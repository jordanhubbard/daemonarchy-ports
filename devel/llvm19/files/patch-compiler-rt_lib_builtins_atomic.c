FreeBSD AArch64: select load-only aligned128-bit atomics when ELF advertises
LSE2. Keep existing older-CPU and unaligned fallbacks and original test bodies.
Upstream context: https://github.com/llvm/llvm-project/issues/61770

--- compiler-rt/lib/builtins/atomic.c.orig
+++ compiler-rt/lib/builtins/atomic.c
@@ -183,9 +183,36 @@
   return false;
 }
 
+// FreeBSD AArch64 LSE2 load dispatch.
+// Older CPUs retain the original implementation and its RO128 limitation.
+#if defined(__FreeBSD__) && defined(__aarch64__) && defined(__SIZEOF_INT128__)
+#include <sys/auxv.h>
+#include <machine/elf.h>
+__attribute__((target("arch=armv8.4-a"), noinline))
+static __uint128_t freebsd_load16_lse2(void *src, int model) {
+  return __c11_atomic_load((_Atomic(__uint128_t) *)src, model);
+}
+static __inline bool freebsd_load16_if_lse2(size_t size, void *src, void *dest,
+                                          int model) {
+  if (size != 16 || ((uintptr_t)src & 15) != 0)
+    return false;
+  unsigned long capabilities = 0;
+  if (elf_aux_info(AT_HWCAP, &capabilities, sizeof(capabilities)) != 0 ||
+      (capabilities & HWCAP_USCAT) == 0)
+    return false;
+  __uint128_t value = freebsd_load16_lse2(src, model);
+  __builtin_memcpy(dest, &value, sizeof(value));
+  return true;
+}
+#else
+#define freebsd_load16_if_lse2(size, src, dest, model) false
+#endif
+
 /// An atomic load operation.  This is atomic with respect to the source
 /// pointer only.
 void __atomic_load_c(int size, void *src, void *dest, int model) {
+  if (freebsd_load16_if_lse2(size, src, dest, model))
+    return;
 #define LOCK_FREE_ACTION(type)                                                 \
   *((type *)dest) = __c11_atomic_load((_Atomic(type) *)src, model);            \
   return;
@@ -273,6 +300,9 @@
 
 #define OPTIMISED_CASE(n, lockfree, type)                                      \
   type __atomic_load_##n(type *src, int model) {                               \
+    type loaded_value;                                                       \
+    if (freebsd_load16_if_lse2(sizeof(type), src, &loaded_value, model))        \
+      return loaded_value;                                                   \
     if (lockfree(src))                                                         \
       return __c11_atomic_load((_Atomic(type) *)src, model);                   \
     Lock *l = lock_for_pointer(src);                                           \
