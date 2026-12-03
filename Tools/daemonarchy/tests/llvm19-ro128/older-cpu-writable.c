#include <assert.h>
#include <inttypes.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/auxv.h>
#include <unistd.h>
#include <machine/elf.h>

typedef unsigned __int128 u128;
#pragma redefine_extname library_load __atomic_load
extern void library_load(int, void *, void *, int);
#pragma redefine_extname library_load16 __atomic_load_16
extern u128 library_load16(void *, int);

static u128 pattern(uint64_t i) { return ((u128)~i << 64) | i; }
int main(void) {
  assert(getuid() == 65534);
  unsigned long caps = 0;
  assert(elf_aux_info(AT_HWCAP, &caps, sizeof(caps)) == 0);
  assert((caps & HWCAP_USCAT) == 0);
  assert(__atomic_always_lock_free(16, 0));
  const int orders[] = {__ATOMIC_RELAXED, __ATOMIC_CONSUME,
                        __ATOMIC_ACQUIRE, __ATOMIC_SEQ_CST};
  _Alignas(16) _Atomic(u128) value;
  for (unsigned n = 0; n < sizeof(orders) / sizeof(orders[0]); n++) {
    for (unsigned i = 0; i < 1000; i++) {
      u128 loaded;
      atomic_store_explicit(&value, pattern(i), memory_order_seq_cst);
      library_load(16, &value, &loaded, orders[n]);
      assert(loaded == pattern(i));
      assert(library_load16(&value, orders[n]) == pattern(i));
    }
    printf("order=%d writable_loads=2000\n", orders[n]);
  }
  printf("UID=%u HWCAP=0x%lx USCAT=0 writable_loads=8000\n",
         (unsigned)getuid(), caps);
  return 0;
}
