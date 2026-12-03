# FreeBSD AArch64 atomic-load controls

These additive native fixtures preserve the original LLVM19
`compiler-rt/test/builtins/Unit/atomic_test.c` and its assertions. Run them in an
isolated native SDK with the selected shared atomic library. They neither install
dependencies nor replace the port's original test target or full qualification.

- `concurrency.c` requires real `HWCAP_USCAT`. It checks both library load entry
  points against baseline inline exclusive-store writers: 800,000 loads over
  relaxed, consume, acquire and sequentially consistent orders, plus eight loads
  from read-only input. It checks value integrity, not every memory-order litmus.
- `capability-interposition.c` runs against a separate coverage-instrumented copy
  of the same library. Mode 0 removes only USCAT from the real capability mask;
  mode 1 returns `ENOENT`; mode 2 preserves the real mask. Each performs 8,000
  writable loads. Coverage must show zero entries into `freebsd_load16_lse2` in
  modes 0/1 and 8,000 in mode 2. The interposition belongs only to this executable.
- `older-cpu-writable.c` requires a real CPU without USCAT and UID 65534. It checks
  8,000 writable loads through both interfaces. The physical control uses CPU 0
  with a ten-second bound and leaves the existing console session untouched.

Compile consumer code with the selected LLVM19 compiler, `-O2 -march=armv8-a
-mno-outline-atomics`, the exact selected `libclang_rt.atomic.so`, and an rpath
to its private directory. The concurrency control also needs `-pthread`.
The capability executable needs `-Wl,--export-dynamic`; its separate library
needs `-fprofile-instr-generate -fcoverage-mapping`. Use the producing compiler's
matching `llvm-profdata` and `llvm-cov` to inspect each mode independently.
Preserve normal producer flags and its explicit builtins archive when rebuilding
the library; compare every exported name/type with the original first.

The [development record](../../../../verification/llvm19-aarch64-lse2-development-20261203.json)
binds native results, failed preparations and independent custody. Modern-CPU
success and older-CPU writable fallback do not solve pre-LSE2 read-only 128-bit
loads. Normal package, complete native suite and release acceptance remain open.
