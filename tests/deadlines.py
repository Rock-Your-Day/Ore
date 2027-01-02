#!/usr/bin/env python3
"""Time limits against the other side's patience: a web request ends after its limit however slowly the server sends or
reads, and a web server lets go of a caller who sends a request slowly, also inside one encrypted record.
Usage: tests/deadlines.py [TARGET...]      everything runs at the same time, in about 10 seconds"""
import base64, hashlib, os, re, shutil, socket, ssl, subprocess, sys, tempfile, threading, time
from targets import RUN
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = tempfile.mkdtemp(); bad = n = 0; lock = threading.Lock(); work = []
def check(what, ok, seen=""):
    global bad, n
    with lock: n += 1; bad += not ok; print(("ok  " if ok else "BAD ") + what + ("" if ok else f"\n    {seen}"), flush=True)
def go(f, *a): t = threading.Thread(target=f, args=a, daemon=True); t.start(); work.append(t)
def build(t, src, name): out = f"{T}/{name}{'.exe' if 'windows' in t else ''}"; subprocess.run([root + "/tools/ore", "build", "-t", t, "-o", out, root + "/" + src], check=True); return RUN[t] + [out]
subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-pkeyopt", "ec_param_enc:named_curve", "-nodes", "-subj", "/CN=localhost", "-days", "30", "-keyout", T + "/k.pem", "-out", T + "/c.pem"], check=True, capture_output=True)
open(T + "/both.pem", "w").write(open(T + "/k.pem").read() + open(T + "/c.pem").read())
PIN = base64.b64encode(hashlib.sha256(subprocess.run(["openssl", "pkey", "-in", T + "/k.pem", "-pubout", "-outform", "der"], check=True, capture_output=True).stdout).digest()).decode()

# ---- servers that are slow. Each function gets a connection; 'drip' sends bytes one at a time.
def drip(c, data, each=.03):
    for b in data: c.sendall(bytes([b])); time.sleep(each)
def head(c):
    while b"\r\n\r\n" not in c.recv(65536): pass
OK = b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n"
def silent(c): time.sleep(20)
def slow_head(c): head(c); drip(c, b"HTTP/1.1 200 OK\r\nX: " + b"y" * 900)
def slow_body(c): head(c); c.sendall(OK); drip(c, b"y" * 999)
def slow_chunks(c): head(c); c.sendall(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"); drip(c, b"1\r\ny\r\n" * 200)
def reads_slowly(c):
    c.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
    while c.recv(1000): time.sleep(.03)
def in_time(c): head(c); c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\n"); drip(c, b"y" * 10)
def late(c): head(c); time.sleep(1.5); c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
class Secure:
    """TLS with the bytes in between in our hands"""
    def __init__(self, c, **how):
        x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if "server" in how else ssl.PROTOCOL_TLS_CLIENT); self.c = c; self.i, self.o = ssl.MemoryBIO(), ssl.MemoryBIO()
        if "server" in how: x.load_cert_chain(T + "/c.pem", T + "/k.pem")
        else: x.check_hostname = False; x.verify_mode = ssl.CERT_NONE
        self.t = x.wrap_bio(self.i, self.o, server_side="server" in how)
        while True:
            try: self.t.do_handshake(); done = True
            except ssl.SSLWantReadError: done = False
            out = self.o.read()
            if out: (drip if how.get("slow") else socket.socket.sendall)(c, out)
            if done: return
            self.i.write(c.recv(65536))
    def sealed(self, data): self.t.write(data); return self.o.read()
    def read(self):
        while True:
            try: return self.t.read(65536)
            except ssl.SSLWantReadError:
                d = self.c.recv(65536)
                if not d: return b""
                self.i.write(d)
def tls_half_hello(c): c.recv(65536); c.sendall(bytes([22, 3, 3, 0, 90, 2])); time.sleep(20)
def tls_slow_hello(c): Secure(c, server=1, slow=1); time.sleep(20)
def tls_silent(c): s = Secure(c, server=1); s.read(); time.sleep(20)
def tls_slow_record(c): s = Secure(c, server=1); s.read(); drip(c, s.sealed(OK + b"y" * 1000))
def tls_small_records(c): s = Secure(c, server=1); s.read(); c.sendall(s.sealed(OK)); [(c.sendall(s.sealed(b"y")), time.sleep(.03)) for _ in range(999)]
def tls_never_reads(c): Secure(c, server=1); time.sleep(20)
SLOW = [(f, "-", 0) for f in (silent, slow_head, slow_body, slow_chunks)] + [(f, "-", 60000000) for f in (silent, reads_slowly)] + [(f, PIN, 0) for f in (silent, tls_half_hello, tls_slow_hello, tls_silent, tls_slow_record, tls_small_records)] + [(tls_never_reads, PIN, 60000000)]
def serve(f):
    l = socket.create_server(("127.0.0.1", 0))
    def one():
        c = l.accept()[0]; l.close()
        try: f(c)
        except OSError: pass
        c.close()
    threading.Thread(target=one, daemon=True).start(); return l.getsockname()[1]
def ask(prog, ms, port, pin, size=0, host="127.0.0.1"):
    r = subprocess.run(prog + [str(ms), host, str(port), pin] + ([str(size)] if size else []), capture_output=True, text=True, timeout=60)
    return [int(x) for x in r.stdout.split()] if re.fullmatch(r"(-?\d+ ){3}\d+\s*", r.stdout) else [r.stdout + r.stderr]
def over(t, prog, f, pin, size): r = ask(prog, 1000, serve(f), pin, size); check(f"{t}: {f.__name__}{' with a large body' if size else ''}{'' if pin == '-' else ', encrypted'}: over after the limit", len(r) == 4 and r[0] == -11 and 990 <= r[3] < 2500, r)
def fine(t, prog, ms, f, size): r = ask(prog, ms, serve(f), "-"); check(f"{t}: {f.__name__} with a limit of {ms}: a whole answer", r[:3] == [0, 200, size], r)
def full_queue(t, prog):
    l = socket.socket(); l.bind(("127.0.0.1", 0)); l.listen(0); hold = []           # so many wait already that the next one gets no answer
    for _ in range(3): c = socket.socket(); c.setblocking(False); c.connect_ex(l.getsockname()); hold.append(c)
    time.sleep(.1); r = ask(prog, 1000, l.getsockname()[1], "-"); check(f"{t}: a server that does not accept: over after the limit", r[0] == -11 and 990 <= r[3] < 2500, r)
def names(t, prog):
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(("127.0.0.1", 0))
    r = ask(prog, 700, u.getsockname()[1], "name"); check(f"{t}: a silent name server: over after the limit", r[0] == -11 and 690 <= r[3] < 2500, r)
    def answer(): q, a = u.recvfrom(999); q, a = u.recvfrom(999); u.sendto(q[:2] + b"\x81\x80\0\1\0\1\0\0\0\0" + q[12:] + b"\xc0\x0c\0\1\0\1\0\0\0\1\0\4\x01\2\3\4", a)
    threading.Thread(target=answer, daemon=True).start(); r = ask(prog, 3000, u.getsockname()[1], "name"); check(f"{t}: a name server within the limit", r[0] == 0x01020304, r)

# ---- callers that are slow: examples/http.ore gives a request 5 seconds
def server(t, exe, *pem):
    p = subprocess.Popen(exe + ["0", T + "/www", *pem], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); port = int(re.search(r":(\d+)/", p.stdout.readline())[1]); mine = []
    def held(what, f, least=4.9, most=9):
        c = socket.create_connection(("127.0.0.1", port)); c.settimeout(30); a = time.time()
        try: f(c)
        except OSError: pass
        a = time.time() - a; check(f"{t}: {what}{', encrypted' if pem else ''}: let go in time", least <= a < most, f"{a:.1f} s")
    def until_closed(c):
        while c.recv(65536): pass
    def drip_until_closed(c, data):
        c.settimeout(.01)
        for b in data:
            c.sendall(bytes([b])); time.sleep(.05)
            try:
                if not c.recv(999): return
            except TimeoutError: pass
        time.sleep(10)
    R = b"GET /big HTTP/1.1\r\nHost: x\r\nX: " + b"y" * 3000
    def patient(c):            # the limit is for the request: an answer may take longer
        s = Secure(c) if pem else None; R2 = b"GET /big HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n"; c.sendall(s.sealed(R2) if s else R2); got = 0; a = time.time()
        while d := (s.read() if s else c.recv(65536)):
            got += len(d)
            if time.time() - a < 7: time.sleep(.02 if s else .1)
        check(f"{t}: an answer that is read for {time.time() - a:.1f} s{', encrypted' if pem else ''}: whole", got > BIG and time.time() - a > 6, got)
    cases = [("half a request, then silence", lambda c: (c.sendall(R), until_closed(c))), ("a request one byte at a time", lambda c: drip_until_closed(c, R))]
    if pem: cases = [("half a hello, then silence", lambda c: (c.sendall(bytes([22, 3, 1, 2, 0, 1, 0, 1, 252])), until_closed(c))), ("half a record, then silence", lambda c: (c.sendall(Secure(c).sealed(R)[:2000]), until_closed(c))),
                     ("a record one byte at a time", lambda c: drip_until_closed(c, Secure(c).sealed(R))), ("many small records", lambda c: drip_records(Secure(c), R))]
    def drip_records(s, data):
        s.c.settimeout(.01)
        for b in data:
            s.c.sendall(s.sealed(bytes([b]))); time.sleep(.05)
            try:
                if not s.c.recv(999): return
            except TimeoutError: pass
    for what, f in cases: mine.append(threading.Thread(target=held, args=(what, f)))
    def last(): c = socket.create_connection(("127.0.0.1", port)); c.settimeout(30); patient(c)
    if "macos" in t: [(x.start(), x.join()) for x in mine]          # one core there: one caller at a time
    else: [x.start() for x in mine]; [x.join() for x in mine]
    last(); check(f"{t}: the server still runs", p.poll() is None); p.kill()

os.makedirs(T + "/www"); BIG = 60000000; open(T + "/www/big", "wb").write(bytes(BIG))
default = ["x86_avx2 linux", "arm64 linux", "x86_avx2 windows"]
for k, t in enumerate(sys.argv[1:] or [t for t in default if t in RUN]):
    prog = build(t, "tests/net/deadlines.ore", f"client{k}")
    for f, pin, size in SLOW: go(over, t, prog, f, pin, size)
    go(fine, t, prog, 3000, in_time, 10); go(fine, t, prog, 0, late, 2); go(full_queue, t, prog); go(names, t, prog)
    if "windows" not in t: exe = build(t, "examples/http.ore", f"http{k}"); go(server, t, exe); go(server, t, exe, T + "/both.pem")
    [w.join() for w in work]
print(f"{n} checks, {bad} failures"); sys.exit(bad > 0)
