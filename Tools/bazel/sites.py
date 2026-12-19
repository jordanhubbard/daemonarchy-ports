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


# ---- GitHub and GitLab archives (USE_GITHUB, USE_GITLAB; GH_TUPLE, GL_TUPLE) ---------------------------------
def _forge_groups(p, prefix, names, defaults, tuples):
    """The variables of bsd.sites.mk's group loop: -> ({var: {group: value}}, [groups in order of appearance])

    Every word of GH_ACCOUNT (or ..._PROJECT, ...) may end in `:group[,group]`; a word without a group sets the DEFAULT
    group. GH_TUPLE and GL_TUPLE add words to these variables first."""
    words = {}
    for n in names:
        words[n] = p.expand(p.vars.get(prefix + n, '')).split() if p.vars.get(prefix + n) else []
    for acct, proj, tag, grp, sub, site in tuples:
        g = ':' + grp if grp else ''
        for n, v in (('ACCOUNT', acct), ('PROJECT', proj), ('TAGNAME', tag)):
            if n in words:
                words[n].append(v + g)
        if 'SITE' in words and site is not None:
            words['SITE'].append(site + g)
        if sub and 'SUBDIR' in words:
            words['SUBDIR'].append(sub.lstrip('/') + g)
    vals = {n: {'DEFAULT': defaults.get(n, '')} for n in names}
    order = ['DEFAULT']
    for n in names:
        for w in words[n]:
            m = re.search(r':([^/:]+)$', w)
            if m:
                v = w[:m.start()]
                for g in m.group(1).split(','):
                    if g not in order:
                        order.append(g)
                    vals[n][g] = v
            else:
                vals[n]['DEFAULT'] = w
    return vals, order


def _gh_extract(tag):
    t = tag.replace('/', '-')
    t = re.sub(r'^[vV]([0-9])', r'\1', t).replace('+', '-')
    return re.sub(r'--+', '-', t)


def forge(p):
    """-> (dists, wrksrc_top, moves, problems) for USE_GITHUB / USE_GITLAB, or None when the port uses neither.

    wrksrc_top is the directory the default archive unpacks to; moves are (top, subdir) of the archives that the framework
    moves below WRKSRC (GH_SUBDIR, group/subdir of a tuple), shallowest first."""
    ex = lambda k: p.expand(p.vars.get(k, ''))
    gh, gl = ex('USE_GITHUB'), ex('USE_GITLAB')
    if not gh and not gl:
        return None
    if gh and gl:
        return [], '', [], ['USE_GITHUB and USE_GITLAB']
    dvf = p.expand(p.distversionfull())
    port = ex('PORTNAME')
    dists, moves, problems = [], [], []
    top = ''
    if gh:
        tup = []
        for t in ex('GH_TUPLE').split():
            m = re.match(r'^([^:]*):([^:]*):([^:]*)((?::[^:/]*)?)((?:/.*)?)$', t)
            if not m:
                problems.append('GH_TUPLE %s' % t[:40])
                continue
            tup.append((m.group(1), m.group(2), m.group(3), m.group(4)[1:], m.group(5), None))
        vals, order = _forge_groups(p, 'GH_', ('ACCOUNT', 'PROJECT', 'TAGNAME', 'SUBDIR'),
                                    {'ACCOUNT': port, 'PROJECT': port, 'TAGNAME': dvf, 'SUBDIR': ''}, tup)
        for g in order:
            if g == 'DEFAULT' and 'nodefault' in gh.split():
                continue
            d = {n: vals[n].get(g, vals[n]['DEFAULT']) for n in vals}
            tsan = d['TAGNAME'].replace('/', '-')
            if g == 'DEFAULT':
                name = '%s-%s-%s' % (d['ACCOUNT'], d['PROJECT'], tsan) if d['TAGNAME'] == dvf else '%s-%s-%s-%s' % (d['ACCOUNT'], d['PROJECT'], dvf, tsan)
            else:
                name = '%s-%s-%s' % (d['ACCOUNT'], d['PROJECT'], tsan)
            url = 'https://codeload.github.com/%s/%s/tar.gz/%s' % (d['ACCOUNT'], d['PROJECT'], d['TAGNAME'])
            dists.append({'name': name + '_GH0.tar.gz', 'urls': [url], 'type': 'tar.gz'})
            t = '%s-%s' % (d['PROJECT'], _gh_extract(d['TAGNAME']))
            if g == 'DEFAULT':
                top = t
                if d['SUBDIR']:
                    problems.append('GH_SUBDIR of the default archive')
            elif d['SUBDIR']:
                moves.append((t, d['SUBDIR']))
            else:
                moves.append((t, ''))
    else:
        tup = []
        for t in ex('GL_TUPLE').split():
            m = re.match(r'^((?:[^:]*://[^:/]*(?::[0-9]{1,5})?(?:/[^:]*[^/])?:)?)([^:]*):([^:]*):([^:]*)((?::[^:/]*)?)((?:/.*)?)$', t)
            if not m:
                problems.append('GL_TUPLE %s' % t[:40])
                continue
            tup.append((m.group(2), m.group(3), m.group(4), m.group(5)[1:], m.group(6), m.group(1).rstrip(':') or None))
        defaults = {'SITE': 'https://gitlab.com', 'ACCOUNT': port, 'PROJECT': port, 'TAGNAME': dvf, 'SUBDIR': ''}
        if not p.vars.get('GL_TAGNAME') and p.vars.get('GL_COMMIT'):
            p.vars['GL_TAGNAME'] = p.vars['GL_COMMIT']
        vals, order = _forge_groups(p, 'GL_', ('SITE', 'ACCOUNT', 'PROJECT', 'TAGNAME', 'SUBDIR'), defaults, tup)
        for g in order:
            if g == 'DEFAULT' and 'nodefault' in gl.split():
                continue
            d = {n: vals[n].get(g, vals[n]['DEFAULT']) for n in vals}
            site, acct, proj, tag = d['SITE'] or defaults['SITE'], d['ACCOUNT'], d['PROJECT'], d['TAGNAME']
            if re.match(r'^[a-f0-9]{40}$', tag):
                name = '%s-%s-%s_GL0.tar.gz' % (acct, proj, tag)
                url = '%s/%s/%s/-/archive/%s/%s-%s.tar.gz' % (site, acct, proj, tag, proj, tag)
                typ = 'tar.gz'
            else:
                name = '%s-%s.tar.bz2' % (proj, tag)
                url = '%s/%s/%s/-/archive/%s/%s' % (site, acct, proj, tag, name)
                typ = 'tar.bz2'
            dists.append({'name': name, 'urls': [url], 'type': typ})
            t = '%s-%s' % (proj, tag)
            if g == 'DEFAULT':
                top = t
                if d['SUBDIR']:
                    problems.append('GL_SUBDIR of the default archive')
            else:
                moves.append((t, d['SUBDIR']))
    moves.sort(key=lambda m: (m[1].count('/'), m[1]))
    return dists, top, moves, problems
