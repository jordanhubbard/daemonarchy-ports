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
import warnings

warnings.filterwarnings('ignore', category=FutureWarning)

ARCH_NAMES = {'amd64': 'amd64', 'aarch64': 'aarch64'}
GLOBAL_DEFAULT_OPTIONS = ('DOCS', 'NLS', 'EXAMPLES', 'IPV6')   # Mk/bsd.options.mk
ASSIGN = re.compile(r'^([A-Za-z_][A-Za-z0-9_.]*(?:\s*\$\{[^}]*\})?[A-Za-z0-9_.]*)\s*([?+:!]?=)\s*(.*)$')
TARGET = re.compile(r'^([A-Za-z0-9_.%${}-]+(?:\s+[A-Za-z0-9_.%${}-]+)*)\s*:(?!=)\s*(.*)$')


RUNTIME_KEEP = ('WRKSRC', 'WRKDIR', 'STAGEDIR', 'FILESDIR', 'TEST_WRKSRC')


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



_CONSTS = {}


def _first(path, pattern, default=''):
    try:
        with open(path, errors='replace') as f:
            m = re.search(pattern, f.read(), re.M)
        return m.group(1).strip() if m else default
    except OSError:
        return default


def consts(root):
    """Versions the frameworks pin, read from Mk/bsd.default-versions.mk and the lang/ version files."""
    if root not in _CONSTS:
        dv = os.path.join(root, 'Mk', 'bsd.default-versions.mk')
        perl = _first(dv, r'^PERL5_DEFAULT\?=\s*([0-9.]+)', '5.42')
        pv = _first(os.path.join(root, 'lang', 'perl' + perl, 'version.mk'), r'^PERL_VERSION=\s*([0-9.]+)', perl + '.0')
        ruby = _first(dv, r'^RUBY_DEFAULT\?=\s*([0-9.]+)', '3.4')
        _CONSTS[root] = {'PERL_VER': perl, 'PERL_VERSION': pv, 'RUBY_VER': ruby}
    return _CONSTS[root]


def framework_vars(p):
    """Variables that Mk/Uses/perl5.mk and gem.mk define for a port, with the values this tree pins."""
    uses = p.vars.get('USES', '')
    out = {}
    c = consts(p.root)
    if re.search(r'\bperl5\b', uses):
        pv = c['PERL_VER']
        out.update({'PERL_VER': pv, 'PERL_VERSION': c['PERL_VERSION'], 'PERL_ARCH': 'mach', 'PERL_PORT': 'perl' + pv,
                    'SITE_PERL_REL': 'lib/perl5/site_perl', 'SITE_ARCH_REL': 'lib/perl5/site_perl/mach/' + pv,
                    'SITE_MAN3_REL': 'lib/perl5/site_perl/man/man3', 'SITE_MAN1_REL': 'lib/perl5/site_perl/man/man1',
                    'SITE_PERL': '/usr/local/lib/perl5/site_perl', 'SITE_ARCH': '/usr/local/lib/perl5/site_perl/mach/' + pv,
                    'SITE_MAN3': '/usr/local/lib/perl5/site_perl/man/man3', 'SITE_MAN1': '/usr/local/lib/perl5/site_perl/man/man1',
                    'PERL': '/usr/local/bin/perl', 'PERL5': '/usr/local/bin/perl', 'PERLMANPREFIX': '/usr/local/lib/perl5/site_perl',
                    'PACKLIST_DIR': '/usr/local/lib/perl5/site_perl/mach/%s/auto' % pv})
    if re.search(r'\b(gem|ruby)\b', uses):
        rv = c['RUBY_VER']
        base = 'lib/ruby/gems/' + rv
        name = p.expand(p.vars.get('GEM_NAME', '')) or p.lookup('DISTNAME')
        out.update({'RUBY_VER': rv, 'RUBY': '/usr/local/bin/ruby', 'RUBY_ARCH': 'x86_64-freebsd', 'GEMS_BASE_DIR': base,
                    'CACHE_DIR': base + '/cache', 'DOC_DIR': base + '/doc', 'EXT_DIR': base + '/extensions',
                    'GEMS_DIR': base + '/gems', 'PLUGINS_DIR': base + '/plugins', 'SPEC_DIR': base + '/specifications',
                    'GEM_NAME': name, 'GEM_LIB_DIR': base + '/gems/' + name, 'GEM_DOC_DIR': base + '/doc/' + name,
                    'GEM_SPEC': base + '/specifications/' + name + '.gemspec', 'GEM_CACHE': base + '/cache/' + name + '.gem',
                    'GEMSPEC': p.expand(p.vars.get('PORTNAME', '')) + '.gemspec', 'RUBYGEMBIN': '/usr/local/bin/gem'})
    return out


_KDE = {}


def kde_versions(root):
    """KDE_*_VERSION/BRANCH defaults of Mk/Uses/kde.mk"""
    if root not in _KDE:
        v = {}
        path = os.path.join(root, 'Mk', 'Uses', 'kde.mk')
        if os.path.exists(path):
            for m in re.finditer(r'^(KDE_(?:PLASMA|FRAMEWORKS|APPLICATIONS)\d_(?:VERSION|BRANCH)|KDE_PIM\d_SHLIB_VER)\?=\s*(\S+)', open(path, errors='replace').read(), re.M):
                v[m.group(1)] = m.group(2)
        _KDE[root] = v
    return _KDE[root]


def kde_defaults(p):
    """Lines for _run: what Mk/Uses/kde.mk defines for a port that uses it: the version variables and, for a port of a KDE
    distribution (kde-applications, kde-plasma, kde-frameworks), the ?= settings of the category"""
    uses = p.vars.get('USES', '')
    m = re.search(r'(?:^|\s)kde:(\d)', uses)
    if not m and 'kde' not in uses.split():
        return []
    cats = p.vars.get('CATEGORIES', '').split()
    kv = m.group(1) if m else '6'
    v = kde_versions(p.root)
    pv = '6lts' if 'kde-plasma6lts' in cats else '6'
    out = ['KDE_PREFIX?=\t/usr/local', '_KDE_VERSION?=\t' + kv, '_PLASMA_VER?=\t' + pv, 'KDE_PLASMA_DEFAULT?=\t6']
    for k, val in sorted(v.items()):
        if k.endswith(('_VERSION', '_BRANCH', '_SHLIB_VER')):
            out.append('%s?=\t%s' % (k, val))
    out += ['KDE_PLASMA_VERSION?=\t${KDE_PLASMA%s_VERSION}' % pv, 'KDE_PLASMA_BRANCH?=\t${KDE_PLASMA%s_BRANCH}' % pv,
            'KDE_FRAMEWORKS_VERSION?=\t${KDE_FRAMEWORKS%s_VERSION}' % kv, 'KDE_FRAMEWORKS_BRANCH?=\t${KDE_FRAMEWORKS%s_BRANCH}' % kv,
            'KDE_APPLICATIONS_VERSION?=\t${KDE_APPLICATIONS6_VERSION}', 'KDE_APPLICATIONS_BRANCH?=\t${KDE_APPLICATIONS6_BRANCH}']
    fw = v.get('KDE_FRAMEWORKS%s_VERSION' % kv, '')
    pl = v.get('KDE_PLASMA%s_VERSION' % pv, '')
    ap = v.get('KDE_APPLICATIONS6_VERSION', '')
    if 'kde-applications' in cats:
        out += ['PORTVERSION?=\t' + ap, 'MASTER_SITES?=\tKDE/%s/release-service/%s/src' % (v.get('KDE_APPLICATIONS6_BRANCH', 'stable'), ap),
                'DIST_SUBDIR?=\tKDE/release-service/' + ap]
        if 'DOCS' in (p.vars.get('OPTIONS_DEFINE', '') + ' ').split():
            out += ['DOCSDIR=\t/usr/local/share/doc', 'PORTDOCS?=\tHTML/*', 'USE_KDE+=\tdoctools:build']
    elif 'kde-plasma' in cats or 'kde-plasma6lts' in cats:
        out += ['PORTVERSION?=\t' + pl, 'PKGNAMEPREFIX?=\tplasma%s-' % pv, 'MASTER_SITES?=\tKDE/%s/plasma/%s' % (v.get('KDE_PLASMA%s_BRANCH' % pv, 'stable'), pl),
                'DIST_SUBDIR?=\tKDE/plasma/' + pl]
    elif 'kde-frameworks' in cats:
        out += ['PORTVERSION?=\t' + fw, 'PKGNAMEPREFIX?=\tkf%s-' % kv,
                'MASTER_SITES?=\tKDE/%s/frameworks/%s' % (v.get('KDE_FRAMEWORKS%s_BRANCH' % kv, 'stable'), fw.rpartition('.')[0]),
                'DIST_SUBDIR?=\tKDE/frameworks/' + (fw.rpartition('.')[0] if kv == '6' else fw)]
    return out


def java_defaults(p):
    """Mk/Uses/java.mk for a port that only installs files (USES=java without ant/build/extract): where jars go, and the JDK the
    framework picks (the default of bsd.default-versions.mk for amd64/aarch64 is 25; JAVA_VERSION of the port restricts it)."""
    uses = p.vars.get('USES', '')
    if not re.search(r'(?:^|\s)java(?:[:\s]|$)', uses):
        return []
    allv = [8, 11, 17, 21, 25, 26, 27]
    want = p.expand(p.vars.get('JAVA_VERSION', '')).split()
    ok = set()
    for w in want or [str(v) for v in allv]:
        if w.endswith('+') and w[:-1].isdigit():
            ok |= {v for v in allv if v >= int(w[:-1])}
        elif w.isdigit():
            ok.add(int(w))
    pick = next((v for v in (25, 25, 21, 17, 11, 8, 27, 26) if v in ok), None)
    out = ['JAVASHAREDIR?=\t${PREFIX}/share/java', 'JAVAJARDIR?=\t${JAVASHAREDIR}/classes', 'JAVALIBDIR?=\t${LOCALBASE}/share/java/classes',
           'PLIST_SUB+=\tJAVASHAREDIR="${JAVASHAREDIR:S,^${PREFIX}/,,}" JAVAJARDIR="${JAVAJARDIR:S,^${PREFIX}/,,}"',
           'SUB_LIST+=\tJAVASHAREDIR="${JAVASHAREDIR}" JAVAJARDIR="${JAVAJARDIR}" JAVALIBDIR="${JAVALIBDIR}"']
    if pick:
        out += ['JAVA_PORT=\tjava/openjdk%d' % pick, 'JAVA_HOME=\t${LOCALBASE}/openjdk%d' % pick, 'JAVA_PORT_VERSION=\t%d' % pick,
                'JAVA_PORT_OS=\tnative', 'JAVA_PORT_VENDOR=\topenjdk']
        for n, t in (('JAVAC', 'javac'), ('JAR', 'jar'), ('JAVA', 'java'), ('JAVADOC', 'javadoc'), ('JAVAP', 'javap'),
                     ('JAVA_KEYTOOL', 'keytool')):
            out.append('%s?=\t${JAVA_HOME}/bin/%s' % (n, t))
        out.append('RUN_DEPENDS+=\t${LOCALBASE}/openjdk%d/bin/java:${JAVA_PORT}' % pick)
    # USES=java:ant: the default do-build runs ant (the JDK and ant are host tools of the build driver)
    ja = [x for u in uses.split() if u.split(':')[0] == 'java' for a in u.split(':')[1:] for x in a.split(',')]
    if 'ant' in ja:
        out += ['DESTDIRNAME=\t-Dfreebsd.ports.destdir', 'ANT=\tant', 'ALL_TARGET?=']
        if 'do-build' not in p.recipes:
            out += ['do-build:', '\t@cd ${BUILD_WRKSRC} && ant ' + ' '.join(
                x for x in (p.expand(p.vars.get('MAKE_ARGS', '')), p.expand(p.vars.get('ALL_TARGET', ''))) if x.strip())]
    return out


def xorg_cat_defaults(p):
    """Lines for _run: Mk/Uses/xorg-cat.mk for USES=xorg-cat:<category>[,meson|autotools] (the dist directory, the site, the
    build system, the libraries a category needs).  The font category without NOFONT (USES=fonts) is left to the caller."""
    m = re.search(r'(?:^|\s)xorg-cat(?::(\S+))?(?:\s|$)', p.vars.get('USES', ''))
    if not m:
        return []
    args = (m.group(1) or '').split(',')
    cats = [a for a in args if a in ('app', 'data', 'doc', 'driver', 'font', 'lib', 'proto', 'test', 'util')]
    sysm = [a for a in args if a in ('autotools', 'meson')]
    if len(cats) != 1 or len(args) != len(cats) + len(sysm) or len(sysm) > 1:
        return []
    cat = cats[0]
    meson = sysm == ['meson']
    out = ['DIST_SUBDIR=\txorg/' + cat]
    if not re.search(r'(?:^|\s)tar(?:[:\s]|$)', p.vars.get('USES', '')):
        out.append('EXTRACT_SUFX?=\t.tar.xz')
    out.append('USES+=\tmeson' if meson else 'GNU_CONFIGURE=\tyes')
    if p.vars.get('USE_GITLAB'):
        out += ['GL_SITE?=\thttps://gitlab.freedesktop.org/xorg', 'GL_ACCOUNT?=\t' + cat, 'GL_PROJECT?=\t${PORTNAME:tl}']
        if not meson:
            out.append('USES+=\tautoreconf')
    else:
        out.append('MASTER_SITES?=\tXORG/individual/' + cat)
    out.append('USES+=\tpkgconfig')
    if p.vars.get('PORTNAME') != 'xorg-macros':
        out.append('USE_XORG+=\txorg-macros')
    if cat in ('data', 'doc', 'proto'):
        out.append('NO_ARCH=\tyes')
    if cat == 'driver':
        out += ['USE_XORG+=\txi xorg-server xorgproto', 'CFLAGS+=\t-Werror=uninitialized']
        if not meson:
            out += ["CONFIGURE_ENV+=\tDRIVER_MAN_SUFFIX=4x DRIVER_MAN_DIR=${PREFIX}/share/man/man4", 'USES+=\tlibtool', 'INSTALL_TARGET=\tinstall-strip']
    elif cat == 'lib':
        out += ['CFLAGS+=\t-Werror=uninitialized', 'USES+=\tpathfix', 'USE_LDCONFIG=\tyes']
        if not meson:
            out += ['USES+=\tlibtool', 'CONFIGURE_ARGS+=\t--enable-malloc0returnsnull']
    if p.vars.get('USE_XORG') or any(x.startswith('USE_XORG+=') for x in out):
        out.append('USES+=\txorg')
    return out


PHP_EXT_DEPENDS = {'bcmath': 'math/php85-bcmath', 'bitset': 'math/pecl-bitset@php85', 'bz2': 'archivers/php85-bz2', 'calendar': 'misc/php85-calendar', 'ctype': 'textproc/php85-ctype', 'curl': 'ftp/php85-curl', 'dba': 'databases/php85-dba', 'dom': 'textproc/php85-dom', 'enchant': 'textproc/php85-enchant', 'exif': 'graphics/php85-exif', 'ffi': 'devel/php85-ffi', 'fileinfo': 'sysutils/php85-fileinfo', 'filter': 'security/php85-filter', 'ftp': 'ftp/php85-ftp', 'gd': 'graphics/php85-gd', 'gettext': 'devel/php85-gettext', 'gmp': 'math/php85-gmp', 'iconv': 'converters/php85-iconv', 'igbinary': 'converters/pecl-igbinary@php85', 'imagick': 'graphics/pecl-imagick@php85', 'imap': 'mail/pecl-imap@php85', 'intl': 'devel/php85-intl', 'ldap': 'net/php85-ldap', 'mbstring': 'converters/php85-mbstring', 'mcrypt': 'security/php-mcrypt@php85', 'memcache': 'databases/pecl-memcache@php85', 'memcached': 'databases/pecl-memcached@php85', 'mysqli': 'databases/php85-mysqli', 'odbc': 'databases/php85-odbc', 'opcache': 'www/php85-opcache', 'pcntl': 'devel/php85-pcntl', 'pdo': 'databases/php85-pdo', 'pdo_dblib': 'databases/php85-pdo_dblib', 'pdo_firebird': 'databases/php85-pdo_firebird', 'pdo_mysql': 'databases/php85-pdo_mysql', 'pdo_odbc': 'databases/php85-pdo_odbc', 'pdo_pgsql': 'databases/php85-pdo_pgsql', 'pdo_sqlite': 'databases/php85-pdo_sqlite', 'pgsql': 'databases/php85-pgsql', 'phar': 'archivers/php85-phar', 'posix': 'sysutils/php85-posix', 'pspell': 'textproc/php-pspell@php85', 'radius': 'net/pecl-radius@php85', 'readline': 'devel/php85-readline', 'redis': 'databases/php-redis@php85', 'session': 'www/php85-session', 'shmop': 'devel/php85-shmop', 'simplexml': 'textproc/php85-simplexml', 'snmp': 'net-mgmt/php85-snmp', 'soap': 'net/php85-soap', 'sockets': 'net/php85-sockets', 'sodium': 'security/php85-sodium', 'sqlite3': 'databases/php85-sqlite3', 'sysvmsg': 'devel/php85-sysvmsg', 'sysvsem': 'devel/php85-sysvsem', 'sysvshm': 'devel/php85-sysvshm', 'tidy': 'www/php85-tidy', 'tokenizer': 'devel/php85-tokenizer', 'xml': 'textproc/php85-xml', 'xmlreader': 'textproc/php85-xmlreader', 'xmlrpc': 'net/php-xmlrpc@php85', 'xmlwriter': 'textproc/php85-xmlwriter', 'xsl': 'textproc/php85-xsl', 'zephir_parser': 'textproc/pecl-zephir_parser@php85', 'zip': 'archivers/php85-zip', 'zlib': 'archivers/php85-zlib'}


def php_defaults(p):
    """Lines for _run: Mk/Uses/php.mk for a port without an extension build: the flavor and version the framework starts with (the
    default of bsd.default-versions.mk, 8.5), the package name prefixes, the extension directory, the `RUN_DEPENDS` on PHP and on the
    extensions of USE_PHP.  The phpize, extension and web (Apache) variants are not modelled (mk2bazel reports them)."""
    uses = p.vars.get('USES', '')
    if not re.search(r'(?:^|\s)php(?:[:\s]|$)', uses):
        return []
    args = [x for u in uses.split() if u.split(':')[0] == 'php' for a in u.split(':')[1:] for x in a.split(',')]
    out = ['PHP_VER=\t85', 'PHP_FLAVOR=\tphp85', 'FLAVOR?=\tphp85', 'PHP_PKGNAMEPREFIX=\tphp85-', 'PHP_PKGNAMESUFFIX=\t-php85',
           'PECL_PKGNAMEPREFIX=\tphp85-pecl-', 'PHP_EXT_DIR=\t20250925', 'PHP_EXT_INC=\thash json opcache openssl pcre random spl',
           'PHP_SAPI?=', 'PHPBASE?=\t${LOCALBASE}', 'PHP_PORT?=\tlang/php85', 'MOD_PHP_PORT?=\twww/mod_php85',
           'PLIST_SUB+=\tPHP_EXT_DIR=20250925', 'SUB_LIST+=\tPHP_EXT_DIR=20250925']
    if 'build' in args:
        out.append('BUILD_DEPENDS+=\t${PHPBASE}/include/php/main/php.h:${PHP_PORT}')
    out.append('RUN_DEPENDS+=\t${PHPBASE}/include/php/main/php.h:${PHP_PORT}')
    ext_inc = 'hash json opcache openssl pcre random spl'.split()
    for ext in p.expand(p.vars.get('USE_PHP', '')).split():
        name, _, mode = ext.partition(':')
        if name.lower() == 'yes' or name in ext_inc or name not in PHP_EXT_DEPENDS:
            continue
        dep = '${PHPBASE}/lib/php/${PHP_EXT_DIR}/%s.so:%s' % (name, PHP_EXT_DEPENDS[name])
        if 'build' in args or mode == 'build':
            out.append('BUILD_DEPENDS+=\t' + dep)
        out.append('RUN_DEPENDS+=\t' + dep)
    return out


def split_delim(s, d):
    """Split s on the unescaped delimiter d (a backslash escapes d and itself); keep other escapes."""
    parts, cur, i = [], '', 0
    while i < len(s):
        c = s[i]
        if c == '\\' and i + 1 < len(s) and s[i + 1] in (d, '\\'):
            cur += c + s[i + 1] if s[i + 1] == '\\' else s[i + 1]
            i += 2
            continue
        if c == d:
            parts.append(cur)
            cur = ''
        else:
            cur += c
        i += 1
    parts.append(cur)
    return parts


def split_name_mods(inner):
    """VAR:mod1:mod2 -> (VAR, [mods]); a :S/:C modifier owns the colons inside its delimiters."""
    depth, i, n = 0, 0, len(inner)
    while i < n:
        c = inner[i]
        if c == '$' and i + 1 < n and inner[i + 1] in '{(':
            depth += 1
            i += 2
            continue
        if c in '})' and depth:
            depth -= 1
        elif c == ':' and not depth:
            break
        i += 1
    name = inner[:i]
    mods = []
    i += 1
    while i <= n and i > 0 and i < n + 1 and name is not None:
        if i >= n:
            break
        j = i
        if inner[j] in 'SC' and j + 1 < n and not inner[j + 1].isalnum():
            d = inner[j + 1]
            k, seen = j + 2, 0
            while k < n and seen < 2:
                if inner[k] == '\\' and k + 1 < n:
                    k += 2
                    continue
                if inner[k] == '$' and k + 1 < n and inner[k + 1] in '{(':
                    dd = 1
                    k += 2
                    while k < n and dd:
                        dd += (inner[k] in '{(') - (inner[k] in '})')
                        k += 1
                    continue
                if inner[k] == d:
                    seen += 1
                k += 1
            while k < n and inner[k] != ':':
                k += 1
            j = k
        else:
            depth = 0
            while j < n and not (inner[j] == ':' and not depth):
                if inner[j] == '$' and j + 1 < n and inner[j + 1] in '{(':
                    depth += 1
                    j += 2
                    continue
                if inner[j] in '})' and depth:
                    depth -= 1
                j += 1
        mods.append(inner[i:j])
        i = j + 1
    return name, mods


def subst_words(val, kind, d, pat, rep, flags):
    anchored_start = pat.startswith('^')
    anchored_end = pat.endswith('$') and not pat.endswith('\\$')
    if kind == 'S':
        core = pat[1 if anchored_start else 0:len(pat) - (1 if anchored_end else 0)]
        rx = re.compile((r'\A' if anchored_start else '') + re.escape(core) + (r'\Z' if anchored_end else ''))
        # in :S a bare & in the replacement is the match; \& is a literal ampersand
    else:
        try:
            rx = re.compile(pat.replace('\\<', r'\b').replace('\\>', r'\b'))
        except re.error as e:
            raise Unresolved('regex %s (%s)' % (pat, e))

    def repl(m):
        out, i = '', 0
        while i < len(rep):
            c = rep[i]
            if c == '\\' and i + 1 < len(rep):
                nx = rep[i + 1]
                if nx.isdigit() and kind == 'C':
                    try:
                        out += m.group(int(nx)) or ''
                    except (IndexError, re.error):
                        pass
                else:
                    out += nx
                i += 2
                continue
            if c == '&':
                out += m.group(0)
            else:
                out += c
            i += 1
        return out

    count = 0 if 'g' in flags else 1
    words = [val] if 'W' in flags else val.split()
    res = []
    for k, w in enumerate(words):
        if '1' in flags and k > 0:
            res.append(w)
            continue
        res.append(rx.sub(repl, w, count=count))
    return ' '.join(res)


class Port:
    def __init__(self, path, arch='amd64'):
        self.path = os.path.abspath(path).rstrip('/')
        self.root = os.path.dirname(os.path.dirname(self.path))
        self.arch = arch
        self.origin = '/'.join(self.path.split('/')[-2:])
        self.unresolved = []
        self.vars = {}
        self.options = set()          # PORT_OPTIONS
        self.recipes = {}             # target -> [lines]
        self.includes = []
        self.notes = set()
        self.masterdir = None         # directory of the master port, when this is a slave (MASTERDIR)
        self._dirs = [self.path]      # directories of the files being read, innermost last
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
            'PYTHON_PKGNAMEPREFIX': 'py312-', 'PY_FLAVOR': 'py312', 'PY_SETUPTOOLS': 'py312-setuptools>0:devel/py-setuptools@py312', 'PYTHON_VER': '3.12', 'PYTHON_VERSION': 'python3.12',
            'PYTHON_CMD': '/usr/local/bin/python3.12', 'PYTHON_SITELIBDIR': '/usr/local/lib/python3.12/site-packages',
            'EXTRACT_SUFX': self.extract_sufx(), 'CC': 'cc', 'CXX': 'c++', 'GMAKE': '${GMAKE}',
            'NOPORTDOCS': None, 'WITH_DEBUG': None, 'DISTVERSIONFULL': self.distversionfull(),
            'PKGNAMEPREFIX': '', 'PKGNAMESUFFIX': '', 'DISTVERSIONPREFIX': '', 'DISTVERSIONSUFFIX': '',
            'SH': '${SH}', 'SED': '${SED}', 'ECHO_CMD': '${ECHO_CMD}',
            'CURDIR': self.path, '.CURDIR': self.path, 'PORTSDIR': '/usr/ports', 'MASTERDIR': self.path,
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
            'PKGBASE': (self.expand(self.vars.get('PKGNAMEPREFIX', '')) + self.expand(self.vars.get('PORTNAME', ''))
                        + self.expand(self.vars.get('PKGNAMESUFFIX', ''))),
            'PYTHONPREFIX_SITELIBDIR': '/usr/local/lib/python3.12/site-packages', 'PYTHON_LIBDIR': '/usr/local/lib/python3.12',
            'PYTHON_INCLUDEDIR': '/usr/local/include/python3.12', 'OPENSSLBASE': '/usr', 'OPENSSLINC': '/usr/include', 'OPENSSLLIB': '/usr/lib',
        }
        if name in b:
            return b[name]
        fw = framework_vars(self)
        return fw.get(name, KeyError)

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
        if re.search(r'\bgem\b', uses):
            return '.gem'
        return self.vars.get('EXTRACT_SUFX', '.tar.gz')

    def distversionfull(self):
        v = self.vars
        dv = v.get('DISTVERSION')
        if dv is None:
            dv = v.get('PORTVERSION', '')
        return v.get('DISTVERSIONPREFIX', '') + dv + v.get('DISTVERSIONSUFFIX', '')

    # ---- expansion ------------------------------------------------------------------------------
    def lookup(self, name):
        if name in RUNTIME_KEEP:
            return '${%s}' % name       # bound by the build driver, not by the Makefile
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
        name, mods = split_name_mods(inner)
        name = self.expand(name) if '$' in name else name
        if name in self._expanding:
            return ''
        self._expanding.append(name)
        try:
            val = self.lookup(name)
            if val is None:
                if name in ('NOPORTDOCS', 'WITH_DEBUG', 'MASTERDIR') or name.startswith('WITH_') or name.startswith('WITHOUT_'):
                    val = ''
                elif mods and mods[0][:1] in 'MNUD' and name in self.vars:
                    val = ''
                elif mods and mods[0][:1] in 'UD':
                    val = ''
                else:
                    return whole      # unknown: kept as text; recipes bind it at run time
            try:
                for mod in mods:
                    val = self.apply_mod(val, mod, name)
            except Unresolved as e:
                self.unresolved.append('%s (in ${%s})' % (e, inner[:50]))
                return whole
            return val
        finally:
            self._expanding.pop()

    def apply_mod(self, val, mod, name=''):
        if mod == 'tl':
            return val.lower()
        if mod == 'tu':
            return val.upper()
        if mod == 'Q':
            return re.sub(r'([^A-Za-z0-9_./,+@:=%-])', r'\\\1', val)
        if mod == 'O':
            return ' '.join(sorted(val.split()))
        if mod == 'On':
            return ' '.join(sorted(val.split(), key=lambda w: (float(w) if re.match(r'^-?[0-9.]+$', w) else 0, w)))
        if mod[:2] == 'ts':
            sep = mod[2:].replace('\\n', '\n').replace('\\t', '\t')
            return sep.join(val.split())
        if mod[:1] == '@':
            ps = mod[1:].split('@')
            if len(ps) < 2:
                raise Unresolved('modifier :' + mod)
            var, body = ps[0], '@'.join(ps[1:-1]) if len(ps) > 2 else ps[1]
            outw = []
            had = self.vars.get(var)
            try:
                for w in val.split():
                    self.vars[var] = w
                    outw.append(self.expand(re.sub(r'\$(%s)(?![\w])' % re.escape(var), '${%s}' % var, body)))
            finally:
                if had is None:
                    self.vars.pop(var, None)
                else:
                    self.vars[var] = had
            return ' '.join(outw)
        if mod == 'L':
            return name
        if mod[:1] == 'U':
            return val if (val or name in self.vars) else self.expand(mod[1:])
        if mod[:1] == 'D':
            return self.expand(mod[1:]) if (val or name in self.vars) else ''
        if mod[:1] == '[' and mod.endswith(']'):
            ws = val.split()
            i = mod[1:-1].strip()
            if i in ('*', '@'):
                return ' '.join(ws)
            if i == '#':
                return str(len(ws))
            m = re.match(r'^(-?\d+)(?:\.\.(-?\d+))?$', i)
            if not m:
                raise Unresolved('modifier :' + mod)
            lo = int(m.group(1))
            hi = int(m.group(2)) if m.group(2) is not None else lo
            n = len(ws)
            lo = lo if lo > 0 else n + lo + 1
            hi = hi if hi > 0 else n + hi + 1
            return ' '.join(ws[lo - 1:hi]) if lo >= 1 else ''
        if mod[:1] in 'MN' and mod[1:]:
            pat = self.expand(mod[1:])
            words = val.split()
            if mod[0] == 'M':
                return ' '.join(w for w in words if fnmatch.fnmatchcase(w, pat))
            return ' '.join(w for w in words if not fnmatch.fnmatchcase(w, pat))
        if mod[:1] in 'SC' and len(mod) > 1:
            d = mod[1]
            ps = split_delim(mod[2:], d)
            if len(ps) < 2:
                raise Unresolved('bad :%s modifier %s' % (mod[0], mod))
            pat, rep = ps[0], ps[1]
            flags = ps[2] if len(ps) > 2 else ''
            pat = self.expand(pat) if '${' in pat or '$(' in pat else pat
            rep = self.expand(rep) if '${' in rep or '$(' in rep else rep
            return subst_words(val, mod[0], d, pat, rep, flags)
        if mod == 'H':
            return ' '.join(os.path.dirname(w) or '.' for w in val.split())
        if mod == 'T':
            return ' '.join(os.path.basename(w) for w in val.split())
        if mod == 'R':
            return ' '.join(os.path.splitext(w)[0] for w in val.split())
        if mod == 'E':
            return ' '.join(os.path.splitext(w)[1].lstrip('.') for w in val.split())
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
        # USES=kde (Mk/Uses/kde.mk): the defaults a port of a KDE distribution gets when its Makefile did not set them
        self._run(kde_defaults(self) + java_defaults(self) + xorg_cat_defaults(self) + php_defaults(self), {'stack': [], 'target': None, 'depth': 0})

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
        self._dirs.append(os.path.dirname(os.path.abspath(path)))
        try:
            self._run(list(logical_lines(text)), {'stack': [], 'target': None, 'depth': 0})
        finally:
            self._dirs.pop()

    def _for_loops(self, header, body, st):
        """Run the body of `.for` once per value; the loop variables are substituted textually, as make does."""
        m = re.match(r'^((?:\w+\s+)+)in\s+(.*)$', strip_comment(header))
        if not m or st['depth'] > 4:
            self.unresolved.append('.for %s' % header[:50])
            return
        names = m.group(1).split()
        try:
            words = self.expand(m.group(2)).split()
        except Unresolved as e:
            self.unresolved.append('.for list (%s)' % e)
            return
        if '${' in ' '.join(words):
            self.unresolved.append('.for over unknown %s' % ' '.join(words)[:40])
            return
        if len(words) % len(names):
            self.unresolved.append('.for with a partial last tuple')
            return
        if len(words) // len(names) > 400:
            self.unresolved.append('.for with more than 400 iterations')
            return
        for i in range(0, len(words), len(names)):
            vals = dict(zip(names, words[i:i + len(names)]))
            lines = [self._subst_loop(l, vals) for l in body]
            st['depth'] += 1
            self._run(lines, st)
            st['depth'] -= 1

    def _subst_loop(self, line, vals):
        def one(m):
            if m.group(5):
                return vals.get(m.group(5), m.group(0))   # $i: a one-letter variable, no braces
            name = m.group(1) or m.group(3)
            if name not in vals:
                inner = self._subst_loop(m.group(2), vals) if m.group(2) else ''
                return '${%s%s}' % (name, inner) if m.group(1) else m.group(0)
            rest = m.group(2)
            if not rest:
                return vals[name]
            saved = self.vars.get(name)
            self.vars[name] = vals[name]
            try:
                return self.expand('${%s%s}' % (name, rest))
            finally:
                if saved is None:
                    self.vars.pop(name, None)
                else:
                    self.vars[name] = saved
        pat = r'\$\{(\w+)((?::[^{}]*(?:\{[^{}]*\}[^{}]*)*)?)\}|\$\((\w+)()\)|(?<!\$)\$([A-Za-z0-9])'
        return re.sub(pat, one, line)

    def _run(self, lines, st):
        stack = st['stack']
        skip_for = 0

        def active():
            return all(fr[2] for fr in stack)

        it = iter(lines)
        for line in it:
            if line.startswith('\t'):
                if st['target'] is not None and active():
                    self.recipes.setdefault(st['target'], []).append(line.strip())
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
                    body, depth = [], 1
                    for l2 in it:
                        s2 = l2.strip()
                        m2 = re.match(r'^\.\s*(for|endfor)\b', s2)
                        if m2:
                            depth += 1 if m2.group(1) == 'for' else -1
                            if depth == 0:
                                break
                        body.append(l2)
                    if active():
                        self._for_loops(rest, body, st)
                elif d in ('include', 'sinclude', '-include') and active():
                    arg = strip_comment(rest)
                    self.includes.append(arg)
                    m2 = re.match(r'^"(.*)"$', arg)
                    if m2:
                        p = self.expand(m2.group(1))
                        if p.startswith('/usr/ports/') and not p.startswith('/usr/ports/Mk'):
                            p = os.path.join(self.root, p[len('/usr/ports/'):])
                        if '${' in p:
                            self.unresolved.append('.include %s' % p[:60])
                        else:
                            cands = [p] if p.startswith('/') else [os.path.join(self._dirs[-1], p), os.path.join(self.path, p)]
                            hit = next((os.path.normpath(c) for c in cands if os.path.isfile(c) and not c.startswith('/usr/ports/Mk')), None)
                            if hit:
                                if os.path.basename(hit) == 'Makefile' and os.path.dirname(hit) != self.path:
                                    self.masterdir = self.masterdir or os.path.dirname(hit)
                                self._read_file(hit)
                continue
            if not active():
                continue
            m = ASSIGN.match(s)
            if m:
                name, op, val = m.groups()
                name = self.expand(name) if '$' in name else name
                val = strip_comment(val)
                st['target'] = None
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
                st['target'] = names[0] if names else None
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
