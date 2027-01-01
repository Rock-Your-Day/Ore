#!/usr/bin/env python3
"""secure_web and https_get against servers of Python (OpenSSL) with certificates of an authority made here:
every kind of key, and every reason to refuse.  web.py"""
import os, shutil, socket, ssl, subprocess, sys, tempfile, threading
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if not shutil.which("openssl"): print("skipped: no openssl"); sys.exit(0)
T = tempfile.mkdtemp(); bad = 0; n = 0
def check(name, ok, info=""):
    global bad, n; n += 1; bad += not ok; print("ok  " if ok else "FAIL", name, "" if ok else str(info)[:500])
def sslc(*a): subprocess.run(["openssl", *a], check=True, capture_output=True)
EC = ("EC", "-pkeyopt", "ec_paramgen_curve:P-256"); EC384 = ("EC", "-pkeyopt", "ec_paramgen_curve:P-384")
RSA = ("RSA", "-pkeyopt", "rsa_keygen_bits:2048")
serial = 0
def make(name, kind=EC, by=None, ext=(), sha=256, days=30):
    global serial; serial += 1
    k, c, q, x = (f"{T}/{name}.{e}" for e in ("key", "crt", "csr", "ext"))
    sslc("genpkey", "-algorithm", *kind, "-out", k); sslc("req", "-new", "-key", k, "-subj", f"/CN={name}", "-out", q)
    open(x, "w").write("[x]\n" + "".join(e + "\n" for e in ext))
    sign = ["-CA", by[0], "-CAkey", by[1]] if by else ["-signkey", k]
    sslc("x509", "-req", "-in", q, *sign, f"-sha{sha}", "-days", str(days), "-set_serial", str(serial), "-extfile", x, "-extensions", "x", "-out", c)
    return c, k
CA = ("basicConstraints=critical,CA:TRUE", "keyUsage=critical,keyCertSign")
def leaf(names="DNS:site.example.test,IP:127.0.0.1", use="serverAuth"): return (f"subjectAltName={names}", f"extendedKeyUsage={use}")
for name, src in (("web", "tests/tls/web.ore"), ("client", "tests/tls/client.ore")):
    subprocess.run([root + "/tools/ore", "build", "-o", f"{T}/{name}", f"{root}/{src}"], check=True)
def serve(cert, chain=(), body=b"hello", version=None, got=None):
    """one connection; returns the port and what the server saw"""
    full = f"{T}/serve{len(os.listdir(T))}.pem"
    open(full, "w").write("".join(open(c).read() for c in (cert[0], *[m[0] for m in chain])))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(full, cert[1]); seen = []
    if version: ctx.maximum_version = version
    ctx.sni_callback = lambda s, name, c: seen.append(name)
    l = socket.create_server(("127.0.0.1", 0)); l.settimeout(20)
    def go():
        try:
            c = l.accept()[0]; l.close(); s = ctx.wrap_socket(c, server_side=True); q = b""
            while b"\r\n\r\n" not in q:
                d = s.recv(4096)
                if not d: break
                q += d
            head, _, sent = q.partition(b"\r\n\r\n")
            size = next((int(x.split(b":")[1]) for x in head.split(b"\r\n") if x.lower().startswith(b"content-length:")), 0)
            while len(sent) < size and (d := s.recv(4096)): sent += d
            if got is not None: got.append((head.split(b"\r\n"), sent))
            s.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: " + str(len(body)).encode() + b"\r\nConnection: close\r\n\r\n" + body)
            try: s.unwrap()
            except OSError: pass
            s.close()
        except OSError: pass
    threading.Thread(target=go, daemon=True).start()
    return l.getsockname()[1], seen
def web(port, roots, name="site.example.test"):
    r = subprocess.run([T + "/web", "127.0.0.1", str(port), name, roots], capture_output=True, timeout=30)
    return r.returncode, r.stdout, r.stderr.decode(errors="replace").strip()
def ok(cert, chain, roots, what, name="site.example.test", sni=None):
    port, seen = serve(cert, chain); r = web(port, roots, name)
    check(what, r[0] == 0 and r[1].endswith(b"hello") and (sni is None or seen == sni), (r, seen))
def refused(cert, chain, roots, why, what, name="site.example.test", **k):
    port, _ = serve(cert, chain, **k); r = web(port, roots, name)
    check(f"{what}: refused", r[0] == 1 and r[1] == b"" and r[2] == f"error {why}", r)
for label, a, b, c, sha in (("P-256", EC, EC, EC, 256), ("P-384", EC384, EC384, EC384, 384), ("RSA", RSA, RSA, RSA, 256),
                            ("RSA SHA-384", RSA, RSA, RSA, 384), ("P-256 under RSA", RSA, RSA, EC, 256), ("RSA under P-384", EC384, EC384, RSA, 384)):
    t = label.replace(" ", ""); r = make("root-" + t, a, ext=CA, sha=sha); m = make("mid-" + t, b, r, CA, sha); l = make("leaf-" + t, c, m, leaf(), sha)
    ok(l, [m], r[0], f"{label}: chain accepted, name sent", sni=["site.example.test"])
r = make("root", ext=CA); m = make("mid", by=r, ext=CA); l = make("leaf", by=m, ext=leaf()); other = make("other", ext=CA)
ok(l, [m], r[0], "an address as the name: no name sent", name="127.0.0.1", sni=[None])
big = os.urandom(3000000); port, _ = serve(l, [m], body=big); x = web(port, r[0]); check("3 MB in many records", x[0] == 0 and x[1].endswith(big), (x[0], len(x[1]), x[2]))
refused(l, [m], other[0], -1048, "an authority that is not trusted")
refused(l, [], r[0], -1048, "the intermediate not sent")
refused(make("self", ext=leaf()), [], r[0], -1048, "a certificate that signs itself")
refused(l, [m], r[0], -1042, "another host's certificate", name="other.example.test")
refused(make("old", by=m, ext=leaf(), days=-1), [m], r[0], -1045, "an expired certificate")
refused(make("forclients", by=m, ext=leaf(use="clientAuth")), [m], r[0], -1043, "a certificate for clients only")
refused(l, [m], r[0], -104, "TLS 1.2 only", version=ssl.TLSVersion.TLSv1_2)     # the server says why and leaves
empty = T + "/empty.pem"; open(empty, "w").write("nothing here\n")
port, _ = serve(l, [m]); x = web(port, empty); check("no trusted certificates: nothing is sent", x[0] == 1 and x[2] == "error -2", x)
# the same checks through the HTTP client
port, _ = serve(l, [m]); x = subprocess.run([T + "/client", "127.0.0.1", str(port), "/", "web:" + r[0]], capture_output=True, timeout=30)
check("https_get", x.stdout == b"0 200 5\nhello", (x.stdout, x.stderr))
port, _ = serve(l, [m]); x = subprocess.run([T + "/client", "127.0.0.1", str(port), "/", "web:" + other[0]], capture_output=True, timeout=30)
check("https_get with another authority: refused", x.stdout == b"-1048 0 0\n", (x.stdout, x.stderr))
got = []; port, _ = serve(l, [m], got=got)
x = subprocess.run([T + "/client", "127.0.0.1", str(port), "/things", "web:" + r[0], "POST", "Authorization: Bearer t0ken\r\n", '{"a":"b"}'], capture_output=True, timeout=30)
check("https_request: POST with a header and a body", x.stdout == b"0 200 5\nhello" and got and got[0][0][0] == b"POST /things HTTP/1.1"
      and b"Authorization: Bearer t0ken" in got[0][0] and b"Content-Length: 9" in got[0][0] and got[0][1] == b'{"a":"b"}', (x.stdout, x.stderr, got))
got = []; port, _ = serve(l, [m], got=got)
x = subprocess.run([T + "/client", "127.0.0.1", str(port), "/", "web:" + other[0], "POST", "Authorization: Bearer t0ken\r\n", "secret"], capture_output=True, timeout=30)
check("https_request with another authority: neither header nor body is sent", x.stdout == b"-1048 0 0\n" and not got, (x.stdout, got))
print(f"{n} checks, {bad} failures"); sys.exit(bad > 0)
