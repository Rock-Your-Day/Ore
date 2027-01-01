"""What the tests of the programs in examples/ share: building them, certificates of an authority made for the test,
and HTTPS servers with a handler of Python."""
import atexit, glob, http.server, os, shutil, ssl, subprocess, sys, tempfile, threading
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = tempfile.mkdtemp(); bad = 0; n = 0
if not shutil.which("openssl"): sys.exit("openssl is needed")
def check(name, ok, info=""):
    global bad, n; n += 1; bad += not ok; print("ok  " if ok else "FAIL", name, "" if ok else str(info)[:800], flush=True)
def done():
    print(f"{n} checks, {bad} failures"); sys.exit(bad > 0)
started = []
def start(*a, **k):
    """a program that does not outlive the test, also if the test breaks off"""
    started.append(subprocess.Popen(*a, **k)); return started[-1]
@atexit.register
def stop_all():
    for p in started:
        if p.poll() is None: p.kill(); p.wait()
def build(name, target=None, *options):
    """examples/NAME.ore, or all files of examples/NAME/ as one program"""
    out = f"{T}/{name}"; files = sorted(glob.glob(f"{root}/examples/{name}/*.ore")) or [f"{root}/examples/{name}.ore"]
    subprocess.run([root + "/tools/ore", "build", *(["-t", target] if target else []), *options, "-o", out, *files], check=True)
    return out
def sslc(*a): subprocess.run(["openssl", *a], check=True, capture_output=True)
serial = 0
def make(name, by=None, ext=(), days=30):
    """a P-256 certificate and its key; without 'by' it signs itself"""
    global serial; serial += 1
    k, c, q, x = (f"{T}/{name}.{e}" for e in ("key", "crt", "csr", "ext"))
    sslc("genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256", "-pkeyopt", "ec_param_enc:named_curve", "-out", k); sslc("req", "-new", "-key", k, "-subj", f"/CN={name}", "-out", q)
    open(x, "w").write("[x]\n" + "".join(e + "\n" for e in ext))
    if days < 0:
        # one that ran out long ago; only "openssl ca" can say so with every version of OpenSSL and LibreSSL
        d = tempfile.mkdtemp(dir=T); open(d + "/index", "w"); open(d + "/serial", "w").write(f"{serial:02x}\n")
        open(d + "/cnf", "w").write(f"[ca]\ndefault_ca=c\n[c]\ndatabase={d}/index\nserial={d}/serial\nnew_certs_dir={d}\ndefault_md=sha256\npolicy=p\n[p]\ncommonName=supplied\n" + open(x).read())
        sslc("ca", "-config", d + "/cnf", "-batch", "-notext", "-cert", by[0], "-keyfile", by[1], "-in", q, "-out", c,
             "-startdate", "000101000000Z", "-enddate", "000102000000Z", "-extensions", "x")
        return c, k
    sign = ["-CA", by[0], "-CAkey", by[1]] if by else ["-signkey", k]
    sslc("x509", "-req", "-in", q, *sign, "-sha256", "-days", str(days), "-set_serial", str(serial), "-extfile", x, "-extensions", "x", "-out", c)
    return c, k
CA = ("basicConstraints=critical,CA:TRUE", "keyUsage=critical,keyCertSign")
def leaf(names="DNS:localhost,IP:127.0.0.1"): return (f"subjectAltName={names}", "extendedKeyUsage=serverAuth")
class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    def handle_error(self, request, client_address): pass          # a caller that refuses the certificate just leaves
def serve(cert, respond):
    """respond(method, path, headers, body) -> (status, body); returns the port"""
    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass
        def answer(self):
            sent = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            status, body = respond(self.command, self.path, self.headers, sent)
            self.send_response(status); self.send_header("Content-Length", str(len(body))); self.send_header("Connection", "close"); self.end_headers()
            if self.command != "HEAD": self.wfile.write(body)
            self.close_connection = True
        do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = answer
    s = Server(("127.0.0.1", 0), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(cert[0], cert[1])
    s.socket = ctx.wrap_socket(s.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_address[1]
