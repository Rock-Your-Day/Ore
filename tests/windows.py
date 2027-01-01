#!/usr/bin/env python3
"""What only Windows programs have: command lines, names in UTF-16, long paths, names of devices, and import tables that
follow the permissions. Needs Wine. Usage: tests/windows.py [target ...]"""
import os, random, re, struct, subprocess, sys, tempfile
from targets import RUN
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); tmp = tempfile.mkdtemp(); fails = 0
def ok(good, what, got=""):
    global fails
    print(("ok  " if good else "BAD ") + what + ("" if good else f"\n{got}")); fails += not good
def build(t, text, *more):
    open(tmp + "/p.ore", "w").write(text); out = f"{tmp}/{abs(hash((t, text, more)))}.exe"
    subprocess.run([root + "/tools/ore", "build", "-t", t, "-o", out, *more, tmp + "/p.ore"], check=True); return out
def imports(f):
    # names of the functions, read the way the system does it
    b = open(f, "rb").read(); pe = struct.unpack_from("<I", b, 60)[0]; assert b[pe:pe + 4] == b"PE\0\0"
    n = struct.unpack_from("<H", b, pe + 6)[0]; opt = pe + 24; rva = struct.unpack_from("<I", b, opt + 120)[0]; sec = []
    for i in range(n): name, vs, va, rs, at, _, _, fl = struct.unpack_from("<8sIIIIQII", b, opt + 240 + 40 * i)[:8]; sec.append((va, vs, rs, at, name.rstrip(b"\0").decode(), struct.unpack_from("<I", b, opt + 240 + 40 * i + 36)[0]))
    # each section begins where the one before ends; none can be both written and executed; all lie in the file
    end = 4096
    for va, vs, rs, at, name, fl in sec: assert va == end and rs % 512 == 0 and at + rs <= len(b) and not (fl & 0x20000000 and fl & 0x80000000), name; end = (va + vs + 4095) & -4096
    assert end == struct.unpack_from("<I", b, opt + 56)[0]
    def at(rva):
        for va, vs, rs, off, *_ in sec:
            if va <= rva < va + rs: return off + rva - va
        assert False, rva
    text = lambda p: b[p:b.index(b"\0", p)].decode(); got = set(); d = at(rva)
    while True:
        look, _, _, dll, first = struct.unpack_from("<5I", b, d); d += 20
        if not dll: return got
        p = at(look)
        while struct.unpack_from("<Q", b, p)[0]: got.add(text(at(dll)).lower().split(".")[0] + "." + text(at(struct.unpack_from("<Q", b, p)[0]) + 2)); p += 8
ARGS = """use io, text;
fn main() -> i64 uses read, write { region r { for i in 1..arg_count() { let a: [u8]@r = arg(r, i); print("<"); print(a); print(">\\n"); } } return arg_count(); }
"""
FILES = """use io, text;
fn main() -> i64 uses read, write, file {
  region r {
    let name: [u8]@r = arg(r, 1);
    print_int(save_file(name, "héllo")); print(" ");
    let f: own stream = open_read(name); let b: [u8]@r = new(r, [u8], 100); var n: i64 = 0;
    borrow s: stream@q = f { n = recv_all(s, b); } drop(f);
    print_int(n); print(" "); print(sub(b, 0, max(n, 0))); print(" "); print_int(remove_file(name)); print("\\n");
  }
  return 0;
}
"""
ENV = dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8")
def run(t, exe, *a, **k): r = subprocess.run(RUN[t] + [exe, *a], capture_output=True, env=ENV, timeout=60, cwd=tmp, **k); return r.returncode, r.stdout.decode(errors="replace")
def target(t):
    e = build(t, ARGS); rnd = random.Random(1); bad = []
    sets = [["a b", "", '"', '\\"', "\\", "\\\\", 'x\\\\"y z\\', "tab\there"], ["grüße", "日本語", "🦀 x", "a'b"]] + [["".join(rnd.choice(' \\"ab\t') for _ in range(rnd.randrange(9))) for _ in range(rnd.randrange(1, 6))] for _ in range(20)]
    for s in sets:
        got = run(t, e, *s)
        if got != (len(s) + 1, "".join(f"<{x}>\n" for x in s)): bad.append((s, got))
    ok(not bad, f"{t}: {len(sets)} command lines", bad[:3])
    e = build(t, FILES); deep = "/".join(["d" * 50] * 6); os.makedirs(f"{tmp}/{deep}", exist_ok=True)
    for name in ["plain.txt", "grüße 日本.txt", deep + "/" + "x" * 100]:
        got = run(t, e, name); ok(got == (0, "0 6 héllo 0\n"), f"{t}: file name of {len(name)} letters", got)
    for name in ["con", "NUL", "com1.txt", deep + "/aux", "no/such/dir", "a?b"]:
        got = run(t, e, name); ok(got[0] == 0 and got[1].startswith("-") and got[1].split()[1].startswith("-"), f"{t}: no file called {name[-12:]}", got)
    got = run(t, build(t, 'use io, lock;\nfn main() -> i64 uses write, file, net { print_int(limit_files("a", "")); print(" "); print_int(limit_ports("", "443")); print_bool(locked()); return 0; }\n')); ok(got == (0, "-38 -38false"), f"{t}: limits say that they do not exist", got)
    # nothing is asked for that the permissions do not need
    always = {"kernel32.ExitProcess", "kernel32.GetStdHandle", "kernel32.WriteFile", "kernel32.GetLastError", "kernel32.VirtualAlloc", "bcrypt.BCryptGenRandom", "kernel32.SwitchToThread", "api-ms-win-core-synch-l1-2-0.WaitOnAddress", "api-ms-win-core-synch-l1-2-0.WakeByAddressAll"}
    page = {"kernel32.GetConsoleOutputCP", "kernel32.SetConsoleOutputCP"}
    none = imports(build(t, "fn main() -> i64 { return 0; }\n")); ok(none == always, f"{t}: a program without permissions asks for {len(none)} functions", none ^ always)
    got = imports(build(t, "fn main() -> i64 uses write { return 0; }\n")); ok(got == always | page, f"{t}: with 'write' for {len(got)}", got ^ always)
    got = imports(build(t, "fn main() -> i64 uses file { return 0; }\n")); ok(any("CreateFileW" in x for x in got) and not any(x.startswith("ws2_32") for x in got), f"{t}: with 'file' for {len(got)}, none of the network", got)
    got = imports(build(t, "fn main() -> i64 uses net { return 0; }\n")); ok(any("ws2_32.connect" in x for x in got) and not any("CreateFileW" in x for x in got), f"{t}: with 'net' for {len(got)}, none for files", got)
    got = imports(build(t, "fn main() -> i64 uses clock { return 0; }\n")); ok(got == always | {"kernel32.QueryPerformanceCounter", "kernel32.QueryPerformanceFrequency", "kernel32.GetSystemTimeAsFileTime"}, f"{t}: with 'clock' for {len(got)}", got)
for t in sys.argv[1:] or [t for t in RUN if "windows" in t]: target(t)
if not any("windows" in t for t in RUN): print("--  no Wine here")
sys.exit(fails > 0)
