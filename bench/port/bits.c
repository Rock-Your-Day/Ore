// The Lorenz system for a million steps: a rounding that differs once changes all digits. Prints the bits.
#include <stdint.h>
#include <stdio.h>
#include <string.h>
int main(void) {
  double x = 1.0, y = 1.0, z = 1.0;
  for (int64_t i = 0; i < 1000000; i++) {
    double dx = 10.0 * (y - x), dy = x * (28.0 - z) - y, dz = x * y - 2.6666666666666665 * z;
    x += dx * 0.001; y += dy * 0.001; z += dz * 0.001;
  }
  int64_t b; memcpy(&b, &x, 8);
  printf("%lld\n", (long long)b);
}
