#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 7, most = 0, check = 0, turn = 0, r = n;
  int64_t *p = malloc(n * sizeof *p), *q = malloc(n * sizeof *q), *count = malloc(n * sizeof *count);
  for (int64_t i = 0; i < n; i++) p[i] = i;
  for (;;) {
    while (r != 1) { count[r - 1] = r; r--; }
    for (int64_t i = 0; i < n; i++) q[i] = p[i];
    int64_t flips = 0, k = q[0];
    while (k != 0) {
      for (int64_t i = 0, j = k; i < j; i++, j--) { int64_t t = q[i]; q[i] = q[j]; q[j] = t; }
      flips++; k = q[0];
    }
    if (flips > most) most = flips;
    check += turn & 1 ? -flips : flips;
    for (;;) {
      if (r == n) { printf("%ld %ld\n", check, most); free(p); free(q); free(count); return 0; }
      int64_t first = p[0];
      for (int64_t i = 0; i < r; i++) p[i] = p[i + 1];
      p[r] = first;
      if (--count[r] > 0) break;
      r++;
    }
    turn++;
  }
}
