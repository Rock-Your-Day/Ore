#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static int32_t min(int32_t a, int32_t b) { return a < b ? a : b; }
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 100, s = 7;
  uint8_t *a = malloc(n), *b = malloc(n); int32_t *row = malloc((n + 1) * sizeof *row);
  for (int64_t i = 0; i < n; i++) { s = (s * 1103515245 + 12345) & 0x7fffffff; a[i] = 'a' + (s >> 16 & 3); s = (s * 1103515245 + 12345) & 0x7fffffff; b[i] = 'a' + (s >> 16 & 3); }
  for (int64_t j = 0; j <= n; j++) row[j] = j;
  for (int64_t i = 0; i < n; i++) {
    int32_t corner = row[0], left = i + 1; row[0] = i + 1; uint8_t c = a[i];
    for (int64_t j = 0; j < n; j++) {
      int32_t above = row[j + 1];
      left = min(min(above, left) + 1, corner + (c != b[j]));
      row[j + 1] = left; corner = above;
    }
  }
  printf("%d\n", row[n]);
  free(a); free(b); free(row);
}
