// client.go URL CERT.pem: fetches URL 20 times on 4 connections at once, posts 1 MB, prints ok.
package main

import ("bytes"; "crypto/tls"; "crypto/x509"; "fmt"; "io"; "net/http"; "os"; "sync")

func main() {
	pem, _ := os.ReadFile(os.Args[2]); pool := x509.NewCertPool(); pool.AppendCertsFromPEM(pem)
	c := &http.Client{Transport: &http.Transport{TLSClientConfig: &tls.Config{RootCAs: pool}}}
	var w sync.WaitGroup; bad := 0
	for k := 0; k < 4; k++ { w.Add(1); go func() { defer w.Done(); for i := 0; i < 5; i++ {
		r, e := c.Get(os.Args[1] + "/70000"); if e != nil { fmt.Println(e); bad++; continue }
		b, e := io.ReadAll(r.Body); r.Body.Close(); if e != nil || len(b) != 70000 || r.TLS.Version != tls.VersionTLS13 { fmt.Println(e, len(b)); bad++ } } }() }
	w.Wait()
	up := bytes.Repeat([]byte("0123456789abcdef"), 65536); r, e := c.Post(os.Args[1]+"/x", "text/plain", bytes.NewReader(up))
	if e != nil { fmt.Println(e); os.Exit(1) }
	b, _ := io.ReadAll(r.Body); if bad > 0 || !bytes.Equal(b, up) { os.Exit(1) }
	fmt.Println("ok")
}
