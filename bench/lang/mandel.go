package main

import ("fmt"; "os"; "strconv")

func argument(other int) int { if len(os.Args) > 1 { if n, err := strconv.Atoi(os.Args[1]); err == nil { return n } }; return other }

func steps(cx, cy float64) int {
	x, y := 0.0, 0.0
	for k := 0; k < 100; k++ {
		a, b := x*x, y*y
		if a+b > 4 { return k }
		y = 2*x*y + cy; x = a - b + cx
	}
	return 100
}
func main() {
	n, sum := argument(200), 0
	for i := 0; i < n; i++ { for j := 0; j < n; j++ { sum += steps(float64(j)*3/float64(n)-2, float64(i)*2/float64(n)-1) } }
	fmt.Println(sum)
}
