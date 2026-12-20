needs review: devel/libinotify: EXTRA_PATCHES is set
converted ports:      304  with a Nix package:      304  rows in all:      304
# Native Bazel conversion of the ports tree (BAZEL-PORTS-001)

Status: pilot landed (15 ports verified on amd64 and aarch64); generator batch 1 landed (section 5). This page sizes the work, describes the
design, and orders the rollout. It applies to Daemonarchy 1.7, which uses no poudriere, no `pkg` build and no
`make` to build packages; the ports Makefiles stay as the data from which the Bazel files are generated.

## 1. Measurements

Counts come from a static read of every `Makefile` (a snapshot of the tree a few hundred ports behind
main; main holds 35,689 port directories in 63 categories).

| What | Count |
| --- | --- |
| Ports (directories with a Makefile) | 35,689 on main; 35,372 in the measured snapshot |
| Slave ports (`MASTERDIR`) | 1,150 |
| Ports with `files/patch-*` | 10,025 |
| Ports with options (`OPTIONS_DEFINE`) | 8,534 |
| Ports whose Makefile uses a shell expression or `.for` loop | 2,346 |
| Ports without `pkg-plist` (autoplist or `PLIST_FILES`) | 18,083 |
| Ports without `distinfo` (metaports, no source) | 1,504 |

Build systems, by `USES`/`USE_*` (a port can count in several):

| System | Ports |
| --- | --- |
| perl5 (`Makefile.PL`/`Build.PL`) | 7,131 |
| python (setuptools, flit, pep517 ...) | 5,747 |
| GNU configure / gmake / libtool / autoreconf | 5,903 |
| ruby gem | 3,532 |
| cmake | 3,193 |
| go (modules) | 858 |
| cargo | 842 |
| meson | 821 |
| qt / qmake | 248 |
| plain (no `USES` build system; plain Makefile or no build) | 8,421 |

Most used frameworks: `python` 7,203, `perl5` 7,124, `pkgconfig` 4,433, `compiler` 3,946, `gmake` 3,769,
`tar` 3,655, `gem` 3,532, `cmake` 3,193, `gnome` 2,182, `xorg` 2,017, `libtool` 1,841, `qt` 1,151, `gl` 1,136.

Dependency closure of the image package lists (`profiles/base.packages`, `desktop*.packages`,
`origins.sh`), computed from `BUILD_DEPENDS`, `LIB_DEPENDS`, `RUN_DEPENDS` and the dependencies implied by
`USES`, over ports (not packages):

| Image | Static dependencies | Upper bound with option-driven dependencies |
| --- | --- | --- |
| base (14 listed, plus pkg, bash, sudo) | 73 ports (run-time only: 21) | 757 |
| desktop (base plus desktop lists plus Omarchy origins, chromium, epiphany, hyprland) | 446 ports (run-time only: 289) | 1,444 |

The upper bound is what a default-options build pulls in once `OPTIONS_DEFAULT` dependencies are counted; the
real closure sits between the two and is computed exactly by the converter once options are resolved. The
desktop closure by build system (upper bound): plain 324, gnu configure 310, python 278, cmake 239,
meson 150, perl 95, cargo 30, go 9, qt 6. The base closure is mostly python (221), gnu configure (177) and
cmake (157).

Convertibility, measured by running the generator over the whole tree: **6,011 ports (17%) convert with no
change to the generator** (python pep517 3,152; gnu configure 916; cmake 759; make 675; cargo 393;
meson 116). The 29,361 others need one of the following, in order of how many ports each unlocks:

| Blocker | Ports | Remedy |
| --- | --- | --- |
| Symbolic `MASTER_SITES` not in the site table (CPAN 5,641, RG/rubygems 3,538, SF 408, GNOME 277, PHP, LOCAL/*) | about 13,000 | add the sites to the table in `Tools/bazel/mk2bazel.py` (data, one line each) |
| go (`USES=go`) and python without pep517 | 2,617 | go rule (module cache from distinfo), distutils rule |
| `.for` loops in the Makefile | 2,526 | evaluate `.for` in the reader |
| recipe targets not translated (`do-install`, `pre-extract` ...) | 2,333 | translate `do-*` bodies like the hooks |
| `USE_GNOME` / `USE_XORG` / `USE_QT` / `USE_KDE` | 2,050 / 1,771 / 1,206 / 581 | dependency tables from `Mk/Uses/*.mk`, which are data |
| `USE_RC_SUBR` | 1,067 | install the rc script, generated from `files/*.in` |
| `.if` the reader cannot decide | 947 | model more conditions |
| slave ports | 670 | read the master Makefile with `MASTERDIR` |
| `GH_TUPLE`, `USE_GITLAB`, `USE_PHP`, `USE_LINUX`, `EXTRA_PATCHES` | 663, 351, 306, 205, 89 | extra distfile kinds |

The counts of blockers overlap; the sequence below removes them in this order.

## 2. Design

The Makefile is data. A restricted static reader (`Tools/bazel/mkread.py`, Python) reads variable
assignments, conditionals evaluated for `ARCH` (amd64, aarch64), `${VAR}` expansion with the modifiers ports
use, `.include` of the port's own `Makefile.*`, the options framework (defaults, groups, the per-option variables
`<OPT>_CONFIGURE_ENABLE`, `_CMAKE_ON`, `_MESON_*`, `_MAKE_ARGS`, `_USES`, `_*_DEPENDS`, `_VARS`) and the text of
recipe targets. It never runs make, a shell, `!=`, `:sh` or `make -V`. Anything it cannot evaluate is recorded
and the port is reported as "needs review" instead of being converted wrongly.

`Tools/bazel/mk2bazel.py` turns that reading, with `distinfo` and `pkg-plist`, into a short `BUILD.bazel` per
port and one `bazel/ports_index.json`. `bazel/ports.list` names the converted ports. `--check` fails if any
generated file is out of date, so the Makefile stays the source of truth. A port whose `BUILD.bazel` does not
start with the generated marker is hand-written and is left alone (dmidecode).

Rules (`bazel/ports.bzl`, `bazel/fetch.bzl`, `bazel/extensions.bzl`):

- **port_fetch** (repository rule, one repository per port, made by a module extension from the index;
  a hub repository `@ports_hub` aliases them so `MODULE.bazel` does not grow by a line per port). It reads the
  port's own `distinfo`, requires every distfile to be listed there, and passes its SHA-256 to the downloader.
  A distfile that is missing from distinfo or does not match fails the fetch. Distfiles are kept packed; the
  build action unpacks them, so Bazel tracks one input instead of a source tree and upstream `BUILD` files cannot
  interfere. Patch distfiles (`PATCHFILES`) and cargo crates are fetched the same way.
- **port_build** patches (`files/patch-*` with `-p0`, `PATCHFILES` with their own `-pN`), then configures,
  builds and stages into a `DESTDIR` tree. `system` is one of `make`, `gnu_configure`, `cmake`, `meson`,
  `python_pep517`, `cargo`, `stage` (native cc rules plus hooks). The Makefile's `post-patch`, `pre-configure`,
  `post-configure`, `pre-build`, `post-build`, `pre-install`, `post-install` (and option-suffixed forms) are kept
  as text and run with the framework's variables and tools (`${INSTALL_DATA}`, `${MKDIR}`, `${STAGEDIR}`,
  `${REINPLACE_CMD}` ...) defined by the driver. The driver also does what the framework does around the
  build: manual pages compressed, `lib/pkgconfig` moved to `libdata/pkgconfig`, info files compressed,
  `.la` files dropped (`USES=libtool`), shebangs fixed, `SUB_FILES` substituted, the standard directories created.
- **port_install** checks the stage against `pkg-plist` (substitutions from `PLIST_SUB` and the options,
  `PLIST_FILES`, `PORTDOCS`/`PORTEXAMPLES` auto-listing, `@dir`, `@sample`, `@info`; or the whole stage for
  autoplist) and fails on any file listed but not staged, or staged but not listed. Its output is the package
  contents tree (`usr/local/...`) and a sorted file list. Documentation and examples a port installs but does
  not list are left out of the package, not an error.
- **Dependencies are labels**: `deps = ["//archivers/liblz4:pkg"]`, taken from the port's `BUILD_DEPENDS`,
  `LIB_DEPENDS`, `RUN_DEPENDS` and `PEP517_BUILD_DEPEND` when the dependency is converted; dependencies not yet
  converted are listed in a comment and come from the host. A dependent sees only the checked package contents of
  its dependencies.
- Every port exposes `//<category>/<port>:pkg`. Per-architecture differences (`ONLY_FOR_ARCHS`, `PLIST_SUB`
  such as dmidecode's `X86`) are `select()` on the CPU, produced by reading the Makefile for both architectures.

Host build tools (gmake, cmake, ninja, meson, cargo, python 3.12) are prerequisites on the PATH of the
Bazel action for now. They are themselves ports, so the rollout converts them early and the rules then take
them as labels. Nix packaging (`nix_package`) and the `/usr/obj`-style output layout are built on top of
`port_install` outputs and follow the pattern of the src module.

Known limits of the pilot: the build is not yet in a hermetic jail (a dependency installed on the host can be
found by `configure`); binaries are not stripped; `USES` are modelled by their effect on the stage rather than
by the source rewriting that `Mk/Uses/*.mk` does (for example `pathfix`); the `${...}` forms in recipes must be
among the variables the driver defines, otherwise the port is reported for review.

## 3. Pilot (verified)

Fifteen ports: dmidecode (native cc rules, staged and checked against its plist), liblz4 and zstd (gmake, with
`PATCHFILES` and an option dependency), jq and oniguruma (jq's regex library), libyaml, libffi and libevent
(GNU configure, patches, `INFO`, shebang fixing, openssl), pcre2 and tinyxml2 (cmake, options, GitHub archive),
inih and tllist (meson), py-flit-core and py-packaging (python pep517, with a dependency), ripgrep (cargo,
crates from distinfo). Each one builds from the checksum-verified distfiles and its installed file list equals
its `pkg-plist` (or, for the autoplist and `PLIST_FILES` ports, the list it declares), on amd64 and on aarch64.
Not in the pilot: go (no toolchain on the workers yet; the design is a module-cache repository built from
the `go/` entries of distinfo), perl and ruby gems.

## 4. Rollout, in order

1. **Reader and site tables** (data): CPAN, rubygems, SourceForge, GNOME, GitHub tuples, GitLab, the
   `LOCAL/` sites; `.for` loops; slave ports. About 13,000 ports stop being blocked by distfile naming alone.
2. **Toolchain ports** converted by hand or with the generator, bottom up: gmake, pkgconf, ninja, cmake-core,
   meson, python 3.12 with flit-core, setuptools, wheel, build, installer, hatchling, then rust and go. After this
   the rules take tools as labels and the host prerequisite list goes away.
3. **Base image closure** (73 static, 757 upper bound): all of it is gnu configure, cmake, meson, python, perl and
   a little go. Gate: `bazel build` of the closure on both architectures, each plist matched.
4. **Python and perl module ports** (about 12,900): generated, checked by plist, in batches by category (devel,
   textproc, www, net, security, math). They need their backends from step 2.
5. **Desktop closure** (446 static, 1,444 upper bound): adds `USE_GNOME`, `USE_XORG`, `USE_QT`, `USE_KDE`
   tables, `USE_RC_SUBR`, gl, then cargo and go ports (hyprland, quickshell, chromium is last: its own build
   system).
6. **The remaining generated population** by category, largest first (devel, www, textproc, net, sysutils,
   security, graphics, math, databases), with `mk2bazel.py --check` required in CI.
7. **Kernel modules, linux-compat ports and the 2,300 ports with `do-*` bodies** by hand or with translated
   recipes, last.

Exit criteria for each step: the generator runs clean over the step's ports, `--check` passes, and a sample
of at least five percent of the step builds on both architectures with plists matching.

## 5. Generator batch 1: automatic coverage 17% -> 46%

`mk2bazel.py --root <ports tree> --coverage` converts every port in memory (nothing is written) and counts them by
build system and by first blocker. Measured on the 35,290 ports of the tree that have a Makefile:

| Build system | Before | After |
| --- | --- | --- |
| python pep517 | 3,152 | 3,204 |
| gnu configure | 916 | 1,946 |
| cmake | 759 | 926 |
| make (`USES=gmake`) | 675 (of which 413 for BSD make) | 262 |
| cargo | 393 | 399 |
| meson | 116 | 445 |
| perl, `Makefile.PL` (new `perl_mm`) | 0 | 4,951 |
| perl, `Build.PL` (new `perl_build`) | 0 | 679 |
| ruby gem (new `gem`) | 0 | 3,514 |
| **Total** | **6,011 (17%)** | **16,326 (46.3%)** |

What changed:

- **Master sites** (`Tools/bazel/sites.py`): the site lists, `MASTER_SITES_ABBREVS` and `MASTER_SITES_SUBDIRS` are read from
  `Mk/bsd.sites.mk`; `SITE`, `SITE/subdir`, `SITE:group`, `MASTER_SITE_SUBDIR` and the CPAN author path
  (`MASTER_SITE_SUBDIR=CPAN:AUTHOR`) follow `bsd.port.mk`. `DIST_SUBDIR` is part of the distinfo name. Only http and https
  URLs are used (the Bazel downloader speaks nothing else); the FreeBSD distfile cache is the last URL of every distfile.
- **Reader**: `:C`, `:S` (per word, `&`, anchors, `g`, `1`, `W`), `:[n]`, `:Q`, `:O`, `:On`, `:ts`, `:U`, `:D`, `:L` and `:@var@..@`
  modifiers; the modifier parser no longer splits on a colon inside `:S|a|b:c|`; recursion is guarded; anything unsupported is
  recorded as needs-review instead of crashing (586 crashes before, none now). `.for` loops (nested, several variables) are
  evaluated statically with make's textual substitution of the loop variables. `${WRKSRC}`, `${WRKDIR}`, `${STAGEDIR}` and
  `${FILESDIR}` stay symbolic: the build driver binds them.
- **Frameworks**: `USES=perl5` (`USE_PERL5=configure|modbuild|modbuildtiny|distbuild`, packlists, man pages under `site_perl/man`,
  the Module::Build dependencies), `USES=gem` (`gem unpack`, `gem build`, `gem install` into the stage, the autoplist of `gem.mk`),
  `USE_RC_SUBR`, `SUB_FILES`, `SUB_LIST`, `USE_GNOME` and `USE_XORG` (component dependencies read from `Mk/Uses/gnome.mk` and
  `xorg.mk`, `gnomeprefix`, `introspection`), the python and perl `PLIST_SUB` names, `DATADIR`/`ETCDIR`/`WWWDIR` set by the Makefile,
  `CARGO_INSTALL_PATH`, compressed `PATCHFILES`.
- **Honesty checks**: a `${VAR}` left in an argument list that the Makefile does not define, a `USES` whose effect on the build
  is not modelled (`java php apache ocaml imake scons qt kde xorg-cat linux cran ...`), `HAS_CONFIGURE`, patches of vendored
  crates, and a plain-make port without `USES=gmake` (its Makefile is written for BSD make, and the 1.7 build has no make) make
  the port "needs review" instead of a wrong conversion. That last rule is why the plain-make count falls.
- **Driver**: the directories of `Templates/BSD.local.dist` exist in every stage, `python3` and `python` name python 3.12,
  `${REINPLACE_CMD}` edits in place without a backup, backups made by `post-patch` recipes are not part of the sources, the
  host's `/usr/local` follows the dependency trees on the include, library and pkg-config paths, `@dir` entries of a plist need
  not exist in the stage, `.packlist` files of perl modules are part of the package.

First blockers of the 18,964 ports still not converted (a port can have several):

| Blocker | Ports |
| --- | --- |
| plain make without `USES=gmake` (BSD make Makefile; needs its `do-*` translated or a native rule) | 4,490 |
| go, python without pep517 | 2,519 |
| `USE_QT` / `USE_KDE` | 1,249 / 28 |
| `MASTERDIR` (slave ports) | 861 |
| recipe targets not translated (`do-install` 694, `do-test` 261, `post-extract` 252) | about 1,400 |
| `USES=cran` / `java` / `php` / `ocaml` / `imake` / `xorg-cat` / `linux` | 511 / 447 / 177 (+307 `USE_PHP`) / 127 / 153 / 198 / 115 (+222 `USE_LINUX`) |
| `USE_GITHUB` with `GH_TUPLE`, `USE_GITLAB` | 339 / 235 |
| `HAS_CONFIGURE` | 316 |
| `EXTRA_PATCHES`, shell expressions (`!=`) | 121 / 82 |

Conversion is not the same as a correct build: the generator decides from the Makefile, the build proves it. After each
change a sample of newly converted ports is built on both architectures and the ports that pass are kept in
`bazel/ports.list` (perl, ruby gem, gnu configure, cmake, meson, cargo, python and gmake ports, 5 or more of each). Ports of
the sample that failed show what the framework still does that the rules do not: libtool patches for old `configure`
scripts (`USES=libtool`), `install -o root`, `@sample` rewriting, build tools that are ports not yet converted
(`vapigen`, `docbook`, Cython) and are not on the host.

## 6. Recipe ports: plain BSD-make ports and custom `do-*` recipes (BAZEL-PORTS-005)

Section 5 left 4,559 ports at "plain make without `USES=gmake`": the framework's default build and install steps run the upstream
`Makefile` with BSD make, and 1.7 has no make. This section is the make-free path for them, and for ports with a custom
`do-build`, `do-install`, `post-extract` or `pre-patch`. The translator is `Tools/bazel/recipes.py`; the driver side is
`bazel/driver/port_build.sh`. Nothing runs make, `make -V`, gmake or bmake, and there is no hidden fallback to one.

### The model of `bsd.port.mk`, read by hand

A port is taken through the phases below. A port changes a phase by defining targets with the names in the table; the option
targets `<pre|do|post>-<phase>-<OPT>-<on|off>` (Mk/bsd.options.mk, `_OPTIONS_TARGETS`) run right after the base target, sorted by
name, only for options the port defines and only when the option is on (`-on`) or off (`-off`). Source: `_EXTRACT_SEQ`,
`_PATCH_SEQ`, `_CONFIGURE_SEQ`, `_BUILD_SEQ`, `_STAGE_SEQ` in Mk/bsd.port.mk.

| Phase | Targets in order | Driver hook | Default when the port defines none |
| --- | --- | --- | --- |
| extract | `pre-extract`, `do-extract`, `post-extract` | `post_extract` (`pre-extract` and `do-extract` are reported) | unpack every distfile (`EXTRACT_ONLY`, `EXTRACT_CMD`) |
| patch | `pre-patch`, `do-patch`, `post-patch` | `pre_patch`, `post_patch` (`do-patch` is reported) | `files/patch-*` with `-p0`, then `PATCHFILES` |
| configure | `pre-configure`, `do-configure`, `post-configure` | `pre_configure`, `do_configure` (system `recipe` only), `post_configure` | the build system's own configure |
| build | `pre-build`, `do-build`, `post-build` | `pre_build`, `do_build`, `post_build` | the build system's own build: the upstream Makefile (make) |
| install and stage | `pre-install`, `do-install`, `post-install`, `post-stage` | `pre_install`, `do_install`, `post_install`, `post_stage` | the build system's own install: `make install` |
| test, package | `pre/do/post-test`, `-package` | not run | the build never runs tests |

A recipe line is one shell invocation in make. The translation of one line (`recipes.translate_line`): the leading `@`, `-` and `+`
are dropped (`-` becomes `|| true`); `$$` is a literal `$` for the shell and is protected while the reader expands the make
variables; variables the Makefile defines are expanded statically (`.if`, `.for` unrolled, `:S`/`:C`/`:M` modifiers, options); the
framework's tool variables become the command they stand for, so the BUILD file shows the real commands:

| Variable | Command | Variable | Command |
| --- | --- | --- | --- |
| `${INSTALL_PROGRAM}`, `${INSTALL_SCRIPT}` | `install -m 555` | `${INSTALL_DATA}`, `${INSTALL_MAN}` | `install -m 0644` |
| `${MKDIR}` | `mkdir -p` | `${RM}`, `${CP}`, `${MV}`, `${LN}`, `${CHMOD}` | `rm`, `cp`, `mv`, `ln`, `chmod` |
| `${FIND}`, `${SED}`, `${GREP}`, `${XARGS}`, `${TR}`, `${CAT}`, `${PAX}` | the tool of that name | `${SETENV}`, `${SETENVI}` | `env` |
| `${REINPLACE_CMD}` | `sed -i ''` | `${ECHO_CMD}`, `${ECHO_MSG}`, `${TRUE}`, `${DO_NADA}` | `echo`, `true` |
| `${PYTHON_CMD}`, `${PERL}` | `python3.12`, `perl` | `${LOCALBASE}`, `${PREFIX}` | `/usr/local` |

Left for the driver, because the value exists only when the action runs: `${STAGEDIR}`, `${WRKDIR}`, `${WRKSRC}`, `${FILESDIR}`,
`${DISTDIR}`, `${DATADIR}` (and the other `*DIR`), `${CC}`, `${CXX}`, `${CFLAGS}`, `${CXXFLAGS}`, `${CPPFLAGS}`, `${LDFLAGS}`,
`${COPYTREE_SHARE}` (copy with cpio, directories 755, files 644, as `Mk/bsd.port.mk`). The compiler variables are never expanded from
the Makefile alone: the driver's value is the framework's flags plus the port's own `CFLAGS+=`. `${WRKDIR}` is the directory that
holds the unpacked sources and the `SUB_FILES`, as in `bsd.port.mk`. `${MAKE_ENV}`, `${CONFIGURE_ENV}` and the like are what the
Makefile sets (empty if nothing). Relative references to `${.CURDIR}` cannot be translated.

The system `recipe` (`port_build system = "recipe"`) is chosen when the port's own recipes cover every step the default would run:
`NO_BUILD` or a `do-build`, and `NO_INSTALL` or a `do-install`. Then only the recipes run, in the order of the table. A `gmake` port
whose install is custom keeps its `make` (or `gnu_configure`, `cmake`, `meson`) system; its `do-build`/`do-install` replace the
default step of that system, and `pre-extract`, `do-configure` (outside `recipe`) and `do-*` of the other systems are reported.
`bazel/recipes/<category>_<port>.<target>` holds a hand translation of an upstream Makefile target for the few ports that matter
(the toolchain's samurai: its seven-line Makefile is a `cc` loop); it is read like the lines of a Makefile and used only when the
port defines no such target. Also modelled for `recipe` ports: `EXTRACT_ONLY`/`NO_EXTRACT`, `NO_WRKSUBDIR`, an explicit `WRKSRC`,
`EXTRACT_CMD=${CP}` (the distfile is installed as it is), `DISTDIR`/`DIST_SUBDIR` (recipes that install a distfile), `USES=fonts`
(`FONTSDIR`, `FONTNAME`), `USES=metaport` (no distfile, empty package), `SHEBANG_FILES` globs, `.orig` backups of `patch`.

### Limits, stated plainly

- A port whose build or install is the upstream `Makefile` run by the default targets is reported, not converted: there is no static
  way to read an upstream Makefile at generation time (it is inside the distfile) and no make to run it. The reports are exact:
  "no do-build recipe", "no do-install recipe", or both. These are 817 + 775 + 118 ports of the tree (about 1,700); the one route
  left for them is a hand translation in `bazel/recipes/` of the upstream Makefile's `cc` steps, per port (samurai is the first), or a
  native rule.
- A recipe that runs make (`${MAKE}`, `${MAKE_CMD}`, `gmake`, `make` at command position) is reported. So are unknown variables
  (`${EMACS_SITE_LISPDIR}`, `${LUA_*}`, `${WISH}`, `${RLN}` ...), make automatic variables, `.CURDIR`, a custom `EXTRACT_CMD`
  other than copy, `unzip -L`, `do-extract`/`do-patch`, `pre-extract`, and recipes that append to the generated plist
  (`${TMPPLIST}`) of a port that has a `pkg-plist` (for a port without one the plist is the whole stage and those lines are dropped).
- `USES=pear`, `horde`, `ada`, `dos2unix`, `fortran`, `vala`, `elfctl`, `electronfix` and `makeself` change the sources or the install
  in ways the recipes do not show; a `recipe` port that uses one is reported.
- A conversion is a claim about the Makefile; the build is the proof. See the verification below.

### Coverage and verification

`mk2bazel.py --coverage` on the 35,689 ports of main: converted 16,570 (46.4%) before, 19,551 (54.8%) after; the new system `recipe`
converts 1,533 ports, and 1,524 of the 4,559 ports that were "plain make without `USES=gmake`" (33%). The rest of the gain is
`gmake`/`configure`/`cmake`/`meson` ports with a custom `do-install` or `do-build` (about 1,450 across systems).

Built from the checksum-verified distfiles on amd64 (FreeBSD 16.0-CURRENT, `--jobs=8`) and aarch64 (FreeBSD VM), each with its
plist checked by `port_install` (listed equals staged):

| Shape | Ports |
| --- | --- |
| plain C and C++ built by the port's own `do-build` or an overlay | devel/samurai (overlay of its Makefile), devel/ninja (`configure.py --bootstrap`), mail/mbox2mdir, korean/hmconv, multimedia/yamdi, net/graphpath, audio/yell (amd64 only: `ONLY_FOR_ARCHS`) |
| library, shared and header-only | math/lp_solve (`liblpsolve55.so`, 33 files), devel/utf8cpp, devel/xtl |
| scripts only | www/ddgr (python), games/cowsay (perl), print/dvips2ascii |
| data only | x11-fonts/noto-sans, tamzen, noto-sans-math, c64bdf, gohufont (`USES=fonts`), textproc/docbook-xsd, www/nginx-module-memc, sysutils/michaelo-periodic |
| documentation only | games/exhaust-doc, lang/libstdc++_stldoc_4.2.2 (7,159 files) |
| metaport (no distfile) | ports-mgmt/port-index-uniquifier |

Batch 1 is these 24 ports. As a measure of the rate beyond hand-picked ports, 100 random converted `recipe` ports were built: 66 built at
the first try, 15 could not be fetched (the upstream site is gone or the distfile mirror's certificate does not verify: not a
conversion problem), 19 failed; the failures were fixed in the generator or the driver (a `$i` loop variable, `WRKDIR` layout,
`NO_WRKSUBDIR`, `EXTRACT_ONLY`, `EXTRACT_CMD=${CP}`, plist-relative `PLIST_FILES`, shebang globs, `unzip -L`, unmodelled `USES`)
or turned into an explicit report. After that, of 114 candidates 13 do not fetch, 2 fail for reasons outside the model
(deskutils/calendar-data: the port's pkg-plist does not match what its recipe stages; security/blst: its assembly build does not
link), and 99 build with their plist matching on amd64; all 94 of those that are not `ONLY_FOR_ARCHS`-limited build on aarch64.
Batch 2 adds the 75 that were not in batch 1. Ports of the existing list were rebuilt after the driver and generator changes (90
of 92 build; net/gemserv and editors/yudit fail with and without this change: the first because plist.py creates `@dir /usr/local/...`
below the output, the second because its pkg-plist yields no entries).

### What remains of the 4,559

About 1,710 ports are reported because their build or install is the default `make` of the upstream Makefile; several hundred because their
recipes use variables of frameworks not modelled (`${EMACS_*}`, `${LUA_*}`, `${PYTHONPREFIX_*}`, tcl/tk tools) or `do-extract`; about
350 use `USES=pear`/`horde` (they need the PHP toolchain and the pear installer); the rest sit behind blockers of section 5 (GitHub
tuples, `MASTERDIR`, `USES=fortran`, `vala`, `dos2unix`). Next steps: model `dos2unix`, `fortran`, `vala` and the `lua`/`emacs`/`tcl`
variable sets (each a small table); a per-port overlay for the most used upstream Makefiles; a cc-pattern reader that turns a
Makefile's `.c.o` rule into the loop of `devel_samurai.do-build` after the distfile is unpacked (a Bazel repository rule, not a
generator step).

## 7. Generator batch 2: automatic coverage 46.4% -> 51.3%

Measured on the same 35,689 ports (`mk2bazel.py --coverage`; "before" is main after #174):

| Build system | Before | After |
| --- | --- | --- |
| perl, `Makefile.PL` | 4,995 | 5,019 |
| python pep517 | 3,610 | 3,728 |
| ruby gem | 3,573 | 3,582 |
| gnu configure | 2,415 | 2,959 |
| recipe (plain BSD-make ports) | 1,533 | 1,847 |
| cmake | 1,238 | 1,747 |
| make (`USES=gmake`) | 594 | 851 |
| perl, `Build.PL` | 685 | 686 |
| meson | 489 | 616 |
| cargo | 419 | 459 |
| **Total** | **19,551 (54.8%)** | **21,494 (60.2%)** |

What changed:

- **Slave ports (`MASTERDIR`)**: the reader follows `.include "${MASTERDIR}/Makefile"` (and every relative `.include`, which is
  looked up in the including file's directory first, and `${PORTSDIR}` which is the tree itself). `PATCHDIR`, `FILESDIR`,
  `DISTINFO_FILE`, `PKGDIR` and `PLIST` default to the master's, as in `bsd.port.mk`. A file that lives in another port's directory
  is a label of that package (`//cat/master:files/patch-x`, `plist = "//cat/master:pkg-plist"`, and a `distinfo` entry in
  `ports_index.json` that `bazel/extensions.bzl` hands to the fetch rule). The generator writes an `exports_files(glob(...))`
  line in every package that a converted port takes files from, a stub `BUILD.bazel` when that port is not converted itself.
- **`GH_TUPLE`, `GL_TUPLE`, `USE_GITLAB`**: `Tools/bazel/sites.py` models the group loops of `bsd.sites.mk` (default group,
  `:group[,group]`, `/subdir`, the `_GH0`/`_GL0` distfile names, tags that are 40-hex commits, `v` prefix and `+` in the unpacked
  directory name). The driver unpacks every archive, takes the default archive as WRKSRC (`wrksrc_top`) and moves the others to
  their subdirectory (`src_moves`), shallowest first.
- **Framework behaviour the rules now carry**: `USES=libtool` patches `configure`, `ltconfig` and `ltmain.sh` before configure
  (`patch-libtool` of `Mk/Uses/libtool.mk`; `libtool:keepla` keeps the `.la` files), `USES=autoreconf` regenerates `configure`
  (`autoreconf -f -i`, tools from the PATH until autoconf, automake and libtool are tool ports), `USES=dos2unix`, `WRKSRC_SUBDIR`,
  `BUILD_WRKSRC`/`CONFIGURE_WRKSRC`/`INSTALL_WRKSRC` below `${WRKSRC}` (make and gnu configure), `HAS_CONFIGURE` ports that run
  their own `./configure` without the GNU arguments (`gnu_args = False`, `configure_script`), recipe targets `*-test` are ignored
  (tests are not part of the package build).
- **Tools implied by USES**: `extra_tools` of `port()` lists the tool ports (pkgconf, autoconf, automake, libtool, texinfo, bison,
  gettext-tools, ninja, cmake-core, meson, m4, python, perl) whose port is converted; the generator emits it as soon as they are.
- **Honesty checks added**: `BUILD_WRKSRC`, `CONFIGURE_WRKSRC` and `INSTALL_WRKSRC` outside make and gnu configure, `PATCH_WRKSRC`,
  `AUTORECONF_WRKSRC`, `DOS2UNIX_WRKSRC`, a `PLIST` or `DISTINFO_FILE` outside the port directories, and `HAS_CONFIGURE` ports whose
  Makefile is for BSD make are reported instead of converted. These ports were silently converted wrongly before.

Still blocked (first blocker): go and python without pep517 2,434; `USE_QT` 1,301; BSD-make upstream builds 1,957 (recipe system);
`USES=cran` 519; `java` 455; `USE_PHP` 311; `USE_LINUX` 221; `xorg-cat` 198; `php` 179; `imake` 154; `HAS_CONFIGURE` with a BSD-make Makefile 146;
`ocaml` 136; `EXTRA_PATCHES` 121. `USE_QT`/`USE_KDE`, cran, java, php, ocaml, imake, xorg-cat and linux are not started: each needs a
framework table or a toolchain port (R, a JDK, php, ocaml, imake) that the rules can take as a tool.

## 8. Generator batch 3: python without pep517, go, Qt (coverage 60.2% -> 72.5%)

Measured with `mk2bazel.py --coverage` on the 35,689 ports of main after #175 (21,488 by this tool; the 21,494 of section 7 was
measured on a tree with six more directories): each step is one pull request, the counts are cumulative.

| Step | Converted | Gain |
| --- | --- | --- |
| main after #175 | 21,488 (60.2%) | |
| `USE_PYTHON=distutils` (system `python_distutils`) | 23,070 (64.6%) | +1,582 |
| `USES=go:modules` with vendored dependencies (system `go`) | 23,167 (64.9%) | +97 |
| `USES=qt`/`qmake`, `USE_QT` (system `qmake`, Qt tables) | 23,552 (66.0%) | +385 |
| `GO_MODULE` with a checked-in lock list (`Tools/bazel/golock.py`) | 23,885 (66.9%) | +333 |
| `USES=kde`, `USE_KDE` (KDE Frameworks/Plasma/Gear tables, cmake) | 24,447 (68.5%) | +562 |
| `USES=java` ports that only install files; two more Go locks | 25,872 (72.5%) | +217 |
| `USES=java:ant` (ant on the host), `GO_MOD_DIST` forge sources with locks, absolute `@dir` | 26,070 (73.0%) | +198 |
| `USES=xorg-cat` (Mk/Uses/xorg-cat.mk) | 26,264 (73.6%) | +194 |
| `USES=php` without an extension build (system `recipe`, `USE_PHP` dependencies) | 26,392 (73.9%) | +128 |
| generator gaps: `${CFLAGS}` in arguments, `EXTRA_PATCHES`, `do-extract`, `nodefault` forge ports, `gmake` in recipes | 26,820 (75.1%) | +428 |

### `python_distutils`

`USES=python` with `USE_PYTHON=distutils` runs what `Mk/Uses/python.mk` runs: `setup.py config`, `setup.py build`
(`PYDISTUTILS_CONFIGUREARGS`, `PYDISTUTILS_BUILDARGS`) and `setup.py install -c -O1 --prefix=$PREFIX
--single-version-externally-managed --root=$STAGEDIR` through setuptools, the way the framework's `PYDISTUTILS_SETUP` does
(`PYSETUP` names another script). The port depends on `//devel/py-setuptools:pkg` (converted here: setuptools 63.1.0 is a pep517
port whose build needs the wheel that `devel/py-wheel044` installs under `setuptools/_vendor`, so that directory is on the
PYTHONPATH of a pep517 build). Python 3.12 has no `distutils`; setuptools supplies it through a `.pth` file that a PYTHONPATH
entry does not run, and `byte_compile` starts a child interpreter that would not see it either, so the driver puts a
`sitecustomize.py` that adds setuptools' shim into the PYTHONPATH of the action. A port that sets `PYDISTUTILS_INSTALLARGS`,
`PYDISTUTILS_INSTALLNOSINGLE`, `PYDISTUTILS_SETUP`, a `PYDISTUTILS_*_TARGET` or `PYTHON_DISABLE_BYTECODE` is reported (a `?=`
default of `python.mk` that the port already defined is lost in `make`, which this does not model). A port without `autoplist`
also packages its `*.egg-info` directory without listing it (`add-plist-egginfo`, `auto_dirs`).

Fixes found while building these ports: `PATCHFILES` of a port with `DIST_SUBDIR` were looked up in distinfo without the
subdirectory; `PYTHON_TAG` and `PYTHON_SOABI` of the plist substitutions carry the leading dot of `python.mk`
(`_dataobject%%PYTHON_TAG%%.so`); a Makefile `PLIST_SUB` that repeats a framework name no longer crashes the reader;
`bsdtar` is run in a UTF-8 locale (an archive with UTF-8 names failed in the C locale of the action); `--coverage` skips the
`bazel-*` output symlinks of a tree where Bazel ran.

Built on amd64 and aarch64, plist matched: devel/py-setuptools (with devel/py-wheel044), archivers/py-zstd (C extension, links
libzstd), devel/py-recordclass (C extensions, pkg-plist with `%%PYTHON_TAG%%`), audio/py-mpd, archivers/py-bz2file, astro/py-jplephem,
astro/py-sgp4 (the last two list the egg-info), textproc/py-langid.

### `go`

`USES=go:modules` without `GO_MODULE`: the dependencies are `GH_TUPLE` entries that the framework extracts into `vendor/<module>`
(the port's distfiles are all in distinfo, so the build needs no network). The driver runs
`go build -mod=vendor -buildmode=exe -v -trimpath -ldflags '-s ...' -buildvcs=false -o $WRKDIR/bin/<name> <package>` for each
`GO_TARGET` (`package[:install name]`, default the port name) with `GOPROXY=off GOSUMDB=off GOTOOLCHAIN=local GOFLAGS=-modcacherw`
and a private `GOPATH`/`GOCACHE`, and installs the binaries, as `Mk/Uses/go.mk` does (`GO_BUILDFLAGS`, `GO_LDFLAGS`, `GO_ENV`,
`CGO_ENABLED`, `CGO_CFLAGS`, `CGO_LDFLAGS` of the Makefile are honoured; `go126` or `go127` is chosen by the `USES` argument).
The `go` command is a host tool until `lang/go127` is converted (the driver says so in the log, as for cmake and meson).

`go.mk` leaves `vendor/modules.txt` to the upstream tree, and `go build -mod=vendor` refuses a vendor directory that does not
match `go.mod` ("explicitly required in go.mod, but not marked as explicit in vendor/modules.txt"). `bazel/driver/gomodtxt.py`
writes it as `go mod vendor` would, from the requirements and replacements of `go.mod`, the `go` line of each vendored
module's own `go.mod` and the directories that hold Go files (a nested module is excluded from its parent), and does nothing when
the tree has one. No module cache and no network.

### `go` with `GO_MODULE`: a lock list instead of the module proxy

A `GO_MODULE` port fetches `<version>.mod` and `<version>.zip` of its own module from the Go module proxy (both are in distinfo) and
`go.mk` then runs `go mod download all`, `go mod tidy -e` and `go mod vendor -e`: the dependency modules are not in distinfo. As
`CARGO_CRATES` does for cargo, a lock list pins them. `Tools/bazel/golock.py ORIGIN...` is the one place that reaches the proxy: it
fetches the main module (checked against distinfo), runs `go mod download all` with the checksum database on (every module is
verified by sum.golang.org), records every `.mod` and `.zip` left in the module cache with its SHA-256 in
`bazel/golock/<category>_<port>.json`, and replays the build (tidy and vendor from a `file://` proxy made only of the locked files)
before it writes the file. The generator turns a lock into a `gomod` filegroup of the port's repository: `bazel/fetch.bzl` downloads
each file from the lock's proxy URL and verifies the digest, so a build fetches only files named and digested in the checked-in lock.
`port_build.sh` makes the files a `file://` module proxy in the work directory, synthesises the `.info` files the protocol wants and
runs `go mod tidy -e` and `go mod vendor -e` before the patches (`go-post-extract` runs before the patch phase, and ports patch
`vendor/`); the build then runs as for any vendored port (`-mod=vendor`, `GOPROXY=off`). A port without a lock is reported with the
command that generates it; a port that sets `DISTFILES` or `WRKSRC_SUBDIR` next to
`GO_MODULE` is not converted yet. A port whose module source is a forge tarball (`GO_MOD_DIST` with `USE_GITHUB`/`USE_GITLAB`, the main
module is the tarball itself) has a lock of `"source": "forge"`: `golock.py` downloads the tarball (the URLs `mk2bazel.dists_of` yields),
verifies it against distinfo, unpacks it, finds `go.mod` in `WRKSRC` (plus `WRKSRC_SUBDIR`) and records the dependency modules as for the proxy
style; the tarball is the port's source as for any `USE_GITHUB` port, so the port keeps its `distinfo` name (`go/<category>_<port>/<archive stem>/`, as `go.mk`
names the `DIST_SUBDIR`). A go port that has only `do-install-<OPTION>-on` recipes still gets the framework's install of the binaries first
(`GO_DEFAULT_INSTALL`); `${GO_WRKDIR_BIN}` is the directory the driver builds into. A lock changes only when the port's module version
does (the generator refuses a stale one).

Not converted, and why (first blocker of the 887 ports that use `USES=go`): the `GO_MODULE` forge ports that fail at lock generation
(`go.work`, a private dependency, a version taken from the distinfo) and those with a recipe or flag the generator does not model; 94 build in GOPATH mode
(`GH_SUBDIR` trees under `src/`, not modelled); 29 set `GO_PKGNAME`; 9 have no default archive; 7 use `GO_BUILDFLAGS` with a
shell expression; the rest are single cases (`GO_WRKSRC`, `GO_WRKDIR_BIN`, `GO_CMD` in a recipe).

GO_MODULE forge ports (39 locks checked in, 22 of 42 candidates convert; the rest are blocked by the port: `go.work`, a private dependency,
`${date}` in a tag, shell expressions in flags), built on amd64 and aarch64 with the plist matched: sysutils/gotop, security/mkcert,
devel/woodpecker-plugin-git, sysutils/goreman, sysutils/helm-docs, www/oauth2-proxy (absolute `@dir` entries are made under the image root,
not the prefix), net/toxiproxy-server, security/enc.

GO_MODULE ports, built on amd64 (msibsd) and aarch64 (yowza VM) with the plist matched: math/hexowl (no dependencies), audio/unflac,
audio/sag (cgo), sysutils/duf, devel/esbuild, devel/capslock, security/gosec; archivers/nfpm also on amd64 (its `go.mod` needs go
1.27.4 and the aarch64 package available to the VM is 1.27.3). 333 locks are checked in, one per convertible port (the 85 locks of
ports that stay blocked for another reason were not kept); `golock.py` replays each lock offline before it writes it. A cgo port on
arm64 needs `ld.bfd` (go refuses lld there, issue 35197): the worker has it from the FreeBSD binutils package unpacked in the home
directory. sysutils/direnv (a `do-install` recipe that runs bash) is not converted.

Built on amd64 and aarch64, plist matched: devel/yaegi, devel/golint, www/websocketd, audio/murmur-cli, dns/rdap,
benchmarks/vegeta (36 vendored modules, `-tags=netgo`, static) and shells/antibody (8 modules). The Go toolchain on the workers
is the FreeBSD `go127` package unpacked into the home directory and put on the action PATH (`--action_env=PATH=...`); no
host state was changed.

### Qt: `USES=qt:5|6`, `USE_QT`, `USES=qmake`

- **Tables**: `Tools/bazel/frameworks.py` reads `Mk/Uses/qt.mk` (`qt-<component>_PORT` lines, the `_USE_QT_COMMON`/`_USE_QT5_ONLY`/`_USE_QT6_ONLY`
  lists, the sql driver loops) and turns the `USE_QT` words into dependency ports (`:build` and `:run` suffixes are honoured, `:test`
  is not built). An unknown component is reported. The Qt ports themselves (`USES=qt-dist`, 109) are not converted: Qt comes from
  the host's `/usr/local` until they are, as the other unconverted dependencies do.
- **What the framework adds**: `QT_SELECT=qtN`, `QMAKEMODULES`, `LDFLAGS += -Wl,--undefined-version`, and the plist substitutions
  `QT_BINDIR`, `QT_INCDIR`, `QT_LIBDIR`, `QT_ARCHDIR`, `QT_PLUGINDIR`, `QT_LIBEXECDIR`, `QT_IMPORTDIR`, `QT_QMLDIR`, `QT_SBOMDIR`,
  `QT_DATADIR`, `QT_DOCDIR`, `QT_L10NDIR`, `QT_EXAMPLEDIR`, `QT_TESTDIR`, `QT_MKSPECDIR`, `QT_TOOLDIR` (not the cmake and etc ones, as
  `qt.mk` does). `QT_*DIR`, `MOC`, `RCC`, `UIC`, `QMAKE`, `LRELEASE`, `LUPDATE`, `LCONVERT` and `QMAKESPEC` are known to recipes.
  Ports that only add `USE_QT` to a cmake or meson build are ordinary cmake or meson ports with these dependencies.
- **`qmake` system**: `qmake` is run as `qmake.mk` runs it (`-spec freebsd-clang`, `QMAKE_CC` ... `PREFIX`, `CONFIG+=release`,
  `-recursive` unless `norecursive`, `outsource` builds in `$WRKDIR/.build`, `QMAKE_ARGS` and `QMAKE_CONFIGURE_ARGS` of the port), then gmake
  builds and installs with `INSTALL_ROOT` (`DESTDIRNAME`). Qt 5 ports get `qmake:build` as `qmake.mk` adds it. `CPPFLAGS` (the
  dependency prefixes) go to `QMAKE_CFLAGS`/`QMAKE_CXXFLAGS`, because qmake knows only the include path of its own spec.
  `QMAKE_ENV`, `QMAKE_SOURCE_PATH`, `QMAKE_VERBOSE` and `WITH_DEBUG` are reported. The plist substitution `DEBUG` is `@comment `.
- **`PORT_LOCALBASE`**: the driver reads the prefix of the host's installed Qt, cmake and libraries from `PORT_LOCALBASE`
  (`--action_env=PORT_LOCALBASE=...`, default `/usr/local`; `PREFIX` and the plist are not affected). This is how the aarch64 VM, which
  has no Qt and where the user has no root, was verified: the FreeBSD qt6-base, cmake and ninja packages and their dependencies
  were unpacked in the home directory (Qt 6's qmake and cmake files are relocatable).

Verified: amd64 (qmake) games/iqpuzzle, archivers/arqiver, audio/qaudiosonar, sysutils/qtpass, cad/veroroute, x11-toolkits/qt6pas; (cmake with Qt) games/peg-e, games/simsu, games/gottet, devel/kdsingleapplication, graphics/kcolorpicker, www/kdsoap. aarch64: qmake graphics/phototonic and cad/veroroute and cmake graphics/kcolorpicker, x11-toolkits/qhotkey plist-matched. On aarch64, ports that install into Qt's own tree (kdsingleapplication, kdsoap, qt6pas) mismatch only because the relocated home-directory Qt reports different install dirs; games/quackle fails in do-install (a non-Qt install recipe, not yet examined).

Not converted: `USE_KDE` and `USES=kde` (649, and more among the ports that also use Qt: a KDE framework table is the next step), `qt-dist`
(109), `pyqt` (27), `QMAKE_SOURCE_PATH` (15), `lxqt` master sites (17), `USES=tex`. Qt 5 ports are generated but not built: the workers have no Qt 5.


### KDE: `USES=kde:5|6`, `USE_KDE`

- **Tables**: `frameworks.kde` reads the `kde-<component>_PORT[56]` lines of `Mk/Uses/kde.mk` and turns `USE_KDE` words into dependency
  ports (`${_KDE_VERSION}`, `${KDE_PLASMA_DEFAULT}` and `${_PLASMA_VER}` are resolved to the Frameworks version of the port and
  Plasma 6; `:test` is not built; an unknown component is reported). Components that do not depend on the version (`ecm`,
  `breeze-icons`) are those of KDE 6.
- **What the framework adds**: `mkread.kde_defaults` gives a KDE port what `kde.mk` defines: the `KDE_*_VERSION`/`BRANCH`
  variables, and for the categories `kde-frameworks`, `kde-plasma` and `kde-applications` the `PORTVERSION`, `PKGNAMEPREFIX`,
  `MASTER_SITES` (`KDE/...`) and `DIST_SUBDIR` defaults, and for a Gear port with a `DOCS` option `DOCSDIR`, `PORTDOCS` and
  `doctools:build`. cmake gets `-DKDE_INSTALL_USE_QT_SYS_PATHS:BOOL=true -DQT_MAJOR_VERSION=<n>` and `-DBUILD_TESTING:BOOL=false`
  (unless `TEST_TARGET`); the driver adds the dependency trees and `PORT_LOCALBASE` to `CMAKE_MODULE_PATH` (`kde_version`). The plist
  substitutions `KDE_PREFIX`, `KDE_FRAMEWORKS_VERSION`, `KDE_PLASMA_VERSION`, `KDE_APPLICATIONS_VERSION` (and the PIM/short
  versions for Gear ports) are known.
- **Not converted**: `KDE_INVENT` (a GitLab source), Qt 5 KDE ports (no Qt 5 on the workers), the components named by a loop over
  `${_USE_..._ALL}` (the plasma metaports), and what the other generators do not model.

Built on amd64 (msibsd, FreeBSD packages of Qt 6 and ECM in `/usr/local`) with the plist matched: archivers/kf6-karchive,
textproc/kf6-kcodecs (gperf), devel/kf6-kitemmodels, x11-toolkits/kf6-kwidgetsaddons, devel/kf6-threadweaver. On aarch64 (yowza VM,
Qt 6, qt6-tools, ECM, gperf and cmake unpacked from the FreeBSD packages in the home directory, `PORT_LOCALBASE`): karchive,
kcodecs and threadweaver match; kitemmodels and kwidgetsaddons list files that go below Qt's own tree (`lib/qt6/qml`,
`lib/qt6/plugins/designer`) and miss there only because of that relocated, partial Qt. ECM on the VM is the 6.31 package; its
`ECMConfigVersion.cmake` was set to 6.32 because the ports ask for 6.32 and nothing of 6.32 is used.

### `USES=java` without a build

A port with `USES=java` (arguments `run` or none) and `NO_BUILD` only installs files (jars, scripts, data: 224 of the 460 java ports are of
this kind); `Mk/Uses/java.mk` adds the jar directories and the JDK that the port runs on. `mkread.java_defaults` reads what a recipe
or `SUB_FILES` can use: `JAVASHAREDIR`, `JAVAJARDIR`, `JAVALIBDIR` (and their plist and `SUB_LIST` substitutions), and `JAVA_HOME`,
`JAVA`, `JAVAC`, `JAR`, `JAVADOC`, `JAVAP`, `JAVA_KEYTOOL` of the JDK the framework would pick: the default of
`bsd.default-versions.mk` (25) unless `JAVA_VERSION` allows only other versions, with the `RUN_DEPENDS` on `java/openjdk<n>` (not a converted port yet, so
the host provides it). The port then is a `recipe` port.

`USES=java:ant` gets the default `do-build` of `Mk/Uses/java.mk` (`cd ${BUILD_WRKSRC} && ant ${MAKE_ARGS} ${ALL_TARGET}`, with `DESTDIR` and
`ANT` defined) as a recipe, so the port is a `recipe` port like the others (its `do-install` copies the jars). Neither the JDK nor ant is a
toolchain port yet: they are host tools. The driver sets `JAVA_HOME` to the newest `/usr/local/openjdk<n>` of the host and `ANT_HOME` from the
`ant` on `PATH` (`share/java/apache-ant` next to it); `JAVA_HOME` inside the generated recipes keeps the path of the framework's pick
(`/usr/local/openjdk25`), which is what installed files must name. There is no network access: ant (and the Ivy or Maven downloads of
some build files) can only use what the distfiles contain, so a port that fetches jars during the build fails (jiic needs jars of
devel/sabre in `JAVALIBDIR`; the `javac` of JDK 25 rejects the sources of other old ports). `USES=java:extract` is still reported (the
JDK runs while the sources are extracted); maven and gradle are not modelled. `USES=java` without `NO_BUILD` and without ant takes the
ports' own recipes or the make path.
Built and plist matched with ant 1.10.17 (the FreeBSD package, unpacked in a home directory) on amd64 and aarch64: math/jtransforms, java/jcalendar,
java/jgraphx, devel/statcvs, textproc/fop. Not built: java/jakarta-oro, java/apache-commons-collections, lang/bsh (a distfile site or checksum
changed), devel/jiic (needs a dependency's jars), net/jgroups (the install step failed).

Built and plist matched on amd64 and aarch64: devel/jakarta-annotation-api, devel/jackson-annotations, devel/flexjson, math/jlatexmath,
textproc/xml-commons, net/apache-commons-net, editors/treeform, textproc/xerces-j, graphics/jalbum, lang/pkl, java/visualvm. Of 13
sampled, devel/apache-ant (its distfile site is gone) and devel/slf4j (a `DISTFILES` entry with a subdirectory that the driver's
`DISTDIR` does not reproduce) did not build. The two heavy Go ports security/lego and security/totp-cli were locked
(`golock.py`); five more failed at generation time for causes in the port (a `go.work` file, a private dependency, a `.mod` that differs from
distinfo).

### `USES=xorg-cat`

`xorg-cat:<category>[,meson|autotools]` (`Mk/Uses/xorg-cat.mk`: app, data, doc, driver, font, lib, proto, test, util) is a table of
defaults, read by `mkread.xorg_cat_defaults` after the port's own Makefile: `DIST_SUBDIR=xorg/<category>`, `EXTRACT_SUFX?=.tar.xz`,
`MASTER_SITES?=XORG/individual/<category>` (or the `GL_*` of `gitlab.freedesktop.org/xorg` with `USE_GITLAB`), `GNU_CONFIGURE=yes` or
`USES=meson`, `USES+=pkgconfig`, `USE_XORG+=xorg-macros` (the `xorg.mk` table of `frameworks.py` then gives the dependencies), and per
category `NO_ARCH` (data, doc, proto), `CFLAGS+=-Werror=uninitialized`, `USES+=pathfix libtool`, `USE_LDCONFIG` and
`--enable-malloc0returnsnull` (lib), `libtool`, `install-strip` and `DRIVER_MAN_DIR` (driver, autotools). The ports are then ordinary
`gnu_configure` or `meson` ports. Not converted of the 197: font ports without `NOFONT` (`USES=fonts` is not modelled), and single cases
(a `${ksh_CMD}`, `${MAKE_CMD}`, a `CONFIGURE_ARGS` condition). The driver moves `share/pkgconfig` to `libdata/pkgconfig` only for
`USES=pathfix` ports (it used to do so for every port; x11/xcb-proto, a `NO_ARCH` port, keeps it).

Built and plist matched: amd64 (msibsd, X libraries of the host) devel/xorg-macros, x11/xcb-proto, x11/libXau, x11/libXdmcp, x11/xhost,
x11/xcalc; aarch64 (yowza VM, `xorgproto` and `xorg-macros` FreeBSD packages unpacked in a home directory as the host dependencies) the
first four. xhost and xcalc need libX11, libXt, libXaw ... which the VM does not have.

### `USES=php` without an extension build

`mkread.php_defaults` is `Mk/Uses/php.mk` for a port that only installs PHP files (a library, a web application: 232 of the 433
ports with `USES=php` are `NO_BUILD`): the flavor and version the framework starts with (`php85`, the default of
`bsd.default-versions.mk`), `PHP_PKGNAMEPREFIX`/`PHP_PKGNAMESUFFIX`/`PECL_PKGNAMEPREFIX`, `PHP_EXT_DIR`, the `PLIST_SUB`/`SUB_LIST` of
`PHP_EXT_DIR`, and the `RUN_DEPENDS` on `lang/php85` and on the extension ports of `USE_PHP` (the `<ext>_DEPENDS` table of `php.mk`;
extensions that are built in, `PHP_EXT_INC`, add nothing). PHP is a host dependency, as it is for other languages' runtimes. `php:web`
adds no Apache dependency when PHP is not installed in the build environment, so it is read as plain `php`. Reported and not converted:
`php:ext`, `zend`, `phpize`, `pecl` (they need PHP and `phpize` to compile an extension) and `mod` (Apache). Of the 232 `NO_BUILD` ports 119
convert; the rest are blocked by `do-extract`, `${WWWOWN}`/`${WWWGRP}`, option conditions or `dos2unix`.

Built and plist matched on amd64 and aarch64: databases/adodb5, mail/phpmailer7, net/nusoap, devel/php-laminas-stdlib, graphics/phplot,
net-mgmt/icinga-php-library, mail/roundcube-larry.

### Generator gaps: compiler variables, `EXTRA_PATCHES`, `do-extract`, `USE_GITHUB=nodefault`, `gmake` in recipes

- **`${CFLAGS}` and the other compiler variables** (`CXXFLAGS`, `CPPFLAGS`, `LDFLAGS`, `CC`, `CXX`) in `MAKE_ARGS`, `CONFIGURE_ARGS` or `MAKE_ENV`
  are allowed: the driver defines them (the framework's flags plus the port's own) and each argument is double-quoted when it is evaluated.
  165 ports were blocked by this; about 60 more were behind it (about 100 of the ports it frees are BSD-make `make` ports, see section 8).
- **`EXTRA_PATCHES`** naming plain files of `files/` (`${FILESDIR}/x`, `${PATCHDIR}/x`, `${.CURDIR}/files/x`) become the attribute
  `extra_patches`; the driver applies them before the `patch-*` files, as `do-patch` does. Directories, globs and files elsewhere are reported.
- **`do-extract`** of a `recipe` port becomes the hook `do_extract`: it replaces the unpacking, runs in `WRKDIR`, and WRKSRC is where the Makefile
  says it is. `${DISTFILES}` and `${EXTRACT_ONLY}` are the distfile names; `${GZCAT}`, `${BZCAT}`, `${XZCAT}`, `${ZCAT}` are the commands.
- **`USE_GITHUB=nodefault`/`USE_GITLAB=nodefault`** with `GH_TUPLE`/`GL_TUPLE`: the port's own `DISTFILES`/`MASTER_SITES` are the source and
  the tuples are the extra archives moved below it (this was reported as "without a default archive").
- **`${MAKE_CMD}`, `${GMAKE}`, `${MAKE}`, `${MAKE_ARGS}`, `${ALL_TARGET}`, `${INSTALL_TARGET}` in the recipes of a `USES=gmake` port** are GNU make
  (`gmake`, a toolchain port added to the port's tools), exactly as the `make` build system runs it for such a port; a recipe of any other port that
  runs make (BSD make) is still reported. `${DO_MAKE_BUILD}`, `${MAKE_FLAGS}` and `${MAKEFILE}` are not translated.
- `Tools/bazel/mk2bazel.py --coverage` writes one line per port (origin, build system, blockers) to the file named by `M2B_DUMP`.

Built and plist matched on amd64 (msibsd): `EXTRA_PATCHES` audio/alac, comms/rtl-sdr, editors/joe, devel/libinotify; `nodefault` audio/minimp3,
cad/kicad-library-templates-devel, x11-fonts/league-gothic, x11-fonts/raleway, x11-fonts/league-spartan; `do-extract` archivers/unlzx,
devel/cvs-syncmail, devel/cvs2cl, devel/cvs2html, devel/svn_load_dirs, net/tcpshow; `gmake` recipes devel/py3c, devel/qbe, math/glucose,
math/lingeling; compiler variables games/tbclock, misc/clpbar, net/wmwifi, shells/rc, print/abcm2ps, math/mpdecimal. On aarch64 (yowza VM) the
same set built except the three `EXTRA_PATCHES` ports that run `autoreconf` (alac, rtl-sdr, rc: the VM has no autoconf toolchain port), clpbar and
wmwifi (their configure scripts fail there); those five are unverified on aarch64. Not built, with the cause:
plzip (lzlib on the host), totd (its Makefile installs without `DESTDIR`), poly-lv2 (LV2 SDK), sqlite-ext-pcre (`-Werror` with the
host compiler), havoc (a patch fails), jiri (no `go.mod` in its tarball), and ports whose distfile sites are gone.

## 9. Nix packages of the ports (BAZEL-PORTS-NIX)

Every converted port has a Nix package, made from the checked package contents of `port_install` the way the src module makes one
per component (`nix_install`, `nix/install.bzl` there). The pieces are all in `nix/` and generated or written without make:

- **`nix_port`** (`nix/nix_port.bzl`, `//nix:<category>_<port>`): takes the port's `:pkg` (the `usr/local` tree and the plist-matched file
  list, so exactly what the plist check accepted is packaged) and writes `files.tar` (sorted, owner and time fixed), `install.list`
  (`f <store mode> <real mode> <path>` and `s <path> <target>`), `plist`, `default.nix`, `builder.sh`, `needs.txt` (DT_NEEDED of every
  ELF file), `provides.txt` (DT_SONAME) and `rdeps.txt`. One Python process per port (`nix/nixport.py`) reads the ELF dynamic section
  itself, so a port with 20,000 files costs seconds. The package has the layout of the installed port under `$out/usr/local`; the real
  mode, the plist and the origin are in `$out/nix-support`. The store cannot hold setuid or group/other-writable files, so the store
  mode is 0555 for ELF files and `#!` scripts and 0444 for everything else (Bazel shows every output as 0555, so the staged modes
  are not available to the rule: a port that installs a setuid program records 0555 until `port_install` passes modes on).
- **Closure**: `nix_ports_index` (`//nix:ports`, `//nix:ports_verified`) writes `ports.nix`, an attribute set of all packages, each given
  its run-time dependencies: the ports of `RUN_DEPENDS` and `LIB_DEPENDS` (and the interpreter of `USES=python|perl5`) that are converted,
  and the package that provides each soname the ELF files need. `ports.unresolved` lists the sonames nobody provides (a library of
  the host's `/usr/local`, until its port is converted) and `ports.report` the counts; a dependency cycle is broken at its closing edge
  and reported. Builds run as root with the sandbox off, as the src Nix does (`nix/install-ports.sh`, whose header also describes the
  rootless setup used on the aarch64 VM).
- **Generator** (`Tools/bazel/nixports.py`): reads `bazel/ports.list` and each port's Makefile with `mkread.py` (both CPUs) and writes
  `nix/tables/<category>.bzl` (one line per port, `origin|version|dependency origins|verified`, about 50 bytes a port: 24,000 ports are
  a 1.2 MB table in 35 to 60 files, not a file per port) and `nix/tables.bzl`. `--check` fails when a table is out of date,
  `--scale N` measures the tables for every Nth port of the whole tree without writing, `nix/check-nix.sh` checks that every listed
  port has a row. `nix/verified.txt` (`origin cpu...`) names the ports built to a Nix package on the workers of a CPU;
  `//nix:ports_verified` selects on the CPU. Adding ports to `bazel/ports.list`, running `mk2bazel.py` and then `nixports.py` is all
  a new port needs.

Verified: all 266 packages of the amd64 set that build were built with Nix as root and each holds exactly the files of its plist
(`nix/install-ports.sh`: 266 packages laid out); 13 on aarch64 (the ports of the pilot), rootless, each equal to its
plist. Not built: go ports (no Go toolchain on the workers) and the ports of `ports.list` that need Qt 5, so they have a row but no
verified flag.

## 10. Static translation of simple BSD-make Makefiles (BAZEL-PORTS-006)

The 1.7 build has no make, so a port whose upstream source builds with `.include <bsd.prog.mk>` cannot use the frameworks default build.

## 10. Static translation of simple BSD-make Makefiles (BAZEL-PORTS-006)

The 1.7 build has no make, so a port whose upstream source builds with `.include <bsd.prog.mk>` cannot use the framework's default build.
`Tools/bazel/bsdmk.py ORIGIN...` reads that Makefile as text, once, when the port is added to the tree (it fetches the distfile, checks it
against `distinfo`, unpacks it, applies the port's `files/patch-*`) and writes the commands as the overlay recipes
`bazel/recipes/<category>_<port>.do-build` and `.do-install`, which `recipes.apply_overlay` already reads. The files are checked in and are the
build: the port becomes a `recipe` port, and neither the tool nor the build runs make, `make -V` or the upstream Makefile.

Understood: `VAR=`, `+=`, `?=`, `:=`, `${VAR}`, `.include <bsd.prog.mk>`, one `PROG`, `SRCS` (default `PROG.c`; C and C++), `CFLAGS`, `LDADD`,
`LIBADD`, `LDFLAGS`, `MAN`/`MANn`/`NO_MAN`, `BINDIR`, `MANDIR`, `LINKS` and `MLINKS`, and the `VAR=value` words of the port's `MAKE_ARGS`.
The port's own `CFLAGS`/`LDFLAGS` reach the compiler through `${CFLAGS}`/`${LDFLAGS}` as in a make build. When the port installs the man pages
itself (`post-install`), the build writes the `.gz` copies make would have built. Refused, with the reason printed: any other directive
(`.if`, `.PHONY`, `.SUFFIXES`), targets and recipe lines, variable modifiers, unknown variables, other sources (`.y`, `.l`), several programs,
`SUBDIR`, `bsd.lib.mk` (libraries are not handled yet), a port that edits the Makefile in `post-patch`, `EXTRA_PATCHES`, `PATCHFILES`.
`MLINKS` are symbolic links, not hard links.

Of the 1,686 ports whose only blocker was the BSD-make default build, 32 are translated. Most of the rest are Makefiles written for any make
with their own targets (`all: $(OBJS)`, `.PHONY`, `.POSIX`, suffix rules), which need a make emulation, not a PROG translation; others use
`bsd.subdir.mk` or `bsd.lib.mk`, have no Makefile, or have distfiles that cannot be fetched. Coverage: 25,500 before, 25,532 after (71.5%).

Built and plist matched on amd64 (msibsd), all 32: devel/tradcpp, filesystems/scan_ffs, filesystems/ufs_copy, games/sex, irc/icbirc, mail/bsd-vacation, misc/hulgalugha, misc/ftdi-eeprom, misc/shuffle, misc/team, net/dual-dhclient-daemon, net/gotthard, net/arpdig, net/suckblow, net/tcplog_dumper, security/mkcacerts, security/pam_worker, sysutils/aird, sysutils/bsdfan, sysutils/checkrestart, sysutils/ebsnvme-id, sysutils/egress-monitor, sysutils/eppctl, sysutils/extrace-freebsd, sysutils/filemon, sysutils/mfid, sysutils/obliterate, sysutils/pstack, sysutils/rdate, sysutils/smart, sysutils/jruls, x11/xidle.
