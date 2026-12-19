"""Master sites for the Bazel generator: the symbolic MASTER_SITES of ports (CPAN, RG, GH, GNOME, SF, XORG, ...).

The site lists are data of Mk/bsd.sites.mk and are read from it statically (never run); the rules by which
bsd.port.mk and bsd.sites.mk combine `SITE`, `SITE/subdir`, `SITE:group`, MASTER_SITE_SUBDIR and the default
subdirectories are modelled here. A name that is not in the table, or a template whose variables cannot be
evaluated, is reported so that the port is not converted wrongly.
"""
import itertools
import os
import re

import mkread

MAX_URLS = 4          # distinfo checks every download: a few mirrors suffice
ABBREVS = {}
SUBDIRS = {}
SITES = {}
_LOADED = None


def _logical(text):
    return mkread.logical_lines(text)


def load(root):
    """Read Mk/bsd.sites.mk once: MASTER_SITE_<NAME> templates, MASTER_SITES_ABBREVS, MASTER_SITES_SUBDIRS."""
    global _LOADED
    if _LOADED == root:
        return
    path = os.path.join(root, 'Mk', 'bsd.sites.mk')
    SITES.clear()
    ABBREVS.clear()
    SUBDIRS.clear()
    loops = []   # stack of (var, [values]) for .for
    with open(path, errors='replace') as f:
        lines = list(_logical(f.read()))
    for line in lines:
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        m = re.match(r'^\.\s*for\s+(\w+)\s+in\s+(.*)$', s)
        if m:
            loops.append((m.group(1), mkread.strip_comment(m.group(2)).split()))
            continue
        if re.match(r'^\.\s*endfor', s):
            loops.pop()
            continue
        if s.startswith('.'):
            continue
        m = re.match(r'^(MASTER_SITE_\w+)\s*\+?=\s*(.*)$', s)
        if m:
            name = m.group(1)[len('MASTER_SITE_'):]
            body = mkread.strip_comment(m.group(2))
            names = [v for v, _ in loops]
            for combo in itertools.product(*[vals for _, vals in loops]):
                b = body
                for n, v in zip(names, combo):
                    b = b.replace('${%s}' % n, v)
                SITES.setdefault(name, []).extend(b.split())
            continue
        m = re.match(r'^(MASTER_SITES_ABBREVS|MASTER_SITES_SUBDIRS)\s*=\s*(.*)$', s)
        if m:
            tgt = ABBREVS if m.group(1) == 'MASTER_SITES_ABBREVS' else SUBDIRS
            for ent in _words(m.group(2)):
                k, _, v = ent.partition(':')
                tgt[k] = v
    # mirrors derived from other sites: ${MASTER_SITE_X:S,%SUBDIR%,sub/&,}
    for name, urls in list(SITES.items()):
        out = []
        for u in urls:
            m = re.match(r'^\$\{MASTER_SITE_(\w+):S(.)(.*?)\2(.*?)\2(?:g)?\}$', u)
            if m and m.group(1) in SITES:
                for base in SITES[m.group(1)]:
                    if '${' in base:
                        continue
                    out.append(base.replace(m.group(3), m.group(4).replace('&', m.group(3))))
            else:
                out.append(u)
        SITES[name] = out
    SITES['PERL_CPAN'] = ['']
    _LOADED = root


def _words(s):
    """Words of a make list with ${...} kept whole."""
    out, cur, depth = [], '', 0
    for c in s:
        if c == '$':
            cur += c
            continue
        if c == '{':
            depth += 1
        elif c == '}' and depth:
            depth -= 1
        if c.isspace() and not depth:
            if cur:
                out.append(cur)
            cur = ''
        else:
            cur += c
    if cur:
        out.append(cur)
    return out


def _gnome_ver(p):
    dv = p.expand(p.vars.get('DISTVERSION', '')) or p.lookup('PORTVERSION') or ''
    m = re.match(r'^(\d+)(?:\.(\d+))?', dv)
    if not m:
        return ''
    return m.group(1) if int(m.group(1)) >= 10 else '%s.%s' % (m.group(1), m.group(2) or '0')


def _templates(p, site):
    """URL templates of a site for this port, private variables of bsd.sites.mk evaluated."""
    if site not in SITES:
        return None
    saved = {k: p.vars.get(k) for k in ('_GNOME_PATH', '_XFCE_PATH')}
    p.vars['_GNOME_PATH'] = '%SUBDIR%/' + _gnome_ver(p)
    p.vars['_XFCE_PATH'] = '${DISTNAME:S/-${DISTVERSIONFULL}//:tl}/${DISTVERSION:C/^([0-9]+\\.[0-9]+).*/\\1/}'
    out = []
    try:
        for t in SITES[site]:
            if '${' in t:
                t = p.expand(t)
                if '${' in t:
                    continue
            out.append(t)
    finally:
        for k, v in saved.items():
            if v is None:
                p.vars.pop(k, None)
            else:
                p.vars[k] = v
    return out


BACKUP = 'https://distcache.freebsd.org/ports-distfiles/'    # MASTER_SITE_BACKUP of bsd.port.mk (flat, by file name)


def _pick(urls):
    # the Bazel downloader speaks http and https only
    https = [u for u in urls if u.startswith('https')]
    rest = [u for u in urls if u.startswith('http') and not u.startswith('https')]
    ordered = https + rest
    seen = []
    for u in ordered:
        if u not in seen:
            seen.append(u)
    return seen[:MAX_URLS]


def resolve(p, var='MASTER_SITES'):
    """-> ({group: [url prefixes ending in /]}, [problems])  following bsd.port.mk and bsd.sites.mk."""
    load(p.root)
    groups, problems = {}, []
    subdir_var = p.vars.get('MASTER_SITE_SUBDIR') if var == 'MASTER_SITES' else p.vars.get('PATCH_SITE_SUBDIR')
    subdir_var = p.expand(subdir_var).split() if subdir_var is not None else None
    for ent in _words(p.expand(p.vars.get(var, ''))):
        if '://' in ent:
            m = re.match(r'^(.*/):([^/:]+)$', ent)
            u, grp = (m.group(1), m.group(2)) if m else (ent, '')
            for g in (grp.split(',') if grp else ['DEFAULT']):
                groups.setdefault(g, []).append(u)
            continue
        mm = re.match(r'^(.*?):([^/:]+)$', ent)
        urlpath, grp = (mm.group(1), mm.group(2)) if mm else (ent, '')
        if '/' in urlpath:
            site, _, sub = urlpath.partition('/')
            sub = sub.rstrip('/')
        else:
            site, sub = urlpath, None
        site = ABBREVS.get(site, site)
        if site not in SITES:
            problems.append('%s symbolic %s' % (var, site))
            continue
        if sub is None and subdir_var is None and site in SUBDIRS:
            sub = p.expand(SUBDIRS[site])
        tmpls = _templates(p, site)
        if site == 'PERL_CPAN':
            tmpls = _cpan(p, subdir_var)
        if not tmpls:
            problems.append('%s %s has no usable URL' % (var, site))
            continue
        urls = []
        for t in tmpls:
            if sub is not None:
                urls.append(t.replace('%SUBDIR%', sub))
            elif '%SUBDIR%' in t:
                dirs = [d for d in (subdir_var or []) if not d.startswith('CPAN:')]
                if dirs:
                    urls += [t.replace('%SUBDIR%', d.rstrip('/')) for d in dirs]
                else:
                    urls.append(t.replace('%SUBDIR%/', ''))
            else:
                urls.append(t)
        for g in (grp.split(',') if grp else ['DEFAULT']):
            groups.setdefault(g, []).extend(urls)
    return {g: _pick([u if u.endswith('/') or '?' in u else u + '/' for u in us]) for g, us in groups.items()}, problems


def _cpan(p, subdir_var):
    """MASTER_SITE_PERL_CPAN: authors/id/<A>/<AB>/<ABC...> for MASTER_SITE_SUBDIR=CPAN:ABC, otherwise modules/by-module."""
    ent = ''
    for d in subdir_var or []:
        if d.upper().startswith('CPAN:'):
            ent = d[5:]
    out = []
    for t in SITES['PERL_CPAN_BY']:
        if ent and len(ent) >= 2:
            sort = 'authors/id/%s/%s/%s' % (ent[0], ent[:2], ent)
            t = t.replace('%CPANSORT%', sort).replace('%SUBDIR%/', '')
        else:
            t = t.replace('%CPANSORT%', 'modules/by-module')
        t = t.replace('%SUBDIRPLUS%/', re.sub(r'-.*', '', p.expand(p.vars.get('PORTNAME', ''))) + '/')
        out.append(t)
    return out
