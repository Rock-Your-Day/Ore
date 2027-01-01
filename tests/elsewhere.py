#!/usr/bin/env python3
"""Tests for real machines of another kind (ARM, RISC-V, Windows), which need nothing there but Python.
  tests/elsewhere.py make DIR SEED TARGET ...     here, on x86-64 Linux: builds programs with the answers they must give
  python elsewhere.py run DIR [TARGET [COMMAND ...]]     there: runs them, all or those of a target, and compares. DIR has a copy
                                                  of this file. COMMAND goes in front of every program, such as an emulator
The programs: tests/ok, those of tests/bad that must stop, random ones (loops, floats, parallel blocks), a web client
with a time limit (tests/net/deadlines.ore), and the compiler itself, which must give the same bytes there. The answers to the random ones come from this machine, those of parallel
blocks from the model in tests/fuzz_parallel.py. One program lists a folder that is
made there, with a link of that system in it (a junction on Windows)."""
import concurrent.futures as cf, glob, hashlib, json, os, platform, re, shutil, socket, subprocess, sys, tempfile, threading, time
here = os.path.dirname(os.path.abspath(__file__))

def make(d, seed, targets):
    sys.path.insert(0, here); from targets import RUN, build
    import fuzz_loops, fuzz_pairs, fuzz_parallel, fuzz_rounds
    root = os.path.dirname(here); src = tempfile.mkdtemp(prefix="elsewhere."); os.makedirs(d); shutil.copy(__file__, d); todo = []; there = {}
    native = "arm64 macos" if sys.platform == "darwin" and os.uname().machine == "arm64" else next(t for t, how in RUN.items() if not how and "avx512" not in t)
    if native == "arm64 macos" and native not in RUN: RUN[native] = []
    # Use the same sensor events and replies as tests/apps/counter.py.
    shutil.copy(here + "/apps/counter.in", d)
    with open(here + "/apps/counter.out") as replies:
        todo.append(("counter", root + "/examples/counter.ore", {"in": "counter.in", "out": replies.read(), "err": "", "code": 0}))
    for f in sorted(glob.glob(root + "/tests/ok/*.ore")):
        todo.append((os.path.basename(f)[:-4], f, {"out": "".join(l[4:] + "\n" for l in open(f).read().splitlines() if l.startswith("//= ")), "code": 0}))
    for f in sorted(glob.glob(root + "/tests/bad/*.ore")):
        want = re.findall(r"^//! (.*)$", open(f).read(), re.M)
        if want and not want[0].startswith("E"): todo.append((os.path.basename(f)[:-4], f, {"says": want[0]}))
    todo.append(("deadlines", root + "/tests/net/deadlines.ore", {"asks": True}))
    def random_(name, text, want=None): f = f"{src}/{name}.ore"; open(f, "w").write(text); todo.append((name, f, want))
    for i in range(seed, seed + 40): random_(f"loop{i}", fuzz_loops.form(fuzz_loops.G(i).program(), 1))
    for i in range(seed, seed + 20): random_(f"pair{i}", fuzz_pairs.Gen(i).program()); random_(f"round{i}", fuzz_rounds.Gen(i).program())
    for i in range(seed, seed + 40):
        text, out, trap = fuzz_parallel.program(i); random_(f"parallel{i}", text, {"words": out, "says": fuzz_parallel.MSG[trap], "code": 0 if trap is None else None, "times": 5})
    todo.append(("folder-there", root + "/tests/io/list.ore", {"folder": True, "out": "0 4\nfolder d\nfile f\nother j\nfile \u00e9 \u65e5\n", "code": 0}))
    def one(a):
        name, f, want = a
        if want is None:
            b = build(f, native, f"{src}/{name}"); assert b.returncode == 0, b.stderr
            r = subprocess.run([f"{src}/{name}"], capture_output=True, text=True, timeout=60); want = {"out": r.stdout, "err": r.stderr, "code": r.returncode}
        for t in targets:
            exe = f"{name}-{t.replace(' ', '-')}" + (".exe" if "windows" in t else ""); b = build(f, t, f"{d}/{exe}"); assert b.returncode == 0, f"{name} for {t}: {b.stderr}"
            if os.path.exists(f"{d}/{exe}.p"): os.remove(f"{d}/{exe}.p")
            there.setdefault(t, []).append((exe, want))
    with cf.ThreadPoolExecutor(os.cpu_count()) as ex: list(ex.map(one, todo))
    text = lambda t: f"target {t};\nconst HEAP_BYTES: i64 = 65536;\n" + "".join(open(f"{root}/{f}").read() for f in ["lib/rt.ore", "lib/bare.ore", "lib/wasi.ore", "lib/windows.ore", "lib/darwin.ore", *sorted(os.path.relpath(f, root) for f in glob.glob(root + "/compiler/*.ore"))])
    base = os.environ.get("OREC") or (root + "/build/orec-macos" if sys.platform == "darwin" else root + "/build/orec")
    orec = lambda t: subprocess.run([base], input=text(t).encode(), capture_output=True, check=True).stdout
    open(f"{d}/compiler.ore", "wb").write(text("x86_sse2 linux").encode()); want = {"sha256": hashlib.sha256(orec("x86_sse2 linux")).hexdigest(), "in": "compiler.ore", "code": 0}
    for t in targets: exe = f"orec-{t.replace(' ', '-')}" + (".exe" if "windows" in t else ""); open(f"{d}/{exe}", "wb").write(orec(t)); there[t].append((exe, want))
    json.dump({"seed": seed, "targets": there}, open(f"{d}/tests.json", "w"))
    print(f"{sum(map(len, there.values()))} programs for {', '.join(targets)} in {d}, random ones from seed {seed}")

def able(target):
    """can this processor run it? The answer for AVX2 and AVX-512 comes from Windows or Linux"""
    level = {"avx2": 40, "avx512": 41}.get(target.split()[0].partition("_")[2])
    if not level: return True
    if os.name == "nt": import ctypes; return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(level))
    if sys.platform == "darwin": return True
    return ("avx512f" if level == 41 else "avx2") in open("/proc/cpuinfo").read()

def folder():
    """a new folder with a file, a folder, a link to it and a name that is not English"""
    d = tempfile.mkdtemp(); os.mkdir(d + "/d"); open(d + "/f", "w").close(); open(d + "/\u00e9 \u65e5", "w").close()
    if os.name == "nt": import _winapi; _winapi.CreateJunction(d + "\\d", d + "\\j")
    else: os.symlink("d", d + "/j")
    return d
def asks(cmd):
    """web requests with the program tests/net/deadlines.ore: they must end after their limit, whatever the other side does"""
    def head(c):
        while b"\r\n\r\n" not in c.recv(65536): pass
    def answers(c): head(c); c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
    def silent(c): time.sleep(9)
    def slow_head(c): head(c); [(c.sendall(b"H"), time.sleep(.03)) for _ in range(300)]
    def slow_body(c): head(c); c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n"); [(c.sendall(b"y"), time.sleep(.03)) for _ in range(300)]
    def never_reads(c): time.sleep(9)
    def ask(ms, port, *more):
        r = subprocess.run([*cmd, str(ms), "127.0.0.1", str(port), *more], capture_output=True, text=True, timeout=60)
        return [int(x) for x in r.stdout.split()] if re.fullmatch(r"(-?\d+ ){3}\d+\s*", r.stdout) else [r.stdout + r.stderr, r.returncode]
    def serve(f, *more, ms=1000):
        l = socket.create_server(("127.0.0.1", 0))
        def one():
            c = l.accept()[0]; l.close()
            try: f(c)
            except OSError: pass
            c.close()
        threading.Thread(target=one, daemon=True).start(); return ask(ms, l.getsockname()[1], *more)
    def full_queue():                  # so many wait already that the next one gets no answer: the limit has to end the connecting
        l = socket.socket(); l.bind(("127.0.0.1", 0)); l.listen(0); hold = []
        for _ in range(3): c = socket.socket(); c.setblocking(False); c.connect_ex(l.getsockname()); hold.append(c)
        time.sleep(.1); r = ask(700, l.getsockname()[1], "-"); [x.close() for x in hold + [l]]; return r
    def name():
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(("127.0.0.1", 0)); r = ask(1000, u.getsockname()[1], "name"); u.close(); return r
    cases = {"a whole answer": lambda: serve(answers, "-", ms=9000), "silence": lambda: serve(silent, "-"), "a slow head": lambda: serve(slow_head, "-"), "a slow body": lambda: serve(slow_body, "-"),
             "a body that nobody reads": lambda: serve(never_reads, "-", "60000000"), "no answer to the connection": full_queue, "a silent name server": name}
    wrong = []
    for what, f in cases.items():
        r = f(); ok = r[:3] == [0, 200, 2] if what == "a whole answer" else len(r) == 4 and r[0] == -11 and 690 <= r[3] < 3000
        if not ok: wrong.append(f"{what}: {r}")
    return "; ".join(wrong)

def run(d, only=None, front=()):
    d = os.path.abspath(d); all_ = json.load(open(d + "/tests.json")); bad = 0; print(f"{platform.system()} on {platform.machine()}, {os.cpu_count()} cores: {platform.processor()}")
    def one(a):
        exe, want = a; p = f"{d}/{exe}"; os.chmod(p, 0o755)
        if "asks" in want: return exe, asks([*front, p])
        if want.get("folder") and exe.endswith(".exe") and os.name != "nt": return exe, ""      # Wine has no junctions
        more, there_ = (["."], folder()) if want.get("folder") else ([], None)
        for _ in range(want.get("times", 1)):
            try: r = subprocess.run([*front, p, *more], cwd=there_, stdin=open(f"{d}/{want['in']}", "rb") if "in" in want else subprocess.DEVNULL, capture_output=True, timeout=120,
                               env=dict(os.environ, ORE_TEST_SET="a value \u00e9", ORE_TEST_EMPTY=""))       # for tests/ok/env.ore, as in targets.py
            except Exception as e: return exe, f"{type(e).__name__}: {e}"
            if "sha256" in want: res = "" if hashlib.sha256(r.stdout).hexdigest() == want["sha256"] and r.returncode == 0 else f"other bytes ({len(r.stdout)}), exit {r.returncode} {r.stderr[-200:]}"
            else:
                out = r.stdout.decode(errors="replace").replace("\r", ""); err = r.stderr.decode(errors="replace").replace("\r", ""); res = ""
                if out != want.get("out", out) or out.split() != want.get("words", out.split()): res = f"wrong answer: {out[-300:]!r}, want {str(want.get('out', want.get('words')))[-300:]!r}"
                if err != want.get("err", err) or want.get("says", "") not in err + out: res += f" says {err[-200:]!r}, want {want.get('err', want.get('says'))!r}"
                if want.get("code") is not None and r.returncode != want["code"]: res += f" exit {r.returncode}, want {want['code']}"
            if res: return exe, res
        return exe, ""
    for t, tests in all_["targets"].items():
        if only not in (None, t): continue
        if not front and not able(t): print(f"NOT TESTED: {t}, which this processor cannot run"); continue
        at = time.time()
        with cf.ThreadPoolExecutor(os.cpu_count()) as ex: res = [r for r in ex.map(one, tests) if r[1]]
        for r in res: print("FAIL", *r)
        bad += len(res); print(f"{len(tests) - len(res)}/{len(tests)} programs right as {t} ({time.time() - at:.0f} s, seed {all_['seed']})")
    return bad

if __name__ == "__main__":
    if len(sys.argv) > 4 and sys.argv[1] == "make": make(sys.argv[2], int(sys.argv[3]), sys.argv[4:])
    elif len(sys.argv) > 2 and sys.argv[1] == "run": sys.exit(run(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None, sys.argv[4:]) > 0)
    else: sys.exit(__doc__)
