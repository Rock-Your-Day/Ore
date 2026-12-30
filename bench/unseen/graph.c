#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 1000, s = 5, first = 0, end = 1, sum = 0;
  int32_t *to = malloc(n * 8 * sizeof *to), *far = malloc(n * sizeof *far), *line = malloc(n * sizeof *line);
  for (int64_t i = 0; i < n * 8; i++) { s = (s * 1103515245 + 12345) & 0x7fffffff; to[i] = (s >> 4) % n; }
  for (int64_t i = 0; i < n; i++) far[i] = -1;
  far[0] = 0; line[0] = 0;
  while (first < end) {
    int32_t at = line[first++];
    for (int k = 0; k < 8; k++) {
      int32_t next = to[(int64_t)at * 8 + k];
      if (far[next] < 0) { far[next] = far[at] + 1; line[end++] = next; }
    }
  }
  for (int64_t i = 0; i < n; i++) sum += far[i];
  printf("%lld %lld\n", (long long)end, (long long)sum);
  free(to); free(far); free(line);
}
