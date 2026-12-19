#!/bin/sh
# Build one port without bsd.port.mk and without make as the orchestrator.
# usage: port_build.sh ENV.SH
# ENV.SH (written by the port_build rule) defines SYSTEM, SRCMARK, STAGE_OUT, the argument lists and the
# hook scripts; this driver is the whole of "extract, patch, configure, build, stage" for the supported
# build systems. Upstream build tools (gmake, cmake, ninja, meson, cargo, python) are run as the port's
# own build; bsd.port.mk and the port's Makefile are never run.
set -eu
. "$1"
EXECROOT=$(pwd)
abs() { case $1 in /*) printf '%s\n' "$1" ;; *) printf '%s/%s\n' "$EXECROOT" "$1" ;; esac; }

WRKDIR=$(mktemp -d "${TMPDIR:-/tmp}/port.XXXXXX")
trap 'cd /; rm -rf "${WRKDIR:?}"' EXIT HUP INT TERM
PREFIX=/usr/local
LOCALBASE=/usr/local
STAGEDIR=$(abs "$STAGE_OUT")
mkdir -p "$STAGEDIR"
# The directories the ports framework's mtree creates in every stage.
for _d in bin sbin lib libexec include etc share/man/man1 share/man/man3 share/man/man5 share/man/man8 share/doc share/examples share/info; do
    mkdir -p "$STAGEDIR$PREFIX/$_d"
done

# Source tree: unpack the distfiles (all of them, as the ports framework does) into a work directory.
mkdir -p "$WRKDIR/work"
if [ -n "${SRCMARK:-}" ]; then
    # a native port: the repository holds the unpacked tree
    SRCDIR=$(dirname "$(abs "$SRCMARK")")
    cp -RLp "$SRCDIR/." "$WRKDIR/work/"
    rm -f "${WRKDIR:?}/work/.port_root"
else
    for f in $SRC_DISTS; do tar -xf "$(abs "$f")" -C "$WRKDIR/work"; done
fi
chmod -R u+w "$WRKDIR/work"
n=$(ls -A "$WRKDIR/work" | wc -l | tr -d ' ')
if [ "$n" = 1 ] && [ -d "$WRKDIR/work/$(ls -A "$WRKDIR/work")" ] && [ -z "${NO_STRIP_TOP:-}" ]; then
    WRKSRC="$WRKDIR/work/$(ls -A "$WRKDIR/work")"
else
    WRKSRC="$WRKDIR/work"
fi
[ -z "${WRKSRC_SUBDIR:-}" ] || WRKSRC="$WRKSRC/$WRKSRC_SUBDIR"

# Files that recipes name by variable (IN_<name>) are given as execroot-relative paths.
for _v in ${NATIVE_INPUTS:-}; do eval "$_v=\$(abs \"\$$_v\")"; done

# FILESDIR: the port's files/ directory.
FILESDIR="$WRKDIR/files"
mkdir -p "$FILESDIR"
for f in ${FILES:-}; do cp "$(abs "$f")" "$FILESDIR/$(basename "$f")"; done

# Dependencies: the install trees of the port's dependencies merged into one prefix.
DEPROOT="$WRKDIR/deproot"
mkdir -p "$DEPROOT$PREFIX"
for d in ${DEP_TREES:-}; do cp -RLp "$(abs "$d")/." "$DEPROOT/"; done
DEPLOCAL="$DEPROOT$PREFIX"

# Tools: the toolchain ports (gmake, cmake, ninja, meson, python, cargo ...) are merged into a root of their own and
# put on PATH, with their libraries on LD_LIBRARY_PATH. Scripts in them name /usr/local/bin/<interpreter> in their
# #! line; the copies in this root are rewritten to name the interpreter in the same root.
TOOLROOT="$WRKDIR/toolroot"
TOOLLOCAL="$TOOLROOT$PREFIX"
mkdir -p "$TOOLLOCAL"
for d in ${TOOL_TREES:-}; do cp -RLp "$(abs "$d")/." "$TOOLROOT/"; done
chmod -R u+w "$TOOLROOT"
if [ -n "${TOOL_TREES:-}" ]; then
    for f in "$TOOLLOCAL"/bin/* "$TOOLLOCAL"/sbin/*; do
        [ -f "$f" ] && [ ! -L "$f" ] || continue
        case $(head -c 2 "$f") in
        '#!') sed -i .bak -E "1s,^#![[:space:]]*$PREFIX/,#!$TOOLLOCAL/," "$f"; rm -f "$f.bak" ;;
        esac
    done
fi

# Tool definitions that recipes of the port expect (bsd.port.mk names, defined here as plain commands).
SH=/bin/sh; SED=sed; LN=ln; RM=rm; MV=mv; CP=cp; ECHO=echo; ECHO_CMD=echo; TRUE=true; FIND=find; CHMOD=chmod; TOUCH=touch
MKDIR="mkdir -p"; RMDIR="rmdir"; STRIP_CMD=strip; GMAKE=gmake; CAT=cat; TR=tr; GREP=grep
INSTALL_PROGRAM="install -m 555"; INSTALL_SCRIPT="install -m 555"; INSTALL_DATA="install -m 0644"; INSTALL_MAN="install -m 0644"
INSTALL_LIB="install -m 0644"
SETENV=env
AWK=awk; MAKEINFO=makeinfo; PERL=perl; PYTHON_CMD=python3.12; GREP_CMD=grep; SORT=sort; BASENAME=basename; DIRNAME=dirname
REINPLACE_CMD="sed -i .bak"
DOCSDIR="$PREFIX/share/doc/${DOCSDIR_NAME:-$PORTNAME}"
EXAMPLESDIR="$PREFIX/share/examples/${DOCSDIR_NAME:-$PORTNAME}"
DATADIR="$PREFIX/share/${DATADIR_NAME:-$PORTNAME}"
ETCDIR="$PREFIX/etc/${PORTNAME}"
WWWDIR="$PREFIX/www/${PORTNAME}"
TEST_WRKSRC=$WRKSRC
# COPYTREE_SHARE SRC DEST: copy a tree below DEST (the ports framework macro).
COPYTREE_SHARE='_cpt'
_cpt() { find "$1" -type f ! -name '*.bak' | cpio -dumpl "$2" >/dev/null 2>&1; }
export PREFIX LOCALBASE STAGEDIR WRKDIR WRKSRC FILESDIR DOCSDIR EXAMPLESDIR DATADIR ETCDIR

JOBS=${PORT_JOBS:-4}
# need TOOL [PORT]: the tool must come from a toolchain port. With host_tools set (transition) the host PATH may
# provide it; otherwise a missing tool is an error that names the toolchain port to add.
need() {
    p=$(command -v "$1" 2>/dev/null) || p=
    case $p in
    "$TOOLROOT"/*) return 0 ;;
    esac
    if [ -n "$p" ] && [ -n "${HOST_TOOLS:-}" ]; then
        echo "port_build: note: host tool '$1' ($p) is used; not yet a toolchain port" >&2
        return 0
    fi
    # GNU make builds itself without make (its build.sh), so the first gmake needs no host tool: it is built in
    # a copy of the source tree and only used for the real build of the same tree.
    if [ "$1" = gmake ] && [ -x "$WRKSRC/build.sh" ]; then
        echo "==> bootstrapping gmake with build.sh"
        mkdir -p "$WRKDIR/boot/bin" "$WRKDIR/bootsrc"
        cp -Rp "$WRKSRC/." "$WRKDIR/bootsrc/"
        ( cd "$WRKDIR/bootsrc" && CONFIG_SHELL=/bin/sh ./configure --disable-nls --without-guile >/dev/null && ./build.sh >/dev/null ) || exit 2
        cp "$WRKDIR/bootsrc/make" "$WRKDIR/boot/bin/gmake"
        rm -rf "$WRKDIR/bootsrc"
        PATH="$WRKDIR/boot/bin:$PATH"; export PATH
        return 0
    fi
    echo "port_build: tool '$1' is not provided by a toolchain port (add ${2:-$1} to TOOLCHAIN in bazel/toolchain.bzl)" >&2
    exit 2
}

# Compiler environment as the ports framework sets it, with dependency prefixes first.
CC=${CC:-cc}; CXX=${CXX:-c++}
CFLAGS="${PORT_CFLAGS:--O2 -pipe}${CFLAGS_EXTRA:+ $CFLAGS_EXTRA}"
CXXFLAGS="$CFLAGS${CXXFLAGS_EXTRA:+ $CXXFLAGS_EXTRA}"
CPPFLAGS="-I$DEPLOCAL/include${CPPFLAGS_EXTRA:+ $CPPFLAGS_EXTRA}"
LDFLAGS="-L$DEPLOCAL/lib${LDFLAGS_EXTRA:+ $LDFLAGS_EXTRA}"
PKG_CONFIG_PATH="$DEPLOCAL/libdata/pkgconfig:$DEPLOCAL/lib/pkgconfig:$DEPLOCAL/share/pkgconfig"
PATH="$TOOLLOCAL/bin:$TOOLLOCAL/sbin:$DEPLOCAL/bin:$PATH:/sbin:/usr/sbin"
LD_LIBRARY_PATH="$TOOLLOCAL/lib:$DEPLOCAL/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
PYTHONPATH="$DEPLOCAL/lib/python3.12/site-packages${PYTHONPATH:+:$PYTHONPATH}"
export CC CXX CFLAGS CXXFLAGS CPPFLAGS LDFLAGS PKG_CONFIG_PATH PATH LD_LIBRARY_PATH PYTHONPATH
# MAKE_ENV / CONFIGURE_ENV style variables
eval "${ENV_EXPORTS:-:}"

run_hooks() { # name script
    [ -n "$2" ] || return 0
    echo "==> $1"
    printf '%s\n' "$2" >"$WRKDIR/hook.lines"
    while IFS= read -r line; do
        [ -n "$line" ] || continue
        ( cd "$WRKSRC" && eval "$line" ) || exit 1
    done <"$WRKDIR/hook.lines"
}

# Patches: port files/patch-* (-p0, relative to WRKSRC) then PATCHFILES with their own strip option.
for p in ${PATCHES:-}; do
    echo "==> patch $(basename "$p")"
    patch -d "$WRKSRC" -E -t -s -p0 <"$(abs "$p")"
done
for e in ${DIST_PATCHES:-}; do # file=-p1
    f=${e%%=*}; o=${e#*=}
    echo "==> patch $(basename "$f") $o"
    patch -d "$WRKSRC" -E -t -s $o <"$(abs "$f")"
done
for f in ${SHEBANG_FILES:-}; do
    sed -i .bak -E "1s,^#![[:space:]]*[^[:space:]]*(python[0-9.]*|perl[0-9.]*|env[[:space:]]+python[0-9.]*),#!/usr/local/bin/${SHEBANG_INTERP:-python3.12}," "$WRKSRC/$f"
    rm -f "${WRKSRC:?}/$f.bak"
done
run_hooks post-patch "${POST_PATCH:-}"
run_hooks pre-configure "${PRE_CONFIGURE:-}"

CONFIGURE_ARGV=${CONFIGURE_ARGS:-}
MAKE_ARGV=${MAKE_ARGS:-}
CMAKE_ARGV=${CMAKE_ARGS:-}
MESON_ARGV=${MESON_ARGS:-}

case $SYSTEM in
stage)
    :
    ;;
make)
    need gmake
    run_hooks pre-build "${PRE_BUILD:-}"
    echo "==> gmake ${BUILD_TARGET:-all}"
    ( cd "$WRKSRC" && eval "gmake -j$JOBS $MAKE_ARGV ${BUILD_TARGET:-}" )
    run_hooks post-build "${POST_BUILD:-}"
    echo "==> gmake ${INSTALL_TARGET:-install}"
    ( cd "$WRKSRC" && eval "gmake $MAKE_ARGV DESTDIR=\"$STAGEDIR\" ${INSTALL_TARGET:-install}" )
    ;;
gnu_configure)
    need gmake
    echo "==> configure"
    ( cd "$WRKSRC" && CONFIG_SHELL=/bin/sh eval "./configure --prefix=$PREFIX --mandir=$PREFIX/share/man --infodir=$PREFIX/share/info --build=$(uname -p)-portbld-freebsd16.0 $CONFIGURE_ARGV" ) \
        || { tail -50 "$WRKSRC/config.log" >&2 || true; exit 1; }
    run_hooks post-configure "${POST_CONFIGURE:-}"
    run_hooks pre-build "${PRE_BUILD:-}"
    echo "==> gmake ${BUILD_TARGET:-all}"
    ( cd "$WRKSRC" && eval "gmake -j$JOBS $MAKE_ARGV ${BUILD_TARGET:-}" )
    run_hooks post-build "${POST_BUILD:-}"
    echo "==> gmake ${INSTALL_TARGET:-install}"
    ( cd "$WRKSRC" && eval "gmake $MAKE_ARGV DESTDIR=\"$STAGEDIR\" ${INSTALL_TARGET:-install}" )
    ;;
cmake)
    need cmake; need ninja
    echo "==> cmake"
    BLD="$WRKDIR/build"
    eval "cmake -S \"$WRKSRC\" -B \"$BLD\" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=$PREFIX \
        -DCMAKE_PREFIX_PATH=$DEPLOCAL -DFETCHCONTENT_FULLY_DISCONNECTED:BOOL=ON -DCMAKE_C_COMPILER=$CC -DCMAKE_CXX_COMPILER=$CXX \
        -DCMAKE_C_FLAGS=\"\$CFLAGS\" -DCMAKE_CXX_FLAGS=\"\$CXXFLAGS\" -DTHREADS_HAVE_PTHREAD_ARG:BOOL=YES -DCMAKE_INSTALL_RPATH_USE_LINK_PATH=YES $CMAKE_ARGV"
    run_hooks post-configure "${POST_CONFIGURE:-}"
    ninja -C "$BLD" -j"$JOBS"
    run_hooks post-build "${POST_BUILD:-}"
    DESTDIR="$STAGEDIR" ninja -C "$BLD" install
    ;;
meson)
    need meson; need ninja
    echo "==> meson setup"
    BLD="$WRKDIR/build"
    eval "meson setup \"$BLD\" \"$WRKSRC\" --prefix $PREFIX --localstatedir /var --infodir share/info --auto-features=enabled -Dpython.bytecompile=-1 --buildtype release --strip -Db_colorout=never $MESON_ARGV"
    run_hooks post-configure "${POST_CONFIGURE:-}"
    ninja -C "$BLD" -j"$JOBS"
    run_hooks post-build "${POST_BUILD:-}"
    meson install -C "$BLD" --destdir "$STAGEDIR" --no-rebuild
    ;;
python_pep517)
    need python3.12 python312
    echo "==> PEP 517 build_wheel"
    WHL="$WRKDIR/dist"; mkdir -p "$WHL"
    ( cd "$WRKSRC" && PYTHONPATH="$DEPLOCAL/lib/python3.12/site-packages" python3.12 "$(abs "$PYINSTALL")" build "$WHL" )
    mkdir -p "$STAGEDIR$PREFIX/lib/python3.12/site-packages"
    python3.12 "$(abs "$PYINSTALL")" install "$WHL" "$STAGEDIR$PREFIX"
    # byte-compiled files are part of the package (autoplist), as the python framework makes them
    python3.12 -m compileall -q -d "$PREFIX/lib/python3.12/site-packages" -f "$STAGEDIR$PREFIX/lib/python3.12/site-packages"
    python3.12 -O -m compileall -q -d "$PREFIX/lib/python3.12/site-packages" -f "$STAGEDIR$PREFIX/lib/python3.12/site-packages"
    ;;
cargo)
    need cargo cargo
    echo "==> cargo build"
    VENDOR="$WRKDIR/vendor"; mkdir -p "$VENDOR"
    for c in $CRATES; do
        cf=$(abs "$c"); cn=$(basename "$cf" .crate)
        tar -xf "$cf" -C "$VENDOR"
        sum=$(sha256 -q "$cf")
        printf '{"files":{},"package":"%s"}' "$sum" >"$VENDOR/$cn/.cargo-checksum.json"
    done
    CH="$WRKDIR/cargo-home"; mkdir -p "$CH"
    cat >"$CH/config.toml" <<EOT
[source.crates-io]
replace-with = "vendored-sources"
[source.vendored-sources]
directory = "$VENDOR"
[net]
offline = true
[build]
jobs = $JOBS
EOT
    export CARGO_HOME="$CH" CARGO_TARGET_DIR="$WRKDIR/target"
    ( cd "$WRKSRC" && eval "cargo install --offline --no-track --root \"$STAGEDIR$PREFIX\" --path . ${CARGO_FEATURES:+--features $CARGO_FEATURES} --locked" )
    rm -f "${STAGEDIR:?}$PREFIX/.crates.toml" "${STAGEDIR:?}$PREFIX/.crates2.json"
    ;;
*)
    echo "port_build: unknown build system '$SYSTEM'" >&2; exit 2 ;;
esac

# Sub files (SUB_FILES): files/NAME.in with %%VAR%% replaced, written to WRKDIR for recipes to install.
printf '%s\n' "${SUB_SED:-}" >"$WRKDIR/sub.sed"
for s in ${SUB_FILES:-}; do
    if [ -f "$FILESDIR/$s.in" ]; then
        # shellcheck disable=SC2086
        sed -e "s|%%PREFIX%%|$PREFIX|g" -e "s|%%LOCALBASE%%|$LOCALBASE|g" -e "s|%%DATADIR%%|$DATADIR|g" -e "s|%%DOCSDIR%%|$DOCSDIR|g" \
            -e "s|%%PORTNAME%%|$PORTNAME|g" -f "$WRKDIR/sub.sed" "$FILESDIR/$s.in" >"$WRKDIR/$s"
    else
        cp "$FILESDIR/$s" "$WRKDIR/$s"
    fi
done
# USES=pathfix: pkg-config files live in libdata/pkgconfig on FreeBSD.
if true; then
    for pcd in "$STAGEDIR$PREFIX/lib/pkgconfig" "$STAGEDIR$PREFIX/share/pkgconfig"; do
        [ -d "$pcd" ] || continue
        mkdir -p "$STAGEDIR$PREFIX/libdata/pkgconfig"
        for f in "$pcd"/*; do mv "$f" "$STAGEDIR$PREFIX/libdata/pkgconfig/"; done
        rmdir "$pcd"
    done
fi
run_hooks pre-install "${PRE_INSTALL:-}"
run_hooks post-install "${POST_INSTALL:-}"
run_hooks post-install-options "${POST_INSTALL_OPTIONS:-}"

# Manual pages are installed compressed, as the ports framework does (MANCOMPRESSED).
for md in "$STAGEDIR$PREFIX/share/man" "$STAGEDIR$PREFIX/man"; do
    [ -d "$md" ] || continue
    find "$md" -type f ! -name '*.gz' | while IFS= read -r f; do gzip -n -f "$f"; done
    find "$md" -type l ! -name '*.gz' | while IFS= read -r l; do
        t=$(readlink "$l"); rm -f "${l:?}"; ln -s "${t%.gz}.gz" "$l.gz"
    done
done
# INFO: info files are installed compressed, and the directory file is not packaged.
rm -f "${STAGEDIR:?}$PREFIX/share/info/dir"
for i in ${INFO:-}; do
    for f in "$STAGEDIR$PREFIX/share/info/$i.info"*; do [ -f "$f" ] && case $f in *.gz) ;; *) gzip -n -f "$f";; esac; done
done
[ -z "${REMOVE_LA:-}" ] || find "$STAGEDIR" -name '*.la' -delete
true
