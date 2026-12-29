package main

import ("fmt"; "os"; "slices"; "strconv")

func argument(other int) int { if len(os.Args) > 1 { if n, err := strconv.Atoi(os.Args[1]); err == nil { return n } }; return other }

func main() {
	n := argument(1000)
	a, x, sum := make([]int64, n), uint32(2463534242), int64(0)
	for i := range a { x ^= x << 13; x ^= x >> 17; x ^= x << 5; a[i] = int64(x) }
	slices.Sort(a)
	for _, v := range a { sum = (sum*31 + v) & 0xffffff }
	fmt.Println(a[0], a[n/2], a[n-1], sum)
}
