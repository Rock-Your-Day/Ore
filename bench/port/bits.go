// The Lorenz system for a million steps: a rounding that differs once changes all digits. Prints the bits.
package main

import (
	"fmt"
	"math"
)

func main() {
	x, y, z := 1.0, 1.0, 1.0
	for i := 0; i < 1000000; i++ {
		dx := 10.0 * (y - x)
		dy := x*(28.0-z) - y
		dz := x*y - 2.6666666666666665*z
		x += dx * 0.001
		y += dy * 0.001
		z += dz * 0.001
	}
	fmt.Println(int64(math.Float64bits(x)))
}
