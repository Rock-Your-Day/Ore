#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static int up(const void *a, const void *b) { int64_t x = *(const int64_t *)a, y = *(const int64_t *)b; return (x > y) - (x < y); }
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 1000, *a = malloc(n * sizeof *a), sum = 0; uint32_t x = 2463534242u;
  for (int64_t i = 0; i < n; i++) { x ^= x << 13; x ^= x >> 17; x ^= x << 5; a[i] = x; }
  qsort(a, n, sizeof *a, up);
  for (int64_t i = 0; i < n; i++) sum = (sum * 31 + a[i]) & 0xffffff;
  printf("%ld %ld %ld %ld\n", a[0], a[n / 2], a[n - 1], sum);
  free(a);
}
