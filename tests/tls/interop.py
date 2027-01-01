#!/usr/bin/env python3
"""lib/tls.ore against other implementations, in both directions: OpenSSL, curl, Python, Go, Node, Chromium.
  interop.py [server|caller|all]      Programs that are not installed are reported and skipped."""
import base64, concurrent.futures as cf, ctypes, hashlib, os, re, shutil, signal, socket, ssl, struct, subprocess, sys, tempfile, threading, time
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here)); T = tempfile.mkdtemp(); part = sys.argv[1] if len(sys.argv) > 1 else "all"
die = lambda: ctypes.CDLL(None).prctl(1, signal.SIGKILL)
env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}; env["GOCACHE"] = T + "/go"; env["GOFLAGS"] = "-mod=mod"; env["GO111MODULE"] = "off"
bad = 0; n = 0
def check(name, ok, info=""):
    global bad, n; n += 1; bad += not ok; print("ok  " if ok else "FAIL", name, "" if ok else str(info)[:600], flush=True)
def run(cmd, data=None, t=40, **k):
    try: r = subprocess.run(cmd, input=data, capture_output=True, timeout=t, env=env, cwd=T, preexec_fn=die, **k); return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired as e: return -1, e.stdout or b"", b"no end after %d s" % t
def cert(name, *kind, extra=()):
    subprocess.run(["openssl", "req", "-x509", "-newkey", *kind, "-nodes", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1", "-days", "30", "-keyout", f"{T}/{name}.key", "-out", f"{T}/{name}.crt", *extra], check=True, capture_output=True)
    open(f"{T}/{name}.pem", "wb").write(open(f"{T}/{name}.key", "rb").read() + open(f"{T}/{name}.crt", "rb").read())
EC = ("ec", "-pkeyopt", "ec_paramgen_curve:prime256v1"); cert("a", *EC); cert("b", *EC); cert("rsa", "rsa:2048"); cert("p384", "ec", "-pkeyopt", "ec_paramgen_curve:secp384r1")
def pin(name): d = run(["openssl", "pkey", "-in", f"{T}/{name}.key", "-pubout", "-outform", "der"])[1]; return base64.b64encode(hashlib.sha256(d).digest()).decode()
def ore(name, src): subprocess.run([root + "/tools/ore", "build", "-o", f"{T}/{name}", root + "/" + src], check=True)
def start(cmd): p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.PIPE, env=env, cwd=T, preexec_fn=die); return p, p.stdout.readline().decode()
want = lambda k: bytes(((i * 7) + (i >> 8)) & 255 for i in range(k)); have = shutil.which
GET = lambda path, end=True: f"GET {path} HTTP/1.1\r\nHost: localhost\r\n{'Connection: close' + chr(13) + chr(10) if end else ''}\r\n".encode()

def server():
    ore("echo", "tests/tls/echo.ore")
    for f, why in (("rsa", "P-256"), ("p384", "P-256")): r = run([T + "/echo", "0", f"{T}/{f}.pem"]); check(f"{f} key refused", r[0] == 1 and why.encode() in r[1], r)
    open(T + "/mix.pem", "wb").write(open(T + "/a.key", "rb").read() + open(T + "/b.crt", "rb").read()); r = run([T + "/echo", "0", T + "/mix.pem"]); check("key of another certificate refused", r[0] == 1 and b"belong" in r[1], r)
    sec1 = run(["openssl", "ec", "-in", T + "/a.key"])[1]; open(T + "/sec1.pem", "wb").write(sec1 + open(T + "/a.crt", "rb").read() + open(T + "/b.crt", "rb").read() + bytes(300)); q, l = start([T + "/echo", "0", T + "/sec1.pem"]); check("old key format, two certificates, zeros at the end", l.endswith(pin("a") + "\n"), l)
    port2 = l.split()[1]; r = run(["openssl", "s_client", "-connect", "127.0.0.1:" + port2, "-CAfile", T + "/a.crt", "-showcerts"], GET("/9")); check("both certificates sent", r[1].count(b"BEGIN CERT") >= 2, r); q.kill()
    p, line = start([T + "/echo", "0", T + "/a.pem"]); port = line.split()[1]; url = "https://localhost:" + port; check("hash of the key", line.split()[3] == pin("a"), line)
    def s_client(name, *args, data=GET("/20000"), good=True, seen=b""):
        r = run(["openssl", "s_client", "-connect", "127.0.0.1:" + port, "-servername", "localhost", "-CAfile", T + "/a.crt", "-verify_return_error", "-quiet", *args], data)
        body = r[1].split(b"\r\n\r\n", 1)[-1]; check("OpenSSL: " + name, (body == want(20000) if good else (r[1] == b"" and seen in r[2])), (r[0], r[1][:80], r[2][-300:]))
    s_client("plain"); s_client("asks for a retry with X25519", "-groups", "P-256:X25519"); s_client("small records", "-max_send_frag", "512"); s_client("no old-equipment messages", "-no_middlebox"); s_client("offers ALPN and status", "-alpn", "h2,http/1.1", "-status")
    s_client("only P-256 refused", "-groups", "P-256", good=False, seen=b"handshake failure"); s_client("only TLS 1.2 refused", "-tls1_2", good=False, seen=b"protocol version"); s_client("only AES-256 refused", "-ciphersuites", "TLS_AES_256_GCM_SHA384", good=False, seen=b"handshake failure"); s_client("only RSA signatures refused", "-sigalgs", "RSA-PSS+SHA256", good=False, seen=b"handshake failure")
    AES = "TLS_AES_128_GCM_SHA256"; s_client("only AES-128", "-ciphersuites", AES); s_client("AES and a retry with X25519", "-groups", "P-256:X25519", "-ciphersuites", AES); s_client("AES, small records", "-max_send_frag", "512", "-ciphersuites", AES)
    for a, seen in ((AES, AES), (AES + ":TLS_CHACHA20_POLY1305_SHA256", "TLS_CHACHA20_POLY1305_SHA256")): r = run(["openssl", "s_client", "-connect", "127.0.0.1:" + port, "-CAfile", T + "/a.crt", "-ciphersuites", a], GET("/9")); check(f"{a} offered, {seen} taken", b"Cipher is " + seen.encode() in r[1], r)
    # key changes: "K" asks the server for a new key too, "k" changes only the client's
    for a in ("TLS_CHACHA20_POLY1305_SHA256", AES):
      c = subprocess.Popen(["openssl", "s_client", "-connect", "127.0.0.1:" + port, "-CAfile", T + "/a.crt", "-ciphersuites", a], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, preexec_fn=die)
      for i in range(12):
        c.stdin.write((b"K\n", b"k\n")[i % 2]); c.stdin.flush(); time.sleep(0.05); c.stdin.write(GET("/3000", i == 11)); c.stdin.flush(); time.sleep(0.05)
      out = c.communicate(timeout=20)[0]; check(f"OpenSSL: 12 key changes, {a}", out.count(want(3000)) == 12 and out.count(b"KEYUPDATE") == 12, (out.count(want(3000)), out[-300:]))
    r = run(["curl", "-sS", "--cacert", T + "/a.crt", "--pinnedpubkey", "sha256//" + pin("a"), url + "/5000000"]); check("curl: 5 MB", r[1] == want(5000000), (len(r[1]), r[2]))
    up = os.urandom(20000000); r = run(["curl", "-sS", "--cacert", T + "/a.crt", "--data-binary", "@-", url + "/x"], up); check("curl: 20 MB there and back", r[1] == up, (len(r[1]), r[2]))
    r = run(["curl", "-sS", "--cacert", T + "/a.crt", "--tls13-ciphers", AES, "--data-binary", "@-", url + "/x"], up); check("curl: 20 MB there and back with AES", r[1] == up, (len(r[1]), r[2]))
    # an AES key is for a limited number of records, here 40 instead of 8 million
    os.makedirs(T + "/few/build"); shutil.copytree(root + "/lib", T + "/few/lib"); shutil.copytree(root + "/tools", T + "/few/tools"); shutil.copytree(root + "/tests/tls", T + "/few/tests/tls"); shutil.copy(root + "/build/orec", T + "/few/build/")
    f = T + "/few/lib/tls.ore"; s = open(f).read(); assert s.count("TLS_AES_MOST: i64 = 8388608;") == 1; open(f, "w").write(s.replace("TLS_AES_MOST: i64 = 8388608;", "TLS_AES_MOST: i64 = 40;"))
    subprocess.run([T + "/few/tools/ore", "build", "-o", T + "/few/echo", T + "/few/tests/tls/echo.ore"], check=True); q, l = start([T + "/few/echo", "0", T + "/a.pem"])
    for a, k in ((AES, 8), ("TLS_CHACHA20_POLY1305_SHA256", 0)):
        r = run(["openssl", "s_client", "-connect", "127.0.0.1:" + l.split()[1], "-CAfile", T + "/a.crt", "-quiet", "-msg", "-msgfile", T + "/msg", "-ciphersuites", a], GET("/5000000"))
        u = open(T + "/msg", "rb").read().count(b"KeyUpdate"); check(f"{a}: {k} new keys for 5 MB", r[1].endswith(want(5000000)) and u == k, (u, len(r[1]), r[2][-200:]))
    q.kill()
    r = run(["curl", "-sS", "--cacert", T + "/a.crt", "-Z", "--parallel-max", "50"] + [url + f"/{i}" for i in range(1, 401)], t=60); check("curl: 400 requests, 50 at a time", len(r[1]) == 400 * 401 // 2 and r[0] == 0, (len(r[1]), r[2]))
    x = ssl.create_default_context(cafile=T + "/a.crt")
    def conn(): return x.wrap_socket(socket.create_connection(("127.0.0.1", int(port)), 10), server_hostname="localhost")
    s = conn(); q = GET("/4000")
    for b in q: s.send(bytes([b]))
    d = b""
    while (b := s.recv(100000)): d += b
    check("Python: one byte in each record, proper end", d.endswith(want(4000)) and s.version() == "TLSv1.3", len(d)); s.close()
    s = conn(); s.sendall(GET("/9000000")); s.recv(10); s.close()                     # goes away in the middle
    s = socket.create_connection(("127.0.0.1", int(port)), 10); s.sendall(GET("/5")); r = s.recv(100); check("plain HTTP gets an alert, not an answer", r[:1] == b"\x15" and b"HTTP" not in r, r); s.close()
    with cf.ThreadPoolExecutor(16) as ex:
        def one(i):
            c = conn(); c.sendall(GET(f"/{i * 100}")); d = b""
            while (b := c.recv(100000)): d += b
            c.close(); return d.endswith(want(i * 100))
        check("Python: 300 connections, 16 at a time", all(ex.map(one, range(300))))
    if have("go"): r = run(["go", "run", here + "/client.go", url, T + "/a.crt"], t=120); check("Go", r[1] == b"ok\n", r)
    else: print("skipped: no Go")
    if have("node"):
        r = run(["node", here + "/client.js", url, T + "/a.crt"]); check("Node", r[1] == b"ok\n", r)
        if run(["node", "-e", "require('playwright')"])[0] == 0: r = run(["node", here + "/browser.js", url, pin("a")], t=60); check("Chromium", r[1] == b"ok\n", r)
        else: print("skipped: no Playwright")
    else: print("skipped: no Node")
    check("server still runs", p.poll() is None); p.kill()

def caller():
    ore("fetch", "examples/fetch.ore")
    ore("client", "tests/tls/client.ore")
    ore("echo", "tests/tls/echo.ore")
    def fetch(port, name="a", host="localhost", t=20): return run([T + "/fetch", host, str(port).strip(), "/", pin(name)], t=t)
    def client(port, name="a", path="/", host="localhost"): return run([T + "/client", host, str(port).strip(), path, pin(name)], t=20)
    def s_server(*a, crt="a", data=None):
        s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
        p = subprocess.Popen(["openssl", "s_server", "-accept", f"127.0.0.1:{port}", "-cert", f"{T}/{crt}.crt", "-key", f"{T}/{crt}.key", *a], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=T, preexec_fn=die)
        for _ in range(100):
            if any(f":{port:04X} 00000000:0000 0A" in l for l in open("/proc/net/tcp")): break
            time.sleep(0.02)
        return p, port
    p, port = s_server("-www"); r = fetch(port); check("OpenSSL", r[0] == 0 and b"TLS_CHACHA20_POLY1305_SHA256" in r[1] and b"TLSv1.3" in r[1], r)
    r = fetch(port, "b"); check("another key than the pinned one refused", r[0] == 1 and b"not the server" in r[2] and r[1] == b"", r); r = run([T + "/fetch", "localhost", str(port), "/", ""]); check("empty pin refused", r[0] == 1, r); p.kill()
    for name, a, crt, why in (("RSA certificate", (), "rsa", b"-10"), ("TLS 1.2 only", ("-tls1_2",), "a", b"-10"), ("retry for another kind of key", ("-groups", "P-256"), "a", b"error"), ("a server that wants our certificate", ("-Verify", "1"), "a", b"error"), ("AES-256 only", ("-ciphersuites", "TLS_AES_256_GCM_SHA384"), "a", b"error")):
        p, port = s_server("-www", *a, crt=crt); r = fetch(port, crt); check(f"OpenSSL: {name}: refused", r[0] == 1 and r[1] == b"" and why in r[2], r); p.kill()
    p, port = s_server("-www", "-ciphersuites", "TLS_AES_128_GCM_SHA256"); r = fetch(port); check("OpenSSL: AES-128 only", r[0] == 0 and b"Cipher is TLS_AES_128_GCM_SHA256" in r[1], r); p.kill()
    open(T + "/big", "wb").write(want(5000000)); p, port = s_server("-WWW", "-ciphersuites", "TLS_AES_128_GCM_SHA256"); r = run([T + "/fetch", "localhost", str(port), "/big", pin("a")]); check("OpenSSL: 5 MB with AES", r[0] == 0 and r[1].endswith(want(5000000)), (r[0], len(r[1]), r[2])); p.kill()
    for a in ("TLS_CHACHA20_POLY1305_SHA256", "TLS_AES_128_GCM_SHA256"):
      p, port = s_server("-ciphersuites", a)         # typed text goes to the caller; K changes both keys
      c = subprocess.Popen([T + "/fetch", "localhost", str(port), "/", pin("a")], stdout=subprocess.PIPE, stderr=subprocess.PIPE, preexec_fn=die); time.sleep(0.4)
      for i in range(6): p.stdin.write(b"K\n"); p.stdin.flush(); time.sleep(0.05); p.stdin.write(b"line %d\n" % i); p.stdin.flush(); time.sleep(0.05)
      p.stdin.write(b"Q\n"); p.stdin.flush(); o, e = c.communicate(timeout=10); check(f"OpenSSL: 6 key changes, {a}", all(b"line %d\n" % i in o for i in range(6)), (o, e)); p.kill()
    big = os.urandom(3000000)
    def py(end):
        x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); x.load_cert_chain(T + "/a.crt", T + "/a.key"); x.num_tickets = 4; l = socket.create_server(("127.0.0.1", 0)); seen = []; x.sni_callback = lambda s, n, c: seen.append(n)
        def go():
            s = x.wrap_socket(l.accept()[0], server_side=True); q = b""
            while b"\r\n\r\n" not in q: q += s.recv(1000)         # what is left unread would reset the connection
            s.sendall(big)
            if end:
                try: s.unwrap()
                except OSError: pass
            else: s.shutdown(socket.SHUT_RDWR)
            s.close()
        threading.Thread(target=go, daemon=True).start(); return l.getsockname()[1], seen
    port, seen = py(True); r = fetch(port); check("Python: 3 MB, four tickets", r[0] == 0 and r[1] == big, (r[0], len(r[1]), r[2])); check("the server is told the name", seen == ["localhost"], seen)
    port, _ = py(False); r = fetch(port); check("an answer that was cut off is an error", r[0] == 1 and b"error -104" in r[2], (r[0], len(r[1]), r[2]))
    l = socket.create_server(("127.0.0.1", 0)); t0 = time.time(); r = fetch(l.getsockname()[1]); check("a server that says nothing: gives up after 10 s", r[0] == 1 and 9 < time.time() - t0 < 12, (r, time.time() - t0))
    if have("go"):
        p, port = start(["go", "run", here + "/server.go", T + "/a.crt", T + "/a.key"]); r = fetch(port); check("Go", r[0] == 0 and b"go!\n" * 50000 in r[1], (r[0], r[1][:100], r[2])); subprocess.run(["pkill", "-P", str(p.pid)]); p.kill()
    else: print("skipped: no Go")
    if have("node"): p, port = start(["node", here + "/server.js", T + "/a.crt", T + "/a.key"]); r = fetch(port); check("Node", r[0] == 0 and r[1].count(b"node") == 50000, (r[0], r[1][:100], r[2])); p.kill()
    else: print("skipped: no Node")
    # The HTTP client on top of the same pinned TLS: framing, several records and a wrong pin.
    p, line = start([T + "/echo", "0", T + "/a.pem"]); port = line.split()[1]
    r = client(port, path="/3000"); check("HTTP client: Content-Length", r[0] == 0 and r[1].startswith(b"0 200 3000\n") and r[1].endswith(want(3000)), (r[0], len(r[1]), r[2]))
    r = client(port, name="b", path="/3000"); check("HTTP client: another pin refused", r[0] == 0 and r[1].startswith(b"-1042 ") and len(r[1]) < 30, (r[0], len(r[1]), r[2])); p.kill()
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(T + "/a.crt", T + "/a.key")
    def answer(parts):
        l = socket.create_server(("127.0.0.1", 0))
        def go():
            c, _ = l.accept(); l.close()
            try:
                s = ctx.wrap_socket(c, server_side=True); q = b""
                while b"\r\n\r\n" not in q: q += s.recv(4096)
                for part in parts: s.sendall(part)
                try: s.unwrap()
                except OSError: pass
                s.close()
            except OSError: pass
        threading.Thread(target=go, daemon=True).start()
        return l.getsockname()[1]
    port = answer([b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\nContent-Type: text/plain\r\n\r\nhe", b"llo"])
    r = client(port); check("HTTP client: answer in pieces", r[0] == 0 and r[1] == b"0 200 5\nhello", (r[0], len(r[1]), r[2]))
    chunked = [b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n4\r\nWi", b"ki\r\n5;x=y\r\npedia\r\n0\r\nX-T: z\r\n\r\n"]
    port = answer(chunked); r = client(port); check("HTTP client: chunked", r[0] == 0 and r[1] == b"0 200 9\nWikipedia", (r[0], len(r[1]), r[2]))
if part in ("server", "all"): server()
if part in ("caller", "all"): caller()
print(f"{n} checks, {bad} failures"); sys.exit(bad > 0)
