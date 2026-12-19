#!/usr/bin/env python3
"""Generate bazel/golock/<cat>_<port>.json for ports with GO_MODULE.

Mk/Uses/go.mk fetches the main module (<version>.mod and <version>.zip, both in distinfo) and then runs
`go mod download all` against the Go module proxy: the dependency modules are not in distinfo. A build without
network needs them pinned, so this tool does what the framework does once, here, against the real proxy:

  1. fetch the main module's .mod and .zip and check them against the port's distinfo;
  2. `go mod download all` with GOPROXY=https://proxy.golang.org (the checksum database stays on: every module
     is verified by sum.golang.org when it is downloaded);
  3. the lock is every .mod and .zip file the download left in the module cache, with its SHA-256;
  4. replay what the build does (go mod tidy -e, go mod vendor -e from a file:// proxy made of the locked
     files only, no network) and refuse the lock when that fails.

The proxy is used here and never by a build: the build fetches the files named in the lock from the same URLs
and checks the digests (bazel/fetch.bzl). Network access happens when this tool runs, nowhere else.

usage: golock.py [--root DIR] [--go GO] ORIGIN...      (run from or with --root at the ports tree)
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkread  # noqa: E402

PROXY = 'https://proxy.golang.org'
INFO_TIME = '2000-01-01T00:00:00Z'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''):
            h.update(blk)
    return h.hexdigest()


def escape(path):
    return re.sub(r'[A-Z]', lambda m: '!' + m.group(0).lower(), path)


def key_of(origin):
    return origin.replace('/', '_').replace('-', '_').replace('.', '_').replace('+', '_')


def distinfo_sums(root, origin):
    sums = {}
    for line in open(os.path.join(root, origin, 'distinfo')):
        if line.startswith('SHA256 ('):
            n, _, d = line[len('SHA256 ('):].partition(') = ')
            sums[n] = d.strip()
    return sums


def main_module(root, origin):
    """-> (module path, version, {file name: sha256 from distinfo})"""
    p = mkread.evaluate(origin, 'amd64')
    gm = p.expand(p.vars.get('GO_MODULE', ''))
    if not gm:
        raise SystemExit('%s: no GO_MODULE' % origin)
    name, _, ver = gm.partition('@')
    sums = distinfo_sums(root, origin)
    if not ver:
        zips = [n for n in sums if n.endswith('.zip')]
        if len(zips) != 1:
            raise SystemExit('%s: cannot tell the version of %s from distinfo' % (origin, name))
        ver = os.path.basename(zips[0])[:-len('.zip')]
    want = {n: s for n, s in sums.items() if os.path.basename(n) in (ver + '.mod', ver + '.zip')}
    if len(want) != 2:
        raise SystemExit('%s: distinfo lacks %s.mod/.zip' % (origin, ver))
    return name, ver, want


def fetch(url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as r, open(dest, 'wb') as f:
        shutil.copyfileobj(r, f)


def run(cmd, env, cwd):
    r = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(r.stdout + r.stderr)
        raise SystemExit('%s failed' % ' '.join(cmd))
    return r


def lock_forge(root, origin, go, p):
    """GO_MOD_DIST: the module's source is the port's forge tarball (USE_GITHUB/USE_GITLAB); go.mod is inside it."""
    import mk2bazel
    distinfo = mkread.parse_distinfo(os.path.join(root, origin, 'distinfo'))
    uses = mk2bazel.split_words(p.expand(p.vars.get('USES', '')))
    dists, _, _, probs = mk2bazel.dists_of(p, distinfo, uses, {})
    src = [d for d in dists if d.get('kind', 'src') == 'src']
    if len(src) != 1 or not src[0]['urls']:
        raise SystemExit('%s: no single source archive (%s)' % (origin, '; '.join(probs)[:80]))
    d = src[0]
    tmp = tempfile.mkdtemp(prefix='golock.')
    try:
        arc = os.path.join(tmp, 'dist', os.path.basename(d['name']))
        for u in d['urls']:
            try:
                fetch(u, arc)
                break
            except Exception:
                continue
        else:
            raise SystemExit('%s: cannot fetch %s' % (origin, d['name']))
        if sha256(arc) != distinfo[d['name']]['sha256']:
            raise SystemExit('%s: %s differs from distinfo' % (origin, d['name']))
        work = os.path.join(tmp, 'work')
        os.makedirs(work)
        base = dict(os.environ, GOPATH=os.path.join(tmp, 'gopath'), GOFLAGS='-modcacherw', GO111MODULE='on', GOTOOLCHAIN='local',
                    GOCACHE=os.path.join(tmp, 'gocache'))
        run(['tar', '-xf', arc, '-C', work], base, tmp)
        tops = os.listdir(work)
        wrksrc = os.path.join(work, tops[0]) if len(tops) == 1 else work
        sub = p.expand(p.vars.get('WRKSRC_SUBDIR', ''))
        if sub:
            wrksrc = os.path.join(wrksrc, sub)
        if not os.path.exists(os.path.join(wrksrc, 'go.mod')):
            raise SystemExit('%s: no go.mod in the source' % origin)
        cache = os.path.join(tmp, 'gopath', 'pkg', 'mod', 'cache', 'download')
        run([go, 'mod', 'download', 'all'], dict(base, GOPROXY=PROXY), wrksrc)
        files = []
        for f in sorted(glob.glob(os.path.join(cache, '**', '@v', '*'), recursive=True)):
            if f.endswith(('.mod', '.zip')):
                files.append({'file': os.path.relpath(f, cache), 'sha256': sha256(f)})
        proxy = os.path.join(tmp, 'proxy')
        for e in files:
            dst = os.path.join(proxy, e['file'])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy(os.path.join(cache, e['file']), dst)
        write_infos(proxy)
        env = dict(base, GOPATH=os.path.join(tmp, 'gopath2'), GOPROXY='file://' + proxy, GOSUMDB='off')
        run([go, 'mod', 'tidy', '-e'], env, wrksrc)
        if files:
            run([go, 'mod', 'vendor', '-e'], env, wrksrc)
        out = os.path.join(root, 'bazel', 'golock', key_of(origin) + '.json')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w') as f:
            json.dump({'source': 'forge', 'dist': d['name'], 'proxy': PROXY, 'files': files}, f, indent=0, sort_keys=True)
            f.write('\n')
        return len(files)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def lock_one(root, origin, go):
    p = mkread.evaluate(origin, 'amd64')
    if p.vars.get('GO_MOD_DIST'):
        return lock_forge(root, origin, go, p)
    name, ver, want = main_module(root, origin)
    esc = escape(name)
    tmp = tempfile.mkdtemp(prefix='golock.')
    try:
        dist = os.path.join(tmp, 'dist')
        for ext in ('mod', 'zip'):
            dest = os.path.join(dist, ver + '.' + ext)
            fetch('%s/%s/@v/%s.%s' % (PROXY, esc, ver, ext), dest)
            exp = [s for n, s in want.items() if n.endswith('.' + ext)][0]
            if sha256(dest) != exp:
                raise SystemExit('%s: %s.%s differs from distinfo' % (origin, ver, ext))
        gopath = os.path.join(tmp, 'gopath')
        base = dict(os.environ, GOPATH=gopath, GOFLAGS='-modcacherw', GO111MODULE='on', GOTOOLCHAIN='local',
                    GOCACHE=os.path.join(tmp, 'gocache'))
        # what go-post-fetch does: go.mod beside the distfiles, go mod download all
        fdir = os.path.join(tmp, 'fetch')
        os.makedirs(fdir)
        shutil.copy(os.path.join(dist, ver + '.mod'), os.path.join(fdir, 'go.mod'))
        run([go, 'mod', 'download', 'all'], dict(base, GOPROXY=PROXY), fdir)
        cache = os.path.join(gopath, 'pkg', 'mod', 'cache', 'download')
        files = []
        for f in sorted(glob.glob(os.path.join(cache, '**', '@v', '*'), recursive=True)):
            if not f.endswith(('.mod', '.zip')):
                continue
            rel = os.path.relpath(f, cache)
            if rel.startswith(esc + '/@v/' + ver + '.'):
                continue    # the main module itself comes from distinfo
            files.append({'file': rel, 'sha256': sha256(f)})
        # replay: extract the main zip, then the build's tidy and vendor from a file:// proxy of the locked files
        proxy = os.path.join(tmp, 'proxy')
        for e in files:
            d = os.path.join(proxy, e['file'])
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy(os.path.join(cache, e['file']), d)
        write_infos(proxy)
        work = os.path.join(tmp, 'work')
        os.makedirs(work)
        run(['tar', '-xf', os.path.join(dist, ver + '.zip'), '-C', work], base, tmp)
        wrksrc = os.path.join(work, name + '@' + ver)
        env = dict(base, GOPATH=os.path.join(tmp, 'gopath2'), GOPROXY='file://' + proxy, GOSUMDB='off')
        run([go, 'mod', 'tidy', '-e'], env, wrksrc)
        run([go, 'mod', 'vendor', '-e'], env, wrksrc)
        out = os.path.join(root, 'bazel', 'golock', key_of(origin) + '.json')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w') as f:
            json.dump({'module': name, 'version': ver, 'proxy': PROXY, 'files': files}, f, indent=0, sort_keys=True)
            f.write('\n')
        return len(files)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def write_infos(proxy):
    """.info files for a file:// proxy (the proxy protocol wants them; the time is not used by the build)"""
    for f in glob.glob(os.path.join(proxy, '**', '@v', '*.mod'), recursive=True):
        info = f[:-len('.mod')] + '.info'
        ver = os.path.basename(f)[:-len('.mod')]
        if not os.path.exists(info):
            with open(info, 'w') as o:
                o.write(json.dumps({'Version': ver, 'Time': INFO_TIME}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--go', default='go')
    ap.add_argument('origins', nargs='+')
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    os.chdir(root)
    rc = 0
    for o in a.origins:
        try:
            n = lock_one(root, o, a.go)
            print('%s: %d files' % (o, n))
        except SystemExit as e:
            print('%s: FAILED %s' % (o, e))
            rc = 1
    return rc


if __name__ == '__main__':
    sys.exit(main())
