package main

import ("fmt"; "os"; "strconv")

func argument(other int) int { if len(os.Args) > 1 { if n, err := strconv.Atoi(os.Args[1]); err == nil { return n } }; return other }
type Tree struct{ left, right *Tree }
func grow(depth int) *Tree { if depth == 0 { return nil }; return &Tree{grow(depth - 1), grow(depth - 1)} }
func count(t *Tree) int { if t == nil { return 1 }; return 1 + count(t.left) + count(t.right) }
func main() {
	deep := argument(10)
	lasting := grow(deep)
	for d := 4; d <= deep; d += 4 {
		times, sum := 1<<(deep-d+4), 0
		for i := 0; i < times; i++ { sum += count(grow(d)) }
		fmt.Println(times, d, sum)
	}
	fmt.Println(count(lasting))
}
