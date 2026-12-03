#include <assert.h>
#include <inttypes.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/auxv.h>
#include <machine/elf.h>

typedef unsigned __int128 u128;
#pragma redefine_extname library_load __atomic_load
extern void library_load(int, void *, void *, int);
#pragma redefine_extname library_load16 __atomic_load_16
extern u128 library_load16(void *, int);

struct shared {
  _Alignas(16) _Atomic(u128) value;
  _Atomic(int) ready, stop;
  uint64_t writes;
};
static const _Alignas(16) u128 readonly_value = (u128)UINT64_MAX << 64;

static u128 pattern(uint64_t value) {
  return ((u128)~value << 64) | value;
}
static void check(u128 value) {
  assert(((uint64_t)value ^ (uint64_t)(value >> 64)) == UINT64_MAX);
}
static void *writer(void *arg) {
  struct shared *s = arg;
  uint64_t i = 1;
  atomic_store_explicit(&s->value, pattern(i++), memory_order_seq_cst);
  atomic_store_explicit(&s->ready, 1, memory_order_release);
  while (!atomic_load_explicit(&s->stop, memory_order_acquire))
    atomic_store_explicit(&s->value, pattern(i++), memory_order_seq_cst);
  s->writes = i - 1;
  return NULL;
}
int main(void) {
  unsigned long caps = 0;
  assert(elf_aux_info(AT_HWCAP, &caps, sizeof(caps)) == 0);
  assert(caps & HWCAP_USCAT);
  assert(__atomic_always_lock_free(16, 0));
  const int orders[] = {__ATOMIC_RELAXED, __ATOMIC_CONSUME,
                        __ATOMIC_ACQUIRE, __ATOMIC_SEQ_CST};
  for (unsigned n = 0; n < sizeof(orders) / sizeof(orders[0]); n++) {
    u128 loaded;
    library_load(16, (void *)&readonly_value, &loaded, orders[n]);
    assert(loaded == readonly_value);
    assert(library_load16((void *)&readonly_value, orders[n]) == readonly_value);
    struct shared s = {0};
    atomic_init(&s.value, pattern(0));
    pthread_t thread;
    assert(pthread_create(&thread, NULL, writer, &s) == 0);
    while (!atomic_load_explicit(&s.ready, memory_order_acquire)) sched_yield();
    for (unsigned i = 0; i < 100000; i++) {
      library_load(16, &s.value, &loaded, orders[n]);
      check(loaded);
      check(library_load16(&s.value, orders[n]));
    }
    atomic_store_explicit(&s.stop, 1, memory_order_release);
    assert(pthread_join(thread, NULL) == 0);
    assert(s.writes > 0);
    printf("order=%d reads=200000 writer_stores=%" PRIu64 "\n",
           orders[n], s.writes);
  }
  return 0;
}
