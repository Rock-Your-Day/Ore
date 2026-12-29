#!/usr/bin/env python3
"""Every built-in with every kind of wrong value: the compiler must accept it or answer with an error in the right
place, never fail itself. tests/errors.py [HOW_MANY_PER_BUILT_IN]"""
import concurrent.futures as cf, itertools, os, random, re, subprocess, sys
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); per = int(sys.argv[1]) if len(sys.argv) > 1 else 60
names = """len sub row fix flat bytes copy new push pop append resize drop clone share read write clock log exit bits from_bits from_bits64 sqrt min max abs lshr
equal hash vload vstore splat fma vsum vdot assert tcfg tzero tload tstore tdp tdpu trel addr peek poke forge syscall invoke entry to_stream stream_id atomic_add i64 f32 f64 print P E.A f""".split()
values = ['5', '2.5', 'true', '"t"', 's', 'l', 'a', 'x', 'p', 'o', 'c', 'r', 'v', 'e', 'i', 'u', 'g', 'f64(1)', '-1', 'own', '[i64]', 'main', 'q', 'V', 'none']
std = f"const HEAP_BYTES: i64 = 1000000;\n" + "".join(open(f"{root}/lib/{l}.ore").read() for l in ("rt", "fmt"))
head = f"target x86_avx512 linux; package _ {len(std.encode())};\n" + std + """struct P { x: i64 } enum E { A, B(i64) } struct Q@r { t: [u8]@r } global V: [f32: 64]; fn f(a: i64) -> i64 { return a; }
fn main() -> i64 uses sys, read, write, clock, file, net { region r { let s: [i64]@r = new(r, [i64], 3); let l: list [i64]@r = new(r, list [i64]); let a: [f32: 2, 8]@r = new(r, [f32: 2, 8]);
let i: [i32]@r = new(r, [i32], 9); let u: [u8]@r = new(r, [u8], 9); let g: [i8]@r = new(r, [i8], 9); let x: f64 = 1.5; let p: P = P(1); let q: Q@r = Q("a"); let v: vf32 = splat(1.0); let e: E = E.A; let o: own [i64] = new(own, [i64], 2); let c: rc [i64] = share(new(own, [i64], 2));
"""
rnd = random.Random(1); calls = []
for n in names:
    calls += [f"{n}()"] + [f"{n}({v})" for v in values] + [f"{n}({', '.join(rnd.choice(values) for _ in range(rnd.choice([2, 2, 3, 3, 4, 5])))})" for _ in range(per)]
for a, b in itertools.product(values, values): calls.append(f"{a} {rnd.choice(['+', '-', '*', '/', '%', '==', '<', '&&', '|', '<<'])} {b}")
for a in values: calls += [f"{a}[0]", f"{a}[1, 2]", f"{a}.x", f"-{a}", f"!{a}", f"match {a} {{ else {{ }} }}", f"{a} = 1", f"if {a} {{ }}", f"for k in 0..{a} {{ }}", f"borrow w: [i64]@w = {a} {{ }}", f"return {a}"]
def go(c):
    kinds = [c + ";"] if c.split()[0] in ("match", "if", "for", "borrow", "return") or " = " in c else [f"raw {{ let y: i64 = {c}; }}", f"raw {{ {c}; }}"]
    for s in kinds:
        r = subprocess.run([root + "/build/orec"], input=(head + s + " } return 0; }\n").encode(), capture_output=True)
        if r.returncode != 0 and not re.search(rb": E\d+ [a-z]", r.stderr): return f"{s}: {r.returncode} {r.stderr[:200]}"
with cf.ThreadPoolExecutor(4) as ex: bad = [x for x in ex.map(go, calls) if x]
for b in bad[:15]: print(b)
print(f"{len(calls)} calls, {len(bad)} failures of the compiler"); sys.exit(bool(bad))
