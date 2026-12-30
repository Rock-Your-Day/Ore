#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static void solve(double *m, double *x, int64_t n) {
  for (int64_t k = 0; k < n; k++) {
    int64_t best = k;
    for (int64_t i = k + 1; i < n; i++) if (fabs(m[i * n + k]) > fabs(m[best * n + k])) best = i;
    if (best != k) {
      for (int64_t j = k; j < n; j++) { double t = m[k * n + j]; m[k * n + j] = m[best * n + j]; m[best * n + j] = t; }
      double t = x[k]; x[k] = x[best]; x[best] = t;
    }
    const double *top = m + k * n;
    for (int64_t i = k + 1; i < n; i++) {
      double *line = m + i * n, f = line[k] / top[k];
      for (int64_t j = k; j < n; j++) line[j] -= f * top[j];
      x[i] -= f * x[k];
    }
  }
  for (int64_t i = n - 1; i >= 0; i--) {
    double s = x[i];
    for (int64_t j = i + 1; j < n; j++) s -= m[i * n + j] * x[j];
    x[i] = s / m[i * n + i];
  }
}
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 50, s = 99;
  double *m = malloc(n * n * sizeof *m), *x = malloc(n * sizeof *x), t = 0;
  for (int64_t i = 0; i < n; i++) {
    for (int64_t j = 0; j < n; j++) { s = (s * 1103515245 + 12345) & 0x7fffffff; m[i * n + j] = s >> 16 & 1023; }
    x[i] = i;
  }
  solve(m, x, n);
  for (int64_t i = 0; i < n; i++) t += fabs(x[i]);
  printf("%.6f %.9f\n", t, x[0]);
  free(m); free(x);
}
