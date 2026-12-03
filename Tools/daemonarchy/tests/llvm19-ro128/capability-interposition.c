#include <assert.h>
#include <dlfcn.h>
#include <errno.h>
#include <inttypes.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/auxv.h>
#include <machine/elf.h>

typedef unsigned __int128 u128;
#pragma redefine_extname library_load __atomic_load
extern void library_load(int, void *, void *, int);
#pragma redefine_extname library_load16 __atomic_load_16
extern u128 library_load16(void *, int);

static int mode;
static unsigned long native_caps;
static unsigned calls;
static int (*real_aux_info)(int, void *, int);

/* Executable interposition controls only this test's private DSO. */
int elf_aux_info(int key, void *buf, int length) {
  if (real_aux_info == NULL) real_aux_info = dlsym(RTLD_NEXT, "elf_aux_info");
  assert(real_aux_info != NULL);
  if (key != AT_HWCAP) return real_aux_info(key, buf, length);
  calls++;
  assert(length == sizeof(unsigned long));
  if (mode == 1) return ENOENT;
  unsigned long caps = mode == 0 ? native_caps & ~HWCAP_USCAT : native_caps;
  memcpy(buf, &caps, sizeof(caps));
  return 0;
}
static u128 pattern(uint64_t i) {
  return ((u128)~i << 64) | i;
}
int main(int argc, char **argv) {
  assert(argc == 2);
  mode = atoi(argv[1]);
  assert(mode >= 0 && mode <= 2);
  real_aux_info = dlsym(RTLD_NEXT, "elf_aux_info");
  assert(real_aux_info != NULL);
  assert(real_aux_info(AT_HWCAP, &native_caps, sizeof(native_caps)) == 0);
  assert(native_caps & HWCAP_USCAT);
  calls = 0;
  const int orders[] = {__ATOMIC_RELAXED, __ATOMIC_CONSUME,
                        __ATOMIC_ACQUIRE, __ATOMIC_SEQ_CST};
  _Alignas(16) _Atomic(u128) value;
  for (unsigned order = 0; order < 4; order++) {
    for (unsigned i = 0; i < 1000; i++) {
      u128 loaded;
      atomic_store_explicit(&value, pattern(i), memory_order_seq_cst);
      library_load(16, &value, &loaded, orders[order]);
      assert(loaded == pattern(i));
      assert(library_load16(&value, orders[order]) == pattern(i));
    }
  }
  assert(calls == 8000);
  printf("mode=%d capability_queries=%u writable_loads=8000 native_HWCAP=0x%lx\n",
         mode, calls, native_caps);
  return 0;
}
