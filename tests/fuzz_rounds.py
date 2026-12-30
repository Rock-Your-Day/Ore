#!/usr/bin/env python3
"""Random programs of the kind hashes, ciphers and parsers are made of: many variables that hand values to each other,
long sums, 32-bit masks, turned bits, words joined from bytes, more values than registers. Each runs as built by the
compiler and by the same compiler without its optimizer; both must print the same or stop with the same error.
Usage: tests/fuzz_rounds.py [COUNT] [SEED] [TARGET ...]"""
import concurrent.futures as cf, os, random, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuzz_loops import plain, root as ROOT

M = "4294967295"
class Gen:
    def __init__(g, seed):
        g.r = random.Random(seed); g.low = g.r.random() < .6; g.wild = g.r.random() < .2; g.n = 0
    def name(g): g.n += 1; return f"t{g.n}"
    def cut(g, e): return f"(({e}) & {M})" if g.low else f"({e})"
    def turn(g, v):
        n = g.r.randint(1, 31)
        if g.low: return f"((({v} >> {n}) | ({v} << {32 - n})) & {M})"
        return g.r.choice([f"({v} >> {n})", f"({v} << {n})", f"(lshr({v}, {n}) | ({v} << {64 - n}))"])
    def byte(g, i):
        # 4 or 8 bytes next to each other, mostly in order; sometimes one is wrong
        r = g.r; n = r.choice([4, 4, 4, 8, 3]); k = list(range(n)); f = r.random()
        s = [8 * j for j in k] if f < .4 else [8 * (n - 1 - j) for j in k]
        if r.random() < .15: s[r.randrange(n)] = 8 * r.randrange(n)
        at = list(k)
        if r.random() < .15: at[r.randrange(n)] = r.randrange(n)
        base = r.choice([f"({i} * 4)", f"({i} * {n})", f"({i} + {i})", f"{r.randint(0, 9)}", i])
        if g.wild: base = f"({base} + {r.randint(20, 60)})"
        p = [f"(b[{base} + {a}] << {q})" if q else f"b[{base} + {a}]" for a, q in zip(at, s)]
        if r.random() < .3: r.shuffle(p)
        while len(p) > 1:
            j = r.randrange(len(p) - 1); p[j:j + 2] = [f"({p[j]} {r.choice('|||+')} {p[j + 1]})"]
        return p[0]
    def leaf(g, vs, i):
        k = g.r.random(); v = g.r.choice(vs)
        if k < .5: return v
        if k < .62: return f"w[({i} * {g.r.randint(1, 3)}) & 31]"
        if k < .70: return str(g.r.choice([1, 7, 255, 65535, 4294967295, 1779033703, g.r.randrange(1 << 32)]))
        if k < .76: return i
        if k < .82: return g.byte(i)
        return g.turn(v)
    def e(g, vs, i, d):
        r = g.r
        if d <= 0 or r.random() < .15: return g.leaf(vs, i)
        k = r.random(); a, b, c = g.leaf(vs, i), g.leaf(vs, i), g.leaf(vs, i)
        if k < .4:                      # a long sum
            p = [g.e(vs, i, d - 1) for _ in range(r.randint(3, 7))]
            while len(p) > 1: j = r.randrange(len(p) - 1); p[j:j + 2] = [f"({p[j]} + {p[j + 1]})"]
            return p[0]
        if k < .5: return f"(({a} & {b}) {r.choice('^|')} (({a} ^ {M if g.low else -1}) & {c}))"
        if k < .6: return f"((({a} & {b}) {r.choice('^|')} ({a} & {c})) {r.choice('^|')} ({b} & {c}))"
        if k < .7: return f"(({g.turn(a)} ^ {g.turn(a)}) ^ {g.turn(a)})"
        x, y = g.e(vs, i, d - 1), g.e(vs, i, d - 1)
        if k < .74: return f"({x} * {y})"
        if k < .77: return f"min({x}, {y})"
        if k < .80: return f"({x} / {r.choice([3, 8, 10, 4096])})"
        if k < .85: return f"({x} - {y})"
        return f"({x} {r.choice('^&|')} {y})"
    def rounds(g, vs, times):
        r = g.r; i = g.name(); o = [f"for {i} in 0..{times} {{"]; loc = []
        order = vs[:]
        if r.random() < .3: r.shuffle(order)
        for _ in range(r.randint(1, 3)):
            t = g.name(); o.append(f"let {t}: i64 = {g.e(vs + loc, i, 2)};"); loc.append(t)
        if r.random() < .35: o.append(f"w[({i} + {r.randint(0, 40)}) & 31] = {g.leaf(vs + loc, i)};")
        if g.wild and r.random() < .4: o.append(f"w[{i} + {r.randint(0, 20)}] = {r.choice(vs)};")
        jump = r.random()
        if jump < .12: o.append(f"if ({r.choice(vs)} & 7) == {r.randrange(8)} {{ {r.choice(['continue', 'break'])}; }}")
        for a, b in zip(order, order[1:]):
            o.append(f"{a} = {g.cut(g.e(vs + loc, i, 1))};" if r.random() < .25 else f"{a} = {b};")
        o.append(f"{order[-1]} = {g.cut(g.e(vs + loc, i, 1))};")
        if r.random() < .2: a, b = r.sample(vs, 2); t = g.name(); o += [f"let {t}: i64 = {a};", f"{a} = {b};", f"{b} = {t};"]
        o.append("}"); return o
    def program(g):
        r = g.r; vs = [f"x{j}" for j in range(r.randint(3, 12))]; o = []
        for v in vs: o.append(f"var {v}: i64 = {g.cut('seed * ' + str(r.randrange(1, 1 << 31)))};")
        outer = r.random() < .5
        if outer: o.append("for z in 0..3 {")
        for _ in range(r.randint(1, 3)): o += g.rounds(vs, r.choice([8, 16, 24, 64, 80, 7, 12, 9]))
        if outer: o.append("}")
        el = "u32" if g.low else "i64"
        o = "\n    ".join(o); show = "\n  ".join(f'print_int({v}); print(" ");' for v in vs)
        return f"""fn work[r](w: [{el}]@r, b: [u8]@r, seed: i64) uses write {{
    {o}
  {show}
}}
fn main() -> i64 uses write {{
  region r {{
    let w: [{el}]@r = new(r, [{el}], 32); let b: [u8]@r = new(r, [u8], {r.choice([700, 700, 64, 40])});
    for i in 0..32 {{ w[i] = (i * 2654435761) & {M}; }}
    for i in 0..len(b) {{ b[i] = (i * 151) + 77; }}
    for s in 1..4 {{ work(w, b, s * 40503); print("\\n"); }}
    var h: i64 = 0; for i in 0..32 {{ h = (h * 31) + w[i]; }} print_int(h); print("\\n");
  }}
  return 0;
}}
"""

def job(a):
    seed, tmp, old, ts = a; text = Gen(seed).program(); src = f"{tmp}/r{seed}.ore"; open(src, "w").write(text); res = []
    for t, orec in [(ts[0], old)] + [(t, None) for t in ts]:
        out = f"{tmp}/r{seed}.{len(res)}"; env = dict(os.environ); env.update({"OREC": orec} if orec else {})
        b = subprocess.run([f"{ROOT}/tools/ore", "build", "-t", t, "-o", out, src], capture_output=True, text=True, env=env)
        if b.returncode: return seed, "build", f"{t}: {b.stdout + b.stderr}"[:300]
        try: p = subprocess.run((["qemu-aarch64"] if t.startswith("arm64") else []) + [out], capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired: return seed, "slow", t
        res.append((p.returncode, p.stdout if p.returncode == 0 else "", p.stderr)); os.unlink(out)
    if any(x != res[0] for x in res): return seed, "differs", str([(x[0], x[1][:80], x[2][:80]) for x in res])
    os.unlink(src); return seed, "stop" if res[0][0] else "ok", ""

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; first = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    ts = sys.argv[3:] or ["x86_avx512 linux", "x86_avx2 linux", "arm64 linux"]
    tmp = tempfile.mkdtemp(prefix="rounds."); old = plain(tmp); c = {}
    with cf.ThreadPoolExecutor(os.cpu_count()) as ex:
        for seed, k, why in ex.map(job, [(s, tmp, old, ts) for s in range(first, first + n)]):
            c[k] = c.get(k, 0) + 1
            if k not in ("ok", "stop"): print(f"{tmp}/r{seed}.ore {k}: {why}")
    bad = n - c.get("ok", 0) - c.get("stop", 0)
    print(f"{n - bad}/{n} random round programs agree with the compiler without optimizer on {', '.join(ts)}; {c.get('stop', 0)} stopped with an error"); sys.exit(bad > 0)
