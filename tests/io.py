#!/usr/bin/env python3
"""Files, folder listings, environment variables, standard input and output, and networking against independent peers
written in Python. Usage: tests/io.py [target ...]"""
import concurrent.futures as cf, os, platform, random, re, shutil, socket, struct, subprocess, sys, tempfile, threading, time
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from targets import RUN as T
tmp = tempfile.mkdtemp(); fails = 0
def ok(good, what, got=""):
    global fails
    print(("ok  " if good else "BAD ") + what + ("" if good else f"\n{got}")); fails += not good
def build(t, name, where="tests/io"):
    out = f"{tmp}/{name}-{t.replace(' ', '-')}"
    subprocess.run([root + "/tools/ore", "build", "-t", t, "-o", out, f"{root}/{where}/{name}.ore"], check=True)
    return T[t] + [out]
def run(cmd, *a, cwd=None):
    r = subprocess.run(cmd + list(a), capture_output=True, timeout=60, cwd=cwd); return r.returncode, r.stdout.decode(errors="replace") + r.stderr.decode(errors="replace")
FILES = """one 3
two words 9
error -2
size -2
read -2
seek -2
again -2
save 0
error 0
size 11
read 11
hello file
seek 2
again 3
append 0
error 0
size 16
read 16
hello file
more
seek 2
again 3
new -17
send -17
dir 0
dir -17
rename 0
error 0
size 16
read 16
hello file
more
seek 2
again 3
"""
AFTER = "seek 2\nagain -21\nerror -22\nsize -22\nread -22\nseek -22\nagain -22\nrename -22\nsave -2\nbig 0\nsame 10000000\nbad 0\nremove 0\nremove -2\n"
def dns(sock, answers):
    while True:
        try: q, who = sock.recvfrom(4096)
        except OSError: return
        name = b""; p = 12
        while q[p]: name += q[p+1:p+1+q[p]] + b"."; p += q[p] + 1
        for a in answers(q, name.decode()): sock.sendto(a, who)
def answer(q, recs, rcode=0, **k):
    h = bytes([q[0], q[1], 0x81, 0x80 | rcode]) + struct.pack(">HHHH", 1, len(recs), 0, 0)
    return h + q[12:] + b"".join(recs)
A = lambda a, name=b"\xc0\x0c": name + struct.pack(">HHIH", 1, 1, 60, 4) + bytes(a)
def answers(q, n):
    if n == "good.test.": return [answer(q, [A([10, 1, 2, 3])])]
    if n == "alias.test.": return [answer(q, [b"\xc0\x0c" + struct.pack(">HHIH", 5, 1, 60, 6) + b"\x04good\xc0", b"\xc0\x0c" + struct.pack(">HHIH", 28, 1, 60, 16) + bytes(16), A([10, 9, 8, 7], b"\x04good\x04test\x00")])]
    if n == "none.test.": return [answer(q, [], 3)]
    if n == "empty.test.": return [answer(q, [])]
    if n == "spoof.test.": return [bytes([q[0] ^ 1]) + answer(q, [A([6, 6, 6, 6])])[1:]] if q[1] & 3 else [answer(q, [A([10, 0, 0, 1])])]
    if n == "refused.test.": return [answer(q, [], 5)]
    # hostile: truncated anywhere, lengths and counts that lie, random bytes
    g = bytearray(answer(q, [A([1, 2, 3, 4])] * 3)); r = random.Random(n)
    for _ in range(r.randrange(1, 6)): g[r.randrange(4, len(g))] = r.choice([0, 1, 63, 64, 191, 192, 255, r.randrange(256)])
    return [bytes(g[:r.choice([len(g), r.randrange(len(g))])])]
# ---- folder listings, compared with what Python sees ----
def touch(path): open(path, "wb").close()
def want(path):
    try:
        with os.scandir(os.fsencode(path)) as found: entries = list(found)
    except FileNotFoundError: return b"-2 0\n"
    except NotADirectoryError: return b"-20 0\n"
    def kind(e): return b"folder" if e.is_dir(follow_symlinks=False) else b"file" if e.is_file(follow_symlinks=False) else b"other"
    return b"0 %d\n" % len(entries) + b"".join(b"%s %s\n" % (kind(e), e.name) for e in sorted(entries, key=lambda e: e.name))
def setup(d, windows, through_links):
    """the folders of one run; windows leaves out what Windows does not have. Returns the names to list and notes"""
    os.makedirs(f"{d}/empty"); os.makedirs(f"{d}/many"); os.makedirs(f"{d}/names/inner"); os.makedirs(f"{d}/odd"); notes = []
    for i in range(10000): touch(f"{d}/many/{i:05d}" + "x" * (i % 40))
    for n in ["a file", "two  spaces", "-dash", "Zebra", "apple", "é", "Ünïcode.txt", "日本語", "Ω and ω", "face \U0001F600", "x" * 200, "inner/deep"]: touch(f"{d}/names/{n}")
    asked = ["empty", "many", "names", "names/inner", "names/nothing", "nothing/at/all", "names/apple"]
    touch(f"{d}/odd/plain"); os.makedirs(f"{d}/odd/folder")
    if not windows:
        os.symlink("plain", f"{d}/odd/link to a file"); os.symlink("folder", f"{d}/odd/link to a folder"); os.symlink("nowhere", f"{d}/odd/broken link"); os.mkfifo(f"{d}/odd/pipe")
        if through_links: asked += ["odd/link to a folder", "odd/link to a file"]
        try: touch(os.fsencode(f"{d}/odd/") + b"not text \xff\xfe")
        except OSError: notes.append("this file system takes no names that are not text")
    return asked + ["odd"], notes
def churn(folder, stop):
    """files come, are renamed and go all the time; each stays for a while, as some hosts look twice"""
    i = 0; live = []
    while not stop.is_set():
        for k in range(i, i + 10): touch(f"{folder}/new-{k}")
        for k in range(i, i + 5): os.rename(f"{folder}/new-{k}", f"{folder}/moved-{k}")
        live.append([f"{folder}/{'moved' if k < i + 5 else 'new'}-{k}" for k in range(i, i + 10)]); i += 10
        if len(live) > 30:
            for f in live.pop(0): os.remove(f)
        time.sleep(0.01)
def folders(t):
    """an empty folder, 10,000 files, names with spaces and non-English letters, a name that is not text, links and pipes,
    a missing folder, a file, and a folder that changes while it is read"""
    name = t.replace(" ", "-"); d = f"{tmp}/folders-{name}"; windows = t.endswith("windows")
    env = dict(os.environ, LANG="C.UTF-8", LC_ALL="C.UTF-8") if windows else None        # Wine reads names in this encoding
    program = build(t, "list")
    def listing(*a): return subprocess.run(program + list(a), capture_output=True, timeout=600, cwd=d, env=env)
    os.makedirs(d); asked, notes = setup(d, windows, not t.startswith("wasm"))       # Node before 20 cannot follow a link there
    for a in asked:
        r = listing(a); out = r.stdout.replace(b"\r", b""); w = want(f"{d}/{a}")
        if out != w:
            g, w_ = out.split(b"\n"), w.split(b"\n"); at = next((i for i, (x, y) in enumerate(zip(g, w_)) if x != y), min(len(g), len(w_)))
            ok(False, f"{t}: list {a}", f"exit {r.returncode} {r.stderr[-300:]!r}; {len(g)} lines, want {len(w_)}; first other line {at}: {g[at:at + 3]!r}, want {w_[at:at + 3]!r}")
        else: ok(True, f"{t}: list {a}: {w.split(b'\n')[0].decode()}")
    os.makedirs(f"{d}/busy")
    for i in range(3000): touch(f"{d}/busy/stay-{i}")
    stop = threading.Event(); other = threading.Thread(target=churn, args=(f"{d}/busy", stop)); other.start()
    try: r = listing("--changing", "busy", "3000", "60")
    finally: stop.set(); other.join()
    ok(r.stdout.replace(b"\r", b"") == b"wrong 0\nothers 1\n", f"{t}: 60 listings of a folder that changes meanwhile", f"{r.stdout!r} {r.stderr[-300:]!r}")
    for n in notes: print(f"--  {t}: {n}")
def environment(t):
    """environment variables as Python set them: empty, long, with '=', line ends and letters beyond ASCII, and many"""
    program = build(t, "env")
    values = {"ORE_PLAIN": "plain", "ORE_EMPTY": "", "ORE_EQUALS": "a=b=c", "ORE_TEXT": "\u00e9 \u65e5\u672c \U0001F600", "ORE_SPACES": "  two  ", "ORE_LINES": "one\ntwo",
              "ORE_LONG": "x" * 30000, "ORE_\u00dc": "a name beyond ASCII", **{f"ORE_{i}": str(i * i) for i in range(500)}}
    if t.endswith("windows"): del values["ORE_\u00dc"]                                    # Wine does not pass such a name on
    env = dict(os.environ, **values)
    if t.endswith("windows"): env.update(LANG="C.UTF-8", LC_ALL="C.UTF-8")             # Wine reads them in this encoding
    asked = [n for n in values if not n[4:].isdigit()] + ["ORE_0", "ORE_499", "ORE_500", "ORE_NOT_SET", "ORE", "ORE_PLAIN ", " ORE_PLAIN"]
    r = subprocess.run(program + asked, capture_output=True, timeout=60, env=env)
    want = "".join(f"{len(values[n].encode())} {values[n]}\n" if n in values else "not set\n" for n in asked)
    got = r.stdout.decode(errors="replace").replace("\r", "")
    ok(r.returncode == 0 and got == want, f"{t}: environment variables", (r.returncode, r.stderr[-300:], next((got[max(i - 60, 0):i + 60] for i, (g, w) in enumerate(zip(got, want)) if g != w), got[-200:])))
def access(t):
    """save_file: who may use the new file. Nobody who could not use the old one; the same people where the system allows it"""
    program = build(t, "save"); d = tempfile.mkdtemp(dir=tmp); os.chmod(tmp, 0o755); os.chmod(d, 0o777); wrong = []; n = 0
    def save(name, mode, want, umask=0o022, owner=None, kept=None, **who):
        nonlocal n
        f = f"{d}/{name}"; n += 1
        if mode is not None: open(f, "w").write("old"); os.chown(f, *(owner or (-1, -1))); os.chmod(f, mode)
        r = subprocess.run(program + [f], capture_output=True, text=True, timeout=60, umask=umask, **who); s = os.stat(f); got = (r.stdout, oct(s.st_mode & 0o7777), (s.st_uid, s.st_gid), s.st_size)
        if got != ("0\n", oct(want), kept or (s.st_uid, s.st_gid), 4): wrong.append((name, oct(mode or 0), oct(umask), owner, got, r.stderr[-200:]))
        return f
    for umask in (0o022, 0o077, 0):
        for mode in (0o600, 0o640, 0o644, 0o664, 0o666, 0o755, 0o400, 0o604, 0o000, 0o4755, 0o2755, 0o711): save(f"m{mode:o}-{umask:o}", mode, mode & 0o777, umask)
        save(f"new-{umask:o}", None, 0o644 & ~umask, umask)
    secret = save("secret", 0o600, 0o600); os.symlink(secret, d + "/link"); os.symlink("nowhere", d + "/broken")
    f = save("link", None, 0o600); g = save("broken", None, 0o644); ok(not os.path.islink(f) and not os.path.islink(g) and open(secret).read() == "new\n" and not wrong, f"{t}: a saved file keeps its permissions, {n} files", wrong[:4]); wrong.clear(); n = 0
    for group in os.getgroups():
        if group != os.getegid(): save(f"g{group}", 0o640, 0o640, owner=(-1, group), kept=(os.geteuid(), group))
    if n: ok(not wrong, f"{t}: and its group, {n} groups", wrong[:4])
    else: print(f"--  {t}: not in a second group")
    wrong.clear()
    if os.geteuid() == 0:
        for mode in (0o600, 0o640, 0o664): save(f"u{mode:o}", mode, mode, owner=(1234, 2345), kept=(1234, 2345))
        # somebody else, who may only write to the folder
        for mode, want in ((0o664, 0o644), (0o660, 0o600), (0o640, 0o600), (0o666, 0o666), (0o604, 0o600), (0o646, 0o644), (0o676, 0o666)): save(f"o{mode:o}", mode, want, owner=(1234, 2345), kept=(65534, 65534), user=65534, group=65534, extra_groups=[])
        save("member", 0o640, 0o640, owner=(1234, 2345), kept=(65534, 2345), user=65534, group=65534, extra_groups=[2345])
        ok(not wrong, f"{t}: and its user if an administrator saves it; otherwise nobody gains", wrong[:4])
    else: print(f"--  {t}: files of other users need an administrator")
    ok(not [x for x in os.listdir(d) if x.startswith(".ore")], f"{t}: nothing left behind by it", os.listdir(d))
def heads(t):
    """lib/http as a server: answers to HEAD are the head alone, and heads that others could read in another way are refused"""
    p = subprocess.Popen(build(t, "heads"), stdout=subprocess.PIPE); port = int(p.stdout.readline())
    def talk(b):
        s = socket.create_connection(("127.0.0.1", port), 20); r = b""
        try:
            s.sendall(b)
            while x := s.recv(1 << 20): r += x
        except ConnectionError: pass
        s.close(); return r
    ask = lambda how, path, more=b"": how + b" " + path + b" HTTP/1.1\r\nHost: x\r\n" + more + b"\r\n"
    for path in (b"/whole", b"/bytes", b"/two", b"/large", b"/chunks"):
        full = talk(ask(b"GET", path, b"Connection: close\r\n")); head, body = full.split(b"\r\n\r\n", 1); head += b"\r\n\r\n"; keep = lambda x: x.replace(b"Connection: close", b"Connection: keep-alive")
        alone = talk(ask(b"HEAD", path, b"Connection: close\r\n"))
        mixed = talk(ask(b"HEAD", path) + ask(b"GET", path) + ask(b"HEAD", path) * 2 + ask(b"GET", path, b"Connection: close\r\n"))
        ok(len(body) > 30 and alone == head and mixed == keep(head) + keep(full[:len(head)]) + body + keep(head) * 2 + full, f"{t}: HEAD and GET of {path.decode()} on one connection", (len(body), alone[-300:], len(mixed), mixed[:600]))
    good = [b"Host: x\r\nX: \xc3\xa9 caf\xe9\r\n", b"Host: x\r\nX:\ta\tb\t\r\n", b"Host: x\r\nX:\r\n", b"host: [::1]:8080\r\n", b"HOST:example.org:80\r\n", b"Host:\r\n", b"X: a:b\r\nHost: x\r\n", b"Host: x\r\nX_y.z-1!#$%&'*+^`|~: 1\r\n"]
    got = [talk(b"GET / HTTP/1.1\r\n" + h + b"Connection: close\r\n\r\n") for h in good] + [talk(b"GET / HTTP/1.0\r\n\r\n"), talk(b"GET / HTTP/1.0\r\nHost: x\r\n\r\n")]
    ok(all(g.startswith(b"HTTP/1.1 200 ") for g in got) and all(h.strip() in g for g, h in zip(got, good)), f"{t}: {len(got)} unusual but correct requests", got)
    any_ = [bytes([c]) for c in [*range(9), *range(10, 32), 127]]
    bad = [b"Host: x\r\nX: a" + c + b"b\r\n" for c in any_] + [b"Host: x\r\nX" + c + b": a\r\n" for c in any_ + [b" ", b"\t", b'"', b"(", b")", b",", b"/", b";", b"<", b"=", b">", b"?", b"@", b"[", b"\\", b"]", b"{", b"}", b"\x80", b"\xff"]] + [b"Host: x\r\n" + c + b"X: a\r\n" for c in any_ + [b" ", b"\t"]] + [
           b"Host: x\nX: a\r\n", b"Host: x\r\nX: a\nContent-Length: 5\r\n", b"Host: x\r\nX: a\rContent-Length: 5\r\n", b"Host: x\r\nX: a\r\r\n", b"", b"X: a\r\n", b"Host: x\r\nHost: x\r\n", b"Host: x\r\nhOST: y\r\n",
           b"Host: a b\r\n", b"Host: a/b\r\n", b"Host: a@b\r\n", b"Host: a\\b\r\n", b"Host: a?b\r\n", b"Host: a#b\r\n", b'Host: "a"\r\n', b"Host: a\xc3\xa9\r\n", b"Hosts: x\r\n"]
    got = [talk(b"GET / HTTP/1.1\r\n" + h + b"\r\n" + b"12345") for h in bad] + [talk(b"GET / HTTP/1.0\r\nHost: x\r\nHost: x\r\n\r\n")]
    ok(all(g.startswith(b"HTTP/1.1 400 ") and g.count(b"HTTP/1.1") == 1 for g in got) and p.poll() is None, f"{t}: {len(got)} heads that the standard forbids", [(b, g[:20]) for b, g in zip(bad, got) if not g.startswith(b"HTTP/1.1 400 ")][:5])
    p.kill(); p.wait()
def streams(t):
    """output that cannot be written and input that cannot be read stop the program; a reader that leaves is not told"""
    program = build(t, "streams")
    def go(what, **how):
        how.setdefault("stderr", subprocess.PIPE); return subprocess.run(program + [what], timeout=120, **how)
    said = b"trap: cannot %s: error -%s\n"
    for sent in (b"", b"abc\n", bytes(3000000)):
        r = go("in", input=sent, stdout=subprocess.PIPE)
        ok((r.returncode, r.stdout, r.stderr) == (0, b"%d\n" % len(sent), b""), f"{t}: {len(sent)} bytes of input are all read", (r.returncode, r.stdout, r.stderr))
    for what in ("out", "parallel"):
        with open(os.devnull, "rb") as nowhere: r = go(what, stdout=nowhere)              # open only for reading
        ok(r.returncode == 134 and re.fullmatch(said % (b"write to standard output", rb"\d+"), r.stderr), f"{t}: {what}: output that cannot be written ends it with a message, said once", (r.returncode, r.stderr))
        if os.path.exists("/dev/full"):
            with open("/dev/full", "wb") as full: r = go(what, stdout=full)
            ok((r.returncode, r.stderr) == (134, said % (b"write to standard output", b"28")), f"{t}: {what}: a full disk ends it with error -28", (r.returncode, r.stderr))
        for ignored in (False, True):               # whether the system's signal for a closed pipe is ignored by who starts it
            p = subprocess.Popen(program + [what], stdout=subprocess.PIPE, stderr=subprocess.PIPE, restore_signals=not ignored)
            first = p.stdout.readline(); p.stdout.close(); err = p.stderr.read(); code = p.wait(120)
            ok(first == b"a line of output\n" and code in (141, -13) and err == b"", f"{t}: {what}: a reader that leaves ends it quietly{', also with the signal ignored' if ignored else ''}", (first, code, err))
    if not t.endswith("windows"):                   # Windows has no way to give a folder as input
        folder = os.open("/", os.O_RDONLY); r = go("in", stdin=folder, stdout=subprocess.PIPE); os.close(folder)
        number = rb"\d+" if t.startswith("wasm") else b"21"        # Node tells a program without 'file' only that it may not
        ok(r.returncode == 134 and r.stdout == b"" and re.fullmatch(said % (b"read standard input", number), r.stderr), f"{t}: a folder as input is an error, not an empty input", (r.returncode, r.stdout, r.stderr))
    # A call that was only interrupted is repeated. strace makes the first calls say so. The program declares 'sys' here:
    # one that is locked down is ended at the number that strace puts in place of the call.
    host = {"x86_64": "x86_", "aarch64": "arm64 "}.get(platform.machine(), "-")
    if sys.platform == "linux" and t.startswith(host) and t.endswith(" linux"):
        if not shutil.which("strace") or subprocess.run(["strace", "-o", os.devnull, "true"], capture_output=True).returncode:
            print(f"--  {t}: no strace here, so interrupted calls are not tried"); return
        source = open(root + "/tests/io/streams.ore").read().replace("uses read, write {", "uses read, write, sys {")
        open(f"{tmp}/streams_sys.ore", "w").write(source); exe = f"{tmp}/streams_sys-{t.replace(' ', '-')}"
        subprocess.run([root + "/tools/ore", "build", "-t", t, "-o", exe, f"{tmp}/streams_sys.ore"], check=True)
        r = subprocess.run(["strace", "-o", exe + ".log", "-e", "trace=read,write", "-e", "inject=read:error=EINTR:when=1..3", "-e", "inject=write:error=EINTR:when=1..3", exe, "in"], input=b"abc\n", capture_output=True, timeout=120)
        made = open(exe + ".log").read().count("(INJECTED)")
        ok((r.returncode, r.stdout, r.stderr, made) == (0, b"4\n", b"", 6), f"{t}: interrupted reads and writes are repeated", (r.returncode, r.stdout, r.stderr, made))
def target(t):
    f = build(t, "files"); n = [] if "wasi" in t else build(t, "net")
    d = tempfile.mkdtemp(); c, o = run(f, "one", "two words", cwd=d)
    dirs = o[len(FILES):].split("\n", 2)      # a directory: opens, has some size, cannot be read
    ok(c == 0 and o.startswith(FILES) and dirs[0] == "error 0" and dirs[1].startswith("size ") and dirs[2].replace("seek -21", "seek 2", 1) == "read -21\n" + AFTER, f"{t}: files", o)
    left = (os.listdir(d), os.listdir(d + "/d"))
    ok(left == (["d"], ["b.txt"]) and open(d + "/d/b.txt").read() == "hello file\nmore\n", f"{t}: nothing left behind", left)
    folders(t)
    environment(t)
    streams(t)
    if "linux" in t or "macos" in t: access(t)           # Windows gives a new file the permissions of its folder
    if "wasi" in t: return                    # no network there
    heads(t)
    # Ore as a server: 100 Python clients, 8 at a time, up to 1 MB each way
    p = subprocess.Popen(n + ["e", "0"], stdout=subprocess.PIPE); port = int(p.stdout.readline())
    def client(i):
        r = random.Random(i); data = r.randbytes(r.choice([1, 100, 70000, 1000000])); got = b""
        s = socket.create_connection(("127.0.0.1", port), 30); th = threading.Thread(target=lambda: (s.sendall(data), s.shutdown(socket.SHUT_WR))); th.start()
        while x := s.recv(65536): got += x
        th.join(); s.close(); return got == data
    with cf.ThreadPoolExecutor(8) as ex: good = sum(ex.map(client, range(100)))
    ok(good == 100 and p.wait(30) == 0, f"{t}: echo server, 100 clients", good)
    # Ore as a client: a peer that answers and leaves, one that stays silent, no peer
    l = socket.create_server(("127.0.0.1", 0)); port = l.getsockname()[1]
    def peer(): s, _ = l.accept(); x = s.recv(100); s.sendall(x.upper()); s.close()
    th = threading.Thread(target=peer); th.start(); c, o = run(n, "c", str(port)); th.join()
    ok((c, o) == (0, "error 0\nsend 0\nrecv 4\nPING\npeer gone\n"), f"{t}: client", (c, o))
    t0 = time.time(); c, o = run(n, "t", str(port)); ok(c == 0 and "recv -11\n" in o and time.time() - t0 < 5, f"{t}: silent peer times out", o)
    ok("error -98" in run(n, "l", str(port))[1], f"{t}: port in use"); l.close()
    c, o = run(n, "c", str(port)); ok(c == 0 and "error -111\nsend -111\nrecv -111\n" in o, f"{t}: nobody listening", o)
    # name lookup, with a server that lies
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    threading.Thread(target=dns, args=(s, answers), daemon=True).start()
    ip = lambda *a: int.from_bytes(bytes(a), "big")
    want = {"good.test": ip(10, 1, 2, 3), "GOOD.test.": None, "alias.test": ip(10, 9, 8, 7), "none.test": -2, "empty.test": -2, "refused.test": -5, "a..b": -22, "x" * 64 + ".test": -22, "": -22, "a b": -22}
    del want["GOOD.test."]
    c, o = run(n, "d", str(port), *want); ok(o == "".join(f"{k} {v}\n" for k, v in want.items()), f"{t}: name lookup", o)
    o = [run(n, "d", str(port), "spoof.test")[1] for _ in range(20)]; ok(not any(str(ip(6, 6, 6, 6)) in x for x in o), f"{t}: forged answers ignored", o)
    c, o = run(n, "d", str(port), *[f"h{i}.test" for i in range(400)]); ok(c == 0 and o.count("\n") == 400, f"{t}: 400 hostile answers", o[-300:])
    s.close()
    want = {"1.2.3.4": ip(1, 2, 3, 4), "255.255.255.255": 2**32 - 1, "0.0.0.0": 0, "256.1.1.1": -1, "1.2.3": -1, "1.2.3.4.5": -1, "01.2.3.4": -1, "1..2.3": -1, "": -1, "1.2.3.4 ": -1, "99999999999999999999.1.1.1": -1}
    c, o = run(n, "p", "0", *want); ok(o == "".join(f"{k} {v}\n" for k, v in want.items()), f"{t}: addresses", o)
    # examples/http.ore against ordinary, hostile and slow clients; examples/fetch.ore as a client
    d = tempfile.mkdtemp(); os.makedirs(d + "/pub/sub"); os.mkdir(d + "/pub/.git"); big = random.Random(1).randbytes(3000000)
    for name, text in {"secret.txt": b"secret", "pub/.git/config": b"secret", "pub/index.html": b"<h1>hi</h1>", "pub/sub/index.html": b"sub", "pub/big.bin": big}.items(): open(f"{d}/{name}", "wb").write(text)
    p = subprocess.Popen(build(t, "http", "examples") + ["0", d + "/pub"], stdout=subprocess.PIPE); port = int(p.stdout.readline().split(b":")[2].strip(b"/\n"))
    def raw(b):
        s = socket.create_connection(("127.0.0.1", port), 20); r = b""
        try:
            s.sendall(b)
            while x := s.recv(65536): r += x
        except ConnectionError: pass
        s.close(); return r
    get = lambda path: raw(b"GET " + path + b" HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
    r = get(b"/"); ok(r.startswith(b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: 11\r\n") and r.endswith(b"\r\n\r\n<h1>hi</h1>"), f"{t}: web page", r)
    ok(get(b"/big.bin").split(b"\r\n\r\n", 1)[1] == big and raw(b"HEAD /big.bin HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n").endswith(b"Connection: close\r\n\r\n"), f"{t}: large file, HEAD")
    # answers must arrive whole even if the server is done before the client has finished sending
    late = []
    for i in range(20):
        s = socket.create_connection(("127.0.0.1", port), 20); r = b""
        try:
            s.sendall(b"GET / HTTP/1.1\r\n"); time.sleep(.05); s.sendall(b"Host: x\r\n"); s.sendall(b"Connection: close\r\n\r\n"); time.sleep(.02)
            while x := s.recv(5): r += x
        except ConnectionError as e: r += str(e).encode()
        s.close(); late.append(r)
    ok(all(r.endswith(b"<h1>hi</h1>") for r in late), f"{t}: slow request gets a whole answer", late[0])
    r = raw(b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 1000000\r\n\r\n" + bytes(1000000)); ok(r.startswith(b"HTTP/1.1 413 ") and r.endswith(b"413 Content Too Large") and r.count(b"HTTP/1.1") == 1, f"{t}: answer to a large upload", r)
    r = raw(b"POST / HTTP/1.1\r\nHost: x\r\n\r\n" + bytes(1000000)); ok([x[:3] for x in r.split(b"HTTP/1.1 ")[1:]] == [b"405", b"431"] and r.endswith(b"431 Request Header Fields Too Large"), f"{t}: bytes after a request without a length are the next request", r)
    # several requests on one connection, cut into pieces anywhere; requests that two servers could read differently
    seq = b"".join(b"GET " + x + b" HTTP/1.1\r\nHost: x\r\n" + y + b"\r\n" for x, y in [(b"/", b""), (b"/none", b""), (b"/sub/", b"Content-Length: 0\r\n"), (b"/", b"connection: Close\r\n"), (b"/sub/", b"")])
    for cut in (len(seq), 1, 7, 90):
        s = socket.create_connection(("127.0.0.1", port), 20); r = b""
        for i in range(0, len(seq), cut):
            try: s.sendall(seq[i:i + cut])
            except ConnectionError: break
        try:
            while x := s.recv(65536): r += x
        except ConnectionError: pass
        s.close(); ok([x[:3] for x in r.split(b"HTTP/1.1 ")[1:]] == [b"200", b"404", b"200", b"200"], f"{t}: four requests on one connection, {cut} bytes at a time", r)
    two = [b"Content-Length: 5\r\nContent-Length: 6\r\n", b"Transfer-Encoding: chunked\r\n", b"Content-Length : 5\r\n", b" Content-Length: 5\r\n", b"Content-Length: +5\r\n", b"Content-Length: 5, 5\r\n", b"Content-Length:\r\n", b"Content-Length: 99999999999999999999\r\n", b"Content-Length: 70000\r\n", b"no colon\r\n"]
    got = [raw(b"GET / HTTP/1.1\r\nHost: x\r\n" + h + b"\r\n" + b"12345") for h in two]; ok(all(g[9:10] in b"45" and g.count(b"HTTP/1.1") == 1 for g in got), f"{t}: {len(two)} unclear requests refused", got)
    evil = [b"/../secret.txt", b"/sub/../../secret.txt", b"/..%2fsecret.txt", b"/%2e%2e/secret.txt", b"/.git/config", b"//etc/passwd", b"/sub/..\0", b"secret.txt", b"/./../secret.txt", b"/..\\secret.txt", b"/con", b"/sub/nul", b"/com1.txt", d.encode() + b"/secret.txt", b""]
    got = [get(e) for e in evil]; ok(all(g.startswith(b"HTTP/1.1 4") and b"secret" not in g for g in got), f"{t}: {len(evil)} ways out of the directory refused", got)
    rnd = random.Random(2); junk = [rnd.randbytes(rnd.randrange(1, 6000)) + b"\n" for _ in range(200)]
    ok(all(not g or g.startswith(b"HTTP/1.1 4") for g in map(raw, junk)) and p.poll() is None, f"{t}: 200 junk requests")
    with cf.ThreadPoolExecutor(16) as ex: good = sum(ex.map(lambda i: get([b"/", b"/sub/", b"/big.bin"][i % 3])[:15] == b"HTTP/1.1 200 OK", range(300)))
    ok(good == 300, f"{t}: 300 requests, 16 at a time", good)
    # connections that never pause, more of them than cores: they must give way, or everyone else starves
    stop = threading.Event(); told = []
    def busy():
        while not stop.is_set():
            with socket.create_connection(("127.0.0.1", port), 20) as s:
                try:
                    while not stop.is_set():
                        s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"); r = b""
                        while not r.endswith(b"</h1>"):
                            x = s.recv(4096); r += x
                            if not x: break
                        if b"Connection: close" in r or not r: told.append(1); break
                except OSError: pass
    crowd = [threading.Thread(target=busy) for _ in range(3 * os.cpu_count())]
    for c in crowd: c.start()
    time.sleep(.5); waits = []
    for _ in range(10): t0 = time.time(); r = get(b"/"); waits.append(time.time() - t0 if r.endswith(b"</h1>") else 99)
    stop.set()
    for c in crowd: c.join()
    ok(max(waits) < 3 and told, f"{t}: busy connections give way to others", (waits, len(told)))
    # a client that sends one byte now and then stays under every single time limit, but not under the total
    s = socket.create_connection(("127.0.0.1", port), 20); t0 = time.time()
    try:
        while time.time() - t0 < 15: s.sendall(b"G"); time.sleep(.3)
    except ConnectionError: pass
    ok(4 < time.time() - t0 < 8, f"{t}: trickling client dropped", time.time() - t0); s.close()
    fetch = build(t, "fetch", "examples"); c, o = run(fetch, "localhost", str(port), "/"); ok(c == 0 and o.endswith("<h1>hi</h1>"), f"{t}: fetch", o)
    p.kill(); p.wait(); c, o = run(fetch, "127.0.0.1", str(port), "/"); ok((c, o) == (1, "127.0.0.1: error -111\n"), f"{t}: fetch without a server", o)
    # The HTTP client reads Content-Length and chunked answers; the request has one Host field.
    one = build(t, "http_get", "tests/io")
    l = socket.create_server(("127.0.0.1", 0)); l.listen(2); port = l.getsockname()[1]; seen = []
    replies = [b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello",
               b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n4\r\nWiki\r\n5\r\npedia\r\n0\r\n\r\n"]
    def client_peer():
        for answer in replies:
            c, _ = l.accept(); q = b""
            while b"\r\n\r\n" not in q: q += c.recv(4096)
            seen.append(q); c.sendall(answer); c.close()
        l.close()
    th = threading.Thread(target=client_peer); th.start()
    c1, o1 = run(one, "127.0.0.1", str(port), "/first")
    c2, o2 = run(one, "127.0.0.1", str(port), "/second")
    th.join()
    ok((c1, o1, c2, o2) == (0, "0 200 5\nhello", 0, "0 200 9\nWikipedia"), f"{t}: HTTP client", (c1, o1, c2, o2))
    ok(len(seen) == 2 and all(q.startswith(b"GET /first HTTP/1.1\r\n") or q.startswith(b"GET /second HTTP/1.1\r\n") for q in seen)
       and all(q.count(b"\r\nHost: ") == 1 and b"Connection: close\r\n" in q for q in seen), f"{t}: HTTP client request", seen)
    # Other methods, the caller's own header lines and a body; nothing can slip a further line into a request.
    send = build(t, "http_send")
    l = socket.create_server(("127.0.0.1", 0)); l.listen(8); l.settimeout(30); port = l.getsockname()[1]; seen = []
    def take(replies):
        for answer in replies:
            c, _ = l.accept(); c.settimeout(20); q = b""
            while b"\r\n\r\n" not in q: q += c.recv(65536)
            head, body = q.split(b"\r\n\r\n", 1)
            size = next((int(x.split(b":")[1]) for x in head.split(b"\r\n") if x.lower().startswith(b"content-length:")), 0)
            while len(body) < size: body += c.recv(65536)
            seen.append((head.split(b"\r\n"), body)); c.sendall(answer); c.close()
    def exchange(reply, method, path, headers="", body=""):
        seen.clear(); th = threading.Thread(target=take, args=([reply],)); th.start()
        c, o = run(send, method, "127.0.0.1", str(port), path, headers, body); th.join()
        return (c, o), seen[0] if seen else ([], b"")
    # A filename may contain UTF-8 or a single Latin-1 byte. The field value needs no decoding.
    def with_field(line):
        got, _ = exchange(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n" + line + b"\r\n\r\nok", "GET", "/")
        return got
    for encoding in ("utf-8", "latin-1"):
        got = with_field('Content-Disposition: attachment; filename="caf\u00e9.txt"'.encode(encoding))
        ok(got == (0, "0 200 2\nok"), f"{t}: {encoding} filename in a response header", got)
    got = with_field(b"X-Bytes: a\t" + bytes(range(128, 256)))
    ok(got == (0, "0 200 2\nok"), f"{t}: tab and bytes 128 to 255 in a field value", got)
    for line in (b"X: a\x00b", b"X: a\x1fb", b"X: a\x7fb", b"X-\x80: a", b"X-\xff: a"):
        got = with_field(line)
        ok(got == (0, "-10001 0 0\n"), f"{t}: bad response header {line!r} refused", got)
    got, _ = exchange(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n2\r\nok\r\n0\r\nX-Trailer: \x80\xff\r\n\r\n", "GET", "/")
    ok(got == (0, "0 200 2\nok"), f"{t}: high bytes in a trailer value", got)
    done = b"HTTP/1.1 201 Created\r\nContent-Length: 2\r\n\r\nok"
    got, (head, body) = exchange(done, "POST", "/items", "Content-Type: application/json\r\nAuthorization: Bearer abc.def\r\n", '{"n":1}')
    ok(got == (0, "0 201 2\nok") and head[0] == b"POST /items HTTP/1.1" and body == b'{"n":1}'
       and head[1:] == [f"Host: 127.0.0.1:{port}".encode(), b"User-Agent: ore", b"Accept: */*", b"Content-Type: application/json", b"Authorization: Bearer abc.def", b"Content-Length: 7", b"Connection: close"], f"{t}: POST with headers and a body", (got, head, body))
    got, (head, body) = exchange(done, "PUT", "/a", "user-agent: me\r\nAccept: text/plain\r\n", "@300000")
    ok(got == (0, "0 201 2\nok") and body == bytes(i & 255 for i in range(300000)) and b"User-Agent: ore" not in head and b"Accept: */*" not in head
       and b"user-agent: me" in head and b"Content-Length: 300000" in head, f"{t}: PUT of 300000 bytes, own User-Agent and Accept", (got, head, len(body)))
    for method, body_, length in (("POST", "", True), ("PATCH", "x", True), ("DELETE", "", False), ("DELETE", "x", True)):
        got, (head, body) = exchange(done, method, "/x", "", body_)
        ok(got[0] == 0 and head[:1] == [f"{method} /x HTTP/1.1".encode()] and body == body_.encode() and any(x.startswith(b"Content-Length:") for x in head) == length, f"{t}: {method} with body {body_!r}", (got, head))
    got, (head, _) = exchange(b"HTTP/1.1 200 OK\r\nContent-Length: 5000000\r\nX-A: b\r\n\r\n", "HEAD", "/big")
    ok(got == (0, "0 200 0\n") and head[0] == b"HEAD /big HTTP/1.1", f"{t}: HEAD of a large resource", (got, head))
    got, _ = exchange(b"HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 103 Early Hints\r\nLink: </a>\r\n\r\nHTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\nreal", "POST", "/x", "", "y")
    ok(got == (0, "0 200 4\nreal"), f"{t}: interim answers skipped", got)
    got, _ = exchange(b"HTTP/1.1 100 Continue\r\n\r\n" * 20, "POST", "/x", "", "y")
    ok(got == (0, "-10001 0 0\n"), f"{t}: endless interim answers refused", got)
    bad = [("TRACE", "", ""), ("get", "", ""), ("GET /y HTTP/1.1\r\nX:", "", ""), ("GET", "", "body"), ("HEAD", "", "body"),
           ("POST", "Host: other\r\n", ""), ("POST", "content-length: 5\r\n", "x"), ("POST", "Transfer-Encoding: chunked\r\n", "x"), ("POST", "Connection: keep-alive\r\n", ""),
           ("POST", "Expect: 100-continue\r\n", "x"), ("POST", "Upgrade: h2c\r\n", ""), ("GET", "X: a", ""), ("GET", "X: a\nY: b\r\n", ""), ("GET", "X: a\rY: b\r\n", ""),
           ("GET", "\r\n", ""), ("GET", "X: a\r\n\r\nGET /y HTTP/1.1\r\n", ""), ("GET", "X : a\r\n", ""), ("GET", "no colon\r\n", ""), ("GET", "X: \x07\r\n", "")]
    got = [run(send, m, "127.0.0.1", str(port), "/", h, b) for m, h, b in bad]
    l.settimeout(0.2)
    try: l.accept(); reached = True
    except (socket.timeout, BlockingIOError): reached = False
    ok(all(g == (0, "-10005 0 0\n") for g in got) and not reached, f"{t}: {len(bad)} requests refused before connecting", ([g for g in zip(bad, got) if g[1] != (0, "-10005 0 0\n")], reached))
    l.close()
for t in sys.argv[1:] or T: target(t)
sys.exit(fails > 0)
