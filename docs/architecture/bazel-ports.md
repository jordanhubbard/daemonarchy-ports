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
