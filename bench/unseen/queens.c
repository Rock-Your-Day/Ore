#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static int64_t place(int64_t all, int64_t columns, int64_t left, int64_t right) {
  if (columns == all) return 1;
  int64_t free = all & ~(columns | left | right), ways = 0;
  while (free) {
    int64_t q = free & -free;
    free ^= q;
    ways += place(all, columns | q, (left | q) << 1, (right | q) >> 1);
  }
  return ways;
}
int main(int argc, char **argv) {
  printf("%lld\n", (long long)place((1LL << (argc > 1 ? atoi(argv[1]) : 8)) - 1, 0, 0, 0));
}
