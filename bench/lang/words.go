package main

import ("bytes"; "cmp"; "fmt"; "io"; "os"; "slices")

func main() {
	text, _ := io.ReadAll(os.Stdin)
	m := map[string]*int{}
	for w := range bytes.FieldsSeq(text) { if c := m[string(w)]; c != nil { *c++ } else { one := 1; m[string(w)] = &one } }
	type entry struct { word string; count int }
	all := make([]entry, 0, len(m))
	for w, n := range m { all = append(all, entry{w, *n}) }
	slices.SortFunc(all, func(a, b entry) int { return cmp.Or(cmp.Compare(b.count, a.count), cmp.Compare(a.word, b.word)) })
	for _, e := range all[:min(20, len(all))] { fmt.Println(e.word, e.count) }
}
