#!/usr/bin/env python3
"""Random parallel blocks compared with a sequential model in Python: overlapping and disjoint views,
wrong item counts, items that fail, calls, allocation and nesting, on different numbers of cores.
A block must stop exactly when the model says memory is shared, and otherwise give the model's result.
Usage: tests/fuzz_parallel.py [COUNT] [SEED] [TARGET ...]"""
import concurrent.futures as cf, os, random, re, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M = 2**64
from targets import RUN as T
wrap = lambda v: (v + M // 2) % M - M // 2
HEAD = """//@fuzz.ore
global G: [i64: 400];
fn get(k: i64) -> i64 { return G[k]; }
fn deep(k: i64) -> i64 { if k > 300 { return get(k - 1); } return get(k); }
fn mix[r](a: [i64]@r, k: i64, n: i64) -> i64 {
  region w { let t: [i64]@w = new(w, [i64], n); for i in 0..n { t[i] = a[(k + i) % len(a)] * (i + 1); } var s: i64 = 0; for i in 0..n { s = s + t[i]; } return s; }
}
fn put[r](a: [i64]@r, i: i64, v: i64) { a[i] = v; }
fn show[a](a: [i64]@a) uses write { var h: i64 = 7; for i in 0..400 { h = (h * 31) + (a[i] + G[i]); } print_int(h); print("\\n"); }
"""
def program(seed):
    r = random.Random(seed); mem = {"G": [i * 3 for i in range(400)], "a": [i * 5 + 1 for i in range(400)]}
    fns, main, out, trap = [], ["  for i in 0..400 { G[i] = i * 3; a[i] = (i * 5) + 1; }"], [], None
    def view():
        w = r.choice("Gaa"); n = r.choice([0, 1, 2, 7, 16, 40, 100]); o = r.randrange(0, 401 - n); return w, o, n
    lit = lambda v: f"sub({'flat(G)' if v[0] == 'G' else 'a'}, {v[1]}, {v[2]})"
    lap = lambda u, v: u[0] == v[0] and u[2] and v[2] and u[1] < v[1] + v[2] and v[1] < u[1] + u[2]
    for k in range(25):
        x = view(); two = r.random() < .4; y = view() if two else None; z = view()
        if r.random() < .9:            # mostly avoid sharing, or programs would stop at once
            for _ in range(200):
                if not (lap(x, z) or (two and (lap(x, y) or lap(y, z)))): break
                x, z = view(), view(); y = view() if two else None
        sx = r.choice([1, 2, 3, 8, 50]); n = -(-x[2] // sx); sy = 1
        if two:
            if n == 0: y = (y[0], y[1], 0)
            else:
                sy = r.randrange(1, 9); need = (n - 1) * sy + r.randrange(1, sy + 1); y = (y[0], min(y[1], 400 - need) if need <= 400 else 0, min(need, 400))
                if lap(x, y) or lap(y, z):
                    if r.random() < .9: two = False
        if r.random() < .02: n += r.choice([-1, 1]); n = max(n, 0)
        c1, c2 = r.randrange(-99, 99), r.randrange(1, 9); useg = r.random() < .5; kind = r.randrange(4)
        fail = r.randrange(n) if n and r.random() < .03 else None; fail2 = r.randrange(n) if fail is not None else None
        if useg and x[0] == "G" and r.random() < .95: useg = False
        if useg and two and y[0] == "G" and r.random() < .95: useg = False
        if not z[2]: z = (z[0], z[1] if z[1] < 400 else 399, 1)
        if lap(x, z) and r.random() < .9: z = ("a" if x[0] == "G" else "G", z[1], z[2])
        g = "deep((i * 7) % 400)" if useg else "0"
        body = {0: f"p[j] = ((p[j] * k) + z[(i + j) % len(z)]) + ({g} + c);", 1: f"put(p, j, mix(z, i + j, k) + ({g} - c));",
                2: f"p[j] = (p[j] ^ (z[(i * k) % len(z)] + j)) + {g};", 3: f"p[j] = p[j] + (((i * 100) + j) * (c + z[0]));" + (f" p[j] = p[j] + {g};" if useg else "")}[kind]
        nest = r.random() < .3
        loop = f"    parallel j in 0..len(p) split e: [i64]@e_ = p step 1 {{ {body.replace('put(p, j,', 'put(e, 0,').replace('p[j]', 'e[0]')} }}" if nest else f"    for j in 0..len(p) {{ {body} }}"
        chk = "".join(f"    assert(i != {f});\n" for f in (fail, fail2) if f is not None)
        # callers may pass any views: the function cannot know whether they overlap
        fns.append(f"fn t{k}[x, {'y, ' if two else ''}z](x: [i64]@x, {'y: [i64]@y, ' if two else ''}z: [i64]@z, n: i64, c: i64, k: i64) {{\n  parallel i in 0..n split p: [i64]@p_ = x step {sx}" + (f" split q: [i64]@q_ = y step {sy}" if two else "") + " {\n" + chk + loop + "\n" + ("    for j in 0..len(q) { q[j] = (q[j] + i) + len(p); }\n" if two else "") + "  }\n}\n")
        main.append(f"  t{k}({lit(x)}, {lit(y) + ', ' if two else ''}{lit(z)}, {n}, {c1}, {c2}); show(a);")
        if trap is not None: continue
        fits = lambda v, s: -(-v[2] // s) == n
        gl = ("G", 0, 400)
        if not fits(x, sx) or (two and not fits(y, sy)):
            trap = "7" if not fits(x, sx) else "7"
        elif (two and lap(x, y)) or lap(x, z) or (two and lap(y, z)) or (useg and (lap(x, gl) or (two and lap(y, gl)))): trap = "8"
        elif fail is not None: trap = "3"
        if trap: continue
        zv = mem[z[0]][z[1]:z[1] + z[2]]; G = list(mem["G"])
        for i in range(n):
            gv = G[(lambda q: q - 1 if q > 300 else q)((i * 7) % 400)] if useg else 0; P = mem[x[0]]; plen = min(sx, x[2] - i * sx)
            for j in range(plen):
                a = x[1] + i * sx + j; v = P[a]
                if kind == 0: v = v * c2 + zv[(i + j) % len(zv)] + gv + c1
                elif kind == 1: v = sum(zv[(i + j + q) % len(zv)] * (q + 1) for q in range(c2)) + gv - c1
                elif kind == 2: v = wrap(wrap(v) ^ wrap(zv[(i * c2) % len(zv)] + j)) + gv
                else: v = v + (i * 100 + j) * (c1 + zv[0]) + gv
                P[a] = wrap(v)
            if two:
                Q = mem[y[0]]
                for j in range(min(sy, y[2] - i * sy)): b = y[1] + i * sy + j; Q[b] = wrap(Q[b] + i + plen)
        h = 7
        for i in range(400): h = wrap(h * 31 + mem["a"][i] + mem["G"][i])
        out.append(str(h))
    return HEAD + "".join(fns) + "fn main() -> i64 uses write {\n  region r {\n    let a: [i64]@r = new(r, [i64], 400);\n" + "\n".join(main) + "\n  }\n  return 0;\n}\n", out, trap
MSG = {"3": "assertion failed", "7": "do not cover the split memory", "8": "can reach its split memory another way", None: ""}
LAST = os.cpu_count() - 1; CORES = list(dict.fromkeys([f"0-{min(3, LAST)}", f"0-{min(1, LAST)}", str(min(2, LAST))]))       # four cores, two and one, as far as there are any
def job(seed):
    src, out, trap = program(seed); t = list(T)[seed % len(T)] if not want else want[seed % len(want)]; p = f"{tmp}/{seed}"
    open(p + ".ore", "w").write(src)
    b = subprocess.run([root + "/tools/ore", "build", "-H", "16777216", "-t", t, "-o", p, p + ".ore"], capture_output=True, text=True)
    if b.returncode: return seed, f"does not compile: {b.stderr}", trap
    res = "" 
    for cores in CORES:
        q = subprocess.run(["taskset", "-c", cores] + T[t] + [p], capture_output=True, text=True, timeout=60)
        if q.stdout.split() != out or MSG[trap] not in q.stderr or (q.returncode != 0) != (trap is not None): res = f"{t} cores {cores}: exit {q.returncode} {q.stderr.strip()}; {len(q.stdout.split())} lines, want {len(out)}, trap {trap}"; break
    if not res: os.remove(p); os.remove(p + ".ore")
    return seed, res, trap
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100; first = int(sys.argv[2]) if len(sys.argv) > 2 else 1; want = sys.argv[3:]; tmp = tempfile.mkdtemp(); bad = 0; traps = {}
    with cf.ThreadPoolExecutor(3) as ex:
        for seed, res, trap in ex.map(job, range(first, first + n)):
            traps[trap] = traps.get(trap, 0) + 1
            if res: bad += 1; print("seed", seed, res, f"({tmp}/{seed}.ore)")
    print(f"{n - bad}/{n} random parallel programs agree; ended by: " + ", ".join(f"{MSG[k] or 'normal exit'} {v}" for k, v in sorted(traps.items(), key=str)))
    sys.exit(bad > 0)
