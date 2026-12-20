"""Make-free translation of the recipe targets of a port (BAZEL-PORTS-005).

bsd.port.mk runs a port through phases; each phase is a sequence of make targets, and a port customises a phase by
defining targets of its own (`post-extract`, `do-build`, `do-install`, `post-install-DOCS-on` ...).  This module
reads those targets, as `mkread.py` collected them, and turns them into explicit shell command lines for the
build driver (`bazel/driver/port_build.sh`).  Nothing here runs make, `make -V` or a shell.

The model, read by hand from Mk/bsd.port.mk (`_EXTRACT_SEQ` ... `_STAGE_SEQ`) and Mk/bsd.options.mk
(`_OPTIONS_TARGETS`), is the PHASES table below: per phase the hook points in the order make runs them.  The
option targets `<kind>-<phase>-<OPT>-on|off` run right after the base target of the same priority, in sorted
order, and only for options that are defined by the port (`-on` when the option is on, `-off` when it is off).

A recipe line is one shell invocation in make, started in the port directory.  The driver starts it in WRKSRC,
which is where every recipe that matters says it works (`cd ${WRKSRC} && ...`, or `${WRKSRC}/...` paths).  The
translation of one line:

  * the leading `@`, `-` and `+` are dropped (`-` becomes `|| true`);
  * `$$` is a literal `$` for the shell, protected while make variables are expanded;
  * variables the Makefile defines are expanded statically by the reader (`.if`, `.for`, modifiers, options);
  * the framework's tool variables are replaced by the command they stand for (TOOLS below), so the BUILD file
    shows the real commands: `${INSTALL_DATA}` is `install -m 0644`, `${MKDIR}` is `mkdir -p`, and so on;
  * variables whose value only exists at build time are left for the driver (RUNTIME below: STAGEDIR, WRKSRC,
    WRKDIR, FILESDIR, CC, CFLAGS ...);
  * everything else is a reason to report the port: an unknown variable, a make automatic variable, the port
    directory (`${.CURDIR}`), a command that runs make (`${MAKE}`, `${GMAKE}`, `gmake ...`), or a modifier on a
    runtime variable.  The port is then "needs review" with that reason, never converted wrongly.
"""
import re

SENT = '\x01'   # stands for a literal `$` (written `$$` in a Makefile) while make variables are expanded

# Hook targets of the phases, in the order make runs them.  (kind, hook name) per phase target.
HOOK_OF = {
    'do-extract': 'do_extract', 'pre-extract': 'pre_extract', 'post-extract': 'post_extract',
    'pre-patch': 'pre_patch', 'post-patch': 'post_patch',
    'pre-configure': 'pre_configure', 'do-configure': 'do_configure', 'post-configure': 'post_configure',
    'pre-build': 'pre_build', 'do-build': 'do_build', 'post-build': 'post_build',
    'pre-install': 'pre_install', 'do-install': 'do_install', 'post-install': 'post_install',
    'post-stage': 'post_stage',
}
# Targets the build never runs: the test phase and packaging.
NOT_RUN = ('pre-test', 'do-test', 'post-test', 'pre-package', 'do-package', 'post-package', 'pre-fetch', 'do-fetch', 'post-fetch')
# Targets that replace a framework step the driver performs itself; a port that defines one is reported.
REPLACES_FRAMEWORK = ('do-patch',)
HOOK_NAMES = tuple(HOOK_OF.values())
PHASE_ORDER = {h: i for i, h in enumerate(HOOK_NAMES)}

OPT_TARGET = re.compile(r'^(pre|do|post)-(extract|patch|configure|build|install|test|package|fetch|stage)-(.+)-(on|off)$')

# Tool variables of the ports framework (Mk/bsd.commands.mk, bsd.port.mk) and the command each stands for.
TOOLS = {
    'INSTALL_PROGRAM': 'install -m 555', 'INSTALL_SCRIPT': 'install -m 555', 'INSTALL_DATA': 'install -m 0644',
    'INSTALL_MAN': 'install -m 0644', 'INSTALL_LIB': 'install -m 0644', 'INSTALL': 'install', 'INSTALL_KLD': 'install -m 0555',
    'MKDIR': 'mkdir -p', 'RMDIR': 'rmdir', 'RM': 'rm', 'CP': 'cp', 'MV': 'mv', 'LN': 'ln', 'CHMOD': 'chmod',
    'FIND': 'find', 'SED': 'sed', 'GREP': 'grep', 'EGREP': 'grep -E', 'CAT': 'cat', 'TR': 'tr', 'XARGS': 'xargs',
    'DIRNAME': 'dirname', 'BASENAME': 'basename', 'SORT': 'sort', 'AWK': 'awk', 'TAR': 'tar', 'TOUCH': 'touch',
    'ECHO': 'echo', 'ECHO_CMD': 'echo', 'ECHO_MSG': 'echo', 'TRUE': 'true', 'FALSE': 'false', 'DO_NADA': 'true',
    'SETENV': 'env', 'SH': '/bin/sh', 'STRIP_CMD': 'strip', 'REINPLACE_CMD': "sed -i ''", 'PATCH': 'patch',
    'GZIP_CMD': 'gzip', 'BZIP2_CMD': 'bzip2', 'XZ_CMD': 'xz', 'UNZIP_CMD': 'unzip', 'ZIP': 'zip', 'MKTEMP': 'mktemp',
    'LS': 'ls', 'PRINTF': 'printf', 'TEST': 'test', 'READLINK': 'readlink', 'CMP': 'cmp', 'DIFF': 'diff', 'HEAD': 'head',
    'TAIL': 'tail', 'WC': 'wc', 'CUT': 'cut', 'UNIQ': 'uniq', 'TEE': 'tee', 'STAT': 'stat', 'PWD': 'pwd', 'REALPATH': 'realpath',
    'PYTHON_CMD': 'python3.12', 'PERL': 'perl', 'RUBY': 'ruby', 'LOCALBASE': '/usr/local', 'PREFIX': '/usr/local',
    'MANPREFIX': '/usr/local', 'MAN1PREFIX': '/usr/local', 'MAN3PREFIX': '/usr/local', 'MAN5PREFIX': '/usr/local',
    'MAN8PREFIX': '/usr/local', 'LINUXBASE': '/compat/linux', 'MAN1': '', 'MAN3': '', 'MAN8': '',
    'NOP': 'true', 'SETENVI': 'env', 'PAX': 'pax', 'AR': 'ar', 'NM': 'nm', 'RANLIB': 'ranlib', 'LD': 'ld', 'CPP': 'cpp',
    'GZCAT': 'gzcat', 'BZCAT': 'bzcat', 'XZCAT': 'xzcat', 'ZSTD_CMD': 'zstd', 'ZCAT': 'zcat',
    'RLN': 'install -l rs', 'MAKEINFO': 'makeinfo',
    'OBJCOPY': 'objcopy', 'STRIP': 'strip', 'LDCONFIG': 'true', 'CCACHE_BIN': '',
}
# Environment lists the framework fills; a port that does not set one has nothing in it for the build.
EMPTY_ENV = ('MAKE_ENV', 'CONFIGURE_ENV', 'SCRIPTS_ENV', 'WRK_ENV', 'TEST_ENV')
# Names the driver binds when the line runs.
RUNTIME = {'STAGEDIR', 'WRKDIR', 'WRKSRC', 'FILESDIR', 'DOCSDIR', 'EXAMPLESDIR', 'DATADIR', 'ETCDIR', 'WWWDIR',
           'CC', 'CXX', 'CFLAGS', 'CXXFLAGS', 'CPPFLAGS', 'LDFLAGS', 'COPYTREE_SHARE', 'COPYTREE_BIN', 'TEST_WRKSRC',
           'DESTDIR', 'DISTDIR', 'GO_WRKDIR_BIN'}
# Work directories that default to WRKSRC unless the Makefile sets them.
WRKSRC_LIKE = ('BUILD_WRKSRC', 'INSTALL_WRKSRC', 'PATCH_WRKSRC', 'CONFIGURE_WRKSRC', 'EXTRACT_WRKDIR')
# Commands of make itself: running one needs make in the build.
MAKE_VARS = ('MAKE', 'MAKE_CMD', 'GMAKE', 'BSDMAKE', 'MAKEFILE', 'MAKE_ARGS', 'MAKE_FLAGS', 'ALL_TARGET', 'INSTALL_TARGET',
             'DO_MAKE_BUILD', 'MAKE_JOBS', '_MAKE_JOBS')
MAKE_WORD_NOG = re.compile(r'(?:^|[;&|(`]|\bthen\b|\bdo\b|\belse\b|\benv\b)\s*(?:\w+=\S+\s+)*(?:/\S*/)?bmake\b')
MAKE_WORD = re.compile(r'(?:^|[;&|(`]|\bthen\b|\bdo\b|\belse\b|\benv\b)\s*(?:\w+=\S+\s+)*(?:/\S*/)?(?:g|b)?make\b')
REF = re.compile(r'\$(?:\{([^}]*)\}|\(([^)]*)\))')
AUTOMATIC = re.compile(r'\$[@<^*?%]')


def defined_options(p):
    """The options the port defines: OPTIONS_DEFINE and the members of its groups."""
    out = set(p.expand(p.vars.get('OPTIONS_DEFINE', '')).split())
    out |= set(p.expand(p.vars.get('OPTIONS_DEFINE_' + p.arch, '')).split())
    for k, x in p.vars.items():
        if re.match(r'^OPTIONS_(GROUP|SINGLE|RADIO|MULTI)_', k):
            out |= set(p.expand(x).split())
    return out


def translate_line(p, raw, problems):
    """One recipe line -> a shell command line, or None when the line only builds a message."""
    ln = raw.strip()
    ignore = False
    while ln[:1] in ('@', '-', '+'):
        if ln[0] == '-':
            ignore = True
        ln = ln[1:].lstrip()
    if not ln:
        return None
    if 'CURDIR' in ln:
        problems.append('recipe uses ${.CURDIR} (the port directory)')
        return None
    ln = ln.replace('$$', SENT)
    # Compiler variables are the driver's (the framework's flags plus the port's own additions), never the Makefile's alone.
    ln = re.sub(r'\$[{(](CFLAGS|CXXFLAGS|CPPFLAGS|LDFLAGS|CC|CXX)[})]', lambda m: '\x02%s\x03' % m.group(1), ln)
    # The JDK's tools run from the JDK the driver found (JAVA_HOME of the host); installed files still name the framework's pick.
    ln = re.sub(r'\$[{(]JAVA_HOME[})]/bin/', '\x02JAVA_HOME\x03/bin/', ln)
    ln = re.sub(r'\$[{(](JAVA|JAVAC|JAR|JAVADOC|JAVAP|JAVA_KEYTOOL)[})]',
                lambda m: '\x02JAVA_HOME\x03/bin/' + {'JAVA': 'java', 'JAVAC': 'javac', 'JAR': 'jar', 'JAVADOC': 'javadoc', 'JAVAP': 'javap',
                                                      'JAVA_KEYTOOL': 'keytool'}[m.group(1)], ln)
    if AUTOMATIC.search(ln):
        problems.append('recipe uses a make automatic variable')
        return None
    gmake_ok = bool(re.search(r'(?:^|\s)gmake(?:[:\s]|$)', p.vars.get('USES', '')))
    if gmake_ok:   # GNU make, a toolchain port (USES=gmake), as for the make build system
        def mk(m):
            n = m.group(1)
            if n in ('MAKE_CMD', 'GMAKE', 'MAKE'):
                return 'gmake'
            return p.expand(p.vars.get(n, '')) or {'ALL_TARGET': 'all', 'INSTALL_TARGET': 'install'}.get(n, '')
        ln = re.sub(r'\$[{(](MAKE_CMD|GMAKE|MAKE|MAKE_ARGS|ALL_TARGET|INSTALL_TARGET)[})]', mk, ln)
    # DISTFILES / EXTRACT_ONLY of a recipe that unpacks by itself: the distfile names (without a :group)
    if re.search(r'\$[{(](DISTFILES|EXTRACT_ONLY)[})]', ln):
        names = [w.partition(':')[0] for w in p.expand(p.vars.get('DISTFILES', '')).split()] or [(p.lookup('DISTNAME') or '') + p.extract_sufx()]
        only = p.expand(p.vars.get('EXTRACT_ONLY', '')).split() or names
        ln = re.sub(r'\$[{(]DISTFILES[})]', ' '.join(names), ln)
        ln = re.sub(r'\$[{(]EXTRACT_ONLY[})]', ' '.join(only), ln)
    ln = p.expand(ln)
    for name in WRKSRC_LIKE:
        ln = re.sub(r'\$[{(]%s[})]' % name, '${WRKDIR}' if name == 'EXTRACT_WRKDIR' else '${WRKSRC}', ln)

    def sub(m):
        inner = m.group(1) if m.group(1) is not None else m.group(2)
        name = re.match(r'^[\w.]*', inner).group(0)
        if inner != name:
            problems.append('recipe modifies ${%s}' % inner[:30])
            return m.group(0)
        if name in MAKE_VARS:
            problems.append('recipe runs make (${%s})' % name)
            return m.group(0)
        if name in EMPTY_ENV:
            return ''
        if name == 'TMPPLIST':
            if has_plist(p):
                problems.append('recipe appends to the generated plist (${TMPPLIST}) of a port that has a plist')
                return m.group(0)
            return '/dev/null'   # no plist file: the plist is the whole stage, so the lines that write it are not needed
        if name == 'MAKE_JOBS_NUMBER':
            return '${JOBS}'
        if name == '_DISTDIR':
            sub_ = p.expand(p.vars.get('DIST_SUBDIR', ''))
            return '${DISTDIR}' + ('/' + sub_ if sub_ else '')
        if name in TOOLS:
            return TOOLS[name]
        if name in RUNTIME:
            return '${%s}' % name
        problems.append('recipe uses ${%s}' % name)
        return m.group(0)

    ln = REF.sub(sub, ln)
    if (MAKE_WORD_NOG if gmake_ok else MAKE_WORD).search(ln):
        problems.append('recipe runs make')
    ln = re.sub('\x02(\\w+)\x03', lambda m: '${%s}' % m.group(1), ln.replace(SENT, '$'))
    return ln + (' || true' if ignore else '')


def translate(p, problems, system_py=False):
    """Hook scripts of one arch-evaluated Port: {hook name: [command lines]}."""
    hooks = {h: [] for h in HOOK_NAMES}
    defined = defined_options(p)
    found = []   # (hook, sort key, target)
    for target, lines in p.recipes.items():
        if not lines:
            continue
        if target in NOT_RUN or (OPT_TARGET.match(target) and OPT_TARGET.match(target).group(2) in ('test', 'package', 'fetch')):
            continue
        if target in HOOK_OF:
            found.append((HOOK_OF[target], 0, target))
            continue
        m = OPT_TARGET.match(target)
        if m:
            kind, phase, opt, onoff = m.groups()
            if opt not in defined:
                continue
            if (opt in p.options) != (onoff == 'on'):
                continue
            base = '%s-%s' % (kind, phase)
            if base in HOOK_OF:
                found.append((HOOK_OF[base], 1, target))
                continue
        if target in REPLACES_FRAMEWORK or target.startswith(('pre-', 'post-', 'do-')):
            problems.append('recipe target %s is not translated' % target)
    found.sort(key=lambda t: (PHASE_ORDER[t[0]], t[1], t[2]))
    for hook, _, target in found:
        for line in p.recipes[target]:
            if system_py and ('compileall' in line or '_PYTHONPKGLIST' in line):
                continue   # the python framework's byte-compilation is done by the build driver
            ln = translate_line(p, line, problems)
            if ln is not None:
                hooks[hook].append(ln)
    return hooks


def make_free_system(p, gmake):
    """-> (system, reason).  A port that is built by the framework's default build and install targets runs the
    upstream Makefile with make; there is no make in the 1.7 build.  When the port's own recipes (or NO_BUILD and
    NO_INSTALL) cover every step the default would run, the port is a `recipe` port: only its recipes run.
    Otherwise `gmake` ports keep the `make` system (gmake is a port of the toolchain) and the others are reported
    with the step that has no translation."""
    v, r = p.vars, p.recipes
    no_build = 'NO_BUILD' in v or 'do-build' in r
    no_install = 'NO_INSTALL' in v or 'do-install' in r
    if no_build and no_install:
        return 'recipe', None
    if gmake:
        return 'make', None
    if no_build:
        return 'make', 'no do-install recipe: the default install target runs the upstream Makefile with BSD make'
    if no_install:
        return 'make', 'no do-build recipe: the default build target runs the upstream Makefile with BSD make'
    return 'make', 'upstream Makefile is built by the default targets with BSD make (no do-build, no do-install)'


# Which hooks the driver can run for which build system (bazel/driver/port_build.sh).
REPLACES_BUILD = ('make', 'gnu_configure', 'cmake', 'meson', 'recipe', 'python_distutils', 'go', 'qmake')   # do-build / do-install replace the default step


def unsupported_hooks(system, present):
    """Reasons the driver cannot honour the hooks the port defines for its build system."""
    out = []
    if present.get('do_extract') and system != 'recipe':
        out.append('do-extract recipe replaces the extraction of a %s build; not supported' % system)
    if present.get('pre_extract'):
        out.append('pre-extract recipe is not supported (it runs before the sources exist)')
    if present.get('do_configure') and system != 'recipe':
        out.append('do-configure recipe replaces the %s configure step; not supported' % system)
    for h in ('do_build', 'do_install'):
        if present.get(h) and system not in REPLACES_BUILD:
            out.append('%s recipe replaces a default step of the %s build; not supported' % (h.replace('_', '-'), system))
    return out


def apply_overlay(p):
    """A hand translation of an upstream Makefile's build: bazel/recipes/<category>_<port>.<target> holds the make
    recipe lines of `<target>` (read like the lines of a Makefile).  Only used when the port defines no such
    target itself.  Each file starts with a comment that says which upstream Makefile it was translated from."""
    import os
    base = os.path.join(p.root, 'bazel', 'recipes')
    prefix = p.origin.replace('/', '_') + '.'
    if not os.path.isdir(base):
        return
    for fn in sorted(os.listdir(base)):
        if fn.startswith(prefix) and fn[len(prefix):] not in p.recipes:
            lines = [l.strip() for l in open(os.path.join(base, fn)) if l.strip() and not l.lstrip().startswith('#')]
            p.recipes[fn[len(prefix):]] = lines


def seed(p):
    """Variables and effects of the small USES frameworks that matter to recipes: fonts, metaport."""
    uses = {u.split(':')[0]: u for u in p.expand(p.vars.get('USES', '')).split()}
    if 'metaport' in uses:
        p.vars.update({'NO_BUILD': 'yes', 'NO_INSTALL': 'yes', 'NO_ARCH': 'yes'})
    for n in ('DATADIR', 'DOCSDIR', 'EXAMPLESDIR', 'WWWDIR', 'ETCDIR'):
        p.vars.setdefault(n + '_REL', '${%s:S,^${PREFIX}/,,}' % n)
    qa = [x for n in ('qt', 'qmake', 'qt-dist') for u in p.expand(p.vars.get('USES', '')).split() if u.split(':')[0] == n
          for a in u.split(':')[1:] for x in a.split(',')]
    qv = [x for x in qa if x in ('5', '6')]
    if qv:
        import frameworks
        for k, v in frameworks.qt_dirs(qv[0]).items():
            p.vars.setdefault('QT_%sDIR_REL' % k, v)
            p.vars.setdefault('QT_%sDIR' % k, '${PREFIX}/' + v)
        for tool, sub in (('LCONVERT', 'BIN/lconvert'), ('LRELEASE', 'BIN/lrelease'), ('LUPDATE', 'BIN/lupdate'), ('QMAKE', 'BIN/qmake'),
                          ('MOC', 'TOOL/moc'), ('RCC', 'TOOL/rcc'), ('UIC', 'TOOL/uic')):
            d, _, n = sub.partition('/')
            p.vars.setdefault(tool, '${QT_%sDIR}/%s' % (d, n))
        p.vars.setdefault('QMAKESPEC', '${QT_MKSPECDIR}/freebsd-clang')
    if 'fonts' in uses:
        p.vars.setdefault('FONTNAME', '${PORTNAME}')
        p.vars.setdefault('FONTSDIR', '${PREFIX}/share/fonts/${FONTNAME}')
        p.plist_sub.setdefault('FONTSDIR', 'share/fonts/' + p.expand('${FONTNAME}'))


def has_plist(p):
    import os
    return os.path.exists(os.path.join(p.path, 'pkg-plist')) or bool(p.vars.get('PLIST_FILES')) or bool(p.vars.get('PLIST'))


def wrksrc_rel(p):
    """WRKSRC relative to WRKDIR, as bsd.port.mk sets it: NO_WRKSUBDIR means WRKDIR itself, else WRKDIR/DISTNAME."""
    w = p.expand(p.vars['WRKSRC']) if 'WRKSRC' in p.vars else ''
    m = re.match(r'^\$\{WRKDIR\}/?(.*)$', w)
    if m:
        return m.group(1)
    if 'NO_WRKSUBDIR' in p.vars:
        return ''
    return p.lookup('DISTNAME')


def wrksrc_explicit(p):
    """WRKSRC relative to WRKDIR when the Makefile fixes it ('.' is WRKDIR itself), else None: the driver then takes
    the single top-level directory of the archive, which is what DISTNAME (or the GitHub tag) names."""
    if 'WRKSRC' in p.vars or 'NO_WRKSUBDIR' in p.vars:
        return wrksrc_rel(p) or '.'
    return None


def extract_mode(p):
    """-> (copy destination or None, problem).  EXTRACT_CMD=${CP} makes the 'extraction' a copy of each distfile
    into EXTRACT_AFTER_ARGS (WRKSRC or WRKDIR); any other EXTRACT_CMD than tar is not translated."""
    if re.search(r'(^|\s)-\w*L', p.expand(p.vars.get('EXTRACT_BEFORE_ARGS', ''))):
        return None, 'EXTRACT_BEFORE_ARGS has unzip -L (lower-cases the names); not translated'
    cmd = p.vars.get('EXTRACT_CMD')
    if cmd is None:
        return None, None
    c = p.expand(cmd).strip()
    if c in ('${CP}', 'cp'):
        dest = p.expand(p.vars.get('EXTRACT_AFTER_ARGS', '.')).strip() or '.'
        if dest == '${WRKSRC}':
            return wrksrc_rel(p) or '.', None
        if dest in ('.', '${WRKDIR}'):
            return '.', None
        return None, 'EXTRACT_AFTER_ARGS=%s is not translated' % dest
    if c in ('${TAR}', 'tar', '/usr/bin/tar', '${BSDTAR}'):
        return None, None
    return None, 'EXTRACT_CMD=%s is not translated' % c[:30]
