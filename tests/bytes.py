#!/usr/bin/env python3
"""Byte loops: the same answer as Python, and proof that the 16-bit-lane path is used.
Usage: tests/bytes.py [count] [seed] [target ...]"""
import os, platform, random, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from targets import RUN as TARGET_RUN
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
targets = sys.argv[3:] or ["arm64 linux", "x86_avx2 linux"]
rnd = random.Random(seed)
run = dict(TARGET_RUN)
if platform.machine() in ("aarch64", "arm64"):
    run["arm64 linux"] = []
    run["x86_avx2 linux"] = ["qemu-x86_64", "-cpu", "max"]
    run["x86_avx512 linux"] = ["qemu-x86_64", "-cpu", "max"]
if sys.platform == "darwin": run["arm64 macos"] = []
NS = [0, 1, 7, 8, 9, 15, 16, 17, 31, 33, 255, 1000]
while len(NS) < N:
    NS.append(rnd.randrange(0, 1024))
NS = NS[:max(N, 1)]
MASK64 = (1 << 64) - 1
def w64(x):
    x &= MASK64
    return x - (1 << 64) if x >> 63 else x
def w8(x):
    x &= 255
    return x - 256 if x >= 128 else x
def checksum(vals):
    s = 0
    for v in vals:
        s = w64(s * 3 + v)
    return s
A = [(i * 7 + 3) & 255 for i in range(1024)]
B = [(i * 13 + 1) & 255 for i in range(1024)]
S = [w8(i - 200) for i in range(1024)]
T = [w8(i * 3) for i in range(1024)]
OPS = {
    # name: (function, call, expected values per n, arm pattern, x86 opcode)
    "add": ("fn op[a, b, c](d: [u8]@a, x: [u8]@b, y: [u8]@c, n: i64) { for i in 0..n { d[i] = x[i] + y[i]; } }",
            "op(sub(c, 0, n), sub(a, 0, n), sub(b, 0, n), n)",
            lambda n: [(A[i] + B[i]) & 255 for i in range(n)], 0x4E608400, 0xFD),
    "minus": ("fn op[a, b, c](d: [u8]@a, x: [u8]@b, y: [u8]@c, n: i64) { for i in 0..n { d[i] = x[i] - y[i]; } }",
              "op(sub(c, 0, n), sub(a, 0, n), sub(b, 0, n), n)",
              lambda n: [(A[i] - B[i]) & 255 for i in range(n)], 0x6E608400, 0xF9),
    "neg": ("fn op[a, b](d: [u8]@a, x: [u8]@b, n: i64) { for i in 0..n { d[i] = 0 - x[i]; } }",
            "op(sub(c, 0, n), sub(a, 0, n), n)",
            lambda n: [(-A[i]) & 255 for i in range(n)], 0x6E608400, 0xF9),
    "addk": ("fn op[a, b](d: [u8]@a, x: [u8]@b, n: i64) { for i in 0..n { d[i] = x[i] + 300; } }",
             "op(sub(c, 0, n), sub(a, 0, n), n)",
             lambda n: [(A[i] + 300) & 255 for i in range(n)], 0x4E608400, 0xFD),
    "eq": ("fn op[a, b, c](d: [u8]@a, x: [u8]@b, y: [u8]@c, n: i64) { for i in 0..n { d[i] = i64(x[i] == y[i]); } }",
           "op(sub(c, 0, n), sub(a, 0, n), sub(b, 0, n), n)",
           lambda n: [1 if A[i] == B[i] else 0 for i in range(n)], 0x6E608C00, 0x75),
    "ne": ("fn op[a, b, c](d: [u8]@a, x: [u8]@b, y: [u8]@c, n: i64) { for i in 0..n { d[i] = i64(x[i] != y[i]); } }",
           "op(sub(c, 0, n), sub(a, 0, n), sub(b, 0, n), n)",
           lambda n: [1 if A[i] != B[i] else 0 for i in range(n)], 0x6E608C00, 0x75),
    "fill": ("fn op[a](d: [u8]@a, v: i64, n: i64) { for i in 0..n { d[i] = v; } }",
             "op(sub(c, 0, n), 300, n)",
             lambda n: [300 & 255 for i in range(n)], 0x4E020C00, 0x79),
    "i8load": ("fn op[a, b, c](d: [u8]@a, x: [i8]@b, y: [i8]@c, n: i64) { for i in 0..n { d[i] = x[i] - y[i]; } }",
               "op(sub(c, 0, n), sub(s, 0, n), sub(t, 0, n), n)",
               lambda n: [(S[i] - T[i]) & 255 for i in range(n)], 0x6E608400, 0xF9),
    "band": ("fn op[a, b, c](d: [u8]@a, x: [u8]@b, y: [u8]@c, n: i64) { for i in 0..n { d[i] = x[i] & y[i]; } }",
             "op(sub(c, 0, n), sub(a, 0, n), sub(b, 0, n), n)",
             lambda n: [A[i] & B[i] for i in range(n)], 0, 0),
    "bor": ("fn op[a, b, c](d: [u8]@a, x: [u8]@b, y: [u8]@c, n: i64) { for i in 0..n { d[i] = x[i] | y[i]; } }",
            "op(sub(c, 0, n), sub(a, 0, n), sub(b, 0, n), n)",
            lambda n: [A[i] | B[i] for i in range(n)], 0, 0),
    "bxor": ("fn op[a, b, c](d: [u8]@a, x: [u8]@b, y: [u8]@c, n: i64) { for i in 0..n { d[i] = x[i] ^ y[i]; } }",
             "op(sub(c, 0, n), sub(a, 0, n), sub(b, 0, n), n)",
             lambda n: [A[i] ^ B[i] for i in range(n)], 0, 0),
    "mul": ("fn op[a, b](d: [u8]@a, x: [u8]@b, n: i64) { for i in 0..n { d[i] = x[i] * 3; } }",
            "op(sub(c, 0, n), sub(a, 0, n), n)",
            lambda n: [(A[i] * 3) & 255 for i in range(n)], 0, 0),
    "bigk": ("fn op[a, b](d: [u8]@a, x: [u8]@b, n: i64) { for i in 0..n { d[i] = x[i] + 40000; } }",
             "op(sub(c, 0, n), sub(a, 0, n), n)",
             lambda n: [(A[i] + 40000) & 255 for i in range(n)], 0, 0),
    "wide": ("fn op[a, b](d: [u8]@a, x: [u8]@b, n: i64) { for i in 0..n { d[i] = x[i] * 1000000; } }",
             "op(sub(c, 0, n), sub(a, 0, n), n)",
             lambda n: [(A[i] * 1000000) & 255 for i in range(n)], 0, 0),
    "shift": ("fn op[a, b](d: [u8]@a, x: [u8]@b, n: i64) { for i in 0..n { d[i] = x[i] << 1; } }",
              "op(sub(c, 0, n), sub(a, 0, n), n)",
              lambda n: [(A[i] << 1) & 255 for i in range(n)], 0, 0),
    "i8store": ("fn op[a, b](d: [i8]@a, x: [i8]@b, n: i64) { for i in 0..n { d[i] = x[i] + 1; } }",
                "op(sub(u, 0, n), sub(s, 0, n), n)",
                lambda n: [w8(S[i] + 1) for i in range(n)], 0, 0),
    "reduce": ("fn op[a](x: [u8]@a, n: i64) -> i64 { var s: i64 = 0; for i in 0..n { s = s + x[i]; } return s; }",
               "op(sub(a, 0, n), n)",
               lambda n: [sum(A[:n])], 0, 0),
}
def program(op):
    fn, call, _, _, _ = OPS[op]
    if op == "i8store":
        check = "var sum: i64 = 0; for i in 0..n { sum = (sum * 3) + u[i]; } print_int(sum); print(\"\\n\");"
    elif op == "reduce":
        check = "print_int(" + call + "); print(\"\\n\");"
        call = ""
    else:
        check = "var sum: i64 = 0; for i in 0..n { sum = (sum * 3) + c[i]; } print_int(sum); print(\"\\n\");"
    if call:
        call = call + ";"
    return f"""//@bytes fuzz
global NS: [i64: {len(NS)}] = [{', '.join(map(str, NS))}];
{fn}
fn main() -> i64 uses write {{
  region r {{
    let a: [u8]@r = new(r, [u8], 1024);
    let b: [u8]@r = new(r, [u8], 1024);
    let c: [u8]@r = new(r, [u8], 1024);
    let s: [i8]@r = new(r, [i8], 1024);
    let t: [i8]@r = new(r, [i8], 1024);
    let u: [i8]@r = new(r, [i8], 1024);
    for i in 0..1024 {{ a[i] = (i * 7) + 3; b[i] = (i * 13) + 1; s[i] = i - 200; t[i] = i * 3; }}
    for k in 0..{len(NS)} {{
      let n: i64 = NS[k];
      {call}
      {check}
    }}
  }}
  return 0;
}}
"""
def has_arm(data, base):
    # dup's immediate occupies the bits that are a register in add/sub/compare
    mask = 0xFFFFFC00 if base == 0x4E020C00 else 0xFFE0FC00
    want = base & mask
    for off in range(len(data) - 3):
        w = int.from_bytes(data[off:off + 4], "little")
        if (w & mask) == want:
            return True
    return False
def has_x86(data, opcode):
    for i in range(len(data) - 3):
        if data[i] == 0xC5 and data[i + 2] == opcode and (data[i + 1] & 4) and (data[i + 1] & 3) == 1:
            return True
        if i + 3 < len(data) and data[i] == 0xC4 and data[i + 3] == opcode and (data[i + 2] & 4) and (data[i + 2] & 3) == 1:
            return True
    return False
def expected(op, n):
    vals = OPS[op][2](n)
    return checksum(vals)
bad = 0
tmp = tempfile.mkdtemp()
for target in targets:
    for op in OPS:
        src = os.path.join(tmp, "b.ore")
        out = os.path.join(tmp, "b.out")
        open(src, "w").write(program(op))
        b = subprocess.run([root + "/tools/ore", "build", "-t", target, "-o", out, src], capture_output=True, text=True)
        if b.returncode:
            print(f"BUILD FAIL {target} {op}: {b.stderr[:300]}")
            bad += 1
            continue
        r = subprocess.run(run.get(target, []) + [out], capture_output=True, text=True)
        want = "".join(f"{expected(op, n)}\n" for n in NS)
        if r.returncode or r.stdout != want:
            print(f"MISMATCH {target} {op}: rc={r.returncode}\ngot {r.stdout[:300]}\nwant {want[:300]}{r.stderr[:200]}")
            bad += 1
        arm_pat, x86_op = OPS[op][3], OPS[op][4]
        data = open(out, "rb").read()
        if arm_pat and target.startswith("arm64") and not has_arm(data, arm_pat):
            print(f"NO 16-BIT PATH {target} {op}: instruction not found")
            bad += 1
        if x86_op and target.startswith("x86") and not has_x86(data, x86_op):
            print(f"NO 16-BIT PATH {target} {op}: instruction not found")
            bad += 1
        os.remove(out)
print(f"{len(targets) * len(OPS) - bad}/{len(targets) * len(OPS)} byte checks passed on {', '.join(targets)}")
sys.exit(bad > 0)
