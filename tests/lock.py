#!/usr/bin/env python3
"""Programs cannot do what 'main' does not declare, even with 'raw' code: live attempts on this machine, and
the list given to the kernel compared with an independent one for every set of permissions on both processors."""
import ctypes, itertools, os, signal, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); tmp = tempfile.mkdtemp(); fails = 0
native = "x86_avx512 linux" if "avx512f" in open("/proc/cpuinfo").read() else "x86_avx2 linux"
def ok(good, what, got=""):
    global fails
    print(("ok  " if good else "BAD ") + what + ("" if good else f"\n{got}")); fails += not good
def build(src, name, t=native):
    open(f"{tmp}/{name}.ore", "w").write(src); r = subprocess.run([root + "/tools/ore", "build", "-t", t, "-o", f"{tmp}/{name}", f"{tmp}/{name}.ore"], capture_output=True, text=True)
    if r.returncode: print(r.stderr); sys.exit(1)
    return f"{tmp}/{name}"
# ---- the list, for all 64 sets of permissions ----
DUMP = """fn main() -> i64 uses write {
  for p in 0..64 {
    raw { RT_BPFN = 0; rt_rules(p); for i in 0..RT_BPFN { print_int(RT_BPF[i]); print(" "); } }
    print("\\n");
  }
  return 0;
}
"""
def run_bpf(prog, arch, nr, args):
    data = nr.to_bytes(4, "little") + arch.to_bytes(4, "little") + bytes(8) + b"".join((a % 2**64).to_bytes(8, "little") for a in args); a = pc = 0
    while True:
        i = prog[pc] % 2**64; code, jt, jf, k = i & 65535, i >> 16 & 255, i >> 24 & 255, i >> 32; pc += 1
        if code == 0x20: assert k % 4 == 0 and k < 64; a = int.from_bytes(data[k:k + 4], "little")
        elif code == 0x54: a &= k
        elif code == 0x15: pc += jt if a == k else jf
        elif code == 0x06: return {0x7fff0000: True, 0x80000000: False}[k]
        else: raise Exception(f"code {code}")
R, W, C, S, F, N = 1, 2, 4, 8, 16, 32
# name: (x86 number, arm number, arguments -> which permission sets may do it)
def table(p):
    st = p & (F | N); every = lambda a: True
    return {"read": (0, 63, lambda a: bool(p & R) if a[0] == 0 else bool(st)), "write": (1, 64, lambda a: a[0] == 2 or (bool(p & W) if a[0] == 1 else bool(st))),
        "close": (3, 57, lambda a: bool(st)), "futex": (202, 98, every), "yield": (24, 124, every), "affinity": (204, 123, every), "exit": (60, 93, every), "exit_group": (231, 94, every),
        "madvise": (28, 233, lambda a: a[2] == 14), "ruleset": (444, 444, every), "rule": (445, 445, every), "restrict": (446, 446, every), "clone": (56, 220, lambda a: a[0] == 0x50f00), "mprotect": (10, 226, lambda a: a[2] == 0),
        "mmap": (9, 222, lambda a: a[2] == 3 and a[3] == 0x4022), "clock": (228, 113, lambda a: bool(p & C)),
        **{n: (x, y, lambda a: bool(p & F)) for n, x, y in [("openat", 257, 56), ("fstat", 5, 80), ("lseek", 8, 62), ("fsync", 74, 82), ("unlinkat", 263, 35), ("mkdirat", 258, 34), ("renameat2", 316, 276), ("getdents64", 217, 61), ("newfstatat", 262, 79), ("fchown", 93, 55)]},
        "fchmod": (91, 52, lambda a: bool(p & F) and a[1] & 0xfffffe00 == 0),
        **{n: (x, y, lambda a: bool(p & N)) for n, x, y in [("sendto", 44, 206), ("accept4", 288, 242), ("ppoll", 271, 73), ("connect", 42, 203), ("bind", 49, 200), ("listen", 50, 201), ("shutdown", 48, 210), ("getsockname", 51, 204), ("getrandom", 318, 278)]},
        "socket": (41, 198, lambda a: bool(p & N) and a[0] == 2 and a[1] & ~0x80000 in (1, 2)), "setsockopt": (54, 208, lambda a: bool(p & N) and a[1] in (1, 6))}
SPECIAL = {"fchmod": [(3, m) for m in (0, 0o600, 0o644, 0o777, 0o1000, 0o1777, 0o2755, 0o4755, 0o100644, -1)], "clone": [(0x50f00, 0), (0x11, 0), (0x50f01, 0), (0, 0)], "mprotect": [(0, 0, k) for k in range(8)], "mmap": [(0, 0, a, b) for a in range(8) for b in (0x4022, 0x22, 2, 0x4032, 1)],
           "socket": [(d, t | c) for d in (0, 1, 2, 10, 16, 17) for t in range(1, 7) for c in (0, 0x80000, 0x800)], "setsockopt": [(3, l) for l in (0, 1, 2, 6, 17, 41, 255)]}
for t, ai, arch, emu in [(native, 0, 0xC000003E, []), ("arm64 linux", 1, 0xC00000B7, ["qemu-aarch64", "-cpu", "max"]), ("riscv64 linux", 1, 0xC00000F3, ["qemu-riscv64"])]:
    lists = [[int(x) for x in l.split()] for l in subprocess.run(emu + [build(DUMP, "dump", t)], capture_output=True, text=True).stdout.splitlines()]; n = 0; wrong = []
    for p in range(64):
        tab = table(p); known = {v[ai]: (k, v[2]) for k, v in tab.items()}
        for nr in list(range(600)) + [2**30 + i for i in range(600)] + [2**32 - 1]:
            name, f = known.get(nr, ("?", lambda a: False))
            for a in SPECIAL.get(name, [(fd,) for fd in (0, 1, 2, 3, 1000)] if name in ("read", "write") else [(0,)]):
                a = tuple(a) + (0,) * (6 - len(a)); n += 1
                if run_bpf(lists[p], arch, nr, a) != f(a): wrong.append((p, nr, name, a))
        if any(run_bpf(lists[p], x, nr, (2,) * 6) for x in {0x40000003, 0xC00000B7, 0xC000003E, 0xC00000F3, 0} - {arch} for nr in range(600)): wrong.append((p, "other processor"))
    ok(len(lists) == 64 and not wrong, f"{t}: list for the kernel, 64 sets of permissions, {n} calls, up to {max(map(len, lists))} instructions", wrong[:5])
# ---- live, on this machine ----
def attempt(perms, call, name):
    # 'forge' code that makes any system call from a program that declares only 'perms'
    src = f"""use io;
fn go() -> i64 uses {perms} {{ raw {{ return {call}; }} }}
fn main() -> i64 uses {perms} {{ return go() & 127; }}
"""
    return subprocess.run([build(src, "a")], capture_output=True, timeout=10, cwd=tmp).returncode
SYS = -signal.SIGSYS
for perms, what, call in [("file", "start a program", "syscall(59, 0, 0, 0)"), ("file", "fork", "syscall(57)"), ("file", "clone a process", "syscall(56, 17, 0, 0, 0, 0)"), ("file", "clone3", "syscall(435, 0, 0)"),
        ("file", "open a socket", "syscall(41, 2, 1, 0)"), ("file", "memory that can run code", "syscall(9, 0, 4096, 7, 34, -1, 0)"), ("file", "make memory run code", "syscall(10, 0, 4096, 5)"),
        ("file", "watch another process", "syscall(101, 16, 1, 0, 0)"), ("file", "send a signal", "syscall(62, 1, 0)"), ("file", "32-bit numbering", "syscall(1073741883, 0, 0, 0)"), ("file", "read the clock", "syscall(228, 1, 0)"), ("file", "set a file to run as its owner", "syscall(91, 9, 2541)"),
        ("file", "write to standard output", "syscall(1, 1, 0, 0)"), ("file", "read standard input", "syscall(0, 0, 0, 0)"), ("net", "open a file", "syscall(257, -100, 0, 0, 0)"), ("net", "a raw socket", "syscall(41, 2, 3, 1)"),
        ("net", "a local socket", "syscall(41, 1, 1, 0)"), ("net", "io_uring", "syscall(425, 1, 0)"), ("net", "bpf", "syscall(321, 0, 0, 0)"), ("file, net", "loosen the list", "syscall(317, 1, 0, 0)")]:
    r = attempt(perms, call, "a"); ok(r == SYS, f"uses {perms}: {what} ends the program", r)
for perms, what, call in [("file", "open a file", "syscall(257, -100, 0, 0, 0)"), ("net", "a TCP socket", "syscall(41, 2, 1, 0)"), ("sys", "anything, with 'sys'", "syscall(39)")]:
    r = attempt(perms, call, "a"); ok(r >= 0, f"uses {perms}: {what} works", r)
# directories and ports
os.makedirs(tmp + "/in/sub"); os.makedirs(tmp + "/out"); os.makedirs(tmp + "/both")
for f in ("in/a", "in/sub/b", "out/c", "both/d"): open(f"{tmp}/{f}", "w").write("x")
os.symlink("../out/c", tmp + "/in/link"); os.symlink("../out", tmp + "/in/way")
LIM = """use net, lock;
fn try[a](what: [u8]@a, s: own stream) uses write { borrow p: stream@q = s { print(what); print(" "); print_int(stream_error(p)); print("\\n"); } drop(s); }
fn list[p](path: [u8]@p) uses write, file { region r { print("list "); print(path); print(" "); print_int(list_dir(r, path).error); print("\\n"); } }
fn main() -> i64 uses write, file, net, clock {
  assert(locked());
  let early: own stream = open_read("out/c");
  print_int(limit_files("in", "both")); print("\\n");
  borrow e: stream@q = early { print_int(file_size(e)); print("\\n"); } drop(early);
  try("in/a", open_read("in/a")); try("in/sub/b", open_read("in/sub/b")); try("in/new", open_write("in/new")); try("in/a", open_append("in/a"));
  try("in/../out/c", open_read("in/../out/c")); try("in/link", open_read("in/link")); try("/etc/passwd", open_read("/etc/passwd")); try("/proc/self/mem", open_read("/proc/self/mem"));
  try("both/d", open_read("both/d")); try("both/new", open_write("both/new")); print_int(remove_file("both/new")); print("\\n"); print_int(remove_file("in/a")); print("\\n");
  list("in"); list("in/sub"); list("both"); list("out"); list("."); list("/etc"); list("in/way");       // in/way leads to out
  print_int(limit_ports("", "9")); print("\\n");
  try("listen", listen(ip(127, 0, 0, 1), 0)); try("port 9", connect(ip(127, 0, 0, 1), 9, 1000)); try("port 10", connect(ip(127, 0, 0, 1), 10, 1000));
  print_int(limit_files("in:both", "in:both")); print("\\n"); try("in/a", open_append("in/a")); try("both/d", open_append("both/d"));
  parallel i in 0..8 { let s: own stream = open_read("out/c"); borrow p: stream@q = s { assert(stream_error(p) == -13); } drop(s); }
  print_int(limit_files("", "")); print("\\n");
  list("in"); list("both");
  return 0;
}
"""
src = open(root + "/lib/io.ore").read(); rm = "remove_file" if "fn remove_file" in src else "remove"
abi = ctypes.CDLL(None).syscall(444, None, 0, 1)
if abi >= 4:
    r = subprocess.run([build(LIM.replace("remove_file", rm), "lim")], capture_output=True, text=True, cwd=tmp, timeout=20)
    want = "0\n1\nin/a 0\nin/sub/b 0\nin/new -13\nin/a -13\nin/../out/c -13\nin/link -13\n/etc/passwd -13\n/proc/self/mem -13\nboth/d 0\nboth/new 0\n0\n-13\nlist in 0\nlist in/sub 0\nlist both 0\nlist out -13\nlist . -13\nlist /etc -13\nlist in/way -13\n0\nlisten -13\nport 9 -111\nport 10 -13\n0\nin/a -13\nboth/d 0\n-16\nlist in 0\nlist both 0\n"
    ok(r.stdout == want and r.returncode == 0, "directories and ports: only those named, also from other threads", r.stdout + r.stderr + str(r.returncode))
else: print("skip directories and ports: this Linux has no Landlock")
# the compiler itself: standard input, output and messages, nothing else
r = subprocess.run([sys.executable, "-c", f"""
import os, subprocess
p = subprocess.Popen(["{root}/build/orec"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
import time
for i in range(100):
    s = open(f"/proc/{{p.pid}}/status").read()
    if "Seccomp:\\t2" in s and "NoNewPrivs:\\t1" in s: print("locked"); break
    time.sleep(.01)
p.kill()"""], capture_output=True, text=True); ok(r.stdout == "locked\n", "the compiler runs locked down", r.stdout + r.stderr)
print(f"{fails} failures"); sys.exit(fails > 0)
