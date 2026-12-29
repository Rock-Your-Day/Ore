// C baselines for bench/matmul.ore. -DNAIVE: the plain loop most people write.
// Otherwise: the same packed 6x32 algorithm, written by an expert with vector extensions.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e9 + t.tv_nsec; }
#ifdef NAIVE
static void gemm(float *restrict c, const float *restrict a, const float *restrict b, int n) {
  for (int i = 0; i < n; i++) for (int k = 0; k < n; k++) for (int j = 0; j < n; j++) c[i*n+j] += a[i*n+k] * b[k*n+j];
}
#else
typedef float V __attribute__((vector_size(64), aligned(4)));
#ifndef ROWS
#define ROWS 240
#endif
enum { KC = 256, MC = ROWS, MR = 6, NR = 32 };   // -fopenmp -DROWS=48: all cores
static void kern(int kc, const float *a, const float *b, float *c, int ld) {
  V x[MR][2] = {0};
  for (int k = 0; k < kc; k++, a += MR, b += NR) {
    V u = *(const V *)b, v = *(const V *)(b + 16);
#pragma GCC unroll 6
    for (int r = 0; r < MR; r++) { V s = a[r] - (V){0}; x[r][0] += s * u; x[r][1] += s * v; }
  }
  for (int r = 0; r < MR; r++) { *(V *)(c + r*ld) += x[r][0]; *(V *)(c + r*ld + 16) += x[r][1]; }
}
static float pa[(MC + MR) * KC] __attribute__((aligned(64))), pb[(2048 + NR) * KC] __attribute__((aligned(64)));
#pragma omp threadprivate(pa)
static void gemm(float *c, const float *a, const float *b, int n) {
  for (int pc = 0; pc < n; pc += KC) {
    int kc = n - pc < KC ? n - pc : KC;
    #pragma omp parallel for schedule(dynamic, 4) if (n > 128)
    for (int j = 0; j < n; j += NR) for (int l = 0; l < kc; l++) for (int q = 0; q < NR; q++) pb[j*KC + l*NR + q] = j+q < n ? b[(pc+l)*n + j+q] : 0;
    #pragma omp parallel for schedule(dynamic) if (n > 128)
    for (int ic = 0; ic < n; ic += MC) {
      int mc = n - ic < MC ? n - ic : MC;
      for (int i = 0; i < mc; i += MR) for (int r = 0; r < MR; r++) for (int l = 0; l < kc; l++) pa[i*KC + l*MR + r] = i+r < mc ? a[(ic+i+r)*n + pc+l] : 0;
      for (int jr = 0; jr < n; jr += NR) for (int ir = 0; ir < mc; ir += MR) {
        if (ir + MR <= mc && jr + NR <= n) kern(kc, pa + ir*KC, pb + jr*KC, c + (ic+ir)*n + jr, n);
        else { float e[MR*NR] = {0}; kern(kc, pa + ir*KC, pb + jr*KC, e, NR);
          for (int i = 0; i < MR && ir+i < mc; i++) for (int j = 0; j < NR && jr+j < n; j++) c[(ic+ir+i)*n + jr+j] += e[i*NR+j]; }
      }
    }
  }
}
#endif
int main(void) {
  int ns[] = {64, 100, 256, 512, 1000, 2000}, rs[] = {200, 100, 40, 12, 4, 2};
  for (int t = 0; t < 6; t++) {
    int n = ns[t]; float *a = aligned_alloc(64, n*n*4+64), *b = aligned_alloc(64, n*n*4+64), *c = aligned_alloc(64, n*n*4+64);
    for (long i = 0; i < n*n; i++) { a[i] = (i*7) % 13 - 6; b[i] = (i*5) % 11 - 5; }
    double best = 1e30;
    for (int q = 0; q < rs[t]; q++) { memset(c, 0, n*n*4); double t0 = now(); gemm(c, a, b, n); double d = now() - t0; if (d < best) best = d; }
    long s = 0; for (long i = 0; i < n*n; i++) s = (s*31 + (long)c[i]) & 1073741823;
    printf("%d %.1f %ld\n", n, 2.0*n*n*n / best, s); free(a); free(b); free(c);
  }
}
