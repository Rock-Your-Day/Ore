package main

import ("fmt"; "os"; "strconv")

func argument(other int) int { if len(os.Args) > 1 { if n, err := strconv.Atoi(os.Args[1]); err == nil { return n } }; return other }

func main() {
	n := argument(7)
	p, q, count := make([]int, n), make([]int, n), make([]int, n)
	for i := range p { p[i] = i }
	most, check, turn, r := 0, 0, 0, n
	for {
		for r != 1 { count[r-1] = r; r-- }
		copy(q, p)
		flips, k := 0, q[0]
		for k != 0 {
			for i, j := 0, k; i < j; i, j = i+1, j-1 { q[i], q[j] = q[j], q[i] }
			flips++; k = q[0]
		}
		most = max(most, flips)
		if turn&1 == 0 { check += flips } else { check -= flips }
		for {
			if r == n { fmt.Println(check, most); return }
			first := p[0]
			for i := 0; i < r; i++ { p[i] = p[i+1] }
			p[r] = first; count[r]--
			if count[r] > 0 { break }
			r++
		}
		turn++
	}
}
