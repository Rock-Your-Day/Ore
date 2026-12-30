#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 1000, count = 0, last = 0;
  uint8_t *out = calloc(n, 1);
  for (int64_t i = 2; i * i < n; i++) if (!out[i]) for (int64_t j = i * i; j < n; j += i) out[j] = 1;
  for (int64_t k = 2; k < n; k++) if (!out[k]) { count++; last = k; }
  printf("%lld %lld\n", (long long)count, (long long)last);
  free(out);
}
