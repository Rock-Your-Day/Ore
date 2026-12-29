#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static void product(float *restrict c, const float *restrict a, const float *restrict b, int64_t n) {
  for (int64_t i = 0; i < n; i++)
    for (int64_t k = 0; k < n; k++) {
      float x = a[i * n + k];
      for (int64_t j = 0; j < n; j++) c[i * n + j] += x * b[k * n + j];
    }
}
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 100; double t = 0;
  float *a = malloc(n * n * sizeof *a), *b = malloc(n * n * sizeof *b), *c = calloc(n * n, sizeof *c);
  for (int64_t i = 0; i < n; i++) for (int64_t j = 0; j < n; j++) { a[i * n + j] = i * j % 7; b[i * n + j] = (i + j) % 5; }
  product(c, a, b, n);
  for (int64_t i = 0; i < n * n; i++) t += c[i];
  printf("%.1f %.1f\n", t, c[n * n - 1]);
  free(a); free(b); free(c);
}
