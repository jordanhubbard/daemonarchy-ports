# Daemonarchy ports changelog

## Unreleased

- Native Bazel for ports (BAZEL-PORTS-001): a restricted static Makefile reader
  and generator (`Tools/bazel/`), rules that fetch distfiles verified against the
  port's `distinfo`, patch, build (make, GNU configure, cmake, meson, python,
  cargo) and stage, and check the installed file list against `pkg-plist`. Fifteen
  pilot ports, dmidecode included, build on amd64 and aarch64.

- Fetch cliamp's checksum-pinned module file through GitHub's contents API,
  separately from its source archive. Apply the AArch64 xbuild compiler
  workaround to Pinta as well; its full package qualification remains pending.

- Apply Mono 5.20's AArch64 compiler-parallelism workaround to the
  `mono-addins` xbuild consumer; preserve other architectures' compiler flags.

- Bind the 1.6 ports checkout candidates to the reviewed sources used by native
  package construction. Both ABI-labelled seeds pass native isolated installation,
  strict Git integrity and unprivileged source-access checks. Signed feeds and
  final release qualification remain pending.

- Add `security/t2-touchid`, KaiT2en's Apple T2 Touch ID bridge for fprintd
  (upstream commit `16b58080ebc8`, GPL-3.0-or-later with its attribution
  term), patched for FreeBSD and disabled by default, and a default-on
  `VIRTUAL` option in `security/libfprint` that builds the virtual storage
  device it drives. The MacBookPro16,1 transport test reached the Secure
  Enclave; login by finger needs macOS-enrolled fingers and remains untested.

- Rebind reviewed authority to framework revision
  `5b9afcd7c9016341620695b9110ec073809d239c`, preserving the complete Standard
  policy and exposing the common retained build/test frontend. Native execution
  and package qualification remain open.

- Add canonical contracts for the original `archivers/liblz4` origin and shared
  ports make support, with exact FreeBSD/pkg locks and inherited policy
  provenance. Preserve original upstream implementations and tests in place.
  Native lifecycle execution, complete catalog coverage and per-unit package
  provenance remain unfinished.
