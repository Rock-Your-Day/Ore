#!/usr/bin/env python3
"""Number literals: every one is either exactly rounded or refused. Compares with Python. tests/literals.py [SEED]"""
import os, random, struct, subprocess, sys, tempfile
from fractions import Fraction
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); ore = os.path.join(root, "tools/ore"); random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
tmp = tempfile.mkdtemp(); src = os.path.join(tmp, "a.ore"); bad = 0
def run(body):
    open(src, "w").write("fn main() -> i64 uses write {\n" + body + "\nreturn 0; }\n")
    p = subprocess.run([ore, "run", src], capture_output=True, text=True); return p.returncode, p.stdout.split(), p.stderr
def f32(s):
    # exactly rounded: going through f64 first could round twice
    x = Fraction(s); y = struct.unpack("<f", struct.pack("<f", float(s)))[0]; b = struct.unpack("<i", struct.pack("<f", y))[0]
    c = [struct.unpack("<f", struct.pack("<i", k))[0] for k in (max(b - 1, 0), b, b + 1)]
    return min(zip(c, (max(b - 1, 0), b, b + 1)), key=lambda t: (abs(Fraction(t[0]) - x), t[1] & 1))[1]
def number():
    k = random.randrange(6); d = lambda n: "".join(random.choice("0123456789") for _ in range(n))
    if k == 0: return f"{random.randrange(10**random.randrange(1, 9))}.{d(random.randrange(1, 23))}"
    if k == 1: return repr(struct.unpack("<d", struct.pack("<q", random.randrange(0x7f0 << 52)))[0]).replace("+", "")
    if k == 2: return f"{d(random.randrange(1, 32))}.0"
    if k == 3: # half way between two f64, and just beside it, as far as 32 digits reach
        x = random.randrange(2**52, 2**53); return f"{2 * x + 1}{random.choice(['.0', '.00000000000001', '.0000000001'])}"
    if k == 4: x = random.randrange(2**52, 2**53) * 2 + 1; return f"{x * 2**random.randrange(1, 40)}.0"
    return f"{random.randrange(1, 10)}.{d(random.randrange(1, 31))}e{random.randrange(-300, 300)}"
nums = [n for n in (number() for _ in range(5000)) if n != "0.0" and 1e-320 < float(n) < 1.7e308]; body = []
for i, n in enumerate(nums): body.append(f"let a{i}: f64 = {n}; print_int(bits(a{i})); print(\" \");")
small = [n for n in nums if 1e-37 < float(n) < 3e38]
for i, n in enumerate(small): body.append(f"let b{i}: f32 = {n}; print_int(bits(b{i})); print(\" \");")
def part(lines, want):
    global bad
    # one function per 200 literals keeps each function small
    fns = ["fn part%d() uses write {\n%s\n}" % (k, "\n".join(lines[i:i + 200])) for k, i in enumerate(range(0, len(lines), 200))]
    open(src, "w").write("\n".join(fns) + "\nfn main() -> i64 uses write { " + " ".join(f"part{k}();" for k in range(len(fns))) + " return 0; }\n")
    p = subprocess.run([ore, "run", src], capture_output=True, text=True); got = p.stdout.split()
    if p.returncode or len(got) != len(want): bad += 1; print("does not run", p.stderr[:300]); return
    for g, (n, w) in zip(got, want):
        if int(g) != w: bad += 1; print("wrong", n, g, w)
want = [(n, struct.unpack("<q", struct.pack("<d", float(n)))[0]) for n in nums] + [(n, f32(n)) for n in small]; part(body, want)
ints = ["0", "007", "9223372036854775807", "-9223372036854775808", "00000000000000000000012", "0xffffffffffffffff", "0x00000000000000000010", "1000000000000000000"]
rc, out, err = run("\n".join(f"let c{i}: i64 = {n}; print_int(c{i}); print(\" \");" for i, n in enumerate(ints)))
if out != ["0", "7", "9223372036854775807", "-9223372036854775808", "12", "-1", "16", "1000000000000000000"]: bad += 1; print(out, err)
for n, t in [("9223372036854775808", "i64"), ("(3 - 9223372036854775809)", "i64"), ("9999999999999999999", "i64"), ("18446744073709551616", "i64"), ("99999999999999999999999999", "i64"), ("0x10000000000000000", "i64"), ("0x", "i64"),
             ("1e400", "f64"), ("2e308", "f64"), ("1e-400", "f64"), ("1e-330", "f64"), ("1.23456789012345678901234567890123456", "f64"), ("1e99999999999999999999", "f64"), ("1e39", "f32")]:
    rc, out, err = run(f"let x: {t} = {n};")
    if rc == 0 or ("E24" not in err and "E4" not in err): bad += 1; print("accepted", n, err)
print(f"{len(want) + len(ints)} literals, {bad} wrong"); sys.exit(bad > 0)
