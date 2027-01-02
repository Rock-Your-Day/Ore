#!/usr/bin/env python3
"""The TCP/IP of bare machines (lib/bare.ore) against the one of Linux, over a cable that loses, repeats,
delays and damages frames, then against hostile frames. Needs root (a TAP interface) and QEMU.
  lossy.py x86|arm cable|load|attack|all [SEED]"""
import ctypes, fcntl, hashlib, os, random, select, socket, struct, subprocess, sys, tempfile, threading, time, http.client
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); arch = sys.argv[1] if len(sys.argv) > 1 else "x86"
part = sys.argv[2] if len(sys.argv) > 2 else "all"; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; rnd = random.Random(seed)
net = 70 + ["x86", "arm"].index(arch) * 4 + ["all", "cable", "load", "attack"].index(part)
HOST, GUEST, name = f"10.{net}.0.1", f"10.{net}.0.2", f"ore{net}".encode(); t = tempfile.mkdtemp()
tap = os.open("/dev/net/tun", os.O_RDWR); fcntl.ioctl(tap, 0x400454ca, struct.pack("16sH22x", name, 0x1002))
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); ad = lambda a: struct.pack("16sH2s4s8x", name, 2, b"\0\0", socket.inet_aton(a))
fcntl.ioctl(s, 0x8916, ad(HOST)); fcntl.ioctl(s, 0x891c, ad("255.255.255.0")); fcntl.ioctl(s, 0x8914, struct.pack("16sH22x", name, 0x43))
cable = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); cable.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 << 20); cable.bind(("127.0.0.1", 0)); A = cable.getsockname()[1]
g = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); g.bind(("127.0.0.1", 0)); B = g.getsockname()[1]; g.close()
subprocess.run([root + "/tools/ore", "build", "-t", "x86_avx2 bare" if arch == "x86" else "arm64 bare", "-o", t + "/web", root + "/tests/net/web.ore"], check=True)
Q = {"x86": "qemu-system-x86_64 -M microvm,isa-serial=on,acpi=off -cpu max -nodefaults -no-user-config -device isa-debug-exit,iobase=0x501,iosize=1", "arm": "qemu-system-aarch64 -M virt -cpu max -nodefaults"}[arch].split()
Q += f"-m 256 -display none -serial stdio -no-reboot -global virtio-mmio.force-legacy=false -netdev dgram,id=n0,local.type=inet,local.host=127.0.0.1,local.port={B},remote.type=inet,remote.host=127.0.0.1,remote.port={A} -device virtio-net-device,netdev=n0,mac=52:54:00:12:34:56".split()
vm = subprocess.Popen(Q + ["-kernel", t + "/web", "-append", f"ip={GUEST}::{HOST}:255.255.255.0 -- 80"], stdout=open(t + "/log", "w"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, preexec_fn=lambda: ctypes.CDLL(None).prctl(1, 9))        # ends with this script
bad = 0; checks = 0
def check(what, ok, seen=""):
    global bad, checks
    checks += 1
    if not ok: bad += 1; print("FAIL", arch, what, str(seen)[:200], open(t + "/log").read()[-300:], flush=True)
loss = [0.0, 0.0, 0.0, 0.0]          # lose, repeat, delay, damage
seen = []; watch = [False]; samples = []; late = []
def bridge():
    r = random.Random(seed)
    def pass_on(f, out):
        x = r.random()
        if x < loss[0]: return
        if r.random() < loss[3] and len(f) > 60: f = bytearray(f); f[r.randrange(14, len(f))] ^= 1 << r.randrange(8); f = bytes(f)
        if r.random() < loss[2]: late.append((time.time() + r.random() * 0.03, f, out)); return
        out(f)
        if r.random() < loss[1]: out(f)
    def to_tap(f):
        try: os.write(tap, f)
        except OSError: pass
    def to_vm(f): cable.sendto(f, ("127.0.0.1", B))
    while True:
        r2, _, _ = select.select([tap, cable], [], [], 0.005)
        if tap in r2:
            f = os.read(tap, 2000)
            if len(samples) < 400: samples.append(f)
            pass_on(f, to_vm)
        if cable in r2:
            f = cable.recv(2000)
            if watch[0]: seen.append(f)
            pass_on(f, to_tap)
        now = time.time()
        for x in [x for x in late if x[0] < now]: late.remove(x); x[2](x[1])
threading.Thread(target=bridge, daemon=True).start()
def ask(method, path, body=None, wait=60):
    c = http.client.HTTPConnection(GUEST, 80, timeout=wait)
    try: c.request(method, path, body); r = c.getresponse(); d = r.read(); return r.status, d
    except Exception as e: return 0, repr(e)
    finally: c.close()
big = lambda n: bytes(((i * 7) + (i >> 8)) & 255 for i in range(n))
for i in range(100):
    if "ready" in open(t + "/log").read(): break
    time.sleep(0.1)
check("starts", "ready 80" in open(t + "/log").read())
check("small", ask("GET", "/") == (200, b"hello from ore\n"))
if part in ("all", "cable"):
    # ---- a good cable, then worse ones ----
    data = rnd.randbytes(1500000); t0 = time.time()
    check("download", ask("GET", "/big?5000000")[1] == big(5000000)); t1 = time.time()
    check("upload", ask("POST", "/echo", data)[1] == data); t2 = time.time()
    print(f"{arch}: 5 MB down in {t1 - t0:.2f} s, 1.5 MB up and down in {t2 - t1:.2f} s", flush=True)
    for l in ([0.02, 0.02, 0.05, 0.01], [0.1, 0.05, 0.1, 0.03]):
        loss[:] = l; t0 = time.time()
        for n in (1, 1459, 1460, 1461, 65535, 65536, 200001): check(f"download {n} {l}", ask("GET", f"/big?{n}")[1] == big(n))
        for n in (1, 1460, 65537, 150000): check(f"upload {n} {l}", ask("POST", "/echo", data[:n])[1] == data[:n])
        print(f"{arch}: with {l[0]:.0%} lost, {l[1]:.0%} twice, {l[2]:.0%} late, {l[3]:.0%} damaged: {time.time() - t0:.1f} s", flush=True)
if part in ("all", "load"):
    loss[:] = [0.0] * 4
    out = [];
    def one(i): out.append(ask("GET", f"/big?{1000 * i}")[1] == big(1000 * i))
    ts = [threading.Thread(target=one, args=(i,)) for i in range(60)]; [x.start() for x in ts]; [x.join() for x in ts]; check("60 at once", out == [True] * 60, out)
    for i in range(200):
        c = socket.create_connection((GUEST, 80), 5); k = i % 4
        if k == 0: c.sendall(b"GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n"); assert b"hello" in c.recv(999)
        if k == 1: c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, b"\1\0\0\0\0\0\0\0")
        if k == 2: c.sendall(b"GET /big?100000 HTTP/1.1\r\nHost: x\r\n\r\n"); c.recv(10)
        c.close()
    check("after 200 connections of all kinds", ask("GET", "/")[0] == 200)
    c = socket.create_connection((GUEST, 80)); c.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096); c.sendall(b"GET /big?300000 HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n"); time.sleep(1.2)
    d = b""
    while True:
        x = c.recv(3000)
        if not x: break
        d += x
        if len(d) < 30000: time.sleep(0.02)
    c.close(); check("a slow reader", d.endswith(big(300000)), len(d))
    c = socket.create_connection((GUEST, 80)); c.sendall(b"GET /slow HTTP/1.1\r\nHost: x\r\n\r\n"); d = c.recv(999); c.close(); check("busy for a while", b"hello" in d)
    try: socket.create_connection((GUEST, 81), 3); check("closed port", False)
    except ConnectionRefusedError: check("closed port", True)
if part in ("all", "attack"):
    # ---- frames made by hand ----
    G = bytes.fromhex("525400123456"); H = open(f"/sys/class/net/{name.decode()}/address").read().strip(); H = bytes.fromhex(H.replace(":", ""))
    def cs(b):
        b += b"\0" * (len(b) & 1); x = sum(struct.unpack(f"!{len(b) // 2}H", b))
        while x >> 16: x = (x & 65535) + (x >> 16)
        return 65535 - x
    def frame(src, sport, seq, ack, flags, data=b"", opt=b"", wnd=65535, dport=80, frag=0, proto=6):
        a, b = socket.inet_aton(src), socket.inet_aton(GUEST); p = struct.pack("!HHIIBBHHH", sport, dport, seq & 0xffffffff, ack & 0xffffffff, (20 + len(opt)) // 4 << 4, flags, wnd, 0, 0) + opt + data
        p = p[:16] + struct.pack("!H", cs(a + b + struct.pack("!HH", 6, len(p)) + p)) + p[18:]; i = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(p), 0, frag, 64, proto, 0, a, b)
        return G + H + b"\x08\0" + i[:10] + struct.pack("!H", cs(i)) + i[12:] + p
    def put(f): cable.sendto(f, ("127.0.0.1", B))
    def replies(sport, wait=0.4):
        time.sleep(wait); r = []
        for f in seen:
            if len(f) >= 54 and f[12:14] == b"\x08\0" and f[23] == 6 and f[36:38] == struct.pack("!H", sport): r.append((*struct.unpack("!II", f[38:46]), f[47], f[54:14 + struct.unpack("!H", f[16:18])[0]]))
        seen.clear(); return r
    F = f"10.{net}.0.99"; watch[0] = True; port = [2000]
    def shake():
        port[0] += 1; put(frame(F, port[0], 1000, 0, 2)); r = replies(port[0]); assert r and r[0][2] == 18, r
        put(frame(F, port[0], 1001, r[0][0] + 1, 16)); return port[0], 1001, r[0][0] + 1
    p, sq, ak = shake(); r = replies(p); check("silent after the handshake", r == [], r)
    put(frame(F, p, sq + 5, ak, 4)); r = replies(p); check("a reset at the wrong place is only questioned", len(r) == 1 and r[0][2] == 16, r)
    put(frame(F, p, sq, ak, 2)); r = replies(p); check("a new start inside a connection is only questioned", len(r) == 1 and r[0][2] == 16, r)
    put(frame(F, p, sq, ak + 5000, 16)); r = replies(p); check("confirming what was never sent", len(r) == 1 and r[0][2] == 16, r)
    q = b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"; put(frame(F, p, sq + 9, ak, 24, q[9:])); r = replies(p); check("a gap is reported", r and r[0][1] == sq, r)
    put(frame(F, p, sq, ak, 24, q[:5])); put(frame(F, p, sq, ak, 24, q)); r = replies(p)
    check("overlapping pieces", b"hello" in b"".join(x[3] for x in r), r); put(frame(F, p, sq + len(q), ak, 4)); replies(p)
    put(frame(F, 1999, 5, 777, 16)); r = replies(1999); check("no connection without a true first number", len(r) == 1 and r[0][2] == 4, r)
    n0 = time.time()
    for i in range(20000): put(frame(f"10.{net}.{1 + i % 200}.{i % 251 + 1}", 1024 + i % 60000, i * 7919, 0, 2))
    check("answers during a flood of 20000 half-open connections", ask("GET", "/")[0] == 200); print(f"{arch}: flood answered after {time.time() - n0:.1f} s", flush=True)
    for o in (b"\2\4\0\0", b"\2\0\0\0", b"\2\1\1\1", b"\xff" * 40, b"\2\4\xff\xff", b"\1" * 40, b"\3\3\7\0", b"\2" * 4, b"\0" * 8): put(frame(F, 2500, 1, 0, 2, opt=o))
    r = replies(2500); check("odd options", len(r) >= 8, len(r))
    base = [f for f in samples if len(f) >= 42] + [frame(F, rnd.randrange(1, 65536), rnd.getrandbits(32), rnd.getrandbits(32), rnd.randrange(256), rnd.randbytes(rnd.randrange(60))) for _ in range(300)]
    for i in range(30000):
        f = bytearray(rnd.choice(base)); k = rnd.randrange(6)
        if k == 0: f = f[:rnd.randrange(1, len(f) + 1)]        # an empty one would end the cable in QEMU
        elif k == 1: f += rnd.randbytes(rnd.randrange(1, 1514 - len(f))) if len(f) < 1500 else b""
        elif k == 5: f = bytearray(frame(F, rnd.choice((2000, 2001, 80, 0)), rnd.choice((0, 1, 2 ** 31, 2 ** 32 - 1, sq)), rnd.choice((0, ak, 2 ** 31)), rnd.randrange(256), rnd.randbytes(rnd.choice((0, 1, 1460))), rnd.randbytes(4 * rnd.randrange(10)), rnd.choice((0, 1, 65535))))
        else:
            for _ in range(rnd.randrange(1, 5)): f[rnd.randrange(len(f))] = rnd.randrange(256)
            if k == 3 and len(f) >= 54: f[24:26] = b"\0\0"; f[24:26] = struct.pack("!H", cs(bytes(f[14:34])))        # header checksum right again
            if k == 4 and len(f) >= 54: f[0:6] = G; f[12:14] = b"\x08\0"; f[14] = 0x45; f[16:18] = struct.pack("!H", len(f) - 14); f[20:22] = b"\0\0"; f[23] = 6; f[30:34] = socket.inet_aton(GUEST); f[24:26] = b"\0\0"; f[24:26] = struct.pack("!H", cs(bytes(f[14:34]))); f[50:52] = b"\0\0"; f[50:52] = struct.pack("!H", cs(bytes(f[26:34]) + struct.pack("!HH", 6, len(f) - 34) + bytes(f[34:])))
        try: put(bytes(f))
        except OSError: pass
        if i % 200 == 199: time.sleep(0.01)
    time.sleep(0.5); n0 = time.time(); x = ask("GET", "/big?100000"); check("answers after 30000 damaged frames", x[1] == big(100000), (time.time() - n0, x[0], len(x[1]), x[1][:80]))
check("still running", vm.poll() is None, vm.poll()); vm.kill(); vm.wait()
print(f"{arch} {part}: {checks} checks, {bad} failures"); sys.exit(bad > 0)
