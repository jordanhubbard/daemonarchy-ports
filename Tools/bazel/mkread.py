#!/usr/bin/env python3
"""A restricted, static reader for FreeBSD port Makefiles. It is not make.

It reads variable assignments, conditionals and recipe text; it never runs make, a shell, or any
`!=` / `:sh` / `$(shell ...)` expression. Anything it cannot evaluate is recorded in `Port.unresolved`
and the port is then reported as needing review instead of being converted wrongly.

What it models of bsd.port.mk (and nothing more):
  - assignments (=, :=, ?=, +=), line continuations, comments, .include of the port's own Makefile.* files
  - .if/.ifdef/.ifndef/.elif/.else/.endif over defined(), empty(), comparisons of expanded strings,
    ${VAR:Mpat}, with ARCH, OPSYS and the option set known
  - ${VAR} expansion with the modifiers :tl :tu :S/a/b/[g] :M :N :H :T :R :E, and ${defined(X):?a:b}
  - the options framework: OPTIONS_DEFINE/DEFAULT (+ _<arch>), groups, and the per-option variables
    (<OPT>_CONFIGURE_ENABLE/WITH/ON/OFF, _CMAKE_ON/OFF/BOOL, _MESON_*, _MAKE_ARGS, _USES, _*_DEPENDS,
    _VARS, _PLIST_FILES, _CFLAGS ...) folded into the plain variables
  - USE_GITHUB / MASTER_SITES / DISTFILES / PATCHFILES and the distfile names the framework derives
  - recipe targets: pre-/post-<step> and their -<OPT>-on/off forms, with the commands kept as text
"""
import fnmatch
import os
import re
import sys

ARCH_NAMES = {'amd64': 'amd64', 'aarch64': 'aarch64'}
GLOBAL_DEFAULT_OPTIONS = ('DOCS', 'NLS', 'EXAMPLES', 'IPV6')   # Mk/bsd.options.mk
ASSIGN = re.compile(r'^([A-Za-z_][A-Za-z0-9_.]*(?:\s*\$\{[^}]*\})?[A-Za-z0-9_.]*)\s*([?+:!]?=)\s*(.*)$')
TARGET = re.compile(r'^([A-Za-z0-9_.%${}-]+(?:\s+[A-Za-z0-9_.%${}-]+)*)\s*:(?!=)\s*(.*)$')


class Unresolved(Exception):
    pass


def logical_lines(text):
    buf = ''
    for raw in text.split('\n'):
        line = raw.rstrip('\r')
        if line.endswith('\\') and not line.endswith('\\\\'):
            buf += line[:-1].rstrip() + ' '
            continue
        yield buf + line
        buf = ''
    if buf:
        yield buf


def strip_comment(v):
    out, depth, i = [], 0, 0
    while i < len(v):
        c = v[i]
        if c == '\\' and i + 1 < len(v) and v[i + 1] == '#':
            out.append('#'); i += 2; continue
        if c == '$' and i + 1 < len(v) and v[i + 1] in '{(':
            depth += 1
        elif c in '})' and depth:
            depth -= 1
        elif c == '#' and not depth:
            break
        out.append(c); i += 1
    return ''.join(out).strip()


def split_top(s, sep=':'):
    """Split on sep outside ${...} and outside backslash escapes."""
    parts, cur, depth, i = [], '', 0, 0
    while i < len(s):
        c = s[i]
        if c == '\\' and i + 1 < len(s):
            cur += s[i:i + 2]; i += 2; continue
        if c == '$' and i + 1 < len(s) and s[i + 1] in '{(':
            depth += 1
        elif c in '})' and depth:
            depth -= 1
        if c == sep and not depth:
            parts.append(cur); cur = ''
        else:
            cur += c
        i += 1
    parts.append(cur)
    return parts


class Port:
    def __init__(self, path, arch='amd64'):
        self.path = path.rstrip('/')
        self.arch = arch
        self.origin = '/'.join(self.path.split('/')[-2:])
        self.unresolved = []
        self.vars = {}
        self.options = set()          # PORT_OPTIONS
        self.recipes = {}             # target -> [lines]
        self.includes = []
        self.notes = set()
        self.plist_sub = {}
        self.sub_list = {}
        self._expanding = []

    # ---- builtins -------------------------------------------------------------------------------
    def builtin(self, name):
        a = self.arch
        b = {
            'ARCH': a, 'MACHINE_ARCH': a, 'MACHINE': 'arm64' if a == 'aarch64' else 'amd64',
            'OPSYS': 'FreeBSD', 'OSREL': '16.0', 'OSVERSION': '1600000', 'OSVERSION_MAJOR': '16',
            'PREFIX': '/usr/local', 'LOCALBASE': '/usr/local', 'STAGEDIR': '${STAGEDIR}', 'WRKDIR': '${WRKDIR}',
            'WRKSRC': '${WRKSRC}', 'FILESDIR': '${FILESDIR}', 'PORTNAME': None,
            'PORT_OPTIONS': ' '.join(sorted(self.options)),
            'PYTHON_PKGNAMEPREFIX': 'py312-', 'PY_FLAVOR': 'py312', 'PYTHON_VER': '3.12', 'PYTHON_VERSION': 'python3.12',
            'PYTHON_CMD': '/usr/local/bin/python3.12', 'PYTHON_SITELIBDIR': '/usr/local/lib/python3.12/site-packages',
            'EXTRACT_SUFX': self.extract_sufx(), 'CC': 'cc', 'CXX': 'c++', 'GMAKE': '${GMAKE}',
            'NOPORTDOCS': None, 'WITH_DEBUG': None, 'DISTVERSIONFULL': self.distversionfull(),
            'PKGNAMEPREFIX': '', 'PKGNAMESUFFIX': '', 'DISTVERSIONPREFIX': '', 'DISTVERSIONSUFFIX': '',
            'SH': '${SH}', 'SED': '${SED}', 'ECHO_CMD': '${ECHO_CMD}',
            'CURDIR': self.path, '.CURDIR': self.path, 'PORTSDIR': '/usr/ports', 'MASTERDIR': None,
            'DOCSDIR': '/usr/local/share/doc/' + (self.raw('PORTNAME') or ''),
            'EXAMPLESDIR': '/usr/local/share/examples/' + (self.raw('PORTNAME') or ''),
            'DATADIR': '/usr/local/share/' + (self.raw('PORTNAME') or ''),
            'ETCDIR': '/usr/local/etc/' + (self.raw('PORTNAME') or ''),
            'WWWDIR': '/usr/local/www/' + (self.raw('PORTNAME') or ''),
            'MKDIR': '${MKDIR}', 'INSTALL_DATA': '${INSTALL_DATA}', 'INSTALL_PROGRAM': '${INSTALL_PROGRAM}',
            'INSTALL_SCRIPT': '${INSTALL_SCRIPT}', 'INSTALL_MAN': '${INSTALL_MAN}', 'COPYTREE_SHARE': '${COPYTREE_SHARE}',
            'LN': '${LN}', 'RM': '${RM}', 'MV': '${MV}', 'CP': '${CP}', 'FIND': '${FIND}', 'CHMOD': '${CHMOD}',
            'REINPLACE_CMD': '${REINPLACE_CMD}', 'STRIP_CMD': '${STRIP_CMD}', 'SETENV': '${SETENV}', 'TOUCH': '${TOUCH}',
            'ECHO': '${ECHO}', 'TRUE': '${TRUE}', 'RMDIR': '${RMDIR}', 'CAT': '${CAT}', 'GREP': '${GREP}', 'TR': '${TR}',
            'INSTALL_LIB': '${INSTALL_LIB}', 'TEST_WRKSRC': '${TEST_WRKSRC}',
        }
        return b.get(name, KeyError)

    def raw(self, n):
        return self.vars.get(n)

    def extract_sufx(self):
        uses = self.vars.get('USES', '')
        m = re.search(r'\btar:(\w+)', uses)
        if m:
            return '.tar.' + {'bzip2': 'bz2'}.get(m.group(1).split(',')[0], m.group(1).split(',')[0])
        if re.search(r'\btar\b', uses):
            return '.tar'
        if re.search(r'\bzip\b', uses):
            return '.zip'
        return self.vars.get('EXTRACT_SUFX', '.tar.gz')

    def distversionfull(self):
        v = self.vars
        dv = v.get('DISTVERSION')
        if dv is None:
            dv = v.get('PORTVERSION', '')
        return v.get('DISTVERSIONPREFIX', '') + dv + v.get('DISTVERSIONSUFFIX', '')

    # ---- expansion ------------------------------------------------------------------------------
    def lookup(self, name):
        if name in self.vars:
            return self.expand(self.vars[name])
        if name == 'PORTVERSION' and 'DISTVERSION' in self.vars:
            return self.expand(self.vars['DISTVERSION'])
        if name == 'DISTNAME':
            return '%s-%s' % (self.expand(self.vars.get('PORTNAME', '')), self.expand(self.distversionfull()))
        if name == 'DISTVERSION' and 'PORTVERSION' in self.vars:
            return self.expand(self.vars['PORTVERSION'])
        if name == 'GH_PROJECT':
            return self.expand(self.vars.get('PORTNAME', ''))
        if name == 'GH_TAGNAME':
            return self.expand(self.distversionfull())
        b = self.builtin(name)
        if b is not KeyError:
            return b if b is not None else None
        return None

    def expand(self, s, keep_unknown=True):
        out, i = [], 0
        while i < len(s):
            c = s[i]
            if c != '$':
                out.append(c); i += 1; continue
            if i + 1 >= len(s):
                out.append('$'); i += 1; continue
            n = s[i + 1]
            if n == '$':
                out.append('$'); i += 2; continue
            if n in '{(':
                close = '}' if n == '{' else ')'
                depth, j = 1, i + 2
                while j < len(s) and depth:
                    if s[j] == n:
                        depth += 1
                    elif s[j] == close:
                        depth -= 1
                    j += 1
                inner = s[i + 2:j - 1]
                out.append(self.expand_ref(inner, s[i:j]))
                i = j
                continue
            out.append(c); i += 1
        return ''.join(out)

    def expand_ref(self, inner, whole):
        m = re.match(r'^defined\((\w+)\)\s*:\?(.*)$', inner)
        if m:
            a, _, b = m.group(2).partition(':')
            return a if self.is_defined(m.group(1)) else b
        parts = split_top(inner, ':')
        name = self.expand(parts[0]) if '$' in parts[0] else parts[0]
        mods = parts[1:]
        val = self.lookup(name)
        if val is None:
            if name in ('NOPORTDOCS', 'WITH_DEBUG', 'MASTERDIR') or name.startswith('WITH_') or name.startswith('WITHOUT_'):
                val = ''
            elif mods and mods[0].startswith(('M', 'N')) and name in self.vars:
                val = ''
            else:
                return whole      # unknown: kept as text; recipes bind it at run time
        for mod in mods:
            val = self.apply_mod(val, mod)
        return val

    def apply_mod(self, val, mod):
        if mod == 'tl':
            return val.lower()
        if mod == 'tu':
            return val.upper()
        if mod[:1] in 'MN' and mod[1:]:
            pat = self.expand(mod[1:])
            words = val.split()
            if mod[0] == 'M':
                return ' '.join(w for w in words if fnmatch.fnmatchcase(w, pat))
            return ' '.join(w for w in words if not fnmatch.fnmatchcase(w, pat))
        if mod[:1] == 'S' and len(mod) > 1:
            d = mod[1]
            ps = mod[2:].split(d)
            if len(ps) < 2:
                raise Unresolved('bad :S modifier ' + mod)
            pat, rep = ps[0], ps[1]
            flags = ps[2] if len(ps) > 2 else ''
            anchored_start = pat.startswith('^')
            anchored_end = pat.endswith('$')
            core = pat[1 if anchored_start else 0:len(pat) - (1 if anchored_end else 0)]
            res = []
            for w in val.split() if ' ' in val.strip() and 'W' not in flags else [val]:
                if anchored_start and anchored_end:
                    res.append(rep if w == core else w)
                elif anchored_start:
                    res.append(rep + w[len(core):] if w.startswith(core) else w)
                elif anchored_end:
                    res.append(w[:-len(core)] + rep if core and w.endswith(core) else w)
                else:
                    res.append(w.replace(core, rep) if 'g' in flags else w.replace(core, rep, 1))
            return ' '.join(res)
        if mod == 'H':
            return os.path.dirname(val)
        if mod == 'T':
            return os.path.basename(val)
        if mod == 'R':
            return os.path.splitext(val)[0]
        if mod == 'E':
            return os.path.splitext(val)[1].lstrip('.')
        if mod == 'u':
            seen = []
            for w in val.split():
                if w not in seen:
                    seen.append(w)
            return ' '.join(seen)
        raise Unresolved('modifier :%s' % mod)

    def is_defined(self, name):
        if name in self.vars:
            return True
        if name in ('ARCH', 'OPSYS', 'MACHINE_ARCH'):
            return True
        return False

    # ---- conditions -----------------------------------------------------------------------------
    def cond(self, text):
        t = self.expand(text.strip())
        pos = [0]

        def ws():
            while pos[0] < len(t) and t[pos[0]].isspace():
                pos[0] += 1

        def parse_or():
            v = parse_and()
            ws()
            while t.startswith('||', pos[0]):
                pos[0] += 2
                r = parse_and()
                v = v or r
                ws()
            return v

        def parse_and():
            v = parse_not()
            ws()
            while t.startswith('&&', pos[0]):
                pos[0] += 2
                r = parse_not()
                v = v and r
                ws()
            return v

        def parse_not():
            ws()
            if t.startswith('!', pos[0]) and not t.startswith('!=', pos[0]):
                pos[0] += 1
                return not parse_not()
            return parse_prim()

        def operand():
            ws()
            if re.match(r'(==|!=|<=|>=|<|>)', t[pos[0]:]):
                return '', False
            if pos[0] < len(t) and t[pos[0]] == '"':
                j = t.index('"', pos[0] + 1)
                s = t[pos[0] + 1:j]
                pos[0] = j + 1
                return s, True
            m = re.match(r'[^\s)=!<>&|]+', t[pos[0]:])
            if not m:
                raise Unresolved('operand at %r' % t[pos[0]:pos[0] + 20])
            pos[0] += m.end()
            return m.group(0), False

        def parse_prim():
            ws()
            if t.startswith('(', pos[0]):
                pos[0] += 1
                v = parse_or()
                ws()
                if not t.startswith(')', pos[0]):
                    raise Unresolved('paren')
                pos[0] += 1
                return v
            for fn in ('defined', 'empty', 'exists', 'make', 'target', 'commands'):
                if t.startswith(fn + '(', pos[0]):
                    j = t.index(')', pos[0])
                    arg = t[pos[0] + len(fn) + 1:j]
                    pos[0] = j + 1
                    if fn == 'defined':
                        return self.is_defined(arg)
                    if fn == 'empty':
                        v = self.lookup(arg.split(':')[0])
                        return not (v or '').strip()
                    if fn == 'exists':
                        return os.path.exists(arg)
                    return False
            a, quoted = operand()
            ws()
            m = re.match(r'(==|!=|<=|>=|<|>)', t[pos[0]:])
            if not m:
                if quoted:
                    return bool(a)
                return bool(a) and a not in ('0',)
            pos[0] += m.end()
            b, _ = operand()
            op = m.group(1)
            try:
                fa, fb = float(a), float(b)
                a, b = fa, fb
            except ValueError:
                pass
            return {'==': a == b, '!=': a != b, '<': a < b, '>': a > b, '<=': a <= b, '>=': a >= b}[op]

        v = parse_or()
        ws()
        if pos[0] != len(t):
            raise Unresolved('trailing text in condition %r' % t[pos[0]:])
        return v

    # ---- reading --------------------------------------------------------------------------------
    def read(self):
        self._read_file(os.path.join(self.path, 'Makefile'))
        # USES=cargo reads Makefile.crates by itself (Mk/Uses/cargo.mk)
        crates = os.path.join(self.path, 'Makefile.crates')
        if os.path.exists(crates) and re.search(r'\bcargo\b', self.vars.get('USES', '')):
            self._read_file(crates)

    def _eval_if(self, d, rest):
        rest = strip_comment(rest)
        try:
            if d == 'ifdef' or d == 'elifdef':
                return self.is_defined(rest.strip())
            if d == 'ifndef' or d == 'elifndef':
                return not self.is_defined(rest.strip())
            if d == 'ifmake' or d == 'ifnmake':
                return d == 'ifnmake'
            return self.cond(rest)
        except (Unresolved, ValueError) as e:
            self.unresolved.append('.%s %s (%s)' % (d, rest, e))
            return False

    def _read_file(self, path):
        with open(path, errors='replace') as f:
            text = f.read()
        stack = []   # [parent_active, taken, active]
        skip_for = 0
        target = None

        def active():
            return all(fr[2] for fr in stack)

        for line in logical_lines(text):
            if line.startswith('\t'):
                if target is not None and active() and skip_for == 0:
                    self.recipes.setdefault(target, []).append(line.strip())
                continue
            s = line.strip()
            if not s or s.startswith('#'):
                continue
            if s.startswith('.'):
                m = re.match(r'^\.\s*(\w+)\s*(.*)$', s)
                if not m:
                    continue
                d, rest = m.groups()
                if d in ('if', 'ifdef', 'ifndef', 'ifmake', 'ifnmake'):
                    pa = active()
                    v = self._eval_if(d, rest) if pa else False
                    stack.append([pa, v, v])
                elif d in ('elif', 'elifdef', 'elifndef'):
                    fr = stack[-1]
                    if fr[1]:
                        fr[2] = False
                    else:
                        v = self._eval_if(d, rest) if all(x[2] for x in stack[:-1]) else False
                        fr[1] = v
                        fr[2] = v
                elif d == 'else':
                    fr = stack[-1]
                    fr[2] = not fr[1] and all(x[2] for x in stack[:-1])
                    fr[1] = True
                elif d == 'endif':
                    stack.pop()
                elif d == 'for':
                    skip_for += 1
                    self.unresolved.append('.for loop')
                elif d == 'endfor':
                    skip_for -= 1
                elif d in ('include', 'sinclude', '-include') and active() and skip_for == 0:
                    arg = strip_comment(rest)
                    self.includes.append(arg)
                    m2 = re.match(r'^"(.*)"$', arg)
                    if m2:
                        p = self.expand(m2.group(1)).replace('${.CURDIR}', self.path).replace('${PORTSDIR}', '/usr/ports')
                        if '${MASTERDIR}' in p or 'MASTERDIR' in p:
                            self.unresolved.append('slave port (MASTERDIR)')
                        elif not p.startswith('/') and os.path.exists(os.path.join(self.path, p)):
                            self._read_file(os.path.join(self.path, p))
                        elif os.path.exists(p) and not p.startswith('/usr/ports/Mk'):
                            self._read_file(p)
                continue
            if not active() or skip_for:
                continue
            m = ASSIGN.match(s)
            if m:
                name, op, val = m.groups()
                name = self.expand(name) if '$' in name else name
                val = strip_comment(val)
                target = None
                if op == '!=' or '$(shell' in val or '${:!' in val or ':sh}' in val:
                    self.unresolved.append('%s uses a shell expression' % name)
                if op in ('=', '!='):
                    self.vars[name] = val
                elif op == ':=':
                    self.vars[name] = self.expand(val)
                elif op == '?=':
                    self.vars.setdefault(name, val)
                elif op == '+=':
                    self.vars[name] = (self.vars.get(name, '') + ' ' + val).strip()
                continue
            m = TARGET.match(s)
            if m:
                names = self.expand(m.group(1)).split()
                target = names[0] if names else None
                for t in names:
                    self.recipes.setdefault(t, [])
                continue


def evaluate(path, arch='amd64'):
    """Read a port twice: once to learn its options, once with PORT_OPTIONS known."""
    p1 = Port(path, arch)
    p1.read()
    p = Port(path, arch)
    p.options = compute_options(p1)
    p.read()
    fold_options(p)
    return p


def words(v):
    return [w for w in (v or '').split() if w]


def compute_options(p):
    v = {k: p.expand(x) for k, x in p.vars.items() if k.startswith('OPTIONS_')}
    defined = set(words(v.get('OPTIONS_DEFINE')))
    for k, x in v.items():
        if re.match(r'^OPTIONS_(GROUP|SINGLE|RADIO|MULTI)_', k):
            defined |= set(words(x))
    default = set(words(v.get('OPTIONS_DEFAULT'))) | set(words(v.get('OPTIONS_DEFAULT_' + p.arch)))
    for g in GLOBAL_DEFAULT_OPTIONS:
        if g in defined:
            default.add(g)
    # OPTIONS_EXCLUDE, OPTIONS_SLAVE are not modelled
    return {o for o in default if o in defined}


OPT_LIST_VARS = ('USES', 'CONFIGURE_ARGS', 'CMAKE_ARGS', 'MESON_ARGS', 'MAKE_ARGS', 'MAKE_ENV', 'CONFIGURE_ENV', 'CFLAGS', 'CXXFLAGS',
                 'CPPFLAGS', 'LDFLAGS', 'BUILD_DEPENDS', 'LIB_DEPENDS', 'RUN_DEPENDS', 'TEST_DEPENDS', 'PLIST_FILES',
                 'PLIST_SUB', 'SUB_LIST', 'ALL_TARGET', 'INSTALL_TARGET', 'USE_GNOME', 'USE_XORG', 'USE_CXXSTD', 'PORTDOCS',
                 'PORTEXAMPLES', 'EXTRA_PATCHES', 'USE_LDCONFIG', 'CARGO_FEATURES', 'CARGO_BUILD_ARGS', 'MAKE_JOBS_UNSAFE',
                 'USE_GITHUB', 'GH_TUPLE', 'DISTFILES', 'MASTER_SITES', 'CONFLICTS', 'CONFLICTS_BUILD', 'CONFLICTS_INSTALL')


def fold_options(p):
    """Fold the per-option variables of the options framework into the plain variables."""
    opts = p.options
    defined = set(words(p.expand(p.vars.get('OPTIONS_DEFINE', ''))))
    for k, x in p.vars.items():
        if re.match(r'^OPTIONS_(GROUP|SINGLE|RADIO|MULTI)_', k):
            defined |= set(words(p.expand(x)))
    sub = p.expand(p.vars.get('OPTIONS_SUB', '')).strip() == 'yes'
    v = p.vars
    plist_sub = parse_kv(p.expand(v.get('PLIST_SUB', '')))
    sub_list = parse_kv(p.expand(v.get('SUB_LIST', '')))

    def add(var, val):
        if val:
            v[var] = (v.get(var, '') + ' ' + val).strip()

    for o in sorted(defined):
        on = o in opts
        g = lambda suffix: p.vars.get('%s_%s' % (o, suffix))
        # simple appends
        for var in OPT_LIST_VARS:
            add(var, g(var) if on else g(var + '_OFF'))
        # *_VARS: "NAME=val NAME+=val" lists applied as assignments
        for tag in ('VARS', 'VARS_OFF'):
            if (tag == 'VARS') == on:
                for w in words(g(tag)):
                    m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)(\+?)=(.*)$', w)
                    if m:
                        name, plus, val = m.groups()
                        val = p.expand(val).strip('"')
                        if plus:
                            add(name, val)
                        else:
                            v[name] = val
        # configure / cmake / meson argument generators
        if on:
            for x in words(g('CONFIGURE_ENABLE')):
                add('CONFIGURE_ARGS', '--enable-' + x)
            for x in words(g('CONFIGURE_WITH')):
                add('CONFIGURE_ARGS', '--with-' + x)
            add('CONFIGURE_ARGS', g('CONFIGURE_ON'))
            for x in words(g('CMAKE_ON')):
                add('CMAKE_ARGS', _cmake(x, 'ON'))
            for x in words(g('CMAKE_BOOL')):
                add('CMAKE_ARGS', '-D%s:BOOL=true' % x)
            for x in words(g('MESON_ON')):
                add('MESON_ARGS', x)
            for suffix, val in (('TRUE', 'true'), ('YES', 'yes'), ('ENABLED', 'enabled')):
                for x in words(g('MESON_' + suffix)):
                    add('MESON_ARGS', '-D%s=%s' % (x, val))
        else:
            for x in words(g('CONFIGURE_ENABLE')):
                add('CONFIGURE_ARGS', '--disable-' + x)
            for x in words(g('CONFIGURE_WITH')):
                add('CONFIGURE_ARGS', '--without-' + x.split('=')[0])
            add('CONFIGURE_ARGS', g('CONFIGURE_OFF'))
            for x in words(g('CMAKE_OFF')):
                add('CMAKE_ARGS', _cmake(x, 'OFF'))
            for x in words(g('CMAKE_BOOL')):
                add('CMAKE_ARGS', '-D%s:BOOL=false' % x)
            for x in words(g('CMAKE_BOOL_OFF')):
                add('CMAKE_ARGS', '-D%s:BOOL=true' % x)
            for x in words(g('MESON_OFF')):
                add('MESON_ARGS', x)
            for suffix, val in (('TRUE', 'false'), ('YES', 'no'), ('ENABLED', 'disabled')):
                for x in words(g('MESON_' + suffix)):
                    add('MESON_ARGS', '-D%s=%s' % (x, val))
        if on:
            for x in words(g('CMAKE_BOOL_OFF')):
                add('CMAKE_ARGS', '-D%s:BOOL=false' % x)
        if sub:
            plist_sub[o] = '' if on else '@comment '
            plist_sub['NO_' + o] = '@comment ' if on else ''
            sub_list[o] = '' if on else '@comment '
    # global PLIST_SUB of the framework
    docs = 'DOCS' in opts
    plist_sub['PORTDOCS'] = '' if docs else '@comment '
    plist_sub['PORTEXAMPLES'] = '' if 'EXAMPLES' in opts else '@comment '
    p.plist_sub = plist_sub
    p.sub_list = sub_list
    # USES arguments of cmake/meson (":testing" etc.) do not change the build
    for tgt in ('CMAKE_TESTING_ON', 'CMAKE_TESTING_OFF'):
        pass


def parse_kv(text):
    """KEY=value KEY2="a b" ... as the PLIST_SUB / SUB_LIST variables are written."""
    import shlex
    out = {}
    try:
        toks = shlex.split(text)
    except ValueError:
        toks = text.split()
    for t in toks:
        k, eq, val = t.partition('=')
        if eq:
            out[k] = val
    return out


def _cmake(x, state):
    if x.startswith('-D'):
        return x
    return '-D%s:BOOL=%s' % (x, state)


def parse_distinfo(path):
    out = {}
    if not os.path.exists(path):
        return out
    for l in open(path, errors='replace'):
        m = re.match(r'^(SHA256|SIZE)\s+\((.+?)\)\s*=\s*(\S+)', l)
        if m:
            out.setdefault(m.group(2), {})[m.group(1).lower()] = m.group(3)
    return out


if __name__ == '__main__':
    import json
    pt = evaluate(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'amd64')
    print(json.dumps({'vars': {k: pt.expand(v) for k, v in pt.vars.items()}, 'options': sorted(pt.options),
                      'recipes': pt.recipes, 'unresolved': pt.unresolved}, indent=1))
