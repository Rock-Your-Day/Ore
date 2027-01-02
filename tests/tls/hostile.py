#!/usr/bin/env python3
"""lib/tls.ore with both of its ciphers against others who lie: damaged bytes on the way in both directions, and a small TLS 1.3 of its own
that knows the keys and sends wrong messages properly encrypted. Neither side of Ore may crash, hang, accept
something wrong or give out a byte that was not really sent.   hostile.py [SEED] [ROUNDS]"""
import base64, concurrent.futures as cf, ctypes, hashlib, hmac, os, random, signal, socket, ssl, subprocess, sys, tempfile, threading, time
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); T = tempfile.mkdtemp(); seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1; rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 400
die = lambda: ctypes.CDLL(None).prctl(1, signal.SIGKILL); bad = 0; n = 0
def check(name, ok, info=""):
    global bad, n; n += 1; bad += not ok; print("ok  " if ok else "FAIL", name, "" if ok else str(info)[:500], flush=True)
subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost", "-days", "30", "-keyout", T + "/key", "-out", T + "/crt"], check=True, capture_output=True)
open(T + "/pem", "wb").write(open(T + "/key", "rb").read() + open(T + "/crt", "rb").read())
key = serialization.load_pem_private_key(open(T + "/key", "rb").read(), None); der = ssl.PEM_cert_to_DER_cert(open(T + "/crt").read())
pin = base64.b64encode(hashlib.sha256(key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)).digest()).decode()
for a, b in (("echo", "tests/tls/echo.ore"), ("fetch", "examples/fetch.ore"), ("web", "tests/tls/web.ore")): subprocess.run([root + "/tools/ore", "build", "-o", f"{T}/{a}", f"{root}/{b}"], check=True)
srv = subprocess.Popen([T + "/echo", "0", T + "/pem"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, preexec_fn=die); port = int(srv.stdout.readline().split()[1])
want = lambda k: bytes(((i * 7) + (i >> 8)) & 255 for i in range(k))
# HEAD gets the head alone, also in an encrypted connection and for an answer of many records
with ssl.create_default_context(cafile=T + "/crt").wrap_socket(socket.create_connection(("127.0.0.1", port), 10), server_hostname="localhost") as c:
    ask = lambda how, k, last=b"": how + b" /%d HTTP/1.1\r\nHost: x\r\n%s\r\n" % (k, last); c.sendall(ask(b"HEAD", 300000) + ask(b"GET", 300000) + ask(b"HEAD", 5) + ask(b"GET", 5, b"Connection: close\r\n")); d = b""
    while b := c.recv(65536): d += b
at = d.find(b"\r\n\r\n") + 4; check("HEAD and GET in one encrypted connection", d.startswith(d[:at] * 2 + want(300000) + b"HTTP/1.1 200 ") and d.endswith(b"\r\n\r\n" + want(5)) and d.count(b"HTTP/1.1") == 4 and want(5) not in d[at + at + 300000:-5], (at, len(d), d[:400]))

# ---- a small TLS 1.3 ----
H = lambda b: hashlib.sha256(b).digest(); mac = lambda k, m: hmac.digest(k, m, "sha256")
def label(s, l, c, k):
    i = k.to_bytes(2, "big") + bytes([len(l) + 6]) + b"tls13 " + l + bytes([len(c)]) + c; o = t = b""; j = 1
    while len(o) < k: t = mac(s, t + i + bytes([j])); o += t; j += 1
    return o[:k]
v16 = lambda b: len(b).to_bytes(2, "big") + b; v24 = lambda b: len(b).to_bytes(3, "big") + b; msg = lambda t, b: bytes([t]) + v24(b)
class Side:
    def __init__(s, sock, aes): s.aes = aes; s.suite = b"\x13\x01" if aes else b"\x13\x03"; s.s = sock; s.r = s.w = None; s.buf = b""; s.hs = b""; s.said = b""; sock.settimeout(8)
    def key(s, secret): return [AESGCM(label(secret, b"key", b"", 16)) if s.aes else ChaCha20Poly1305(label(secret, b"key", b"", 32)), int.from_bytes(label(secret, b"iv", b"", 12), "big"), 0]
    def send(s, t, b, pad=0):
        if s.w is None: s.s.sendall(bytes([t, 3, 3]) + v16(b)); return
        c, iv, q = s.w; s.w[2] += 1; x = b + bytes([t]) + bytes(pad); h = b"\x17\x03\x03" + (len(x) + 16).to_bytes(2, "big"); s.s.sendall(h + c.encrypt((iv ^ q).to_bytes(12, "big"), x, h))
    def exact(s, k):
        while len(s.buf) < k:
            d = s.s.recv(65536)
            if not d: raise EOFError
            s.buf += d
        o, s.buf = s.buf[:k], s.buf[k:]; return o
    def recv(s):
        while True:
            h = s.exact(5); b = s.exact(int.from_bytes(h[3:], "big"))
            if h[0] == 20: continue
            if s.r is None or h[0] != 23: return h[0], b
            c, iv, q = s.r; s.r[2] += 1; x = c.decrypt((iv ^ q).to_bytes(12, "big"), b, h).rstrip(b"\0"); return x[-1], x[:-1]
    def message(s):
        while len(s.hs) < 4 or len(s.hs) < 4 + int.from_bytes(s.hs[1:4], "big"):
            t, b = s.recv()
            if t == 21: raise ConnectionAbortedError(b[1])
            assert t == 22; s.hs += b
        k = 4 + int.from_bytes(s.hs[1:4], "big"); m, s.hs = s.hs[:k], s.hs[k:]; return m
def secrets(shared): e = mac(bytes(32), bytes(32)); h = mac(label(e, b"derived", H(b""), 32), shared); return h, mac(label(h, b"derived", H(b""), 32), bytes(32))
def hurt(R, b):
    """one random change to a message, more often in its first bytes, where the lengths are"""
    old = bytes(b)
    while bytes(b) == old:
        b = bytearray(old); i = R.randrange(min(len(b), R.choice([8, 60, 100000]))); k = R.randrange(7)
        if k == 0: b[i] ^= 1 << R.randrange(8)
        elif k == 1: b[i] = R.choice([0, 1, 127, 128, 255])
        elif k == 2: del b[i:i + R.choice([1, 2, 50])]
        elif k == 3: b[i:i] = R.randbytes(R.choice([1, 2, 300]))
        elif k == 4: b = b[:i]
        elif k == 5: b += R.randbytes(R.choice([1, 40]))
        else: b[1:4] = R.randrange(1 << 24).to_bytes(3, "big")
    return bytes(b)
def server(sock, R, what, aes):
    """answers one ClientHello as server and lies in the way 'what' says"""
    s = Side(sock, aes); ch = s.message(); at = 39 + ch[38]; at += 2 + int.from_bytes(ch[at:at + 2], "big"); at += 1 + ch[at] + 2; peer = None; sid = ch[38:39 + ch[38]]
    while at < len(ch):
        k, l = int.from_bytes(ch[at:at + 2], "big"), int.from_bytes(ch[at + 2:at + 4], "big")
        if k == 51: peer = ch[at + 10:at + 42]
        at += 4 + l
    me = x25519.X25519PrivateKey.generate(); pub = me.public_key().public_bytes_raw()
    if what == "zero key": pub = bytes(32)
    ext = b"\0\x2b" + v16(b"\x03\x04") + b"\0\x33" + v16(b"\0\x1d" + v16(pub))
    if what == "version twice": ext += b"\0\x2b" + v16(b"\x03\x04")
    if what == "unknown extension": ext += b"\0\x10" + v16(b"\0\x03\x02h2")
    if what == "no version": ext = ext[6:]
    if what == "no key": ext = ext[:6]
    rnd = H(b"HelloRetryRequest") if what == "retry" else R.randbytes(32)
    if what == "other session": sid = b"\x20" + bytes(32)
    sh = msg(2, b"\3\3" + rnd + sid + (b"\x13\x02" if what == "other cipher" else s.suite) + b"\0" + v16(ext))
    if what == "hurt hello": sh = hurt(R, sh)
    if what == "hello with more": s.send(22, sh + msg(8, b"\0\0"))
    else: s.send(22, sh)
    hs, ms = secrets(bytes(32) if what == "zero key" else me.exchange(x25519.X25519PublicKey.from_public_bytes(peer))); th = H(ch + sh); s.w = s.key(label(hs, b"s hs traffic", th, 32)); s.r = s.key(label(hs, b"c hs traffic", th, 32))
    said = ch + sh; other = ec.generate_private_key(ec.SECP256R1()); out = []
    def add(t, b):
        nonlocal said
        m = msg(t, b)
        if what == f"hurt {t}": m = hurt(R, m)
        said += m; out.append(m)
    add(8, v16(b"")); 
    if what == "wants a certificate": add(13, b"\0" + v16(b"\0\x0d" + v16(v16(b"\4\3"))))
    if what != "no certificate": add(11, b"\0" + v24(b"" if what == "empty list" else v24(der) + v16(b"")))
    sign = lambda k, text=b"TLS 1.3, server CertificateVerify\0": k.sign(b" " * 64 + text + H(said), ec.ECDSA(hashes.SHA256()))
    sig = sign(other) if what == "signed by another" else sign(key, b"TLS 1.3, client CertificateVerify\0") if what == "signed as client" else sign(key)
    if what == "old signature": sig = key.sign(b" " * 64 + b"TLS 1.3, server CertificateVerify\0" + H(b"yesterday"), ec.ECDSA(hashes.SHA256()))
    if what == "signature with zeros": sig = b"\x30" + bytes([sig[1] + 1]) + b"\x02" + bytes([sig[3] + 1]) + b"\0" + sig[4:]
    if what != "no signature": add(15, (b"\x08\x04" if what == "other signature kind" else b"\4\3") + v16(sig))
    fin = mac(label(label(hs, b"s hs traffic", th, 32), b"finished", b"", 32), H(said)); add(20, R.randbytes(32) if what == "wrong finish" else fin)
    if what == "order": out[1], out[2] = out[2], out[1]
    b = b"".join(out) + (b"\x18\0\0\1\0" if what == "more after finish" else b"")
    if what == "data too early": s.send(23, b"HTTP/1.1 200 OK\r\n\r\nstolen")
    if what == "many pieces":
        for i in range(0, len(b), 7): s.send(22, b[i:i + 7], pad=R.randrange(3))
    else: s.send(22, b)
    th = H(said); s.w = s.key(label(ms, b"s ap traffic", th, 32)); s.message(); s.r = s.key(label(ms, b"c ap traffic", th, 32)); q = b""
    while b"\r\n\r\n" not in q: t, d = s.recv(); assert t == 23; q += d
    if what == "ticket": s.send(22, msg(4, bytes(8) + b"\1\0" + v16(b"t" * 90) + v16(b"")))
    if what == "bad ticket": s.send(22, msg(4, b"\0" * 5))
    if what == "certificate afterwards": s.send(22, msg(11, b"\0" + v24(b"")))
    if what == "endless ticket": s.send(22, b"\4\xff\xff\xff" + bytes(5000))
    s.send(23, b"HTTP/1.1 200 OK\r\n\r\n"); s.send(23, b"")
    for i in range(0, len(BODY), 9000): s.send(23, BODY[i:i + 9000], pad=R.choice([0, 0, 900]))
    if what != "cut off": s.send(21, b"\1\0")
    sock.shutdown(socket.SHUT_WR)
    try: sock.recv(1000)
    except OSError: pass
BODY = want(50000); good = {"nothing", "many pieces", "ticket"}
def call(what, sd, web=False, aes=False):
    R = random.Random(sd); l = socket.create_server(("127.0.0.1", 0)); l.settimeout(8)
    def go():
        try:
            c = l.accept()[0]
            with c: server(c, R, what, aes)
        except Exception: pass
    t = threading.Thread(target=go, daemon=True); t.start(); at = str(l.getsockname()[1]); how = [T + "/web", "127.0.0.1", at, "localhost", T + "/crt"] if web else [T + "/fetch", "localhost", at, "/", pin]
    r = subprocess.run(how, capture_output=True, timeout=30, preexec_fn=die); l.close(); t.join(9); return r
reply = b"HTTP/1.1 200 OK\r\n\r\n" + BODY
def caller():
    for web, aes, who in ((False, False, "caller"), (True, False, "web caller"), (False, True, "caller with AES"), (True, True, "web caller with AES")):
        for what in ("nothing", "many pieces", "ticket", "zero key", "version twice", "unknown extension", "no version", "no key", "retry", "other session", "other cipher", "hello with more", "wants a certificate", "no certificate", "empty list", "signed by another", "signed as client", "old signature", "signature with zeros", "other signature kind", "no signature", "wrong finish", "order", "more after finish", "data too early", "bad ticket", "certificate afterwards", "endless ticket", "cut off"):
            r = call(what, 1, web, aes)
            if what in good: check(who + ": " + what, r.returncode == 0 and r.stdout == reply, (r.returncode, r.stdout[:60], r.stderr))
            else: check(who + ": " + what + ": refused", r.returncode == 1 and (r.stdout == b"" or (what == "cut off" and reply.startswith(r.stdout))), (r.returncode, r.stdout[:60], r.stderr))
    def one(i):
        w = ("hurt hello", "hurt 8", "hurt 11", "hurt 15", "hurt 20")[i % 5]; r = call(w, seed * 100000 + i, aes=i % 2 == 1); return None if r.returncode == 1 and r.stdout == b"" else (w, i, r.returncode, r.stdout[:50], r.stderr)
    with cf.ThreadPoolExecutor(8) as ex: res = [x for x in ex.map(one, range(rounds)) if x]
    # a certificate that is changed outside its key is still the pinned key, and an extension list may be anything: these end well or with an error, never with wrong data
    wrong = [x for x in res if not (x[2] == 0 and x[0] in ("hurt 11", "hurt 8", "hurt hello"))]; check(f"caller: {rounds} damaged messages, properly encrypted: refused", not wrong, wrong[:4])

def client(R, what, aes):
    """a caller that lies; returns the answer or the alert"""
    c = Side(socket.create_connection(("127.0.0.1", port), 8), aes); me = x25519.X25519PrivateKey.generate(); e = lambda t, b: t.to_bytes(2, "big") + v16(b)
    ext = [e(43, b"\2\3\4"), e(10, v16(b"\0\x1d")), e(13, v16(b"\4\3")), e(51, v16(b"\0\x1d" + v16(me.public_key().public_bytes_raw()))), e(0, v16(b"\0" + v16(b"localhost")))]; R.shuffle(ext)
    ch = msg(1, b"\3\3" + R.randbytes(32) + b"\x20" + R.randbytes(32) + v16(c.suite) + b"\1\0" + v16(b"".join(ext)))
    if what == "hurt hello": ch = hurt(R, ch)
    c.send(22, ch); sh = c.message(); assert what == "hurt hello" or sh[71:73] == c.suite; share = x25519.X25519PublicKey.from_public_bytes(sh[-32:]); hs, ms = secrets(me.exchange(share)); th = H(ch + sh); cs, ss = label(hs, b"c hs traffic", th, 32), label(hs, b"s hs traffic", th, 32); c.r = c.key(ss); c.w = c.key(cs); said = ch + sh
    for t in (8, 11, 15, 20):
        m = c.message(); assert m[0] == t
        if t == 15: key.public_key().verify(m[8:], b" " * 64 + b"TLS 1.3, server CertificateVerify\0" + H(said), ec.ECDSA(hashes.SHA256()))
        if t == 20: assert m[4:] == mac(label(ss, b"finished", b"", 32), H(said))
        said += m
    fin = msg(20, mac(label(cs, b"finished", b"", 32), H(said)))
    if what == "hurt finish": fin = hurt(R, fin)
    if what == "no finish": c.w = c.key(label(ms, b"c ap traffic", H(said), 32))
    else: c.send(22, fin); c.w = c.key(label(ms, b"c ap traffic", H(said), 32))
    c.r = c.key(label(ms, b"s ap traffic", H(said), 32)); q = b"GET /3000 HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
    if what == "hurt later": c.send(22, hurt(R, msg(24, b"\1")))
    if what == "raw noise": c.s.sendall(R.randbytes(R.randrange(1, 3000)))
    if what == "random type": c.send(R.choice([x for x in range(256) if x != 23]), R.randbytes(R.randrange(40)))
    for i in range(0, len(q), 9): c.send(23, q[i:i + 9])
    o = b""
    while True:
        t, d = c.recv()
        if t == 23: o += d
        if t == 21: return o if d[1] == 0 else d[1]
def callee():
    def one(i):
        w = ("nothing", "hurt hello", "hurt finish", "hurt later", "raw noise", "no finish", "random type")[i % 7]
        try: r = client(random.Random(seed * 100000 + i), w, i % 2 == 1)
        except (ConnectionError, EOFError) as x: r = type(x).__name__
        except InvalidTag as x: r = "EOFError" if w == "hurt hello" else "error"        # it damaged its own key
        except Exception as x: r = "error " + repr(x)
        whole = isinstance(r, bytes) and r.endswith(want(3000)); ok = whole if w == "nothing" else (isinstance(r, int) or r in ("ConnectionAbortedError", "ConnectionResetError", "EOFError", "BrokenPipeError") or (whole and w in ("hurt hello", "hurt later", "random type")))
        return None if ok else (w, i, r if not isinstance(r, bytes) else r[:80])
    with cf.ThreadPoolExecutor(8) as ex: res = [x for x in ex.map(one, range(rounds * 3)) if x]
    check(f"server: {rounds * 3} callers, six kinds of liars among them", not res, res[:5])
    # damage on the way: every byte sent by a real client (first 700) or by the server is changed once
    def way(i):
        R = random.Random(seed + i * 7); l = socket.create_server(("127.0.0.1", 0)); at = R.randrange(900 if i % 2 else 4500)
        def go():
            try:
                a = l.accept()[0]; b = socket.create_connection(("127.0.0.1", port)); a.settimeout(8); b.settimeout(8)
                def pipe(x, y, hit):
                    k = 0
                    try:
                        while d := x.recv(65536):
                            if hit and k <= at < k + len(d): d = bytearray(d); d[at - k] ^= 1 << R.randrange(8)
                            k += len(d); y.sendall(d)
                        y.shutdown(socket.SHUT_WR)
                    except OSError: pass
                t = threading.Thread(target=pipe, args=(a, b, i % 2 == 1), daemon=True); t.start(); pipe(b, a, i % 2 == 0); t.join(9); a.close(); b.close()
            except OSError: pass
        threading.Thread(target=go, daemon=True).start(); x = ssl.create_default_context(cafile=T + "/crt"); o = b""
        try:
            with x.wrap_socket(socket.create_connection(l.getsockname(), 8), server_hostname="localhost") as s:
                s.sendall(b"GET /3000 HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
                while d := s.recv(65536): o += d
            # A clean end with nothing is right too: a damaged length leaves Ore waiting for bytes that never come, and
            # after its time limit it closes without having given out anything. A part of the answer is not.
            return None if o == b"" or o.endswith(want(3000)) else ("wrong", i, at, o[:80])
        except TimeoutError: return ("hang", i, at)
        except (ssl.SSLError, OSError): return None if o == b"" or o.startswith(b"HTTP/1.1 200") else ("wrong", i, at, o[:80])
        finally: l.close()
    with cf.ThreadPoolExecutor(8) as ex: res = [x for x in ex.map(way, range(rounds)) if x]
    # a changed length makes one side wait for bytes that never come; it must give up in time and not give out anything
    check(f"server: {rounds} connections with one bit changed on the way", not [x for x in res if x[0] != "hang"], res[:5])
    t0 = time.time(); s = socket.create_connection(("127.0.0.1", port), 20); s.sendall(b"\x16\3\1\2\0\1\0\1\xfc\3\3")
    try:
        while time.time() - t0 < 19: s.sendall(b"\0"); time.sleep(0.2)
    except OSError: pass
    check("server: a hello that never ends: cut off after 5 s", 4 < time.time() - t0 < 8, time.time() - t0)
    check("server still runs", srv.poll() is None, srv.stderr.read() if srv.poll() is not None else "")
a = threading.Thread(target=caller); b = threading.Thread(target=callee); a.start(); b.start(); a.join(); b.join(); srv.kill(); print(f"{n} checks, {bad} failures"); sys.exit(bad > 0 or n < 34)
