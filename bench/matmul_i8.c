// C baselines for bench/matmul_i8.ore. -DNAIVE: plain loop. Otherwise AMX intrinsics, same algorithm.
#include <immintrin.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e9 + t.tv_nsec; }
#ifdef NAIVE
static void gemm(int *restrict c, const signed char *restrict a, const signed char *restrict b, int n) {
  for (int i = 0; i < n; i++) for (int k = 0; k < n; k++) for (int j = 0; j < n; j++) c[i*n+j] += a[i*n+k] * b[k*n+j];
}
#else
enum { AK = 1024 };
static signed char pa[(2000+32)*AK] __attribute__((aligned(64))), pb[(2000+32)*AK] __attribute__((aligned(64)));
static void gemm(int *c, const signed char *a, const signed char *b, int n) {
  struct { unsigned char p, s, r[14]; unsigned short cb[16 - 8]; unsigned char r2[16], rows[16]; } cfg = {0};
  unsigned char *q = (unsigned char *)&cfg; q[0] = 1; for (int i = 0; i < 8; i++) { ((unsigned short *)(q + 16))[i] = 64; q[48 + i] = 16; }
  _tile_loadconfig(&cfg); static int o[32][32] __attribute__((aligned(64)));
  for (int pc = 0; pc < n; pc += AK) {
    int kc = n - pc < AK ? n - pc : AK, d = (kc + 63) & -64;
    memset(pa, 0, sizeof pa < (size_t)(n+32)*AK ? sizeof pa : (size_t)(n+32)*AK); memset(pb, 0, (size_t)(n+32)*AK > sizeof pb ? sizeof pb : (size_t)(n+32)*AK);
    for (int i = 0; i < n; i++) memcpy(pa + i*AK, a + i*n + pc, kc);
    for (int j = 0; j < n; j += 16) for (int p = 0; p < kc; p++) for (int x = 0; x < 16 && j+x < n; x++) pb[j*AK + p/4*64 + x*4 + p%4] = b[(pc+p)*n + j+x];
    for (int j = 0; j < n; j += 32) for (int i = 0; i < n; i += 32) {
      _tile_zero(0); _tile_zero(1); _tile_zero(2); _tile_zero(3);
      for (int p = 0; p < d; p += 64) {
        _tile_loadd(4, pa + i*AK + p, AK); _tile_loadd(6, pb + j*AK + p*16, 64); _tile_dpbssd(0, 4, 6);
        _tile_loadd(7, pb + (j+16)*AK + p*16, 64); _tile_dpbssd(1, 4, 7); _tile_loadd(5, pa + (i+16)*AK + p, AK); _tile_dpbssd(2, 5, 6); _tile_dpbssd(3, 5, 7);
      }
      _tile_stored(0, o, 128); _tile_stored(1, &o[0][16], 128); _tile_stored(2, o[16], 128); _tile_stored(3, &o[16][16], 128);
      for (int r = 0; r < 32 && i+r < n; r++) for (int x = 0; x < 32 && j+x < n; x++) c[(i+r)*n + j+x] += o[r][x];
    }
  }
  _tile_release();
}
#endif
int main(void) {
  if (syscall(SYS_arch_prctl, 0x1023, 18)) return puts("no AMX"), 0;
  int ns[] = {64, 100, 256, 512, 1000, 2000}, rs[] = {200, 100, 40, 12, 4, 2};
  for (int t = 0; t < 6; t++) {
    int n = ns[t]; signed char *a = malloc(n*n), *b = malloc(n*n); int *c = malloc(n*n*4);
    for (long i = 0; i < n*n; i++) { a[i] = (i*37) % 255 - 127; b[i] = (i*53) % 251 - 125; }
    double best = 1e30;
    for (int q = 0; q < rs[t]; q++) { memset(c, 0, n*n*4); double t0 = now(); gemm(c, a, b, n); double d = now() - t0; if (d < best) best = d; }
    long s = 0; for (long i = 0; i < n*n; i++) s = (s*31 + c[i]) & 1073741823;
    printf("%d %.1f %ld\n", n, 2.0*n*n*n / best, s); free(a); free(b); free(c);
  }
}
