package main

import ("fmt"; "math"; "os"; "strconv")

func argument(other int) int { if len(os.Args) > 1 { if n, err := strconv.Atoi(os.Args[1]); err == nil { return n } }; return other }

func cell(i, j int) float64 { return 1 / float64((i+j)*(i+j+1)/2+i+1) }
func times(out, v []float64) { for i := range out { s := 0.0; for j, x := range v { s += cell(i, j) * x }; out[i] = s } }
func turned(out, v []float64) { for i := range out { s := 0.0; for j, x := range v { s += cell(j, i) * x }; out[i] = s } }
func main() {
	n := argument(100)
	u, v, t := make([]float64, n), make([]float64, n), make([]float64, n)
	for i := range u { u[i] = 1 }
	for k := 0; k < 10; k++ { times(t, u); turned(v, t); times(t, v); turned(u, t) }
	a, b := 0.0, 0.0
	for i := range u { a += u[i] * v[i]; b += v[i] * v[i] }
	fmt.Printf("%.9f\n", math.Sqrt(a/b))
}
