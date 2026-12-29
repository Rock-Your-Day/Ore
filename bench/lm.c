// C yardstick for lm/infer.ore: the same model written the usual way. Usage: lm WEIGHTS
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
enum { V = 128, L = 4, H = 6, HD = 32, D = H*HD, F = 4*D, C = 128 };
typedef struct { float g1[D], qkv[D][3*D], out[D][D], g2[D], up[D][F], down[F][D]; } Layer;
typedef struct { float emb[V][D], pos[C][D]; Layer l[L]; float gf[D], head[D][V]; } Model;
static Model m; static float K[L][H][C][HD], VV[L][H][C][HD], prob[V];
static void norm(float *y, const float *x, const float *g) { float s = 0; for (int i = 0; i < D; i++) s += x[i]*x[i]; s = 1/sqrtf(s/D + 1e-5f); for (int i = 0; i < D; i++) y[i] = x[i]*s*g[i]; }
static void mul(float *restrict y, const float *restrict x, const float *restrict w, int k, int n) { for (int p = 0; p < k; p++) for (int j = 0; j < n; j++) y[j] += x[p] * w[p*n+j]; }
static void softmax(float *x, int n) { float t = x[0], s = 0; for (int i = 1; i < n; i++) if (x[i] > t) t = x[i]; for (int i = 0; i < n; i++) { x[i] = expf(x[i]-t); s += x[i]; } for (int i = 0; i < n; i++) x[i] /= s; }
static void feed(int tok, int pos) {
  float x[D], a[D]; for (int i = 0; i < D; i++) x[i] = m.emb[tok][i] + m.pos[pos][i];
  for (int l = 0; l < L; l++) {
    Layer *y = &m.l[l]; float q[3*D] = {0}, z[D] = {0}, h[F] = {0};
    norm(a, x, y->g1); mul(q, a, y->qkv[0], D, 3*D);
    for (int i = 0; i < H; i++) {
      float s[C]; memcpy(K[l][i][pos], q + D + i*HD, 4*HD); memcpy(VV[l][i][pos], q + 2*D + i*HD, 4*HD);
      for (int u = 0; u <= pos; u++) { float d = 0; for (int j = 0; j < HD; j++) d += q[i*HD+j] * K[l][i][u][j]; s[u] = d * 0.17677669f; }
      softmax(s, pos + 1); mul(z + i*HD, s, VV[l][i][0], pos + 1, HD);
    }
    mul(x, z, y->out[0], D, D); norm(a, x, y->g2); mul(h, a, y->up[0], D, F);
    for (int i = 0; i < F; i++) h[i] = h[i] > 0 ? h[i]*h[i] : 0;
    mul(x, h, y->down[0], F, D);
  }
  norm(a, x, m.gf); memset(prob, 0, sizeof prob); mul(prob, a, m.head[0], D, V); softmax(prob, V);
}
int main(int c, char **v) {
  FILE *f = fopen(v[1], "rb"); if (!f || fread(&m, 1, sizeof m, f) != sizeof m) return puts("cannot read weights"), 1;
  struct timespec a, b; clock_gettime(CLOCK_MONOTONIC, &a); int n = 0; float s = 0;
  for (int r = 0; r < 16; r++) for (int p = 0; p < C; p++, n++) { feed((p*7 + r) % 96 + 32, p); s += prob[65]; }
  clock_gettime(CLOCK_MONOTONIC, &b); printf("%.0f tokens per second (%.4f)\n", n / (b.tv_sec - a.tv_sec + (b.tv_nsec - a.tv_nsec)*1e-9), s);
}
