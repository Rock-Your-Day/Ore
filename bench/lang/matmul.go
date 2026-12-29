package main

import ("fmt"; "os"; "strconv")

func argument(other int) int { if len(os.Args) > 1 { if n, err := strconv.Atoi(os.Args[1]); err == nil { return n } }; return other }
func product(c, a, b []float32, n int) {
	for i := 0; i < n; i++ {
		line := c[i*n : (i+1)*n]
		for k := 0; k < n; k++ {
			x, from := a[i*n+k], b[k*n:(k+1)*n]
			for j := range line { line[j] += x * from[j] }
		}
	}
}
func main() {
	n := argument(100)
	a, b, c := make([]float32, n*n), make([]float32, n*n), make([]float32, n*n)
	for i := 0; i < n; i++ { for j := 0; j < n; j++ { a[i*n+j] = float32(i * j % 7); b[i*n+j] = float32((i + j) % 5) } }
	product(c, a, b, n)
	t := 0.0
	for _, x := range c { t += float64(x) }
	fmt.Printf("%.1f %.1f\n", t, c[n*n-1])
}
