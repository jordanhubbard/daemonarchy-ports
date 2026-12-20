#!/usr/bin/env python3
"""Static translation of simple BSD-make upstream Makefiles (BAZEL-PORTS-006).

A port whose upstream source ships a Makefile for BSD make (`.include <bsd.prog.mk>`) is built by the framework's
default targets, which run make.  There is no make in the 1.7 build.  This tool reads such a Makefile as text, once,
when the port is added to the tree, and writes the equivalent commands as the port's overlay recipes
(`bazel/recipes/<category>_<port>.do-build` and `.do-install`, read by `recipes.apply_overlay`).  The generated
files are checked in and are the build; nothing here runs make, `make -V` or a Makefile.

Understood: `VAR=`, `+=`, `?=`, `:=`, `${VAR}` references, `.include <bsd.prog.mk>`, PROG, SRCS (default PROG.c),
CFLAGS, LDADD, LDFLAGS, MAN/NO_MAN, BINDIR, MANDIR and the `VAR=value` words of the port's MAKE_ARGS.
Refused, with the reason printed: `.if` and every other directive, targets, variable modifiers, unknown variables,
sources that are not C or C++ files, several programs, subdirectories.

usage: bsdmk.py [--root DIR] [--keep] ORIGIN...
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkread  # noqa: E402

RUNTIME = ('CC', 'CXX', 'CFLAGS', 'CXXFLAGS', 'LDFLAGS', 'CPPFLAGS', 'PREFIX', 'LOCALBASE', 'STAGEDIR', 'WRKSRC')
KNOWN = {'LIBM': '-lm', 'LIBUTIL': '-lutil', 'LIBCRYPT': '-lcrypt', 'LIBZ': '-lz', 'LIBMD': '-lmd', 'LIBKVM': '-lkvm',
         'LIBNCURSES': '-lncurses', 'LIBTHREAD': '-lpthread', 'LIBPTHREAD': '-lpthread', 'LIBDEVSTAT': '-ldevstat',
         'LIBBSDXML': '-lbsdxml', 'LIBJAIL': '-ljail', 'LIBPROCSTAT': '-lprocstat', 'LIBGEOM': '-lgeom'}
EMPTY = ('DEBUG_FLAGS', 'COPTS', 'DPADD', 'STRIP', 'PROGNAME_', 'LDFLAGS_', 'WARNS', 'NO_SHARED', 'MK_DEBUG_FILES')


class Refuse(Exception):
    pass


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def logical_lines(text):
    out, cur = [], ''
    for raw in text.split('\n'):
        if raw.endswith('\\'):
            cur += raw[:-1] + ' '
            continue
        cur += raw
        out.append(cur)
        cur = ''
    if cur:
        out.append(cur)
    return out


class Mk:
    def __init__(self, cmd):
        self.v = {'CFLAGS': '${CFLAGS}', 'LDFLAGS': '${LDFLAGS}', 'CXXFLAGS': '${CXXFLAGS}', '.CURDIR': '.', '.OBJDIR': '.',
                  'LDADD': ''}
        self.cmd = dict(cmd)
        self.kind = None

    def expand(self, s, depth=0):
        if depth > 20:
            raise Refuse('variable loop')

        def rep(m):
            n = m.group(1)
            if ':' in n or '(' in n:
                raise Refuse('variable modifier ${%s}' % n)
            if n in RUNTIME:
                if n in self.v and n not in ('CFLAGS', 'LDFLAGS', 'CXXFLAGS'):
                    return self.expand(self.v[n], depth + 1)
                if n in ('CFLAGS', 'LDFLAGS', 'CXXFLAGS') and n in self.v:
                    return self.v[n]
                return m.group(0)
            if n in self.cmd:
                return self.expand(self.cmd[n], depth + 1)
            if n in self.v:
                return self.expand(self.v[n], depth + 1)
            if n == 'BINDIR':
                return '${PREFIX}/bin'
            if n == 'MANDIR':
                return '${PREFIX}/share/man/man'
            if n in KNOWN:
                return KNOWN[n]
            if n in EMPTY:
                return ''
            raise Refuse('unknown variable ${%s}' % n)
        return re.sub(r'\$\{([^}]*)\}', rep, s)

    def parse(self, text):
        for line in logical_lines(text):
            line = re.sub(r'(^|\s)#.*$', '', line).rstrip()
            if not line.strip():
                continue
            if line.startswith('\t'):
                raise Refuse('recipe line (custom target)')
            if line.startswith('.'):
                m = re.match(r'^\.\s*include\s+<(bsd\.[a-z]+\.mk)>\s*$', line)
                if m and m.group(1) in ('bsd.prog.mk', 'bsd.lib.mk', 'bsd.port.mk'):
                    if m.group(1) == 'bsd.port.mk':
                        raise Refuse('bsd.port.mk')
                    self.kind = m.group(1)[4:-3]
                    continue
                raise Refuse('directive ' + line.split()[0] + (' ' + line.split()[1] if len(line.split()) > 1 else ''))
            m = re.match(r'^([A-Za-z_][A-Za-z0-9_.]*)\s*(\+|\?|:|!)?=\s*(.*)$', line)
            if not m:
                raise Refuse('target or unknown syntax: ' + line[:40])
            name, op, val = m.groups()
            if op == '!':
                raise Refuse('shell assignment')
            if name in self.cmd:
                continue   # command line (MAKE_ARGS) wins
            if op == '?':
                if name not in self.v or name in ('CFLAGS', 'LDFLAGS', 'CXXFLAGS'):
                    if name not in self.v:
                        self.v[name] = self.expand(val)
                continue
            if op == '+':
                old = self.v.get(name, '')
                self.v[name] = (old + ' ' + self.expand(val)).strip()
                continue
            self.v[name] = self.expand(val)
            if name == 'LDADD' or name == 'SRCS':
                pass


def words(s):
    return s.split()


def plan(mk, wrksrc, own_man=False):
    if mk.kind != 'prog':
        raise Refuse('bsd.%s.mk is not handled yet' % mk.kind)
    v = lambda n: mk.expand(mk.cmd.get(n) or mk.v.get(n, ''))
    for bad in ('SUBDIR', 'PROGS', 'LIB', 'SHLIB_MAJOR', 'SHAREDIR', 'FILES', 'SCRIPTS', 'INCS', 'CONFS', 'DIRS', 'SYMLINKS', 'BINOWN', 'BINGRP'):
        if mk.v.get(bad, '').strip() and bad not in ('BINOWN', 'BINGRP'):
            raise Refuse(bad + ' is set')
    prog = v('PROG').strip()
    if not prog or len(prog.split()) != 1:
        raise Refuse('no single PROG')
    bindir = v('BINDIR').strip() or '${PREFIX}/bin'
    mandir = v('MANDIR').strip() or '${PREFIX}/share/man/man'
    srcs = words(v('SRCS')) or [prog + '.c']
    objs, lines, cxx = [], [], False
    cf = v('CFLAGS').strip()
    cxf = v('CXXFLAGS').strip()
    for s in srcs:
        base, ext = os.path.splitext(os.path.basename(s))
        if ext not in ('.c', '.cc', '.cpp', '.cxx', '.C'):
            raise Refuse('source %s is not C or C++' % s)
        if not os.path.isfile(os.path.join(wrksrc, s)):
            raise Refuse('source %s missing' % s)
        o = base + '.o'
        if o in objs:
            raise Refuse('object name clash ' + o)
        objs.append(o)
        if ext == '.c':
            lines.append('${CC} %s -c -o %s %s' % (cf, o, s))
        else:
            cxx = True
            lines.append('${CXX} %s -c -o %s %s' % (cxf.replace('${CFLAGS}', '${CXXFLAGS}') if cxf else '${CXXFLAGS}', o, s))
    ld = v('LDFLAGS').strip()
    lines.append('%s %s -o %s %s %s %s' % ('${CXX}' if cxx else '${CC}', ld, prog, ' '.join(objs), v('LDADD').strip(),
                                               ' '.join('-l' + w for w in words(v('LIBADD')))))
    build = [re.sub(r' +', ' ', l).strip() for l in lines]
    inst = []
    inst.append('${MKDIR} ${STAGEDIR}%s' % bindir)
    inst.append('${INSTALL_PROGRAM} %s ${STAGEDIR}%s' % (prog, bindir))
    mans = []
    if not mk.v.get('NO_MAN') and 'NO_MAN' not in mk.cmd:
        ml = []
        for k in sorted(mk.v):
            if k == 'MAN' or re.match(r'^MAN[1-9]$', k):
                ml += words(v(k))
        if 'MAN' not in mk.v and not any(re.match(r'^MAN[1-9]$', k) for k in mk.v):
            ml = [prog + '.1']
        for m in ml:
            n = m.rsplit('.', 1)[-1]
            if not re.match(r'^[1-9]$', n):
                raise Refuse('man page %s' % m)
            if not os.path.isfile(os.path.join(wrksrc, m)):
                if m == prog + '.1' and 'MAN' not in mk.v:
                    continue
                raise Refuse('man page %s missing' % m)
            mans.append((m, n))
    if own_man:   # the port's own recipes install the pages from the compressed copies make would have built
        for m, n in mans:
            build.append('gzip -n -c %s > %s.gz' % (m, m))
        mans = []
    for m, n in mans:
        d = '%s%s' % (mandir, n)
        inst.append('${MKDIR} ${STAGEDIR}%s' % d)
        inst.append('${INSTALL_MAN} %s ${STAGEDIR}%s' % (m, d))
    lk = words(v('LINKS'))
    if len(lk) % 2:
        raise Refuse('odd LINKS')
    for a, b in zip(lk[::2], lk[1::2]):
        inst.append('${LN} -f ${STAGEDIR}%s ${STAGEDIR}%s' % (a, b))
    ml = words(v('MLINKS'))
    if len(ml) % 2:
        raise Refuse('odd MLINKS')
    for a, b in zip(ml[::2], ml[1::2]):
        n, n2 = a.rsplit('.', 1)[-1], b.rsplit('.', 1)[-1]
        inst.append('${MKDIR} ${STAGEDIR}%s%s' % (mandir, n2))
        if own_man:
            raise Refuse('MLINKS with the port installing its own man pages')
        inst.append('${LN} -sf %s ${STAGEDIR}%s%s/%s' % ('../man%s/%s' % (n, a), mandir, n2, b))
    return build, inst


def fetch(url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={'User-Agent': 'bsdmk/1'})
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, 'wb') as f:
        shutil.copyfileobj(r, f)


def translate(root, origin, keep=False):
    import mk2bazel
    p = mkread.evaluate(os.path.join(root, origin), 'amd64')
    distinfo = mkread.parse_distinfo(os.path.join(root, origin, 'distinfo'))
    uses = mk2bazel.split_words(p.expand(p.vars.get('USES', '')))
    dists, _, _, probs = mk2bazel.dists_of(p, distinfo, uses, {})
    if probs:
        raise Refuse('distfiles: ' + probs[0][:60])
    src = [d for d in dists if d.get('kind', 'src') == 'src']
    if len(src) != 1 or not src[0]['urls']:
        raise Refuse('no single source archive')
    for var in ('EXTRA_PATCHES', 'PATCHFILES', 'USE_GITHUB_X'):
        if p.vars.get(var):
            raise Refuse(var + ' is set')
    d = src[0]
    tmp = tempfile.mkdtemp(prefix='bsdmk.')
    try:
        arc = os.path.join(tmp, 'dist', os.path.basename(d['name']))
        for u in d['urls']:
            try:
                fetch(u, arc)
                break
            except Exception:
                continue
        else:
            raise Refuse('cannot fetch ' + d['name'])
        if sha256(arc) != distinfo[d['name']]['sha256']:
            raise Refuse('distfile differs from distinfo')
        work = os.path.join(tmp, 'work')
        os.makedirs(work)
        r = subprocess.run(['tar', '-xf', arc, '-C', work], capture_output=True)
        if r.returncode:
            raise Refuse('cannot unpack')
        tops = os.listdir(work)
        wrksrc = os.path.join(work, tops[0]) if len(tops) == 1 and os.path.isdir(os.path.join(work, tops[0])) else work
        sub = p.expand(p.vars.get('WRKSRC_SUBDIR', ''))
        if sub:
            wrksrc = os.path.join(wrksrc, sub)
        pdir = os.path.join(root, origin, 'files')
        if os.path.isdir(pdir):
            for f in sorted(os.listdir(pdir)):
                if f.startswith('patch-'):
                    with open(os.path.join(pdir, f), 'rb') as fh:
                        r = subprocess.run(['patch', '-d', wrksrc, '-E', '-t', '-s', '-p0'], stdin=fh, capture_output=True)
                    if r.returncode:
                        raise Refuse('patch %s does not apply' % f)
        for h in ('pre-patch', 'post-patch', 'post-extract', 'pre-configure', 'do-configure', 'post-configure', 'pre-build'):
            if any('Makefile' in l or 'makefile' in l for l in p.recipes.get(h, [])):
                raise Refuse('%s edits the Makefile' % h)
        mf = [n for n in ('Makefile', 'makefile', 'BSDmakefile') if os.path.isfile(os.path.join(wrksrc, n))]
        if not mf:
            raise Refuse('no Makefile')
        cmd = {}
        for w in mk2bazel.split_words(p.expand(p.vars.get('MAKE_ARGS', ''))):
            m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)=(.*)$', w)
            if not m:
                raise Refuse('MAKE_ARGS word ' + w)
            cmd[m.group(1)] = m.group(2)
        for var in ('MAKE_ENV', 'ALL_TARGET', 'INSTALL_TARGET', 'MAKEFILE'):
            if p.vars.get(var) and p.expand(p.vars[var]).strip() not in ('', 'all', 'install'):
                if var != 'MAKE_ENV':
                    raise Refuse(var + ' is set')
        mk = Mk(cmd)
        with open(os.path.join(wrksrc, mf[0]), errors='replace') as f:
            mk.parse(f.read())
        own = any(re.search(r'\.gz|/man|MAN', l) for t, ls in p.recipes.items() for l in ls)
        build, inst = plan(mk, wrksrc, own)
        return build, inst, os.path.basename(wrksrc)
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


def write(root, origin, build, inst, top):
    base = os.path.join(root, 'bazel', 'recipes')
    os.makedirs(base, exist_ok=True)
    stem = os.path.join(base, origin.replace('/', '_'))
    head = '# Generated by Tools/bazel/bsdmk.py from the BSD-make Makefile of %s: compile and link (no make is run).\n' % top
    with open(stem + '.do-build', 'w') as f:
        f.write(head)
        f.write('\n'.join(build) + '\n')
    head = '# Generated by Tools/bazel/bsdmk.py from the BSD-make Makefile of %s: install the program and its man pages.\n' % top
    with open(stem + '.do-install', 'w') as f:
        f.write(head)
        f.write('\n'.join(inst) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--keep', action='store_true')
    ap.add_argument('origins', nargs='+')
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    os.chdir(root)
    for o in a.origins:
        try:
            b, i, top = translate(root, o, a.keep)
            write(root, o, b, i, top)
            print('%s: ok' % o)
        except Refuse as e:
            print('%s: refused: %s' % (o, e))
        except Exception as e:
            print('%s: error: %s' % (o, str(e)[:80]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
