#!/usr/bin/env python3
"""Programs on machines without an operating system: faults, sizes of machines, clock, disks, calls to
other machines, idle time, encryption. Usage: machine.py [x86|old|arm ...]"""
import concurrent.futures as cf, ctypes, os, random, re, select, signal, socket, ssl, subprocess, sys, tempfile, threading, time
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); t = tempfile.mkdtemp()
Q = {"x86": "qemu-system-x86_64 -M microvm,isa-serial=on,acpi=off -cpu max -nodefaults -no-user-config -device isa-debug-exit,iobase=0x501,iosize=1",
     "arm": "qemu-system-aarch64 -M virt -cpu max -nodefaults"}
Q["old"] = Q["x86"].replace("-cpu max", "-cpu core2duo"); TARGET = {"x86": "x86_avx2 bare", "old": "x86_sse2 bare", "arm": "arm64 bare"}        # an x86 processor of 2006
END = " -display none -serial stdio -no-reboot -global virtio-mmio.force-legacy=false"
NET = " -netdev user,id=n0{} -device virtio-net-device,netdev=n0"; IP = "ip=10.0.2.15::10.0.2.2:255.255.255.0 -- "
bad = checks = 0; lock = threading.Lock()
def check(what, ok, seen=""):
    global bad, checks
    with lock:
        checks += 1
        if not ok: bad += 1; print("FAIL", what, repr(seen)[:400], flush=True)
def build(a, name):
    subprocess.run([root + "/tools/ore", "build", "-t", TARGET[a], "-o", f"{t}/{name}-{a}", f"{root}/tests/{'tls' if name == 'echo' else 'net'}/{name}.ore"], check=True)
def boot(a, name, line, more="-m 256 -smp 4"):
    try: r = subprocess.run((Q[a] + END + " " + more + f" -kernel {t}/{name}-{a}").split() + ["-append", line], capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
    except subprocess.TimeoutExpired as e: return f"no end after 30 seconds: {e.stdout}"
    return (r.stdout + r.stderr).decode(errors="replace").replace("\r", "")
FAULT = {1: "address 0x0,", 2: "address 0x8,", 3: r"address 0x[1-9a-f]", 4: r"address 0x40\d*000,", 5: "address 0x700000000000,", 6: "stack overflow in deep line", 7: "stack overflow in", 8: "address 0x0,"}
def fault(a, k): o = boot(a, "faults", f"-- {k}"); check(f"{a} fault {k}", re.search(FAULT[k], o) and "end" not in o, o)
def size(a, m): o = boot(a, "faults", "-- 9", m); ms = re.search(r"(\d+) ms", o); check(f"{a} {m}", ms and int(ms[1]) == 1500 and "end" in o, o)
def disk(a):
    d = random.Random(5).randbytes(20000000); p = f"{t}/image-{a}"; open(p, "wb").write(d + b"x" * 512); w = lambda b: (lambda h: h - 2 ** 64 if h >> 63 else h)(hashed(b))
    o = boot(a, "disk", "-- ", f"-m 256 -smp 2 -drive file={p},format=raw,if=none,id=d0,readonly=on -device virtio-blk-device,drive=d0")
    check(f"{a} disk", o == f"20000768\n20000000 {w(d)}\n{w(b''.join(d[k * 40099:k * 40099 + 700] for k in range(200)))}\n-30\n-2\n-2\n", o)
def hashed(b):
    h = 0
    for i in range(0, len(b), 4096):                     # in blocks, to keep the numbers small
        v = 0
        for c in b[i:i + 4096]: v = (v * 31 + c) & (2 ** 64 - 1)
        h = (h * pow(31, len(b[i:i + 4096]), 2 ** 64) + v) & (2 ** 64 - 1)
    return h
def echo(l):
    def one(c):
        while True:
            d = c.recv(65536)
            if not d: break
            c.sendall(d)
        c.close()
    while True: threading.Thread(target=one, args=(l.accept()[0],), daemon=True).start()
def call(a):
    l = socket.create_server(("127.0.0.1", 0)); threading.Thread(target=echo, args=(l,), daemon=True).start()
    o = boot(a, "call", IP + str(l.getsockname()[1]), "-m 256 -smp 2" + NET.format("")); check(f"{a} calls", o == "same\n-111\n-110\n" or o == "same\n-111\n-113\n", o)
    o = boot(a, "call", "-- 80"); check(f"{a} no network", "error -19" in o, o)
def idle(a, more=""):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    v = subprocess.Popen((Q[a] + END + " -m 256 -smp 4 " + more + NET.format(f",hostfwd=tcp:127.0.0.1:{p}-:80") + f" -kernel {t}/web-{a}").split() + ["-append", IP + "80"], stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL, preexec_fn=lambda: ctypes.CDLL(None).prctl(1, 9))
    try:
        time.sleep(3); used = lambda: sum(map(int, open(f"/proc/{v.pid}/stat").read().split()[13:15])) / os.sysconf("SC_CLK_TCK"); u = used(); time.sleep(4); u = (used() - u) / 4
        print(f"{a} {more}: an idle server with 4 cores uses {u:.1%} of one core"); check(f"{a} idle", u < 0.25, u)
        t0 = time.time(); c = socket.create_connection(("127.0.0.1", p), 5); c.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"); d = c.recv(999); check(f"{a} wakes up", b"hello" in d and time.time() - t0 < 0.5, (d, time.time() - t0))
        c.sendall(b"HEAD / HTTP/1.1\r\nHost: x\r\n\r\nGET /big?5 HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n"); d = b"".join(iter(lambda: c.recv(999), b"")); check(f"{a} HEAD and GET", b"hello" not in d and d.count(b"HTTP/1.1 200") == 2 and d.endswith(b"\r\n\r\n" + bytes([0, 7, 14, 21, 28])), d)
    finally: v.kill(); v.wait()
def paused(a, n):
    # paused again and again while it starts, as on a busy host: its clock must still go as fast as ours
    r = random.Random(n); v = subprocess.Popen((Q[a] + END + f" -m 64 -smp 1 -kernel {t}/faults-{a}").split() + ["-append", "-- 10"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL); at = []
    try:
        end = time.time() + .25
        while time.time() < end: v.send_signal(signal.SIGSTOP); time.sleep(r.uniform(.005, .03)); v.send_signal(signal.SIGCONT); time.sleep(r.uniform(.0005, .004))
        for l in v.stdout:
            if l.strip() == b"tick": at.append(time.time())
        check(f"{a} clock after pauses", len(at) == 2 and .24 < at[1] - at[0] < .36, [round(x - at[0], 3) for x in at])
    finally: v.kill(); v.wait()
def exchange(c, text):
    # sends and reads in turn: two threads on one TLS connection, one for each, damage the memory of Python now and then
    c.setblocking(False); d = b""; end = time.time() + 20
    while time.time() < end:
        if not c.pending(): select.select([c], [c] if text else [], [], 1)
        try:
            if text: text = text[c.send(text[:65536]):]
        except (ssl.SSLWantReadError, ssl.SSLWantWriteError): pass
        try:
            b = c.recv(1 << 20); d += b
            if not b: break
        except (ssl.SSLWantReadError, ssl.SSLWantWriteError): pass
    return d
def secret(a, chance=True):
    # encryption, with the key on a disk; without a generator of random numbers it must refuse, not guess
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); q = Q[a] if chance else Q[a].replace("-cpu max", "-cpu max,-rdrand,-rdseed" if a == "x86" else "-cpu cortex-a57")
    v = subprocess.Popen((q + END + f" -m 256 -smp 4 -drive file={t}/pem,format=raw,if=none,id=d0,readonly=on -device virtio-blk-device,drive=d0" + NET.format(f",hostfwd=tcp:127.0.0.1:{p}-:443") + f" -kernel {t}/echo-{a}").split() + ["-append", IP + "443 /dev/vda 0.0.0.0"], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, preexec_fn=lambda: ctypes.CDLL(None).prctl(1, 9))
    x = ssl.create_default_context(cafile=t + "/crt"); up = random.Random(a).randbytes(3000000)
    try:
        said = v.stdout.readline(); check(f"{a} {'with' if chance else 'without'} random numbers starts", said.startswith(b"port "), said)
        if not said.startswith(b"port "): return
        raw = socket.create_connection(("127.0.0.1", p), 20)
        try:
            with x.wrap_socket(raw, server_hostname="localhost") as c:
                t0 = time.time(); d = exchange(c, b"POST /x HTTP/1.1\r\nHost: x\r\nConnection: close\r\nContent-Length: %d\r\n\r\n" % len(up) + up)
            check(f"{a} encrypted, 3 MB there and back", chance and d.endswith(b"\r\n\r\n" + up), f"{len(d)} bytes, then the end after {time.time() - t0:.2f} s")
        except OSError as e: time.sleep(.5); check(f"{a} refuses without random numbers", not chance and not isinstance(e, TimeoutError) and v.poll() is None, repr(e))       # and goes on
    finally: v.kill(); v.wait()
subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost", "-days", "30", "-keyout", t + "/key", "-out", t + "/crt"], check=True, capture_output=True)
open(t + "/pem", "wb").write(open(t + "/key", "rb").read() + open(t + "/crt", "rb").read())
which = sys.argv[1:] or ["x86", "old", "arm"]
with cf.ThreadPoolExecutor(4) as ex:
    list(ex.map(lambda x: build(*x), [(a, n) for a in which for n in ("faults", "disk", "call", "web", "echo")]))
    jobs = [f for a in which for f in [lambda a=a, k=k: fault(a, k) for k in FAULT] + [lambda a=a, m=m: size(a, m) for m in ("-m 32 -smp 1", "-m 3000 -smp 32") + (("-m 256 -smp 12 -M gic-version=3",) if a == "arm" else ())] + [lambda a=a: disk(a), lambda a=a: call(a)]]
    for j in [ex.submit(f) for f in jobs]: j.result()
if "x86" in which:
    with cf.ThreadPoolExecutor(3) as ex: list(ex.map(lambda n: paused("x86", n), range(24)))
for a in which: a == "old" or secret(a); secret(a, False); idle(a)          # the old one has no generator
if "arm" in which: idle("arm", "-M gic-version=3"); idle("arm", "-cpu neoverse-n1")          # the second has no generator, like most
print(f"{checks} checks, {bad} failures"); sys.exit(bad > 0)
