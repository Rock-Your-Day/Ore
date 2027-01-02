#!/usr/bin/env python3
"""examples/gateway in front of stand-in servers and of the real examples store and search: what goes through, what must not,
what happens when a server is gone, and a wrong configuration.  gateway.py [SEED]"""
import http.client, http.server, json, os, random, shutil, socket, ssl, subprocess, sys, threading, time
from _common import T, build, check, done, start
seed = int(sys.argv[1]) if len(sys.argv) > 1 else int(time.time()); rnd = random.Random(seed); print("seed", seed)
program = build("gateway", None, "-H", "2000000000"); token = "gate-token-0123456789"; open(T + "/token", "w").write(token + "\n")
subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost", "-keyout", T + "/k.pem", "-out", T + "/c.pem"], check=True, capture_output=True)
open(T + "/server.pem", "w").write(open(T + "/k.pem").read() + open(T + "/c.pem").read())
class Backend:
    """answers with what it was asked, or as 'say' tells it"""
    def __init__(self, name, port=0):
        me = self; self.name = name; self.seen = []; self.say = None
        class H(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *a): pass
            def do(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0))); me.seen.append((self.command, self.path, self.headers, body))
                if me.say: return me.say(self, body)
                data = json.dumps({"by": name, "method": self.command, "path": self.path, "body": body.decode("latin-1")}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("X-By", name); self.send_header("Content-Length", str(len(data))); self.end_headers()
                if self.command != "HEAD": self.wfile.write(data)
            do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do
        self.s = http.server.ThreadingHTTPServer(("127.0.0.1", port), H); self.s.daemon_threads = True; self.s.handle_error = lambda *a: None; self.port = self.s.server_port; self.at = f"127.0.0.1:{self.port}"; threading.Thread(target=self.s.serve_forever, kwargs={"poll_interval": .02}, daemon=True).start()
    def stop(self): self.s.shutdown(); self.s.server_close()
class Gate:
    def __init__(self, config, name="gate.json"):
        open(f"{T}/{name}", "w").write(json.dumps(config)); self.p = start([program, name], cwd=T, stdout=open(f"{T}/{name}.log", "w"), stderr=subprocess.STDOUT); self.file = f"{T}/{name}.log"; self.port = None; end = time.time() + 20
        while time.time() < end and not self.port:
            for l in self.log():
                if l.startswith("gateway on"): self.port = int(l.split(":")[2].split("/")[0]); self.tls = l.startswith("gateway on https")
            time.sleep(.01)
    def log(self): return open(self.file).read().split("\n")
    def connect(self):
        if not self.tls: return http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        return http.client.HTTPSConnection("localhost", self.port, timeout=30, context=ssl.create_default_context(cafile=T + "/c.pem"))
    def ask(self, method, path, body=None, head={}):
        c = self.connect()
        try: c.request(method, path, body, head); r = c.getresponse(); return r.status, r.headers, r.read()
        finally: c.close()
    def raw(self, text):
        with socket.create_connection(("127.0.0.1", self.port), 10) as c:
            c.sendall(text if isinstance(text, bytes) else text.encode()); c.shutdown(socket.SHUT_WR); out = b""
            while True:
                b = c.recv(65536)
                if not b: return out
                out += b
    def stop(self): self.p.kill(); self.p.wait()
a, b, c, d = Backend("a"), Backend("b"), Backend("c"), Backend("d")
config = {"port": 0, "certificate": "server.pem", "limit": 1000000, "routes": [{"path": "/", "to": [a.at]}, {"path": "/api/", "to": [b.at], "strip": True}, {"path": "/api/v2/", "to": [c.at]}, {"path": "/closed/", "to": [d.at], "token_file": "token", "strip": True, "seconds": 1}]}
g = Gate(config); by = lambda r: (r[0], json.loads(r[2])["by"], json.loads(r[2])["path"])

# ---- routes and what goes through ----
got = [by(g.ask("GET", p)) for p in ("/", "/x/y?q=1&r=%20", "/api", "/api/", "/api/x?y", "/api/v2/z", "/api/v2", "/apiary")]
check("the longest path decides; 'strip' takes it away", got == [(200, "a", "/"), (200, "a", "/x/y?q=1&r=%20"), (200, "b", "/"), (200, "b", "/"), (200, "b", "/x?y"), (200, "c", "/api/v2/z"), (200, "c", "/api/v2"), (200, "a", "/apiary")], got)
wrong = []
for i in range(60):
    m = rnd.choice(["POST", "PUT", "PATCH", "DELETE"]); body = rnd.randbytes(rnd.choice([0, 1, 1000, 16384, 300000])); s, h, out = g.ask(m, "/x", body); seen = a.seen[-1]
    if s != 200 or seen[0] != m or seen[3] != body or json.loads(out)["body"].encode("latin-1") != body: wrong.append((m, len(body), s))
check("bodies of every size and kind, both ways", not wrong, wrong[:3])
s, h, out = g.ask("HEAD", "/abc"); check("HEAD", s == 200 and out == b"" and int(h["Content-Length"]) > 30 and a.seen[-1][0] == "HEAD")
g.ask("GET", "/", head={"X-Mine": "1", "Cookie": "a=b; c=d", "Accept-Language": "de", "Authorization": "Basic eA==", "Connection": "x-hop, close", "X-Hop": "no", "Keep-Alive": "5", "TE": "trailers", "Proxy-Authorization": "no", "Forwarded": "for=evil", "X-Forwarded-For": "1.2.3.4", "x-forwarded-proto": "evil", "X-Real-IP": "1.2.3.4", "X-Forwarded-Host": "evil"}); h = a.seen[-1][2]
check("headers of the message go on", (h["X-Mine"], h["Cookie"], h["Accept-Language"], h["Authorization"]) == ("1", "a=b; c=d", "de", "Basic eA=="), h)
check("those of the connection, and those that only a gateway may say, do not", all(k not in h for k in ("X-Hop", "Keep-Alive", "TE", "Proxy-Authorization", "Forwarded", "X-Forwarded-For", "X-Real-IP")) and h.get_all("X-Forwarded-Proto") == ["https"] and h.get_all("X-Forwarded-Host") == [f"localhost:{g.port}"] and h.get_all("Host") == [a.at] and "x-hop" not in str(h).lower(), h)
def echo_header(h, body):
    h.send_response(200); h.send_header("X-Echo", h.headers.get("X-Bytes", "")); h.send_header("Content-Length", "0"); h.end_headers()
a.say = echo_header
octets = bytes(range(128, 256))
s, h, _ = g.ask("GET", "/", head={"X-Bytes": octets})
# Python's HTTP library maps each header byte to the corresponding Latin-1 character.
forwarded = a.seen[-1][2].get("X-Bytes", "").encode("latin-1")
echoed = h.get("X-Echo", "").encode("latin-1")
check("header bytes survive both directions", s == 200 and forwarded == echoed == octets, (s, forwarded, echoed))
def special(h, body):
    h.send_response(int(h.path[1:4])); h.send_header("Set-Cookie", "one=1"); h.send_header("Set-Cookie", "two=2"); h.send_header("Location", "/there"); h.send_header("Connection", "x-inner"); h.send_header("X-Inner", "no"); h.send_header("Content-Length", "0"); h.end_headers()
a.say = special; wrong = []
for status in (200, 201, 301, 302, 303, 304, 307, 400, 401, 403, 404, 409, 412, 418, 429, 451, 500, 502, 503, 599):
    s, h, out = g.ask("GET", f"/{status}")
    if s != status or h.get_all("Set-Cookie") != ["one=1", "two=2"] or h["Location"] != "/there" or "X-Inner" in h or out: wrong.append((status, s, dict(h)))
check("every status and its headers come back", not wrong, wrong[:2])
def chunks(h, body):
    h.send_response(200); h.send_header("Transfer-Encoding", "chunked"); h.send_header("Content-Type", "text/x"); h.end_headers()
    for i in range(50): d = bytes([65 + i % 26]) * (i * 37 + 1); h.wfile.write(b"%x\r\n" % len(d) + d + b"\r\n")
    h.wfile.write(b"0\r\n\r\n")
a.say = chunks; s, h, out = g.ask("GET", "/"); check("an answer in chunks", s == 200 and out == b"".join(bytes([65 + i % 26]) * (i * 37 + 1) for i in range(50)) and h["Content-Type"] == "text/x" and h["Content-Length"] == str(len(out)))
a.say = None; conn = g.connect(); got = []
for i in range(30): conn.request("GET", f"/{i}"); r = conn.getresponse(); got.append(json.loads(r.read())["path"])
conn.close(); check("30 requests on one connection", got == [f"/{i}" for i in range(30)])

# ---- what must not go through ----
before = [len(x.seen) for x in (a, b, c, d)]
paths = ("/api/../closed/x", "/x/..", "/./x", "/api/%2e%2e/closed/", "/api/.%2E/closed/", "/api/..%2fclosed/", "/api/%2e%2e%2fclosed/", "/api/..\\closed/", "/api/..%5cclosed/", "/%00", "/%", "/%zz", "/x/.", "/x/..;/closed/", "/x/.;a=b/y", "/x#/../closed/", "//closed/x", "/%63losed/x", "/closed%2Fx", "/closed;a/x", "/\\closed/x", "/;a/closed/x", "/%2fclosed", "/%5cclosed/", "/x//../closed/", "/api/v2;/x")
got = [g.ask("GET", p)[0] for p in paths]; check("paths that could lead out of a route: 400", got == [400] * len(paths), list(zip(paths, got)))
check("names with dots are fine", [g.ask("GET", p)[0] for p in ("/..x", "/x..", "/.well-known/x", "/a...b", "/%2e%2ex", "/a//b;c=d", "/a%2Fb")] == [200] * 7 and a.seen[-1][1] == "/a%2Fb"); before[0] += 7
check("a body that is too big: 413", g.ask("POST", "/", b"x" * 1000001)[0] == 413)
auth = lambda t: {"Authorization": t}
got = [g.ask("GET", "/closed/x", head=h)[0] for h in ({}, auth(token), auth("Bearer " + token[:-1]), auth("Bearer " + token + "x"), auth("Basic " + token), auth("Bearer " + "x" * len(token)))]; check("a route with a token: 401 without it", got == [401] * 6, got)
check("nothing of all that reached a server", [len(x.seen) for x in (a, b, c, d)] == before, before)
s, h, out = g.ask("GET", "/closed/x", head=auth("Bearer " + token)); check("with the token it goes through, without the token", s == 200 and d.seen[-1][1] == "/x" and "Authorization" not in d.seen[-1][2])
# a token for a part of a server whose other parts are open: no spelling of the path gets around it
part = Gate({"port": 0, "log": False, "routes": [{"path": "/", "to": [d.at]}, {"path": "/admin/", "to": [d.at], "token_file": "token"}]}, "part.json"); d.seen.clear(); got = {}
from urllib.parse import unquote
pieces = ["/", "//", "/", "\\", "%2f", "%2F", "%5c", ";x", ";", ".", "%2e", "..", "%2e%2e", "a", "%61", "%41", "x", "?", "#", "%3b", "%23", "%25", "%252e", "admin", "admin", "/admin", "/admin/", "%61dmin", "adm%69n", "/admi", "n/"]
for i in range(1500): p = "/" + "".join(rnd.choices(pieces, k=rnd.randint(1, 5))); got[part.ask("GET", p)[0]] = got.get(part.ask("GET", p)[0], 0) + 1
def generous(p):
    """the path as a server would see it that does everything one server or another is known to do"""
    p = unquote(p.split("?")[0].split("#")[0]).replace("\\", "/"); out = []
    for s in p.split("/"):
        s = s.split(";")[0]
        if s == "..": out = out[:-1]
        elif s not in ("", "."): out.append(s)
    return out
check("a token for a part of a server: no spelling of its path gets around it", got.get(200, 0) > 100 and got.get(401, 0) > 10 and got.get(400, 0) > 100 and not [x[1] for x in d.seen if generous(x[1])[:1] == ["admin"]], (got, [x[1] for x in d.seen if generous(x[1])[:1] == ["admin"]][:5])); part.stop()
plain = Gate({"port": 0, "routes": [{"path": "/api/", "to": [b.at]}]}, "plain.json"); check("a path without a route: 404", plain.ask("GET", "/x")[0] == 404 and plain.ask("GET", "/api/")[0] == 200 and b.seen[-1][2]["X-Forwarded-Proto"] == "http")
n = len(b.seen); wrong = []
for text in ("GET /api/ HTTP/1.1\r\nHost: x\r\nX: a\nX-Forwarded-For: b\r\n\r\n", "GET /api/ HTTP/1.1\r\nHost: x\r\nX: a\rX-Forwarded-For: b\r\n\r\n", "GET /api/ HTTP/1.1\r\nHost: x\r\nX: a\0b\r\n\r\n", "GET /api/ HTTP/1.1\r\n\r\n", "GET /api/ HTTP/1.1\r\nHost: x\r\nHost: y\r\n\r\n", "GET /api/ HTTP/1.1\r\nHost: x\r\nContent-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n", "POST /api/ HTTP/1.1\r\nHost: x\r\nContent-Length: 5\r\nContent-Length: 6\r\n\r\nhello", "POST /api/ HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n", "GET /api/ HTTP/1.1\r\nHost: x\r\n X: folded\r\n\r\n", "GET /api/ HTTP/1.1\r\nHost: x\r\nX : space\r\n\r\n", "POST /api/ HTTP/1.1\r\nHost: x\r\nContent-Length: +5\r\n\r\nhello", "GET http://other/api/ HTTP/1.1\r\nHost: x\r\n\r\n", "TRACE /api/ HTTP/1.1\r\nHost: x\r\n\r\n", "GET /api/ HTTP/1.1\r\nHost: x\r\nContent-Length: 2\r\n\r\nhi", "GET /api/x\x01y HTTP/1.1\r\nHost: x\r\n\r\n"):
    out = plain.raw(text)
    if b" 200 " in out[:20] or len(b.seen) != n: wrong.append((text, out[:60], len(b.seen) - n)); n = len(b.seen)
check("requests that two servers could understand differently are refused", not wrong, wrong[:3])
plain.raw(b"GET /api/\x1b[31m HTTP/1.1\r\nHost: x\r\n\r\n")
for i in range(60): plain.raw(rnd.choice([b"", b"GET /api/ HTTP/1.1\r\n"]) + rnd.randbytes(rnd.randrange(1, 200)) + b"\r\n\r\n")
check("nonsense on 60 connections, and it still works", plain.ask("GET", "/api/")[0] == 200 and "\x1b" not in "".join(plain.log())); plain.stop()

check("too long a path: 400 or 414", g.ask("GET", "/" + "x" * 9000)[0] in (400, 414) and g.ask("GET", "/" + "x" * 8000)[0] == 200)

# ---- servers that fail ----
def late(h, body): time.sleep(1.6); h.send_response(200); h.send_header("Content-Length", "0"); h.end_headers()
d.say = late; t = time.time(); s = g.ask("GET", "/closed/", head=auth("Bearer " + token))[0]; check("a server that takes too long: 504 after its time", s == 504 and .9 < time.time() - t < 1.6, (s, time.time() - t)); g.stop()
def cut(h, body): h.connection.close()
def strange(h, body): h.wfile.write(b"SSH-2.0\r\n\r\n"); h.close_connection = True
def smuggle(h, body): h.wfile.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nTransfer-Encoding: chunked\r\n\r\nhi"); h.close_connection = True
two = Gate({"port": 0, "routes": [{"path": "/", "to": [a.at, b.at]}, {"path": "/none/", "to": ["127.0.0.1:1"]}]}, "two.json"); a.seen.clear(); b.seen.clear(); a.say = b.say = None
got = {json.loads(two.ask("GET", "/")[2])["by"] for _ in range(40)}; check("two servers share the work", got == {"a", "b"}, got)
wrong = []
for bad_ in (cut, strange, smuggle):
    a.say = bad_; a.seen.clear(); b.seen.clear(); got = [two.ask("GET", "/")[0] for _ in range(12)]; posts = [two.ask("POST", "/", b"once")[0] for _ in range(12)]; asked = [x for x in a.seen + b.seen if x[0] == "POST"]
    if got != [200] * 12 or len(asked) != 12 or sorted(set(posts)) != [200, 502] or posts.count(502) != sum(x[0] == "POST" for x in a.seen): wrong.append((bad_.__name__, got, posts, len(asked)))
check("one gives no proper answer: reading goes to the other, a change is never sent twice", not wrong, wrong); a.stop(); a.say = None; b.seen.clear()
got = [two.ask(m, "/", b"x" if m == "POST" else None)[0] for m in ("GET", "POST") * 20]; check("one is gone: nobody notices", got == [200] * 40 and len(b.seen) == 40, got)
a = Backend("a", a.port); time.sleep(2.1); got = {json.loads(two.ask("GET", "/")[2])["by"] for _ in range(40)}; check("and it is used again when it is back", got == {"a", "b"}, got)
check("no server at all: 502", two.ask("GET", "/none/")[0] == 502); wrong = []
def many(k):
    for i in range(40):
        s, h, out = two.ask("POST", f"/{k}/{i}", f"{k}-{i}" * 50)
        if s != 200 or json.loads(out)["path"] != f"/{k}/{i}" or json.loads(out)["body"] != f"{k}-{i}" * 50: wrong.append((k, i, s))
t = [threading.Thread(target=many, args=(k,)) for k in range(8)]; [x.start() for x in t]; [x.join() for x in t]; check("8 clients at once: everyone gets their own answer", not wrong, wrong[:3])
log = [l.split() for l in two.log() if l.startswith("POST /3/")]; check("a line for every request", len(log) == 40 and all(l[2] == "200" and l[4] == "bytes" and l[6] == "ms" and l[7] in (a.at, b.at) for l in log), log[:2]); two.stop()

# ---- in front of the real examples ----
store = build("store", None, "-H", "1000000000"); search = build("search", None, "-H", "1000000000"); os.makedirs(T + "/data", exist_ok=True); key = "store-token-0123456789"; open(T + "/key", "w").write(key); open(T + "/doc.md", "w").write("# Title\nzebra <b>crossing</b>\n")
one = start([store, "0", T + "/data", T + "/key"], stdout=subprocess.PIPE, text=True); other = start([search, "0", T + "/doc.md"], stdout=subprocess.PIPE, text=True); ports = [x.stdout.readline().split(":")[2].split("/")[0] for x in (one, other)]
g = Gate({"port": 0, "certificate": "server.pem", "log": False, "routes": [{"path": "/store/", "to": ["127.0.0.1:" + ports[0]], "strip": True}, {"path": "/", "to": ["localhost:" + ports[1]]}]}, "real.json"); H = auth("Bearer " + key); body = rnd.randbytes(500000)
check("store over HTTPS", g.ask("PUT", "/store/kv/a%2Fb", body, H)[0] == 201 and g.ask("GET", "/store/kv/a%2Fb", head=H)[2] == body and g.ask("PUT", "/store/kv/a%2Fb", b"", {**H, "If-Match": '"9"'})[0] == 412 and g.ask("GET", "/store/stats")[0] == 401)
s, h, out = g.ask("GET", "/?q=zebra"); check("search over HTTPS, with its page and its rules for the browser", s == 200 and b"<mark>zebra</mark>" in out and "default-src 'none'" in h["Content-Security-Policy"] and h.get_all("X-Content-Type-Options") == ["nosniff"]); check("no log if none is wanted", [l for l in g.log() if l and not l.startswith(("note:", "gateway on"))] == [], g.log())
g.stop(); [x.kill() for x in (one, other)]

# ---- the configuration ----
R = [{"path": "/", "to": ["127.0.0.1:1"]}]
for what, config, want in (("fine", {"port": 1, "routes": R}, "good: 1 routes, 1 backends"), ("no port", {"routes": R}, "'port' is missing"), ("port too big", {"port": 65536, "routes": R}, "not a number that is possible here: port"), ("port as text", {"port": "80", "routes": R}, "possible here: port"), ("half a port", {"port": 1.5, "routes": R}, "possible here: port"), ("no routes", {"port": 1}, "'routes' is missing"), ("misspelt", {"port": 1, "certifcate": "x", "routes": R}, "unknown field: certifcate"), ("misspelt in a route", {"port": 1, "routes": [{**R[0], "token": "x"}]}, "unknown field: token"), ("path", {"port": 1, "routes": [{"path": "x", "to": ["a:1"]}]}, "starts and ends with '/': x"), ("no end of path", {"port": 1, "routes": [{"path": "/x", "to": ["a:1"]}]}, "starts and ends with '/': /x"), ("twice", {"port": 1, "routes": R + R}, "two routes with the same path"), ("no backend", {"port": 1, "routes": [{"path": "/"}]}, "a route without"), ("backend", {"port": 1, "routes": [{"path": "/", "to": ["http://x"]}]}, "HOST:PORT: http://x"), ("token", {"port": 1, "routes": [{**R[0], "token_file": "none"}]}, "16 characters or more: none"), ("certificate", {"port": 1, "certificate": "none", "routes": R}, "certificate: "), ("address", {"port": 1, "address": "here", "routes": R}, "not an address: here"), ("strip", {"port": 1, "routes": [{**R[0], "strip": "yes"}]}, "true or false: strip"), ("a list", [], "an object"), ("seconds", {"port": 1, "routes": [{**R[0], "seconds": 0}]}, "possible here: seconds")):
    open(T + "/x.json", "w").write(json.dumps(config)); r = subprocess.run([program, "-check", "x.json"], cwd=T, capture_output=True, text=True, timeout=20); check(f"configuration: {what}", (r.returncode == 0) == (what == "fine") and want in r.stdout + r.stderr, r)
open(T + "/x.json", "w").write("{"); r = [subprocess.run([program, *x], cwd=T, capture_output=True, text=True, timeout=20) for x in (["x.json"], ["none.json"], [], ["a", "b"])]; check("no JSON, no file, no name", [x.returncode for x in r] == [2] * 4 and "is not JSON" in r[0].stderr and "cannot be read" in r[1].stderr and "usage" in r[2].stderr, r)
done()
