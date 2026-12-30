#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static void step(const uint8_t *restrict from, uint8_t *restrict to, int64_t n) {
  for (int64_t y = 1; y < n - 1; y++) {
    const uint8_t *up = from + (y - 1) * n, *here = from + y * n, *down = from + (y + 1) * n;
    uint8_t *o = to + y * n;
    for (int64_t x = 1; x < n - 1; x++) {
      int near = up[x - 1] + up[x] + up[x + 1] + here[x - 1] + here[x + 1] + down[x - 1] + down[x] + down[x + 1];
      o[x] = near == 3 || (near == 2 && here[x] == 1);
    }
  }
}
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 64, s = 42, alive = 0;
  uint8_t *a = calloc(n, n), *b = calloc(n, n);
  for (int64_t y = 1; y < n - 1; y++) for (int64_t x = 1; x < n - 1; x++) { s = (s * 1103515245 + 12345) & 0x7fffffff; a[y * n + x] = s >> 16 & 1; }
  for (int t = 0; t < 100; t++) { step(a, b, n); step(b, a, n); }
  for (int64_t i = 0; i < n * n; i++) alive += a[i];
  printf("%lld\n", (long long)alive);
  free(a); free(b);
}
