#!/usr/bin/env python3
"""Random programs that calculate with 64-bit floats in structs and arrays, as in simulations: the same steps for x and y,
sums of products, divisions and square roots, results stored next to each other, variables that change, places in memory
that may be the same. compiler/06_pair.ore does such steps two at a time and in another order. Compared bit by bit with
the compiler without its optimizer. Usage: tests/fuzz_pairs.py [COUNT] [SEED] [TARGET ...]"""
import concurrent.futures as cf, os, random, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuzz_loops import plain, root as ROOT

F = ["x", "y", "z", "vx", "vy", "vz", "m"]
class Gen:
    def __init__(g, seed):
        r = g.r = random.Random(seed); g.n = 0; g.wild = r.random() < .15; g.nan = r.random() < .15; g.ints = r.random() < .3
    def name(g): g.n += 1; return f"t{g.n}"
    def who(g): return g.r.choice(["0", "1", "2", "3", "i", "j", "i", "j", *(["k", "k + 3"] if g.wild else [])])
    def place(g, f=None): return f"b[{g.who()}].{f or g.r.choice(F)}" if g.r.random() < .75 else f"a[{g.r.choice(['0', '1', '2', '3', '4', '5', 'i', 'i + 1', 'j', 'j + 1', 'j + 2', *(['k'] if g.wild else [])])}]"
    def leaf(g, vs):
        k = g.r.random()
        if vs and k < .6: return g.r.choice(vs[-8:])
        if k < .92: return g.place()
        return g.r.choice(["0.5", "2.0", "-1.25", "0.0", "3.0"])
    def e(g, vs, d):
        r = g.r
        if d <= 0 or r.random() < .2: return g.leaf(vs)
        k = r.random(); a, b = g.e(vs, d - 1), g.e(vs, d - 1)
        if k < .75: return f"({a} {r.choice('++--***')} {b})"
        if k < .83: return f"({a} / {b})"
        if k < .90: return f"sqrt({a if g.nan else 'abs(' + a + ')'})"
        if k < .97: return f"{r.choice(['min', 'max'])}({a}, {b})"
        return f"abs({a})"
    def twin(g, vs, d):
        # the same steps for two or three fields next to each other
        r = g.r; s = r.choice([["x", "y"], ["x", "y", "z"], ["vx", "vy"], ["vx", "vy", "vz"], ["y", "z"], ["z", "vx"]]); p, q = g.who(), g.who(); u = [g.name() for _ in s]; o = []
        w = g.leaf(vs); op = r.choice("+-*"); op2 = r.choice("+-*"); same = r.random() < .85
        form = r.randrange(4)
        for n, f in zip(u, s):
            if not same and r.random() < .3: op = r.choice("+-*/")
            e = [f"b[{p}].{f} {op} b[{q}].{f}", f"b[{p}].{f} {op} ({w} * b[{q}].{f})", f"(b[{p}].{f} {op} {w}) {op2} b[{q}].{f}", f"{w} / (b[{p}].{f} {op} b[{q}].{f})"][form]
            o.append(f"let {n}: f64 = {e};")
        more = [*u]
        if r.random() < .6:
            t = g.name(); e = f"({u[0]} * {u[0]}) + ({u[1]} * {u[1]})"
            if len(u) > 2: e = f"({e}) + ({u[2]} * {u[2]})"
            o.append(f"let {t}: f64 = {e};"); more.append(t)
            if r.random() < .7: t2 = g.name(); o.append(f"let {t2}: f64 = {r.choice([w, '0.01', '1.0'])} / ({t} * sqrt({t}));"); more.append(t2)
        if r.random() < .6:
            to = g.who(); k = g.leaf(vs + more)
            for n, f in zip(u, r.choice([s, s, s, s[::-1]])):
                o.append(f"b[{to}].{f} = b[{to}].{f} {op} ({n} * {k});" if r.random() < .9 else f"b[{to}].{f} = {n};")
        return o, more
    def piece(g, vs, vars_):
        r = g.r; o = []
        for _ in range(r.randint(2, 9)):
            k = r.random()
            if k < .45: p, m = g.twin(vs + vars_, 2); o += p; vs = vs + m
            elif k < .65: t = g.name(); o.append(f"let {t}: f64 = {g.e(vs + vars_, 3)};"); vs = vs + [t]
            elif k < .78 and vars_: o.append(f"{r.choice(vars_)} = {g.e(vs + vars_, 2)};")
            elif k < .93: o.append(f"{g.place()} = {g.e(vs + vars_, 2)};")
            elif g.ints: o.append(r.choice(["n = (n * 31) + i;", "n = n + w[i & 3];", "w[(i + j) & 3] = n;", f"n = n + i64(min(max({g.leaf(vs + vars_)}, -1000.0), 1000.0));", f"n = n / (1 + (i & 7));"]))
            elif r.random() < .5: o.append(f"if {g.leaf(vs + vars_)} < {g.leaf(vs + vars_)} {{ {g.place()} = {g.leaf(vs + vars_)}; }}")
        return o
    def program(g):
        r = g.r; vars_ = [f"s{i}" for i in range(r.randint(0, 4))]; o = [f"var {v}: f64 = {r.choice(['0.0', '1.0', '0.75'])};" for v in vars_]
        hi = r.choice(["2", "4", "h"]); o.append(f"for i in 0..{hi} {{")
        if r.random() < .5: o.append(f"for j in {r.choice(['0', '(i + 1)'])}..{r.choice(['4', '4', 'h'])} {{"); o += g.piece([], vars_); o.append("}")
        else: o.append(f"let j: i64 = {r.choice(['i + 1', '3 - i', '(i * 2) & 3', '2'])};"); o += g.piece([], vars_)
        if r.random() < .3: o += [re.sub(r"\bj\b", "i", l) for l in g.piece([], vars_)] if o.count("}") else g.piece([], vars_)
        o.append("}")
        if r.random() < .4: o += [re.sub(r"\bj\b", "1", re.sub(r"\bi\b", "0", l)) for l in g.piece([], vars_)]
        text = "\n    ".join(o); show = " ".join(f"print_int(tidy({v})); print(\" \");" for v in vars_)
        return f"""struct Body {{ x: f64, y: f64, z: f64, vx: f64, vy: f64, vz: f64, m: f64 }}
fn tidy(x: f64) -> i64 {{ if x != x {{ return 7; }} return bits(x); }}
fn work[r](b: [Body]@r, a: [f64]@r, w: [i64]@r, h: i64, k: i64) uses write {{
    var n: i64 = k;
    {text}
    {show} print_int(n); print("\\n");
}}
fn main() -> i64 uses write {{
  region r {{
    let b: [Body]@r = new(r, [Body], {r.choice([4, 4, 4, 5, 8])}); let a: [f64]@r = new(r, [f64], {r.choice([8, 8, 7, 40])}); let w: [i64]@r = new(r, [i64], 4);
    for i in 0..len(b) {{ let q: f64 = f64(i) + 0.3; b[i] = Body(q * 1.7, 3.1 - q, q * q, 0.01 * q, 0.2 - (0.03 * q), q / 7.0, 1.0 / (q + 2.0)); }}
    for i in 0..len(a) {{ a[i] = (f64((i * 37) % 11) - 4.5) / 3.0; }}
    for s in 0..3 {{
      work(b, a, w, {r.choice(['4', '4', '3', '2 + (s & 1)'])}, {r.choice(['s', 's', '1', 's * 3', '-1', 's * 4', 's << 40', 's << 40', '(s << 40) + 1'])});
      var t: i64 = 0; for i in 0..len(b) {{ t = (t * 31) + tidy(b[i].x); t = (t * 31) + tidy(b[i].y); t = (t * 31) + tidy(b[i].z); t = (t * 31) + tidy(b[i].vx); t = (t * 31) + tidy(b[i].vy); t = (t * 31) + tidy(b[i].vz); t = (t * 31) + tidy(b[i].m); }}
      for i in 0..len(a) {{ t = (t * 31) + tidy(a[i]); }} print_int(t); print("\\n");
    }}
  }}
  return 0;
}}
"""

def job(a):
    seed, tmp, old, ts = a; text = Gen(seed).program(); src = f"{tmp}/p{seed}.ore"; open(src, "w").write(text); res = []
    for t, orec in [(ts[0], old)] + [(t, None) for t in ts]:
        out = f"{tmp}/p{seed}.{len(res)}"; env = dict(os.environ); env.update({"OREC": orec} if orec else {})
        b = subprocess.run([f"{ROOT}/tools/ore", "build", "-t", t, "-o", out, src], capture_output=True, text=True, env=env)
        if b.returncode: return seed, "build", f"{t}: {b.stdout + b.stderr}"[:300], 0
        try: p = subprocess.run((["qemu-aarch64"] if t.startswith("arm64") else []) + [out], capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired: return seed, "slow", t, 0
        res.append((p.returncode, p.stdout if p.returncode == 0 else "", p.stderr)); os.unlink(out)
    if any(x != res[0] for x in res): return seed, "differs", str([(x[0], x[1][:80], x[2][:80]) for x in res]), 0
    os.unlink(src); return seed, "stop" if res[0][0] else "ok", "", 1

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; first = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    ts = sys.argv[3:] or ["x86_avx512 linux", "x86_avx2 linux", "arm64 linux"]
    tmp = tempfile.mkdtemp(prefix="pairs."); old = plain(tmp); c = {}
    with cf.ThreadPoolExecutor(os.cpu_count()) as ex:
        for seed, k, why, _ in ex.map(job, [(s, tmp, old, ts) for s in range(first, first + n)]):
            c[k] = c.get(k, 0) + 1
            if k not in ("ok", "stop"): print(f"{tmp}/p{seed}.ore {k}: {why}")
    bad = n - c.get("ok", 0) - c.get("stop", 0)
    print(f"{n - bad}/{n} random float programs agree with the compiler without optimizer on {', '.join(ts)}; {c.get('stop', 0)} stopped with an error"); sys.exit(bad > 0)
