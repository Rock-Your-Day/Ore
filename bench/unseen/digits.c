#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 1000, s = 11, sum = 0, count = 0; size_t len = 0, room = 64;
  char *l = malloc(room);
  for (int64_t i = 0; i < n; i++) {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    if (len + 32 > room) l = realloc(l, room *= 2);
    len += sprintf(l + len, "%lld ", (long long)((s >> 4) - 60000000));
  }
  char *p = l, *e;
  for (;;) {
    long long v = strtoll(p, &e, 10);
    if (e == p) break;
    sum = (sum * 31 + v) % 1000000007; count++; p = e;
  }
  printf("%zu %lld %lld\n", len, (long long)count, (long long)sum);
  free(l);
}
