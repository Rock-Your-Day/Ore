#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static int64_t steps(double cx, double cy) {
  double x = 0, y = 0;
  for (int64_t k = 0; k < 100; k++) {
    double a = x * x, b = y * y;
    if (a + b > 4) return k;
    y = 2 * x * y + cy; x = a - b + cx;
  }
  return 100;
}
int main(int argc, char **argv) {
  int64_t n = argc > 1 ? atoi(argv[1]) : 200, sum = 0;
#pragma omp parallel for reduction(+ : sum) schedule(dynamic)
  for (int64_t i = 0; i < n; i++)
    for (int64_t j = 0; j < n; j++) sum += steps((double)j * 3 / (double)n - 2, (double)i * 2 / (double)n - 1);
  printf("%ld\n", sum);
}
