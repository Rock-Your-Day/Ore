package main

import ("fmt"; "os"; "runtime"; "strconv"; "sync"; "sync/atomic")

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
	n := argument(200)
	var next, sum atomic.Int64
	var all sync.WaitGroup
	for w := 0; w < runtime.NumCPU(); w++ {
		all.Add(1)
		go func() {
			defer all.Done()
			mine := 0
			for i := int(next.Add(1)) - 1; i < n; i = int(next.Add(1)) - 1 {
				for j := 0; j < n; j++ { mine += steps(float64(j)*3/float64(n)-2, float64(i)*2/float64(n)-1) }
			}
			sum.Add(int64(mine))
		}()
	}
	all.Wait()
	fmt.Println(sum.Load())
}
