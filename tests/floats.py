#!/usr/bin/env python3
"""Reads and prints random 64-bit floats with lib/text.ore and compares with Python, which rounds exactly."""
import os, random, struct, subprocess, sys, tempfile
from fractions import Fraction
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t = tempfile.mkdtemp(); r = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
open(t + "/n.ore", "w").write("""use text;
fn main() -> i64 uses read, write {
  region r {
    let in_: Reader@r = input(r);
    let o: list [u8]@r = new(r, list [u8]);
    while true {
      match next_line(in_) {
        None { break; }
        Some(l) {
          let w: list [[u8]@r]@r = words(r, l);
          match to_f64(w[0]) {
            None { append(o, "none\\n"); }
            Some(v) { add_int(o, bits(v)); push(o, ' '); add_f64(o, v, int_or(w[1], 0)); push(o, ' '); add_number(o, v); push(o, '\\n'); }
          }
        }
      }
    }
    print(o);
  }
  return 0;
}
""")
def b2f(b): return struct.unpack("<d", struct.pack("<Q", b))[0]
def f2b(f): return struct.unpack("<q", struct.pack("<d", f))[0]
xs = []
for i in range(20000):
    k = i % 8
    if k == 0: x = repr(b2f(r.randint(0, (2047 << 52) - 1)))
    elif k == 1: x = f"{r.randint(0, 10**r.randint(1, 25))}.{r.randint(0, 10**r.randint(1, 25))}"
    elif k == 2: x = f"{r.randint(-99999, 99999) / 8}"
    elif k == 3: x = f"{r.randint(1, 10**19)}e{r.randint(-345, 300)}"
    elif k == 4: x = repr(r.uniform(-1000, 1000))
    elif k == 5: b = r.randint(0, 2046 << 52); f = (Fraction(b2f(b)) + Fraction(b2f(b + 1))) / 2; b = f; x = None
    elif k == 6: x = f"{r.randint(0, 10**6)}.{r.choice(['5', '25', '125', '375', '0', '05', '15', '995'])}"
    else: x = r.choice(["0", "-0", "1e400", "-1e400", "1e-400", "4.9e-324", "2.4703282292062327e-324", "2.4703282292062328e-324", "1.7976931348623157e308", "1.7976931348623159e308", "9007199254740993", "x", "", "1.", ".5", "1e", "1e5x", "--1", "2.2250738585072011e-308"])
    if x is None:
        # a number exactly in the middle between two floats, sometimes a little more or less
        n, d, e = f.numerator, f.denominator, 0
        while d % 2 == 0: d //= 2; n *= 5; e -= 1
        if len(str(n)) > 790: continue
        x = f"{n}{r.choice(['', '', '0001'])}e{e}"; 
        if x.split('e')[0].endswith('0001') and len(str(n)) < 780: x = f"{n}0001e{e - 4}"
        else: x = f"{n}e{e}"
    if x == "": x = "+"
    xs.append((x, r.choice([0, 1, 2, 2, 3, 6, 15])))
subprocess.run([root + "/tools/ore", "build", "-o", t + "/n", t + "/n.ore"], check=True)
out = subprocess.run([t + "/n"], input="".join(f"{a} {b}\n" for a, b in xs), capture_output=True, text=True).stdout.splitlines(); bad = 0; longer = 0
for (x, p), g in zip(xs, out):
    try: v = float(x)
    except ValueError: v = None
    if v is None: ok = g == "none"
    else:
        w = g.split(); ok = len(w) == 3 and w[0] == str(f2b(v)) and w[1] == f"{v:.{p}f}" and (float(w[2]) == v)
        if ok and abs(v) not in (0, float("inf")): longer += len(w[2].replace("-", "").replace(".", "").split("e")[0].strip("0")) > len(repr(v).replace("-", "").replace(".", "").split("e")[0].strip("0"))
    if not ok: bad += 1; print("BAD", x, p, g, v, None if v is None else f2b(v)) if bad < 8 else None
print(f"{len(xs)} numbers, {len(out)} answers, {bad} wrong, {longer} printed longer than needed"); sys.exit(bad > 0 or len(out) != len(xs))
