#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static double cell(int64_t i, int64_t j) { return 1.0 / (double)((i + j) * (i + j + 1) / 2 + i + 1); }
static void times(double *out, const double *v, int64_t n) {
  for (int64_t i = 0; i < n; i++) { double s = 0; for (int64_t j = 0; j < n; j++) s += cell(i, j) * v[j]; out[i] = s; }
}
static void turned(double *out, const double *v, int64_t n) {
  for (int64_t i = 0; i < n; i++) { double s = 0; for (int64_t j = 0; j < n; j++) s += cell(j, i) * v[j]; out[i] = s; }
}
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 100;
  double *u = malloc(n * sizeof *u), *v = malloc(n * sizeof *v), *t = malloc(n * sizeof *t), a = 0, b = 0;
  for (int64_t i = 0; i < n; i++) u[i] = 1;
  for (int k = 0; k < 10; k++) { times(t, u, n); turned(v, t, n); times(t, v, n); turned(u, t, n); }
  for (int64_t i = 0; i < n; i++) { a += u[i] * v[i]; b += v[i] * v[i]; }
  printf("%.9f\n", sqrt(a / b));
  free(u); free(v); free(t);
}
