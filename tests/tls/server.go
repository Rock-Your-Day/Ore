// server.go CERT.pem KEY.pem [p256]: HTTPS server on any port, prints the port; p256: refuses X25519.
package main

import ("crypto/tls"; "fmt"; "net"; "net/http"; "os"; "bytes")

func main() {
	c, e := tls.LoadX509KeyPair(os.Args[1], os.Args[2]); if e != nil { panic(e) }
	cfg := &tls.Config{Certificates: []tls.Certificate{c}, MinVersion: tls.VersionTLS13}
	if len(os.Args) > 3 { cfg.CurvePreferences = []tls.CurveID{tls.CurveP256} }
	l, _ := net.Listen("tcp", "127.0.0.1:0"); fmt.Println(l.Addr().(*net.TCPAddr).Port)
	http.Serve(tls.NewListener(l, cfg), http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.Write(bytes.Repeat([]byte("go!\n"), 50000)) }))
}
