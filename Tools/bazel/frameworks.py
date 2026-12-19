"""Dependency tables of the USE_GNOME and USE_XORG frameworks, read from Mk/Uses/gnome.mk and xorg.mk.

The component definitions in those files are data: `<component>_{BUILD,LIB,LIB_PC,RUN}_DEPENDS` lines and
`<component>_USE_GNOME_IMPL` (the components a component implies). They are read statically; make is not run.
A component whose definition does more than add dependencies (a PRE_PATCH, a CONFIGURE_TARGET) is not modelled,
and the port that uses it is reported.
"""
import os
import re

import mkread

_CACHE = {}
DEP = re.compile(r'^([A-Za-z0-9+_.-]+?)_(BUILD|LIB_PC|LIB|RUN|PATCH)_DEPENDS\s*=\s*(.*)$')
IMPL = re.compile(r'^([A-Za-z0-9+_.-]+?)_USE_GNOME_IMPL\s*\+?=\s*(.*)$')
SPECIAL = re.compile(r'^([A-Za-z0-9+_.-]+?)_(PRE_PATCH|CONFIGURE_TARGET|MAKE_ENV|CONFIGURE_ENV|CONFIGURE_ARGS)\s*\+?=\s*(.*)$')


def _origins(text):
    out = []
    for t in text.split():
        m = re.search(r':([A-Za-z0-9_+.-]+/[A-Za-z0-9_+.-]+)(?::\w+)?$', t)
        if m:
            out.append(m.group(1))
    return out


def load(root, fw):
    key = (root, fw)
    if key in _CACHE:
        return _CACHE[key]
    deps, impl, special = {}, {}, {}
    path = os.path.join(root, 'Mk', 'Uses', fw + '.mk')
    lines = []
    if os.path.exists(path):
        with open(path, errors='replace') as f:
            lines = list(mkread.logical_lines(f.read()))
    raw = {}
    for ln in lines:
        s = mkread.strip_comment(ln.strip())
        m = re.match(r'^([A-Za-z0-9+_.-]+)\s*\+?=\s*(.*)$', s)
        if m:
            raw[m.group(1)] = m.group(2)
    for ln in lines:
        s = mkread.strip_comment(ln.strip())
        m = DEP.match(s)
        if m:
            val = m.group(3)
            ref = re.match(r'^\$\{(\w[\w+.-]*)\}$', val.strip())
            if ref and ref.group(1) in raw:       # xaw_LIB_PC_DEPENDS= ${xaw7_LIB_PC_DEPENDS}
                val = raw[ref.group(1)]
            deps.setdefault(m.group(1), {}).setdefault(m.group(2), []).extend(_origins(val))
            continue
        m = IMPL.match(s)
        if m:
            impl.setdefault(m.group(1), []).extend(m.group(2).split())
            continue
        m = SPECIAL.match(s)
        if m:
            special.setdefault(m.group(1), {})[m.group(2)] = m.group(3)
    _CACHE[key] = (deps, impl, special)
    return _CACHE[key]


def components(root, fw, use):
    """USE_GNOME / USE_XORG words -> ([(component, mode)], problems); mode is '', 'build', 'run' or 'both'."""
    deps, impl, special = load(root, fw)
    known = set(deps) | set(impl) | set(special)
    out, problems = [], []

    def add(c, mode):
        if (c, mode) not in out:
            out.append((c, mode))

    for w in use.split():
        c, _, mode = w.partition(':')
        if c not in known and fw == 'gnome' and c not in ('intltool', 'introspection', 'gnomeprefix', 'intlhack'):
            problems.append('USE_%s component %s is not in %s.mk' % (fw.upper(), c, fw))
            continue
        add(c, mode)
        stack = list(impl.get(c, []))
        seen = set()
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            add(x, '')
            stack += impl.get(x, [])
    return out, problems


def gnome(root, use):
    """-> (dep origins, configure_args, env, problems) for USE_GNOME."""
    deps, impl, special = load(root, 'gnome')
    comps, problems = components(root, 'gnome', use)
    origins, cargs, env = [], [], {}
    for c, mode in comps:
        d = deps.get(c, {})
        if mode == 'build' and 'BUILD' in d:
            cand = d['BUILD']
        elif mode == 'run' and 'RUN' in d:
            cand = d['RUN']
        elif 'LIB' in d:
            cand = d['LIB']
        else:
            cand = d.get('BUILD', []) + d.get('RUN', [])
        origins += cand + d.get('PATCH', [])
        sp = special.get(c, {})
        if 'PRE_PATCH' in sp or 'CONFIGURE_TARGET' in sp:
            problems.append('USE_GNOME=%s needs %s' % (c, ' '.join(sorted(set(sp) & {'PRE_PATCH', 'CONFIGURE_TARGET'}))))
        if c == 'gnomeprefix':
            cargs += ['--localstatedir=/usr/local/share', '--with-html-dir=/usr/local/share/doc', '--disable-gtk-doc',
                      '--with-gconf-source=xml:merged:/usr/local/etc/gconf/gconf.xml.defaults']
            env['GTKDOC'] = 'false'
        elif c == 'introspection':
            env['GI_SCANNER_DISABLE_CACHE'] = '1'
        elif 'CONFIGURE_ARGS' in sp or 'CONFIGURE_ENV' in sp or 'MAKE_ENV' in sp:
            problems.append('USE_GNOME=%s sets build variables' % c)
    return origins, cargs, env, problems


def xorg(root, use, gnu_configure):
    deps, impl, special = load(root, 'xorg')
    origins, problems = [], []
    for w in use.split():
        c, _, mode = w.partition(':')
        d = deps.get(c)
        if d is None:
            problems.append('USE_XORG component %s is not in xorg.mk' % c)
            continue
        origins += d.get('LIB_PC', []) + d.get('BUILD', []) + (d.get('BUILD', []) if mode == 'both' else [])
    cargs = ['--x-libraries=/usr/local/lib', '--x-includes=/usr/local/include'] if gnu_configure else []
    return origins, cargs, problems


# --- Qt (Mk/Uses/qt.mk) -----------------------------------------------------------------------------------------------

def qt_dirs(ver):
    """QT_<NAME>DIR_REL of Mk/Uses/qt.mk for Qt 5 or 6: directory relative to the prefix."""
    rel = 'qt' + ver
    d = {'LIB': 'lib/' + rel, 'INC': 'include/' + rel, 'LIBEXEC': 'libexec/' + rel, 'DATA': 'share/' + rel,
         'DOC': 'share/doc/' + rel, 'EXAMPLE': 'share/examples/' + rel}
    d['ARCH'] = d['LIB']
    d['BIN'] = d['ARCH'] + '/bin'
    d['PLUGIN'] = d['ARCH'] + '/plugins'
    d['IMPORT'] = d['ARCH'] + '/imports'
    d['QML'] = d['ARCH'] + '/qml'
    d['SBOM'] = d['ARCH'] + '/sbom'
    d['L10N'] = d['DATA'] + '/translations'
    d['TEST'] = d['DATA'] + '/tests'
    d['MKSPEC'] = d['ARCH'] + '/mkspecs'
    d['TOOL'] = d['LIBEXEC'] if ver == '6' else d['BIN']
    return d


def _qt_table(root):
    key = (root, 'qt-table')
    if key in _CACHE:
        return _CACHE[key]
    path = os.path.join(root, 'Mk', 'Uses', 'qt.mk')
    ports, lists = {}, {}
    if os.path.exists(path):
        with open(path, errors='replace') as f:
            lines = [mkread.strip_comment(l.strip()) for l in mkread.logical_lines(f.read())]
        loop = None
        for s in lines:
            m = re.match(r'^\.\s*for\s+db\s+in\s+(.*)$', s)
            if m:
                loop = m.group(1).split()
                continue
            if re.match(r'^\.\s*endfor', s):
                loop = None
                continue
            m = re.match(r'^(_USE_QT(?:_COMMON|5_ONLY|6_ONLY))\s*=\s*(.*)$', s)
            if m:
                lists[m.group(1)] = m.group(2).split()
                continue
            m = re.match(r'^(qt-[\w+.${}-]+)_PORT\s*=\s*(\S+)', s)
            if m:
                for db in (loop or [None]):
                    name, val = m.group(1), m.group(2)
                    if db is not None:
                        name, val = name.replace('${db}', db), val.replace('${db}', db)
                    ports[name[3:]] = val
    _CACHE[key] = (ports, lists)
    return _CACHE[key]


def qt(root, ver, use):
    """USE_QT words -> (dep origins, problems) for Qt version `ver` ('5' or '6')."""
    ports, lists = _qt_table(root)
    valid = set(lists.get('_USE_QT_COMMON', [])) | set(lists.get('_USE_QT%s_ONLY' % ver, []))
    origins, problems = [], []
    for w in use.split():
        c, _, typ = w.partition(':')
        if c not in valid:
            problems.append('USE_QT component %s is not in qt.mk for Qt %s' % (c, ver))
            continue
        if typ == 'test':
            continue
        v = ports.get(c)
        if v is None:
            problems.append('USE_QT component %s has no port in qt.mk' % c)
            continue
        o = v.replace('${_QT_RELNAME}', 'qt' + ver).split('@')[0]
        if re.match(r'^[\w.+-]+/[\w.+-]+$', o) and o not in origins:
            origins.append(o)
        elif not re.match(r'^[\w.+-]+/[\w.+-]+$', o):
            problems.append('USE_QT component %s port %s' % (c, v))
    return origins, problems


def _kde_table(root):
    key = (root, 'kde-table')
    if key in _CACHE:
        return _CACHE[key]
    path = os.path.join(root, 'Mk', 'Uses', 'kde.mk')
    ports = {}
    if os.path.exists(path):
        with open(path, errors='replace') as f:
            lines = [mkread.strip_comment(l.strip()) for l in mkread.logical_lines(f.read())]
        for s in lines:
            m = re.match(r'^kde-([\w+.-]+)_PORT([56]?)\s*=\s*(\S+)', s)
            if m:
                ports.setdefault(m.group(1), {})[m.group(2)] = m.group(3)
    _CACHE[key] = ports
    return ports


def kde(root, ver, use):
    """USE_KDE words -> (dep origins, problems) for KDE Frameworks `ver` ('5' or '6'); components that do not depend on
    the version (ecm, breeze-icons, apidox ...) are the ones of version 6"""
    ports = _kde_table(root)
    origins, problems = [], []
    for w in use.split():
        c, _, typ = w.partition(':')
        if typ == 'test':
            continue
        ent = ports.get(c)
        if ent is None:
            problems.append('USE_KDE component %s is not in kde.mk' % c)
            continue
        v = ent.get(ver) or ent.get('')
        if v is None or '${kde-' in v or '${_QT_RELNAME}' in v.split('@')[0]:
            problems.append('USE_KDE component %s has no port for KDE %s' % (c, ver))
            continue
        o = v.replace('${_KDE_VERSION}', ver).replace('${KDE_PLASMA_DEFAULT}', '6').replace('${_PLASMA_VER}', '6').split('@')[0]
        if re.match(r'^[\w.+-]+/[\w.+-]+$', o):
            if o not in origins:
                origins.append(o)
        else:
            problems.append('USE_KDE component %s port %s' % (c, v))
    return origins, problems
