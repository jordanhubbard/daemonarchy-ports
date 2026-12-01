# Native ports development

The [December 1 LLVM development record](../../verification/llvm19-native-shell-dependency-20261201.json)
adds a diagnosed Bash test dependency after genuine matched-CURRENT ARM64
construction. The first original unfiltered command remains failed and partial:
the kernel kills its runner for memory exhaustion after 80,111 of 87,029
reported progress, with 73 observed FAIL lines. Separate shell controls and
original make metadata pass; they do not replace full upstream qualification.
Complete failed work is retained. Both-architecture full-suite, installed
consumer, canonical lifecycle and release acceptance remain open.

The [current-kernel display composition](../../verification/pi4-current-efi-display-composition-20261130.json)
retains the opt-in EFI software KMS candidate and VirtIO extent repair together
as revision 9. Fresh controller checks pass all three complete source profiles:
3,697 files with EFI enabled and 3,691 each for ARM EFI-disabled and amd64.
Every source file byte, mode and symlink target matches the complete pinned
upstream archive plus its independently applied selected patch delta. All
applicable 16,404 EFI and 23 VirtIO helper cases and the original AMD reservation
checks pass within the unchanged 300-second bound. The retained baseline is
unchanged. Earlier location-observer and extraction-timeout cases stay failed.
The explicit device control compiles on the controller but remains unrun
natively. Matching 1600032 construction, sealed package/device and physical
acceptance remain pending; historical 1600031 results and R12 stay unchanged.

The [VirtIO framebuffer extent repair](../../verification/drm-virtio-framebuffer-bounds-development-20261130.json)
adds a full GEM-object range check to the existing custom framebuffer callback.
The exact original callback accepts four invalid ranges in the retained
controller diagnostic; the repaired callback rejects all four, keeps the exact-fit
case and balances every reference. All 23 production-helper cases and zero-fuzz
patch application pass. Matching-CURRENT original port construction, real device
ioctl/modeset controls and package acceptance remain pending. This source repair
does not modify R12 or qualify the physical Pi4 display.

### [ ] PORT-BRCM-001 — Qualify Broadcom packages and Pi SDIO operation

- **Owner:** net/if_brcmfmac-kmod and matching source/kernel profiles.
- **Direction:** Retain all downstream PCIe/security patches while enabling aarch64 development and original FreeBSD CTF generation.
- **Evidence:** [Native package and independent consumer results](../user/brcmfmac-native-packages.md) cover arm64 GENERIC-MMCCAM and amd64 GENERIC, original package scripts, complete payload checks and two installed-driver cycles. The amd64 base SDIO dependency requires reboot for cleanup; a real same-disk reboot restored the original module list.
- **Remaining:** Physical PCIe/SDIO radios, Pi power/pin/firmware integration, association/traffic/recovery, native SD/Ethernet regression, final CURRENT closure and canonical provenance/SDK/lifecycle admission. No signed feed or release acceptance is implied.

### [ ] PORT-UNIT-001 — Qualify original port and shared make composition

- **Priority:** P1
- **Owner:** Original port contracts and retained native lifecycle
- **Direction:** Unify source and ports build targets through installed litai-dev in the parallel workspace, preserving regular upstream imports.
- **Conclusion:** Begin with the real liblz4 origin and shared ports make support; keep registration, native probes and admitted per-unit products distinct.
- **Depends on:** Daemonarchy DEV-001, COMP-001 and PERF-001; framework retained native lifecycle issue 22
- **Implementation:**
  - [x] Author canonical liblz4 and shared framework contracts, exact FreeBSD/pkg locks and reviewed original-source authority without moving implementation.
  - [ ] Bind exact selected port/Mk/distfile/patch/options/bootstrap inputs and the full installed Standard policy to executable retained profiles.
  - [ ] Implement and qualify complete-tree scaling through the canonical framework. Exact requested limits remain in Tools/daemonarchy/retained/project-scale-limits.requested.json; the installed manifest schema does not support activating them.
  - [ ] Expose installed build/test/package execution and original outcomes plus independent sealed-product acceptance; forbid ambient dependency installation.
  - [ ] Prove clean/warm/source/Mk/options/toolchain invalidation and actual pkg BOM/provenance, then disposable VM installation/update/rollback.
- **Evidence:**
  - [x] At the recorded Standard-binding checkpoint, project authority, documentation review and both exact FreeBSD/pkg locks validated through the installed canonical wheel at framework revision `5b9afcd7c9016341620695b9110ec073809d239c`. Standard binding preserves all sixteen required evidence kinds. Verification fails solely on the missing current test receipt; native execution is not admitted.
  - [ ] The installed CLI executes the original build, complete selected upstream tests and independent acceptance, and admits per-unit pkg products with actual provenance.
  - [ ] Equivalent native measurements and upstream-refresh/cut-over/rollback evidence satisfy the product requirements.

The reviewed installed-wheel rebind plan
`sha256:633d5a210fbf887155ffb855b6dab5c242bbbf78b29054bcc3a77e1f94fb8f5e`
selects the common retained build/test frontend while preserving all sixteen
evidence kinds and the Standard policy. Native deployment and executable
profile/toolchain admission remain the next work; this rebind grants no receipt.

### [ ] PORT-T2-001 — Reconcile and qualify the retained Touch ID software

- **Owner:** security/t2-touchid and libfprint virtual-device integration.
- **Direction:** Preserve the previously reviewed legacy integration in owned main and qualify its actual FreeBSD software behavior.
- **Implementation:**
  - [x] Merge the legacy PR33 port and libfprint VIRTUAL option without replacing current category or changelog entries.
  - [x] Verify the checksum-bound source archive and apply all retained FreeBSD patches with zero fuzz.
  - [ ] Build/package/install the selected ports in the disposable native worker and inspect every original test outcome.
  - [ ] Qualify the matching CURRENT package closure and independent virtual-fprintd/software failure behavior.
- **Evidence:** Native phase logs and package manifests remain separate from canonical Component/SDK/lifecycle receipts. No physical Touch ID success is claimed; physical sensor acceptance is outside this execution.



### [ ] PORT-MONO-001 — Qualify ARM64 Mono bootstrap compiler serialization

- **Priority:** P1
- **Owner:** lang/mono5.20 native ARM64 port
- **Direction:** Complete the existing ARM64 Roslyn serialization at direct bootstrap compiler calls without reducing default build concurrency or dependencies.
- **Conclusion:** The original full selected ARM64 closure crashes in Mono and skips four dependents. Two direct bootstrap calls omit the existing serialization flags; the candidate is not yet natively qualified. Product issue #333 tracks this work.
- **Depends on:** Daemonarchy issue #333 and COMP-001
- **Implementation:**
  - [ ] Extend the existing aarch64-only patch to both direct BOOTSTRAP_MCS calls and bump PORTREVISION; preserve all original options, distfiles and four make jobs.
- **Evidence:**
  - [ ] Preserve the original native SIGSEGV log and exact source/patch identities; qualify a full default-options native build/package, original tests and all skipped dependents before complete selected-closure and release acceptance.

The native source99 diagnostic builds of both the original revision and the
bootstrap serialization candidate completed, so the original source97 build
crash is not yet reproduced under that newer kernel. The candidate's original
`make test` (`check -k`, four make jobs, default X11 and all test dependencies)
failed: Roslyn compilation crashed, some upstream test inputs were missing,
and the sampling profiler aborted after `clock_nanosleep` returned EOPNOTSUPP.
The complete failed work directory, cores, logs and reports are retained on
healthy storage. These failures remain release qualification gaps.

A separate native clock probe reproduced the profiler's incorrect selection of
the unsupported process CPU sleep clock. A follow-up port patch selects it only
after a successful probe and retains the existing monotonic clock fallback.
The fallback passed the standalone native probe. Rebuilding the actual runtime
with that one source change then passed all nine unchanged original profiler
checks, including the previously aborting sampling case. The original port
source, all 174 cached package bytes and the host guards remained unchanged in
that declared runtime experiment; both its closed evidence and the earlier full
failure archive are verified on two healthy hosts. The remaining original tests,
a complete revised-port build and the affected closure still require
qualification. No complete Mono test or causal bootstrap crash-repair pass is
claimed.

The same diagnostic worker also reproduced the original test compiler's
SIGSEGV/abort once in three invocations of the unchanged `builtin-types.cs`
input. Adding only `/parallel-` compiled all three paired invocations; all five
produced executables each passed their 80 original runtime cases. The ARM64-only
workaround now also covers the direct compiler definitions in `mono/mini` and
`mono/tests`, retaining four make jobs and the complete test selection.

The release tarball omits three required test sources and seven xUnit binaries.
Restore those inputs from the exact original Mono 5.20.1.34 tag commit
`feca91f7eb1b440a6520cf754370b98271339d1a` and its xUnit submodule commit
`bb583470c7fc9f5b8369a4c273176c8202f00b1a`, with checksum-bound distfiles.
These upstream prebuilt test tools do not establish source-built SDK provenance.
The complete revised original test target and a clean revision 7 port build
remain qualification requirements.

The retained-workdir follow-up completed with 249 passing cases in five XML
reports, but its full target still failed on further omitted test inputs. Its
generated compiler rules also remained old under disabled maintainer mode, so
it does not qualify the new compiler flags. An expanded audit found 3,472
missing original-tag test files (about 16 MB), including the NUnit launcher,
shared test helpers and runtime fixtures. A revision 8 follow-up restores the
original test trees without overwriting existing files or downstream patches.
The existing monodoc test files match the original api-doc-tools submodule;
restoring the test directories makes their original relative paths resolve.
A clean original autoreconf/configure/build/package and the complete revised
test target remain required; the failed workdir and raw reports are retained
and verified on two healthy hosts.

The clean revision 8 native build completed and activated the intended compiler
flags. Its full original test target still failed: the gc-descriptor compiler
has a separate definition without the ARM workaround; FreeBSD's empty AOT
suffix aliases AOT recipes to ordinary DLL targets; and six original-tag test
inputs remain absent outside the previously restored trees. The retained run
includes 27,914 passing mini test executions across 23 optimization combinations
and 293 passing XML cases, but these do not qualify the complete target. All
original reports, the compiler core and the complete workdir are preserved on
two healthy hosts. The produced revision 8 package is also preserved separately;
the first observer checked only an absent convenience repository path.

Revision 9 extends the existing ARM compiler workaround to every remaining
Mono test compiler definition, assigns the ELF AOT suffix on FreeBSD and
restores the remaining original-tag resource/remote-executor/xbuild fixtures
without overwriting source. Default options, four make jobs and all original
test groups remain selected. Complete native patch/extraction checks, a clean
revised build and the full upstream test target remain required.

### [ ] PORT-HERDR-001 — Bind the required Zig compiler series

- **Owner:** sysutils/herdr and its vendored libghostty-vt build.
- **Direction:** Retain the original default build and bind its actual compiler requirement through the shared Zig framework.
- **Implementation:** Select `USES=zig:016` and bump PORTREVISION. The current unversioned Zig port supplies 0.17, while the vendored Ghostty build requires 0.16 and fails with removed Build API members under 0.17. The existing `lang/zig016` origin supplies the required compiler at the existing command path.
- **Evidence:** The original default AMD64 source99/ports2ba0 bulk reached the actual vendored Ghostty compile and failed with both the version requirement and missing `Build.build_root`. The complete failed log and frozen port inputs are preserved on two healthy hosts. Actual native FreeBSD metadata resolves the original compiler dependency to `lang/zig` 0.17 and the candidate to `lang/zig016` 0.16, retaining the original Cargo flags, four jobs and options in the isolated view. A clean source-built compiler/package build, original runtime controls and the complete selected closure still require qualification; no passing build or SDK/lifecycle receipt is implied by this repair.


The fresh revision 9 build on the complete current ports source tree first
rebuilt all 21 stale test-support dependencies successfully, but failed before
packaging or upstream tests during compiler AOT generation. Giving FreeBSD its
proper `.so` AOT suffix exposes an original GNU Make whitespace bug: two compiler
profile options expand into separate arguments, and Mono treats the second
`,profile=...` argument as an assembly path. Actual native GNU Make 4.4.1 and the
two unchanged source profile files reproduce that argument split. Defining the
separator as one literal space preserves both profiles in one AOT option.
Revision 10 applies that narrow original Makefile correction and keeps all AOT
work, default options, four jobs and original tests selected. The failed full
revision 9 work directory and all output remain retained; full revised native
build, package, original tests and affected current closure are still required.

The isolated actual compiler follow-up reproduces the original malformed
argument failure. With the separator corrected, Mono reads both unchanged
profiles and compiles all 132 selected compiler methods, then fails because
the default native jail has no `as`. Bind the real GNU assembler through the
shared binutils support, selecting only AS and retaining the base compiler and
linker; retain it as a runtime dependency for `mono --aot` too. The next native
control uses a verified source-built binutils package in a private directory,
with no installation on the live worker. Full port/package/test and current
closure qualification remain required after these focused controls.

The corrected native AOT control now completes with both original profiles:
all 132 methods compile, GNU assembler 2.44 assembles the output and the base
linker produces an ELF64 AArch64 shared image. The original runtime, compiler,
mscorlib and profile inputs remain byte-identical, and host state is unchanged.
The source-built assembler and Zstd dependency were extracted into a private
directory; no packages were installed on the live worker. The original argument
failure and missing-assembler failure remain preserved alongside the successful
control. Native ports metadata confirms only AS switches to binutils; base
CC/CXX/LD, default MONOLITE/NLS/X11, four jobs, the six test-support dependencies
and the full `check -k` target remain selected. These focused checks do not
qualify a complete revision 10 build, package, upstream tests or release closure.

The complete revision 10 build gets past AOT argument assembly and all six
compiler AOT image generations, but aborts when Roslyn starts to build mscorlib.
The ARM64 PLT decoder expects ADRP/ADD; FreeBSD LLD 21 relaxes nearby sequences
to NOP/ADR. The original core, all runtime/compiler/AOT inputs and complete
failed workdir are retained on two healthy hosts with source/cache/host guards.
An actual native control generates each of the six assembly objects once and
links those same objects both ways. Default linking reproduces the exact
trampoline assertion; adding only `--no-relax` preserves every PLT entry and
runs the compiler with all six AOT images loaded. All original input bytes stay
unchanged. Revision 11 selects that native AOT linker flag on FreeBSD ARM64,
preserving AOT, the base compiler/linker, four jobs, profiles and original tests.
A clean revised port build, package and full original upstream tests remain
required; the successful controlled compiler startup is bounded evidence.

### [ ] PORT-HERDR-001 — Bind the required Zig compiler series

- **Owner:** sysutils/herdr and its vendored libghostty-vt build.
- **Direction:** Retain the original default build and bind its actual compiler requirement through the shared Zig framework.
- **Implementation:** Select `USES=zig:016` and bump PORTREVISION. The current unversioned Zig port supplies 0.17, while the vendored Ghostty build requires 0.16 and fails with removed Build API members under 0.17. The existing `lang/zig016` origin supplies the required compiler at the existing command path.
- **Evidence:** The original default AMD64 source99/ports2ba0 bulk reached the actual vendored Ghostty compile and failed with both the version requirement and missing `Build.build_root`. The complete failed log and frozen port inputs are preserved on two healthy hosts. Actual native FreeBSD metadata resolves the original compiler dependency to `lang/zig` 0.17 and the candidate to `lang/zig016` 0.16, retaining the original Cargo flags, four jobs and options in the isolated view. A clean source-built compiler/package build, original runtime controls and the complete selected closure still require qualification; no passing build or SDK/lifecycle receipt is implied by this repair.

### [ ] PORT-DESKTOP-002 — Qualify current desktop package snapshots

- **Owner:** x11-wm/omarchy and the retained FreeBSD adapter.
- **Direction:** Package the reviewed current desktop and native adapter without treating their focused tests as complete release acceptance.
- **Implementation:** Select Omarchy `853c91cea133c203fe199329b85278dc213ccf9c` and adapter `0c139ec87394775ea948a8ad945c9a8035ef3485`, retaining the existing dated package version with PORTREVISION 1. Update the network patch to preserve upstream's `switchingNetwork` term and the existing FreeBSD NetworkManager guard. Refresh the package inventory for the exact added/deleted sources and native adaptation, including the translation watcher and privileged firmware helper.
- **Evidence:** Both complete source archives match every Git blob, mode and path (5,709 desktop and 87 adapter files) and are verified on two healthy hosts. Original native checksum/extract/patch/FreeBSD adaptation succeeds in a fresh private view after the one network hunk rebase; the first failed patch, reject and complete workdir remain preserved. The first observer's environment-directory override mistake was stopped and preserved, then corrected with native make command-line variables and explicit directory checks. Original port files and host/jail package inventories remain unchanged. The adapted firmware helper has its native Bash interpreter with `-p` retained. The candidate package list follows the original install mapping; actual native build/package/staging/check-plist/install, installed helper/policy and GUI behavior, complete current source/ports closure and per-unit SDK/lifecycle acceptance remain required.

The first actual native desktop package run resolves its original dependencies,
verifies both source checksums and reaches staging, but developer QA rejects
three new script interpreters. Extend the original shebang selection to the
console-font Python script and app scaffold. Preserve the firmware helper's
`-p` flag when rewriting the retained dev-link command copy. The normal main
command was already rewritten correctly. Keep developer stage QA, package,
plist and install checks enabled. Preserve the complete original selected work
directory on both success and failure in subsequent native workflow artifacts;
the first run's complete uploaded raw logs remain retained. Original native
package/staging/plist/install qualification still requires a fresh corrected run.

The snapshot diagnostics above retain their original November 18 input identities.
After synchronization this branch keeps the newer snapshot selected by owned
main below; those historical results do not qualify a replacement snapshot.

### Current Omarchy snapshot for SYNC-001

The dated desktop snapshot selects Omarchy
`0640b8c1c761fd962298907712596c1197c13a29` and the FreeBSD adapter
`029e0eba6ff69392e416abb5bbd58206d4d20443`. Their original source archives
match every Git blob, executable mode and path: 5,719 desktop files, including
six literal symbolic links, and 87 adapter files. Each selected tree is
identical to its reviewed reference/native compatibility test head.

The port carries the 179 built-in icon templates used by the installed icon
selector, alongside the refreshed source packing list. Its native installed
command control runs as nobody with an empty user icon directory and requires
Arcade, Papercraft and Original to remain discoverable. Original source,
staging, products and failure statuses remain retained by the native driver.

This selected-port workflow uses ordinary binary dependency bootstrap and a
source-built libdvdcss dependency on FreeBSD 15.1 amd64. It does not establish
the full matching-CURRENT source-built closure, graphical session, physical
hardware, canonical per-unit SDK or retained lifecycle/release acceptance.

### GDBM supplied-descriptor close-on-exec repair

The original GDBM 1.26 default NLS profile built and packaged on matching
CURRENT aarch64, with 27 original checks passing and 11 original compatibility
skips. Independent packaged-library acceptance found that reorganization clears
a requested close-on-exec flag. Four additional native controls inspect both
file descriptor flags and actual exec inheritance: the original library passes
the two flag-off cases and fails both flag-on cases.

The port revision applies the requested flag to supplied descriptors while
preserving existing flags and error ownership. Original upstream tests remain
unchanged. Repaired native construction and the original checks pass; the same four
regression controls now all pass, including actual exec inheritance. Fixed sealed C/CXX shared/static consumers and ASCII/binary CLI round-trips
also pass with unchanged original C/API assertions. Eight actual private package actions, including comparison upgrade/rollback,
and four positive default-namespace consumer phases pass. One normal package
add now delivers 34 exact payloads and registry 132 while preserving 131
inherited providers. Complete construction, failure, private lifecycle and normal-delivery evidence
is independently retained on ARM and Intel; the development hold is cleared.
Previous released baseline and canonical admission remain open; this repair grants no canonical
Component, SDK or release admission. The [native observation](../verification/gdbm-cloexec-native-20261126.json)
keeps the exact original failure, controls and qualification boundary.


**Storage revalidation, 2026-11-27:** the previously used ARM worker was found
to have root/data filesystem corruption. Its original disks are preserved;
recovery is running in an isolated copy-on-write data layer. The qualification
above remains evidence for the original retained artifacts and transactions.
Recovered SDK, source and historical-work contents require comparison against
accepted independent inventories and custody before further use. No recovered
runtime or new release qualification is claimed.

The current documentation review is stale and the canonical receipt remains
missing. Two committed locks are current. The historical Standard-binding
validation above is not a current passing authority review; that review still
must be earned without fabricating the human attestation marker.

### [ ] PORT-NOSE-PY312-001 — Restore Nose conversion and original command registration

- **Priority:** P1
- **Owner:** devel/py-nose native qualification
- **Direction:** Preserve original Nose implementation, assertions, suite discovery and selected runner closure; restore legacy conversion with the current setuptools toolchain.
- **Conclusion:** Revision 8 passes the original 387-entry runner, sealed consumers, eight private pkg transactions and actual normal development delivery. SDK129 adds 154 exact payloads while preserving all 128 inherited providers. Complete evidence is retained on ARM and Intel. Source integration is tracked in [PR #123](https://github.com/jordanhubbard/daemonarchy-ports/pull/123); human authority review, canonical Component lifecycle and full release admission remain open.
- **Depends on:** PORT-UNIT-001; PORT-PY312-GRAMMAR-001
- **Implementation:**
  - [x] Restore source and doctest conversion within the original setup3lib commands; retain both existing patches, all original tests and constraints, and bump the package revision.
- **Evidence:**
  - [x] Retain original failures and all control attempts; qualify fresh original selected targets, discovery/completion with actual skips, sealed clients, bounded native lifecycle, two-host custody and actual normal development delivery separately.
  - [ ] Complete reviewed integration and canonical Component lifecycle/provenance admission; optional plugin configurations and full previous-release update/rollback remain separate.

The [bounded native conversion control](../verification/nose-conversion-native-control-20261126.json)
passes actual command registration, source conversion and a doctest with the
current setuptools toolchain. It uses an explicitly bound private grammar
control; it does not qualify a repaired Python package or the original Nose
suite. Complete shared source/object/failure custody verifies all 9,403 nodes
on ARM and Intel. Original test execution and normal Nose delivery remain open.

The fresh original revision3 build now runs against the repaired normal Python5.
Checksum, extraction, three patches and configure pass; build fails because the
new fallback sends non-Python package data `nose/usage.txt` to lib2to3. No original
selftest cases run and no package is delivered. All 433 original inputs, 427
patched code/test bodies, generated metadata deltas and partial build artifacts
are retained in 974 records verified on ARM and Intel.

Revision4 filters only Python source outputs for conversion, keeps the complete
base byte-compile output list and retains explicit doctest conversion. A fresh
same-fixture negative source3 reproduces the real failure; positive source4 passes
registration, module, test-source, doctest and exact 4,425-byte package-data checks.
Native BSD zero-fuzz patch output equals the independent GNU output. All 62
control records verify on both hosts. Source identity is recorded in the report;
full native source verification and original revision4 construction now pass.
The unchanged selftest aborts during import because Python3.12 removed `imp`;
zero original cases execute. All 2,104 failure/source/object/stage/package records
verify on ARM and Intel. Packaged runtime/CLI, lifecycle and normal delivery
remain open. Nose is still
uninstalled. The Python prerequisite now passes normal unprivileged use, without
implying complete SDK provenance or canonical release admission.

Revision5 preserves Nose's path-specific importer with an importlib fallback on
Python3.12, retaining the import lock, module identity, package paths and failure
cleanup. An isolated native importer control uses only a stand-in nose.config;
it runs the actual importer and normal Python5 with no imp shim. Original4
reproduces the import failure; fixed5 passes17 checks for path collisions,
cache reuse, firstPackageWins, relative/dotted/circular imports, failure cleanup,
bytecode, native extensions and source preservation. GNU and BSD zero-fuzz patch
outputs are identical. Full changed-source verification and the unchanged
original build/selftest are next; this control grants no original case acceptance.

Revision5 verifies all184397 source members and passes the eight original
construction/package phases. Original selftest then stops importing the removed
private unittest `_TextTestResult`; zero original cases execute. All2104 native
source/object/stage/package/failure records verify on ARM and Intel. The raw
capture retains a previous three-patch scope label; the exact original input
reference and actual construction bind four patches, as explicitly corrected.

Revision6 uses public TextTestResult under Nose's original internal name. A
native isolated reporter control passes12 checks, including four reporter cases
with intentional assertion/error/skip outcomes and exact reasons/summaries. A
full actual-runtime prototype completes one authored passing case. Five further
module-fixture and legacy/modern-plugin cases then all fail removed getargspec;
the same five assertions pass with a shared four-field inspection adapter that
retains bound-method self and an older-Python fallback. Native BSD zero-fuzz
combined patch equals GNU output. All earlier failures are retained; the full
original revision6 suite, packaged runtime/CLI, lifecycle, normal delivery and
canonical release admission remain open. No original test/assertion/selection,
dependency or default deadline changes accompany these API repairs.

Revision 6 verifies all 184,398 source files and passes all eight original
construction targets through packaging. The unchanged original runner reports
301 entries in 31.534 seconds: 262 pass, 15 errors, 13 failures and 11 skips.
Every progress marker reconciles to that summary. Fourteen errors block module
discovery through the original shared imp.new_module fixture; another fixture
use causes the fifteenth error. Failures comprise ten legacy unittest display
or xUnit identity differences, two requested-import category differences and
one removed config readfp call. This does not complete original discovery or
per-case acceptance. The default reporter emits no individual identities or
reasons for the 11 skips; all remain explicitly unreconciled.

The complete source, objects, staging, package, private database, raw logs,
28 outer failure details and independent text audit are retained in 2,150 records
verified on ARM and Intel. Nested expected failures remain in the raw logs and
are excluded only from the derived outer-failure count. All normal SDK, old and
frozen SDK, base, accounts, loader/cache, mount and source guards pass; Nose stays
uninstalled. Next repairs must retain original input and assertion bodies,
restore discovery and preserve actual skip evidence without inferring reasons.

Revision 7 restores stream-config reading and legacy unittest display/IDs within
Nose while preserving custom overrides and class/stdlib globals. Requested
missing-module failures keep the legacy ImportError category and original
cause/name/path/traceback; internal dependency and specific exception types are
preserved. A build-only conversion fixer translates imp.new_module to the
standard types.ModuleType constructor, leaving unsupported uses and alias
collisions untouched. All 433 original input files remain retained. The exact
patched reference now includes a 434th file, the converter; all source observers
must bind it. The two original fixture files retain all 50 assertion AST nodes
and 13 test definitions through conversion. Earlier registration, source,
test, doctest and 4,425-byte data checks remain in the authored control.

Native negative revision 6 passes 3 of 12 authored checks; repaired revision 7
passes all 12. BSD source/setup patches apply with zero fuzz and match GNU.
The upstream xUnit reporting control records three outer cases with an actual
Unicode skip identity/reason, while a nested case completes without inheriting
reporting. Two earlier authored setup/capture failures remain preserved. All
516 control records verify on ARM and Intel. Optional TEST_ARGS support permits
reporting flags for the next original run without selection or deadline flags.
Full 184,399-file source verification precedes original revision-7 construction
and complete case/skip auditing. The historical revision-6 unprinted skips remain
unreconciled. Nose remains uninstalled and full release admission remains open.


Revision 7 verifies all 184,399 source members and passes all eight construction
phases. The original runner with upstream reporting flags records 387 entries:
366 pass, 15 actual skips, one error and five failures. All entries reconcile
with the upstream XML, preserving two duplicate identity groups by occurrence.
All 15 emitted skip identities, types and messages are retained: coverage (six),
Twisted (three), profile plugin (four), and unsupported string exceptions (two).
These do not reconcile the earlier revision-6 unprinted skips. All 2,142 source,
object, package, raw-log, XML and audit records verify on ARM and Intel.

Revision 8 addresses the remaining raw-result reporter description, internal
missing-dependency exception category, three direct xUnit callback IDs and the
original non-.py imp.load_source fixture. The conversion extension accepts only
two positional arguments and preserves module cache/reload identity, failure
cleanup and locking; unsupported file handles, mixed APIs and aliases remain
unchanged. Only exact builtin missing-module exceptions receive the legacy
ImportError category at the synthetic Failure boundary; original cause and
metadata and specific subclasses remain intact. This extends revision 7's
requested-name-only policy after the unchanged upstream internal-import doctest
exposed the remaining difference. No global imp shim is installed.

The same 17 authored boundary checks pass on revision 8; unchanged revision 7
passes 11. An earlier positive result of 16/17 exposed generated-import spacing;
that failure and the direct xUnit prototype's 1/4 result remain retained. Four
original fixture files retain 53 assertion AST nodes and 15 test definitions.
All 535 control records verify on ARM and Intel. Full source verification now
checks 184,400 members and seven port patches before the fresh original run.
Original revision-8 acceptance, sealed product/CLI, metadata, lifecycle, normal
delivery and canonical release admission remain open. Nose stays uninstalled.


Revision 8 now verifies all 184,400 source members, passes all eight original
construction phases and completes the original runner in 23.564 seconds:
387 entries, 372 passed, 15 actual skips, no errors or failures. XML and runner
counts reconcile; case identities and occurrences match revision 7 exactly.
Both duplicate identity groups and every emitted skip identity/type/message
remain retained. Complete source/object/stage/package/log/XML/audit custody
covers 2,145 records verified on ARM and Intel. Historical revision-6 unprinted
skip reasons and optional plugin/dependency configurations remain unqualified.

Independent sealed-package consumption verifies all 154 payloads against the
archive, including modes, owners, mtimes and symlink targets. No ELF or scripts
are present. Package-only imports, distribution origins, both entry points,
all six generated metadata files and exact 4,425-byte usage data pass. Actual
CLI consumers record the required five intentional pass/failure/error/skip/
doctest outcomes and a separate passing case. An initial authored assertion
incorrectly required an empty not-zip-safe marker; both original input and
package contain a single newline. The corrected client requires that exact
newline and reuses the unchanged sealed payload; the failure remains retained.
Normal SDK128, old/frozen SDKs, matching base, accounts, loader/cache, mounts,
original run and both consumer attempts pass their preservation guards.
All 218 consumer records verify on ARM and Intel. Private package lifecycle checks,
checksum validation through its registered database and normal delivery remain
open. Nose is uninstalled; canonical per-unit and full release gates remain open.


Revision 8 passes eight real private package transactions: comparison7 install,
upgrade8, same-version reinstall8, explicit comparison7 rollback, re-upgrade8,
delete8, fresh install8 and final delete8. The first two completed actions are
retained without replay; the continuation runs the remaining six. Both package
checksums and direct dependencies pass in all six observed installed states.
Four revision-8 phases pass actual uid65534 default-/usr/local origin, metadata,
data, console, direct callbacks and five intentional outcomes plus one passing
consumer. Comparison7 reproduces its known three direct-callback regressions
before and after rollback; all four callbacks pass on revision8. It is an
unqualified comparison package, not previous-release upgrade acceptance.

Three observer failures remain preserved: readonly query SQLite sidecars versus
the saved normal baseline; exact old versioned license records retained after
upgrade; and a normal SQLite sidecar missing from the private copied state.
The complete failed state, two SDK copies, logs, registry and diagnostics are
retained as 101,892 records in 43 parts verified on ARM and Intel. Only then does
the continuation resume its existing owned working copy, preserving original
failure results/logs/source and archive bytes, without another large copy.

The final private registry has 128 providers and no Nose runtime, distribution
or console. Three exact comparison7 license records and their directory remain;
all inherited provider payloads stay exact. Private DB/directory metadata do not
claim full initial restoration. Original normal/old/frozen SDKs, matching base,
accounts, loader/cache, mounts, original run and sealed evidence pass guards.
Final custody binds the immutable full prestate, every changed or added body,
removed-node preimages and complete final inventories. All 245 final-delta and
continuation records verify on ARM and Intel, bound to the 101,892-record
immutable prestate. All 50,529 final private SDK nodes are covered; 14 exact
delta nodes and 166 retained removal preimages make the final state recoverable.
Normal delivery and canonical per-unit/full release admission remain open.


Normal revision-8 delivery now passes one actual pkg add with scripts and direct
dependency checks enabled. The normal registry grows from 128 to 129 providers;
all 154 new payloads and 12 new directories match the sealed package, and every
inherited provider payload and version stays exact. Registered checksums and
dependencies pass. Actual uid65534 default-/usr/local imports, both entry points,
six metadata files, exact usage data, direct callbacks and both authored CLI
consumers pass. Matching base, accounts, loader/cache, mounts, old/frozen SDKs,
source, original run and private lifecycle state pass preservation guards.

All 504 normal-delivery records in two parts verify on ARM and Intel, including
raw before/after registry databases and complete SDK128/129 inventories. The
normal Nose development hold clears after that custody; the producer's earlier
pending-custody flag remains retained. Canonical Component/provenance/lifecycle,
TCB, SDK and full release gates remain open. The next original dependency target
is Parameterized, whose Nose/Nose2/pytest/unittest/unittest2 runner closure stays
unchanged. Its tool metadata is being refreshed against the retained SDK129.


**Nose recovery scope, 2026-11-27:** the native delivery observations above
remain bound to their original source, package and runtime identities. The
worker filesystem corruption and current SDK/source revalidation requirement
recorded above also apply to Nose. Accepted independent custody is preserved;
no recovered SDK, new dependency closure, optional profile or canonical release
acceptance follows from integrating this source correction.

### PBR metadata compatibility qualification

The [native observations](../verification/pbr-importlib-metadata-native-20261126.json)
retain the original packaged `pbr freeze` failure and nine authored metadata/CLI
regressions: original 3 pass, 3 fail and 3 error; repaired 9 pass on matching
FreeBSD CURRENT arm64 with Python 3.12.16_5. The patch preserves upstream test
bodies. All 184,402 native Git members verify; the fresh repaired package passes all
eight original construction phases. Its 207 sealed payloads, version/API/CLI
checks, the original freeze assertion, nine unchanged package regressions and
actual PEP517 metadata/wheel/sdist/fresh-child consumers pass. Construction
and all 617 sealed evidence records verify on ARM and Intel.
Eight private pkg actions pass, including upgrade/reinstall/comparison rollback,
re-upgrade, delete/fresh install/delete; four default-namespace repaired phases
pass all nine authored regressions and real PEP517 consumers. Complete private
evidence verifies on ARM and Intel. Final private state has 129 inherited
providers and no PBR runtime or registration, retaining three exact comparison
license records; full database/directory metadata rollback is not claimed. One
normal pkg add also passes: registry 129 to 130, 207 exact new payloads, 26 new
directories and all inherited provider payloads preserved. Normal unprivileged
default-namespace consumers pass; all 637 normal evidence records verify on
ARM and Intel. Normal PBR development delivery is qualified. The
original port has no `do-test` target; no upstream-suite pass or canonical
Component, provenance, SDK or release admission is claimed.

PBR recovery scope, November 27: these source and artifact observations retain
their original identities. Worker filesystem recovery is in progress; independent
accepted SDK, source and prior-work content readback is required before further
package qualification. Integration grants no current recovered-SDK or canonical
release admission.

### Linecache2 native qualification observations

The [native report](../verification/linecache2-native-consumers-20261126.json)
records unchanged Linecache2 1.0.0_2 original construction and 28 exact sealed
payloads with 15 independent cache/encoding/loader/metadata cases. Five private
pkg actions and three default-namespace consumer phases pass without changing
130 inherited providers. Complete original, sealed and private evidence verifies
on ARM and Intel. One normal pkg add also passes, producing registry131 with all
inherited providers intact. All 405 normal evidence records verify on ARM and
Intel; normal development delivery is qualified.

The original port has no do-test target; the unchanged upstream tests need
unittest2, which remains in the bootstrap closure. No upstream-suite or prior
release upgrade/rollback acceptance is claimed. Canonical Component execution,
complete ownership/provenance/TCB, SDK and full release admission remain open.

Linecache2 recovery scope, November 27: historical qualification retains its
original source and custody identities. Worker storage recovery is active;
independent SDK/source/prior-work content readback remains required before
further package qualification. Current recovered-SDK and canonical release
admission remain unearned.

### [ ] PORT-PY312-GRAMMAR-001 — Deliver readable Python 3.12 grammar caches

- **Priority:** P1
- **Owner:** lang/python312 native qualification
- **Direction:** Preserve original Python implementation and selected defaults; deliver both generated standard-library grammar pickles with shared-data permissions for unprivileged clients.
- **Conclusion:** Original registered artifact ships both pickles root-owned mode 0600 and fails actual unprivileged lib2to3 import. Native isolated source-command control passed eight conversion cases and 16 checks under both unprivileged umasks; only the two modes changed. Fresh original construction stopped at the unchanged vulnerability gate before extraction. Qualification now composes the retained PR84 mail-validation repair with revision 3; fresh package, original suite, lifecycle and normal custody remain pending. See [the bounded report](../verification/python312-grammar-native-control-20261126.json). No live chmod or canonical admission is claimed.
- **Depends on:** PORT-UNIT-001; mail-validation repair PR84 (package revision 2).
- **Implementation:**
  - [x] Normalize the two manifest-listed generated grammar files during original package staging and bump the package revision. Preserve all options, dependencies, source patches and upstream tests.
- **Evidence:**
  - [ ] Retain original failures and artifact identity; verify native unprivileged import/conversion, original targets/tests, sealed payloads and lifecycle/normal custody separately.

### [ ] PORT-PY312-PREFIX-001 — Preserve configured Python pkg-config installation prefix

- **Priority:** P1
- **Owner:** lang/python312 native qualification
- **Direction:** Keep original full freeze/install tests and make pkg-config installation follow the configured lowercase Python prefix after shared pathfix.
- **Conclusion:** The original full test_tools freeze installation fails with permission denied at /usr/local/libdata/pkgconfig: generic pathfix rewrites LIBPC to uppercase PREFIX, while Python and the private freeze build configure lowercase prefix. Localize the port repair; preserve all original assertions, cases and deadlines.
- **Depends on:** PORT-UNIT-001; PORT-PY312-GRAMMAR-001
- **Implementation:**
  - [x] Normalize only the LIBPC assignment during original post-patch to use lowercase prefix; retain all original source patches/options/dependencies/tests and bump the package revision.
- **Evidence:**
  - [ ] Retain full original suite outcomes, failed objects and independent sealed-package findings; verify source-emitted native prefix behavior and then fresh construction/full tests/runtime/lifecycle/custody/normal delivery.

The complete original Python suite on package revision 3 now terminates with
logging and freeze-tool failures (the full report retains all initial and
built-in rerun outcomes). Sealed grammar conversion passes. The current libc
reproduces the known POSIX-TZ weekday defect addressed by source PR130; no test
assertion is changed. The revision-4 LIBPC repair passes an actual source-command
control at the default and two private configured prefixes. Fresh revision-4
construction and complete tests on a matching runtime remain open.

The allocated ARM worker has now cleanly booted the retained matching f4eb
kernel/world. All 6,159 selected core sysroot files/links and the original SDKs
verify; the causal POSIX-TZ timestamp now reports Sunday correctly. An independent
50,521-node SDK19 copy preserves the original 128-package state and Python hold.
Candidate4 source verifies all 184,395 Git members. The first configure attempt
failed because the build user could not traverse its database path; recursive
dependency work displaced the shared temporary Python work tree. All 1,669
remaining nodes and controls are verified on ARM and Intel; canonical Git and
original source archives remain intact. Corrected database-access/dependency
preflight and per-origin work isolation are now running. Upstream JUnit reporting
is added solely for outcome retention when the complete original suite runs.
Package4/full-suite/runtime/lifecycle/normal and canonical release gates remain
pending; all package3 failures and the clone helper mode omission are retained
in the [Python terminal report](../verification/python312-grammar-native-control-20261126.json).

Candidate4 original construction completed all eight phases, yielding the sealed
3.12.16_4 package. Its grammar and three weekly-logging probes pass. The original
suite reached 491/492 program outcomes but is unqualified: the passive background
launcher leaked ignored SIGINT into test children. The confirmed invalid run was
intentionally stopped; all outcomes, the separate OOM observation and the real
test_tools man-directory failure remain retained. All 25,177 selected package4
source/object/stage/product/runtime/control nodes verify in 13 capsules on ARM
and Intel. The native embedding failure was a symbol-origin observer error:
direct function pointers name the executable trampoline; the dynamic definition
names the sealed library. Original artifacts and failed probes remain intact.

Candidate5 keeps the GNU man directory relative and preserves literal dollars
through configure and sysconfig metadata. Five actual native configure/parser
cases and two unprivileged private-prefix man installs pass; all 10,156 control
nodes verify in two capsules on both hosts. The fresh source5 build below uses
restored child signal defaults and retains all original assertions, resources,
jobs, builtin reruns and deadlines. Real package lifecycle, normal delivery and
canonical release gates remain open; see the [Python terminal report](../verification/python312-grammar-native-control-20261126.json).

All 184,396 candidate5 Git bodies verify natively. The original nine phases,
including the complete unchanged buildbottest suite, finished successfully.
All 492 programs have outcomes: 461 passed, 30 skipped and one was resource-denied;
the original runner reports 42,374 tests and 1,656 skips in 9 min 56 sec.
The XML retains 42,374 case occurrences: 40,963 passed, 1,404 explicit skips with
reasons and seven expected failures. The additional 252 aggregate skips remain
unreconciled; no missing case identities or reasons are invented. All 56 duplicate
case identities remain separate occurrences. The first audit's seven expected-
failure classification errors are corrected while preserving its original output.

Independent sealed verification passes all 8,031 payloads and 77 native ELF files,
eight grammar cases / 16 checks, three weekly-logging cases, 36 embedding checks
and 164 stable-ABI / all-75-native-extension checks. Packaged sysconfig retains
the literal man-directory expression and four private installation schemes.
All 25,179 selected source/object/stage/package/test/XML/API/control records
verify on ARM and Intel in 13 bounded archives, streamed directly without an
extra Linux-root archive. All protected SDK/base/accounts/cache/mount guards pass.

Eight real isolated package transactions now pass, with original hooks and six
adds retaining direct dependency checks. Two forced fixture deletions explicitly
override reverse-dependency protection; no full solver closure is claimed.
All five installed-candidate states pass the unprivileged default APIs. Rollback
matches every original-package payload field, including archive timestamps;
8,029 initial SDK fractional timestamps are absent from that archive, so exact
initial namespace metadata restoration remains unqualified. Both failed observer
attempts and all three fixtures verify in 69 archives / 151,956 records on ARM
and Intel. No successful upgrade, reinstall or rollback command was replayed.

The working SDK19 is now upgraded once to Python 3.12.16_5. All 8,031 default
payloads, 127 inherited providers and old license metadata are preserved. New
versioned license records are added. Grammar16, weekly3, embedding36 and all75
native-extension / stable-ABI164 checks pass as uid65534 without loader overrides.
The original hook adds seven lower-priority legacy bootstrap fallback entries;
14 fresh native loader controls and seven post-upgrade default controls prove
the same existing GLib/GI libraries and bytes are selected. The full loader
profile and old/new cache bytes are retained. All 8,121 installed-payload/control
records verify on both hosts in seven archives. The Python conversion feature
hold is cleared; the installed count128 still grants no full SDK admission.

All nine original stdtime cases also pass on the matching f4eb runtime, using
unchanged original programs/selection/default deadlines. Source, SDKs, host
accounts, timezone file, loader/cache and mounts remain preserved; failed setup
and reused extraction are retained with the complete tests archive on both hosts.

Nose remains uninstalled. Next run its revision3 original construction, complete
selftest, runtime/CLI and lifecycle against the now working normal Python.
Canonical ownership/provenance, full per-unit TCB/BOM/SDK and all wider 1.6 release
requirements remain open. Current locks pass; stale human authority review and
lifecycle receipt gates remain unsatisfied. The original 252 XML/aggregate skip
difference remains explicitly unreconciled. Audit child signal state before
reusing older background-launched qualifications; retain their original outcomes.

Python recovery scope, November 27: mail-validation PR84 precedes grammar PR122;
the complete resulting Python port matches qualified native source ee5dbbc99b46.
Historical package and registry observations retain their original identities.
Current worker filesystem recovery is active, with independent accepted SDK,
source and prior-work readback required before more package qualification.
The 252 aggregate skip attribution gap and canonical/release gates remain open.

### [ ] PORT-LLVM-001 — Qualify the LLVM 19 CMake upstream test target

- **Priority:** P1
- **Owner:** devel/llvm19 and native FreeBSD qualification
- **Direction:** Run the original port test target against its complete configured CMake build while preserving all selected components and unprivileged execution.
- **Conclusion:** The unchanged target exits before testing because it references the obsolete top-level test directory; the candidate selects check-all in the configured build tree. The first corrected run builds test support but fails before case discovery because source LIT imports were rewritten to the installed namespace. Namespace rewriting now applies only to staged copies, with exact native stage equivalence and both CLI startup checks passing; full tests remain open. The additional MLIR unit CMake fix removes mixed static/shared native-codegen linking; its seven original cases run with five passes and two explicit tool-availability skips. All 46 Python dependencies and the six non-Python dependencies with restricted generated SBOM files have been rebuilt after correcting the qualification controller umask; normal installation in an independent SDK copy now passes all139 checksum/dependency checks and local nobody installed consumers while preserving the original SDK. The next full unfiltered run discovers 87540 tests but ends before a complete summary: kernel memory-reclaim kills include the LIT driver, original make exits1 and Ninja reports137; final integrity guards pass. Native diagnosis observes a FreeBSD TLS anchor mismatch causing the ASan startup underflow; its changed dynamic runtime now allows both unchanged original unit programs to discover119 cases each and pass95 default cases each, with24 upstream-disabled cases per program retained. Broader sanitizer and full-suite qualification remain open. The candidate also adds missing psutil test support and binds LIT workers to the selected make job budget. A separate observed SDK140 now passes normal psutil installation, all140 package checksum/dependency checks and nobody installed APIs while preserving all139 preceding package payloads; its complete boundary is independently verified on both physical filesystems. The next unfiltered original test target reaches87562 LIT entries with four workers, then again loses the threaded-fork case and LIT driver to kernel memory reclaim before a final summary;43 FAIL and3 XPASS partial lines remain. All final SDK140/rawDB/source/ports/base/data/mount guards pass. The complete failed frontier is now independently verified on both physical filesystems. Original changed-input builds pass; exit-statistics, stdlib and default interpreter scripts pass. The TSan thread-exit bookkeeping repair allows its unchanged original threaded-fork case to exit0 in a standalone replay. The revised shared-ASan driver removes the ineffective early-readlink bypass; its fresh original patch and changed-input build pass. All eleven targeted executions now pass, including both original shared-ASan scripts, the original TSan compile/run script and new/complete original driver regressions. The complete R12-R18 boundary is independently verified on both filesystems before that build. The new full unfiltered R22 target again ends incomplete: make1/Ninja137, kernel memory-reclaim kills of huge_malloc and LIT,38FAIL3XPASS partial lines, no final summary or requested reports. All final source/SDK140/rawDB/ports/base/registry/mount/data guards pass; the complete551031-node failed frontier is independently verified on both physical filesystems before further diagnosis. Original package tests, disposable-VM/reboot acceptance and full LLVM qualification remain open.
- **Allocation termination diagnosis:** Original ASan/MSan allocation binaries return0; the UBSan binary is externally stopped at sampledRSS358872KiB with libc memset called from free(p), never counted as a pass. Read-only mallctl shows default debug/junk filling. One per-process junk:false diagnostic completes all64 original iterations with the same body/options. This is causal evidence, not original-option acceptance. Source review confirms the intended debug-malloc defaults; an explicit per-process huge-allocation fixture precondition now passes fresh original patch and original do-test with a temporary four-case filter (3PASS/1originalUNSUPPORTED). All64 sizes/calls and sanitizer flags remain; global settings, persistent selection and full-test completion cookies are unchanged. This earns no complete-suite or release acceptance.
- **TSan teardown follow-up:** A fresh scope-balanced FreeBSD thread-exit runtime passes the original ignored-library and threaded-fork scripts plus the original negative user-ignore assertions. Full default configure/named runtime build and final integrity guards pass. The four-script consumer controller remains failed: compare_exchange still reports five rather than four warnings, and deadlock stress still reports an extra native libthr race. Failed fast-path-only candidate and controller routing/header-order mistakes remain retained. The complete801282-node cold/diagnostic frontier is independently verified on both physical filesystems. This candidate is cold-built; warm integration, complete tests/package and lifecycle/release acceptance remain open.
- **Integrated follow-up:** Native libthr private-allocation interception repairs now pass the original compare-exchange four-warning check, ignored-library and fork scripts. A precise optional-underscore portability correction passes all nine original deadlock RUN commands and all lock modes. New positive/API and genuine application-memset race checks, plus the original user-ignore diagnostic, pass. The complete794218-node cold/diagnostic frontier is independently verified on both physical filesystems. API/TSan changes are integrated and original default all do-build passes with all final integrity guards. A paired unchanged original permissions testcase confirms that test TMPDIR must inherit the actor group; do-test now sets nobody:nobody. The complete551059-node integrated default-build frontier is independently verified both hosts. Original selected do-test now produces1435PASS/2FAIL/1originalUNSUPPORTED with complete JSON/xUnit reports and all final guards; original permissions, no-execute-directory removal and both mirror-permissions cases pass with actual nobody group. Remaining selected failures are symbolizer module markup and the TSan destructor unit case. The complete551067-node failed selected-test frontier is independently verified on both physical filesystems. Complete unfiltered tests, fresh staging/package/installed acceptance and full release gates remain open.
- **Unit CMake follow-up:** The remaining symbolizer case lacked a GNU build ID; FreeBSD SupportTests now links with an explicit build ID while preserving module/map/backtrace assertions. TSan unit bytes had remained unchanged across runtime rebuilds: the common test generator discarded declared dependencies and the aggregate tsan target supplied ordering alone. Preserve declared link dependencies and add both concrete per-architecture TSan archives. Fresh original checksum/full patch passes without fuzz; original default all and named SupportTests/TsanUnitTests builds pass with unchanged defaults/four jobs and all final guards. Actual Ninja inputs bind both archives, the new unit contains the setter interceptor, and SupportTests has the GNU note. Original selected do-test now exits0 with1437PASS/1originalUNSUPPORTED: exactly the same1438case names as failed R63, with only the two failures changing to PASS. Both structured reports and all final guards pass. The complete711782-node cold/integrated frontier is independently verified on both physical filesystems. The subsequent unfiltered original R74 target completes with make1 and both structured reports:87566 initial LIT entries,117174 expanded report entries,111246PASS/5410UNSUPPORTED/269XFAIL/3XPASS/239FAIL/4UNRESOLVED/3TIMEOUT. The249 unexpected report entries remain open. All final integrity guards pass and test cookies are unchanged. Its complete589383-node failed frontier and actual report bodies are independently verified on both physical filesystems. Fresh package/installed/release acceptance remains open.
- **Fixture follow-up:** Fresh original checksum/full patch passes without fuzz for configured-shell propagation, FreeBSD DAP server selection, anonymous mmap fd, exact OMPT loader diagnostics and observed XPASS expectations. Original R100 do-test completes a disclosed1747-entry selection with1040PASS/179FAIL/4UNRESOLVED/28XFAIL/496UNSUPPORTED, make1 and complete reports. The same1747names were in R74:13FAIL/3TIMEOUT/3XPASS becomePASS, while one thread-exit case changes PASS toFAIL and remains open. All final integrity guards pass and test cookies are unchanged. The four supported CFI shadow cases now complete mmap but still fail a later dlopen RUN; four other variants retainUNSUPPORTED. The complete749919-node cold/integrated/diagnostic frontier is independently verified on both hosts. Complete unfiltered tests, fresh package/installed consumers, canonical/lifecycle and release acceptance remain open.
- **Additional API follow-up:** Separate diagnosis confirms invalid zero-initialized POSIX spawn handles and a signed ASLR-policy assertion that fails on the documented active flag. Explicit initialization/destruction and stronger child-status checks pass with the base compiler and four existing sanitizer variants; ASLR correction passes except for a real MSan interceptor output-direction defect. A fresh original full configure/selected MSan runtime build and independent origin-tracking/query/error/input consumer checks now qualify that runtime candidate locally. Two invalid diagnostic-controller criteria remain recorded as failures; independent archive/link/consumer review passes without rebuilding or rewriting results. The complete400902-node cold frontier is independently verified on both physical filesystems. These added API patches do not alter failed R22; all-runtime/full-suite/package/lifecycle acceptance remains open.
- **ELF/Capsicum/event follow-up:** Optional ELF auxiliary-provider lookup, failed-dlopen handling and exact native TSan symbol checks pass original default/named builds. R164 still fails its disclosed1761-entry selection:1223PASS/15FAIL/4UNRESOLVED/27XFAIL/492UNSUPPORTED;161 shared failures becomePASS and one event case becomesFAIL. R228 original selected do-test passes17 cases, including all four original Capsicum variants and a new MSan regression; three new non-MSan variants remain explicitlyUNSUPPORTED. Original event logging identifies stdout notifications incorrectly counted as stops. A deterministic regression rejects the original helper; its correction preserves all original assertions/timeouts and passes all four original methods plus that new case. Fresh original checksum/full patch and complete160706-node fresh-source comparison pass. Explicit Lua53 discovery exposes SIGSEGV in the original file-handle script. A native debugger reproduction locates generic SWIG SBFile conversion before the exact native-file check. A targeted typecheck-priority repair generates the correct order for all three setters and passes original wrapper compile/library link commands in private outputs. All four unchanged original Lua scripts then pass all16 observed methods with final integrity guards. The original R267 failure remains failed; normal ports Lua acceptance remains pending. Additional controls prove all three setters accept closed Lua files; the revised candidate checks Lua closef before using FILE*. Its generation/original private compile/link pass. The revised library passes all16 original methods plus the new regression, and both language bindings resolve the same candidate. All final guards pass. Current revision7 checksum/full patch passes without fuzz; all160708 fresh nodes match R268 except the two Lua changes and exact original backups. R323 now passes normal revision7 configure/build with fresh owned cookies and the selected Lua53 in actual cache/LIT; original cookies remain unchanged. R327 normal selected target retains1769 names (all1761 originals plus8 Capsicum):1230PASS/14FAIL/3UNRESOLVED/27XFAIL/495UNSUPPORTED. Independent JSON/XML review confirms Lua and events are the only shared status changes, both toPASS;17 unexpected outcomes remain. The complete1620278-node normally configured frontier is independently verified on both hosts. Private libc++ compatibility repairs then pass actual CLI/binding identity, all11 current values with typed payloads,60 string-layout combinations and5 unique-pointer layouts; original sources/build/SDK remain unchanged. These12 port patches now pass R350 original checksum/full patch with zero fuzz and strict160720-node fresh-source comparison against R313, permitting only declared changes and exact backups. All87 current origin Git identities match. R358 additionally reproduces the QEMU socket error only after actual LIT temporary-directory nesting:115 bytes exceeds native104; the shorter-base pair passes. The recipe allocates a fresh short private TMPDIR and preserves group/cleanup/failure semantics. R361 actual recipe controls pass root/nobody success/failure and nested real Unix-socket binding; original9 QEMU methods remain pending. R360 fresh original checksum/full patch and strict160720-node comparison pass with all87 origin identities matching and only the declared test TMPDIR setting changed. R347 complete1620504-node failed normal frontier and recovery helpers now verify independently on both hosts. R355 normal configure/full default build now passes0/0 with49 actions, full defaults/four jobs and all final guards; R364 actual normal CLI/binding checks all11 values without private DLL/loader substitution. R365 normal target retains1769 names:1240PASS/5FAIL/2UNRESOLVED/27XFAIL/495UNSUPPORTED. All60+5 simulator and9 QEMU methods pass, with10 improvements/no shared regressions and7 unexpected outcomes retained; thread-exit improvement has no established cause. Original cleanup-review variable-assumption failure remains recorded; independent actualJSON/XML/body/hash/name/status and standardTMPDIR-based cleanup review passes without rerunning or rewriting original tests. Private FreeBSD map-cache refresh repairs original heap queries; a stricter four-stop regression exposes dropped mapped identity for PROT_NONE. Combined cache/empty-permissions encoding passes all four states with the same executable/client and actual server identities; original and cache-only failures remain. An additive original API regression retains all old method ASTs/C++ body. R382 current93-file checksum/full patch and strict160726-node comparison pass with only18 changes/backups. R378 complete2408651-node current failed frontier,14 hardlink groups/full decode and recovery helpers now verify independently on both hosts. R385 verifies the complete warm closure before exact6-change/backups integration:160705 source nodes, normalconfigure/defaultall0/0 with38 actions through the full header-dependent graph, defaults/four jobs/cookies and all final guards preserved. R386 actual normal server/client passes the identical four-stop mapping executable and all4 original find-memory helper queries, with kernel server identity and unchanged products/headers/fixtures/metadata. R387 original selected target now completes make1 with1769 names:1240PASS/3FAIL/2TIMEOUT/2UNRESOLVED/27XFAIL/495UNSUPPORTED. The new authored mapping method and all60+5 simulator/9Qemu/Lua/event/Capsicum contracts pass; independent rawJSON/XML/name/status/method/standardTMPDIRcleanup review passes. Two original memory-search FAILs becomeTIMEOUT, retaining7 unexpected outcomes; no success is claimed for them. Their progression defect matches still-open/unmerged LLVM189950/head29cd509. R411 private one-object/archive/DLL/CLI commands all pass with other members and all1383 inputs preserved. R416 actual native original/candidate pair isolates the alignment8 stall; the candidate passes all4 original contracts with the identical executable and normalserver. R417 privately passes all17 unchanged original driver methods, actual mappedDLL/server identities and original-source/product/module guards, confirmed by independent body/hash/method review. R419 current94-file checksum/fullpatch0/0 and strict160727-node comparison pass with only19 bodies and exactbackups; R399 complete2802519-node current failed frontier and recovery instructions/helpers now independently pass on both hosts. R421 matches full closed warm nodes/hardlinks then integrates exactly1 body+origbackup to160706source nodes; originalconfigure/defaultall0/0 with actualProcess.cpp compile, DLLchanged and all default/fourjob/source/SDK/ports/base/registry/data/mount/cookie guards pass. R427 actualnormalCLI/binding/kernelserver passes4 original search contracts+11formatter values without private loader substitution. R428 now completes originalmake1 with all1769 names:1241PASS/4FAIL/2UNRESOLVED/27XFAIL/495UNSUPPORTED. Both prior memory-searchTIMEOUT files pass all17 original methods; an originalthread-exitPASS becomesFAIL, retaining6 unsuccessful outcomes. IndependentR429 actualJSON/XML/hash/name/status/method/standardTMPDIRcleanup review and all final guards/sealed copies pass. Both new owned-main imports are merged into this review branch; all94 origin Git bodies/types/modes remain identical to the tested native view, without implying fresh shared-framework/CURRENT/package/installed qualification. Direct documented ptrace controls separately produce valid trace-me cores but EBUSY after initial attach to running/sleeping children, with exact PID acceptance and all guards; no kernel/server fix claimed. Package/installed acceptance remains open. The complete1065921-node preceding source/build/SDK140 and failed-control frontier is independently verified on both physical filesystems. Candidate revision7 records these production changes, but historical native recipe observations used private revision6 and the new library is an isolated diagnostic product. Fresh revision7 stage/package/installed consumers, complete original tests, remaining failures and full release gates remain open. See verification/llvm19-native-runtime-followup-20261123.json.
- **Depends on:** PORT-UNIT-001
- **Implementation:**
  - [ ] Qualify the revised shared-ASan driver and TSan cleanup along with sysctl, explicit stdlib and interpreter PIC repairs. All eleven selected original scripts/default unit programs and new/original driver regressions now pass. The revised compiler/runtime build and all final guards pass. Full original default tests remain pending. Retain and review per-case JSON/xUnit reports in the new full run.
  - [ ] Retain the original failed target and complete built source/SDK139 frontier; repair the test target and writable test HOME/TMP/cache; review full upstream results, sealed package consumers and lifecycle/provenance gates.
- **Evidence:**
  - [ ] Original native make test exits 1 before the suite; SDK139, all 160681 extracted LLVM nodes, original ports and stopped-data/base guards pass. The baseline and additive failure frontier are independently retained on two physical filesystems. Candidate complete CMake tests are not yet qualified.
### Pi4 EFI KMS allocator reopen

The physical current-kernel Pi4 recognizes the EFI KMS device and fixed mode,
but the installed Aquamarine 0.15.1_2 / Hyprland 0.56.2_2 diagnostic session exits
during backend initialization. libdrm supplies a render-node name that this
KMS-only device does not expose; the allocator reopen path treats the failed
open as fatal. Direct native GBM and EGL initialization on the primary node
succeeds. A corrected short-IPC/logging baseline still fails; the initial
namespace error and both native failures remain retained.

The Aquamarine 0.16.0_3 source repair falls back to the same descriptor's primary
node only when opening the reported render node returns ENOENT or ENODEV.
Primary authentication is retained, and permission/device faults remain fatal.
Original patches, tests and dependency/option constraints are unchanged.
The first repair (0.16.0_2 and an ABI 14 compatibility build, 0.15.1_3)
passes all nine original native port phases, all four current upstream tests,
and independent packaged real-render-node and unprivileged EACCES controls.
The original missing-device failure and candidate primary reopen both pass
on the physical Pi4. Its compositor advances through allocator creation but
still fails EGL DRM device identity lookup; that failure is retained.

A native and physical non-modeset probe confirms the existing GBM renderer
initializes GLES 3.2 llvmpipe with 76 formats on this same device. The next
source revision retains the normal renderer attempt and falls back to the
same owned GBM allocator only when no render descriptor exists. Construction
of this changed revision, candidate physical compositor rendering, and
canonical source/SDK/lifecycle admission remain pending. The [observation record](../../verification/aquamarine-missing-render-node-20261130.json)
keeps these source and runtime boundaries separate.

The paired Aquamarine GBM repair now passes all nine original native construction
commands and all four upstream tests for each of 0.16.0_3 and the ABI-compatible
0.15.1_4 diagnostic. Independent packaged render/primary/EACCES controls pass;
all 1,043 retained native evidence records are reopened and verified on another
host. With the separate Hyprland primary-reopen repair, the physical Pi4 renders
a fullscreen native Wayland terminal, independently verified from its actual
1920×1080 framebuffer. This temporary software-rendered configuration is scoped
in the [observation record](../../verification/aquamarine-missing-render-node-20261130.json);
it does not qualify the default desktop, input, image boot, GPU acceleration or
all 17 original release goals. Earlier failures remain retained.

### Pi4 compositor primary-device reopen

With the paired Aquamarine allocator and GBM renderer repairs, the physical
Pi4 initializes its DRM backend and reaches Hyprland's own renderer. The
installed Hyprland 0.56.2_2 independently opens libdrm's nonexistent render-node
name and asserts `Couldn't open a gbm fd`. Explicit diagnostic logging reveals
this failure; the earlier failed sessions remain preserved.

The current 0.57.2_5 source candidate retries only ENOENT/ENODEV through
Aquamarine's authenticated same-device primary reopen operation. Permission
failures and the existing primary-only and evdi paths remain intact. The exact
0.56.2_3 compatibility package passes all nine original construction commands
and independent package/runtime checks. Paired with Aquamarine 0.15.1_4 it
renders a fullscreen native Wayland terminal on the physical Pi4: the real
1920×1080 framebuffer contains 2,047,365 matching blue pixels. The compositor
exits zero; the terminal receives status 230 after deliberate server shutdown.
This temporary software-rendered configuration does not qualify the default
desktop, input, image boot or GPU acceleration.

The original production test command discovered zero tests. Enabling upstream
WITH_TESTS exposes original plugin build errors: BSD make misreads its GNU
Makefile and a private macro changes libc++ ranges class access. Retain every
original test, use declared GNU make for the plugin and include ranges before
the macro. A fresh 0.56.2_4 case with both original BUILD_TESTING and upstream
WITH_TESTS flags passes all 270 discovered unit tests with zero failures, under
the unchanged deadlines. Its missing-test-prerequisite predecessor remains
failed. Both prior failures and the original zero-discovery result are retained.
The interactive test driver builds but has not been executed. Current 0.57.2_5
native construction and its full 857-test result are recorded below; canonical
admission and full release acceptance remain pending in the [observation record](../../verification/hyprland-absent-render-node-20261130.json).

The first current-version native build correctly refuses the SDK's older
hyprutils 0.14.2. Native hyprutils 0.14.4 construction and normal package
upgrade/file checks pass with the same SONAME13 and unchanged other providers;
its Release test command discovers no tests; the separate original Debug
profile passes 143 unchanged tests. A fresh compositor build then exposes a missing direct
`<algorithm>` include in Socket2's `std::replace` caller. Add that header while
retaining the original compiler flags, tests and ARM no-PCH workaround. Both
failed cases remain retained; the corrected current-version result follows.

With the include repair, current compositor construction passes and the full
suite discovers 857 tests: 834 pass and 23 capture-fixture cases abort. Nine
fixture writes use INTEGER pointers for seven options now registered as Bool;
that unchecked API makes those writes unsafe. Use BOOL pointers with identical
initial values, preserve both permission-enabled cases and every original
assertion. A fresh native case passes all 857 discovered tests with zero failures,
then completes all nine original package phases within 554.607 seconds. Independent
acceptance reopens the package, matches all 648 payloads to the original stage,
resolves its libraries and runs its ELF version query unprivileged. All 337
sealed evidence records, including original failures, are verified on another
host. A later unrelated inspection exceeded the first worker allocation; its
failed record is retained. The fresh evidence-recovery VM exits cleanly within
its own 1800-second bound with all source hashes unchanged. The matching utilities library
separately passes all 143 upstream tests in its original Debug mode; the Release
package remains unchanged.

### Earlier native checkpoint retained as history

The [original review 0758c563 checkpoint](../verification/native-checkpoint-0758c563-active-work.txt)
retains its earlier Python conversion and Nose installation holds verbatim.
Later source-identified entries above supersede those earlier holds. The
[initial Nose source3 conversion-only control](../verification/nose-conversion-source3-initial-control-20261126.json)
remains separate from the cumulative source8 report. These historical reports
do not establish present worker health, complete SDK or release admission.

### Native libuv kqueue poll repair

The original FreeBSD ARM64 `poll_nested_kqueue` test fails because both
nonblocking operations reject the kqueue descriptor with `ENOTTY`. The candidate
checks that descriptor using a zero-event, zero-timeout `kevent` call before
accepting this specific failure. Native controls preserve a pending event and
reject five other descriptor cases. Seven original poll cases pass; the two
Windows-only cases keep their original skips. Test code and filters stay unchanged.

The [native observation](../verification/libuv-freebsd-kqueue-20261124.json)
binds the original and candidate source bodies. The probe relinks original test
objects; it is separate from a fresh complete port build. The full unfiltered
runner invokes all 451 cases: 436 pass, 12 keep original skips, and three
pre-existing connect/UDP failures remain. Network-policy and IPv6 fixture
qualification is still needed.
AMD64, independent packages, normal installation and canonical lifecycle/SDK
acceptance remain open. No kernel or network policy is changed by this repair.

The preceding libuv paragraph records the initial relinked prototype. Later
original construction and sealed/normal static/shared controls are retained
under the libuv group in the [historical bootstrap report](../verification/native-python-bootstrap-20261124.json):
435 of 451 cases pass, 13 retain original skips, and the same three connect/UDP
cases fail. This is a failed full-suite result. The reviewed production patch
reproduces the exact native-tested poll source hash from the checksum-bound
1.52.1 distfile. Main already used revision 2 before this repair, so the
new library is revision 3; that package identity has not been built or accepted.
Matched-CURRENT native construction, AMD64, those network failures and canonical
lifecycle/SDK/release acceptance remain open.

### [ ] PORT-MONO-001 — Qualify ARM64 Mono bootstrap compiler serialization

- **Priority:** P1
- **Owner:** lang/mono5.20 native ARM64 port
- **Direction:** Complete the existing ARM64 Roslyn serialization at direct bootstrap compiler calls without reducing default build concurrency or dependencies.
- **Conclusion:** The original full selected ARM64 closure crashes in Mono and skips four dependents. Two direct bootstrap calls omit the existing serialization flags; the candidate is not yet natively qualified. Product issue #333 tracks this work.
- **Depends on:** Daemonarchy issue #333 and COMP-001
- **Implementation:**
  - [ ] Extend the existing aarch64-only patch to both direct BOOTSTRAP_MCS calls and bump PORTREVISION; preserve all original options, distfiles and four make jobs.
- **Evidence:**
  - [ ] Preserve the original native SIGSEGV log and exact source/patch identities; qualify a full default-options native build/package, original tests and all skipped dependents before complete selected-closure and release acceptance.

The native source99 diagnostic builds of both the original revision and the
bootstrap serialization candidate completed, so the original source97 build
crash is not yet reproduced under that newer kernel. The candidate's original
`make test` (`check -k`, four make jobs, default X11 and all test dependencies)
failed: Roslyn compilation crashed, some upstream test inputs were missing,
and the sampling profiler aborted after `clock_nanosleep` returned EOPNOTSUPP.
The complete failed work directory, cores, logs and reports are retained on
healthy storage. These failures remain release qualification gaps.

A separate native clock probe reproduced the profiler's incorrect selection of
the unsupported process CPU sleep clock. A follow-up port patch selects it only
after a successful probe and retains the existing monotonic clock fallback.
The fallback passed the standalone native probe. Rebuilding the actual runtime
with that one source change then passed all nine unchanged original profiler
checks, including the previously aborting sampling case. The original port
source, all 174 cached package bytes and the host guards remained unchanged in
that declared runtime experiment; both its closed evidence and the earlier full
failure archive are verified on two healthy hosts. The remaining original tests,
a complete revised-port build and the affected closure still require
qualification. No complete Mono test or causal bootstrap crash-repair pass is
claimed.

The same diagnostic worker also reproduced the original test compiler's
SIGSEGV/abort once in three invocations of the unchanged `builtin-types.cs`
input. Adding only `/parallel-` compiled all three paired invocations; all five
produced executables each passed their 80 original runtime cases. The ARM64-only
workaround now also covers the direct compiler definitions in `mono/mini` and
`mono/tests`, retaining four make jobs and the complete test selection.

The release tarball omits three required test sources and seven xUnit binaries.
Restore those inputs from the exact original Mono 5.20.1.34 tag commit
`feca91f7eb1b440a6520cf754370b98271339d1a` and its xUnit submodule commit
`bb583470c7fc9f5b8369a4c273176c8202f00b1a`, with checksum-bound distfiles.
These upstream prebuilt test tools do not establish source-built SDK provenance.
The complete revised original test target and a clean revision 7 port build
remain qualification requirements.

The retained-workdir follow-up completed with 249 passing cases in five XML
reports, but its full target still failed on further omitted test inputs. Its
generated compiler rules also remained old under disabled maintainer mode, so
it does not qualify the new compiler flags. An expanded audit found 3,472
missing original-tag test files (about 16 MB), including the NUnit launcher,
shared test helpers and runtime fixtures. A revision 8 follow-up restores the
original test trees without overwriting existing files or downstream patches.
The existing monodoc test files match the original api-doc-tools submodule;
restoring the test directories makes their original relative paths resolve.
A clean original autoreconf/configure/build/package and the complete revised
test target remain required; the failed workdir and raw reports are retained
and verified on two healthy hosts.

The clean revision 8 native build completed and activated the intended compiler
flags. Its full original test target still failed: the gc-descriptor compiler
has a separate definition without the ARM workaround; FreeBSD's empty AOT
suffix aliases AOT recipes to ordinary DLL targets; and six original-tag test
inputs remain absent outside the previously restored trees. The retained run
includes 27,914 passing mini test executions across 23 optimization combinations
and 293 passing XML cases, but these do not qualify the complete target. All
original reports, the compiler core and the complete workdir are preserved on
two healthy hosts. The produced revision 8 package is also preserved separately;
the first observer checked only an absent convenience repository path.

Revision 9 extends the existing ARM compiler workaround to every remaining
Mono test compiler definition, assigns the ELF AOT suffix on FreeBSD and
restores the remaining original-tag resource/remote-executor/xbuild fixtures
without overwriting source. Default options, four make jobs and all original
test groups remain selected. Complete native patch/extraction checks, a clean
revised build and the full upstream test target remain required.


The fresh revision 9 build on the complete current ports source tree first
rebuilt all 21 stale test-support dependencies successfully, but failed before
packaging or upstream tests during compiler AOT generation. Giving FreeBSD its
proper `.so` AOT suffix exposes an original GNU Make whitespace bug: two compiler
profile options expand into separate arguments, and Mono treats the second
`,profile=...` argument as an assembly path. Actual native GNU Make 4.4.1 and the
two unchanged source profile files reproduce that argument split. Defining the
separator as one literal space preserves both profiles in one AOT option.
Revision 10 applies that narrow original Makefile correction and keeps all AOT
work, default options, four jobs and original tests selected. The failed full
revision 9 work directory and all output remain retained; full revised native
build, package, original tests and affected current closure are still required.

The isolated actual compiler follow-up reproduces the original malformed
argument failure. With the separator corrected, Mono reads both unchanged
profiles and compiles all 132 selected compiler methods, then fails because
the default native jail has no `as`. Bind the real GNU assembler through the
shared binutils support, selecting only AS and retaining the base compiler and
linker; retain it as a runtime dependency for `mono --aot` too. The next native
control uses a verified source-built binutils package in a private directory,
with no installation on the live worker. Full port/package/test and current
closure qualification remain required after these focused controls.

The corrected native AOT control now completes with both original profiles:
all 132 methods compile, GNU assembler 2.44 assembles the output and the base
linker produces an ELF64 AArch64 shared image. The original runtime, compiler,
mscorlib and profile inputs remain byte-identical, and host state is unchanged.
The source-built assembler and Zstd dependency were extracted into a private
directory; no packages were installed on the live worker. The original argument
failure and missing-assembler failure remain preserved alongside the successful
control. Native ports metadata confirms only AS switches to binutils; base
CC/CXX/LD, default MONOLITE/NLS/X11, four jobs, the six test-support dependencies
and the full `check -k` target remain selected. These focused checks do not
qualify a complete revision 10 build, package, upstream tests or release closure.

The complete revision 10 build gets past AOT argument assembly and all six
compiler AOT image generations, but aborts when Roslyn starts to build mscorlib.
The ARM64 PLT decoder expects ADRP/ADD; FreeBSD LLD 21 relaxes nearby sequences
to NOP/ADR. The original core, all runtime/compiler/AOT inputs and complete
failed workdir are retained on two healthy hosts with source/cache/host guards.
An actual native control generates each of the six assembly objects once and
links those same objects both ways. Default linking reproduces the exact
trampoline assertion; adding only `--no-relax` preserves every PLT entry and
runs the compiler with all six AOT images loaded. All original input bytes stay
unchanged. Revision 11 selects that native AOT linker flag on FreeBSD ARM64,
preserving AOT, the base compiler/linker, four jobs, profiles and original tests.
A clean revised port build, package and full original upstream tests remain
required; the successful controlled compiler startup is bounded evidence.

The clean revision 11 native ARM64 run passes the previous Roslyn AOT startup
failure and reaches staging, but its original `check-plist` gate refuses seven
unlisted compiler AOT images. All seven staged files are independently reopened
as ELF64 AArch64 shared images. The testport launcher returns zero despite the
recorded port failure; the independent failed-row check correctly stops before
upstream tests. The complete retained workdir and raw logs are preserved and
verified on two healthy hosts, and all 184,085 source inputs, 176 original seed
packages and host guards remain unchanged. No revision 11 package or full-test
acceptance is claimed.

Revision 12 explicitly lists those seven existing payloads on the FreeBSD
targets whose upstream configure enables system AOT by default: aarch64, amd64
and i386. Other supported targets keep their original selection. AOT generation,
compiler/linker choices, default options, four jobs and all upstream test groups
remain selected. Native metadata, a clean revised build/package and the complete
original upstream tests remain required; the package-list correction does not
qualify the selected closure, SDK or release.


The complete clean revision 12 ARM64 package build passes, including check-plist
and all seven compiler AOT images. The actual 90,239,621-byte package has SHA256
`00a04ff4fa9b18f4af6ef019cd5209bf0f2d20fe9d93cb9b616b6d94472854a7`.
Its original full `make test` / `check -k` command then runs for 37 minutes and
exits 1. All source inputs, 176 seed packages and host postguards pass. The full
workdir, raw logs and all 114 retained report products are independently archived
and verified on two healthy hosts. Of those products, 107 XML reports retain
46,628 case records, including failures, errors and original ignored outcomes.
Repeated upstream profile runs can overwrite reports; these counts are not a
claim of complete unique coverage, and no failure or ignored case is waived.

The failed run exposes missing libgdiplus and SQLite test libraries, GNU patch's
`--binary` requirement in the original mdoc tests, and an upstream runtime rule
named `mcs-do-xunit-run-test-profiles` while check invokes
`mcs-do-run-xunit-test-profiles`. Revision 13 declares the three test packages,
lets mdoc select GNU patch through the test environment and makes that existing
xUnit recipe reachable under its caller's name. Original test groups, default
options, four jobs and native build tools remain selected. Other retained test
failures still require diagnosis; these prerequisite and rule corrections do
not establish a full-test pass, affected-dependent qualification or current
source/ports/SDK/lifecycle/release acceptance. A fresh clean native build and
the complete original target remain required.

### FreeBSD update snapshot configuration (Daemonarchy issue 334)

The current desktop still lets the historical snapshot-service migration reach
Linux Snapper setup on FreeBSD. The port now guards that shared setup leaf by
operating system. FreeBSD keeps the existing `omarchy-snapshot` boot-environment
backend; Linux keeps its original Snapper configuration and timer operations.
The historical migration and the runner's completion markers and stop-on-failure
behavior are unchanged. The package revision increases to distinguish the fix.

Private shell controls reproduce the original missing-Snapper exit 127, then
complete the migration with the patched leaf. Another migration's exit 17 still
stops the runner without writing its completion marker. Executed and sourced
leaf controls pass, and Linux configuration bytes, modes and service arguments
match the original. Native FreeBSD ARM64 controls also reject the old leaf and
accept the patched leaf as nobody, without invoking Snapper or systemctl or
creating their configuration files. The native driver retains that check for
the actual installed file. These source controls do not establish a new package,
an installed-product pass, a full desktop update or lifecycle/release acceptance;
the revised native package and installed checks remain required.

