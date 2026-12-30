#!/usr/bin/env python3
"""Random programs with three loops inside each other around one store, like a product of matrices: the shape that
compiler/06_tile.ore changes to work in blocks. Arrays may overlap, bounds may be odd, indexes may be out of range.
The compiler used here changes such loops however small they are. Its programs must print the same as those of the
compiler without its optimizer, or stop with the same error.
Usage: tests/fuzz_nests.py [COUNT] [SEED] [TARGET ...]"""
import concurrent.futures as cf, os, random, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glob
from fuzz_loops import plain, root as ROOT

def changed(tmp, name, old, new):
    text = "target x86_avx2 linux;\nconst HEAP_BYTES: i64 = 65536;\n" + "".join(open(f).read() for f in [ROOT + "/lib/rt.ore", ROOT + "/lib/bare.ore", *sorted(glob.glob(ROOT + "/compiler/*.ore"))])
    assert text.count(old) == 1; text = text.replace(old, new)
    with open(f"{tmp}/{name}", "wb") as f: subprocess.run([ROOT + "/build/orec"], input=text.encode(), stdout=f, check=True)
    os.chmod(f"{tmp}/{name}", 0o755); return f"{tmp}/{name}"

class Gen:
    def __init__(g, seed):
        r = g.r = random.Random(seed); g.t = r.choice(["f32", "f32", "f64", "i64", "u32"]); g.fl = g.t[0] == "f"
        g.near = r.random() < .3;       # rows closer together than they are long
        g.odd = r.random() < .35; g.wild = r.random() < .15
    def at(g, x, y, z=None):
        # an index that grows by a row for each x and by one for each y
        r = g.r; k = r.random(); row = r.choice(["n", "n", "n", "40"])
        if g.odd and k < .4: return r.choice([f"{x} + {y}", f"({y} * n) + {x}", x, y, f"(({x} * n) + {y}) + {r.randint(1, 9)}", f"({x} * n) + ({y} * 2)", f"(({x} * n) + {y}) + z", f"({x} * n) - {y}"])
        if g.wild and k > .85: return r.choice([f"(({x} * n) + {y}) - 1", f"(({x} * n) + {y}) + 2500", f"(({x} * n) + {y}) * z", f"({x} * z) + {y}", f"({x} * z) + {y}", f"{x} - {y}"])
        return f"({x} * {row}) + {y}"
    def cut(g, e): return f"({e}) & 4294967295" if g.t == "u32" else e
    def program(g):
        r = g.r; t = g.t; el = "f64" if t == "f64" else "f32" if t == "f32" else "i64"; o = []
        names = ["i", "k", "j"]; hi = {"i": r.choice(["h", "h", "n", "5"]), "k": r.choice(["m", "m", "n", "24"]), "j": r.choice(["p", "p", "n", "17"])}
        lo = {v: r.choice(["0", "0", "0", "0", "1", "z"]) for v in names}
        if r.random() < .15: names = r.sample(names, 3)
        a, b, c = names; put = g.at(a, c); ls = []
        if r.random() < .3: line = "line"; way = f"line[{c}]"; pre = [f"let line: [{t}]@r = sub(c, {a} * n, {r.choice(['n', 'p'])});"]
        else: way = f"c[{put}]"; pre = []
        if pre == [] and r.random() < .15:
            one = r.choice([a, f"({a} * n) + 3", f"{a} * n"]); way = f"c[{one}]"        # the same place for all of the inner loops
            if r.random() < .7: pre.append(f"let y: {el} = c[{one}];"); ls += ["y", "y"]
        elif r.random() < .25: pre.append(f"let y: {el} = {r.choice(['a', 'b', 'c'])}[{r.choice([a, a + ' * n', g.at(a, a)])}];"); ls.append("y")
        mid = []
        if r.random() < .8: mid.append(f"let x: {el} = {r.choice(['a', 'a', 'a', 'c'])}[{g.at(a, b)}];"); ls.append("x")
        read = f"b[{g.at(b, c)}]"
        if r.random() < .35: mid.append(f"let from: [{t}]@r = sub(b, {b} * n, {r.choice(['n', 'p'])});"); read = f"from[{c}]"
        v = r.choice(ls) if ls else ("2.0" if g.fl else "3")
        w = r.choice(ls) if ls else v
        e = r.choice([f"({v} * {read}) + {w}", f"{way} + ({v} * {read})"] * 5 + [f"{way} - ({v} * {read})", f"({v} * {read})", f"max({way}, {read})", f"({way} + {read}) + ({v} * a[{g.at(a, c)}])", f"({way} + {read}) + (b[{g.at(b, c)}] * {v})", f"{way} + (a[{g.at(b, a)}] * {read})"])
        body = [f"{way} = {g.cut(e)};"]
        if r.random() < .06: body.append(f"a[{g.at(a, c)}] = {g.cut(e)};")
        if r.random() < .06: body.append(f"if {c} == 3 {{ continue; }}" if r.random() < .5 else f"if {c} == 9 {{ break; }}")
        o = [f"for {a} in {lo[a]}..{hi[a]} {{", *pre, f"for {b} in {lo[b]}..{hi[b]} {{", *mid, f"for {c} in {lo[c]}..{hi[c]} {{", *body, "}", "}"]
        if r.random() < .05: o.append(f"c[{a}] = {g.cut('c[' + a + '] + c[' + a + ']')};")
        o.append("}"); text = "\n    ".join(o)
        calls = []
        for _ in range(3):
            n = r.choice([16, 17, 20, 33, 40, r.randint(1, 40)]); h, m, p = r.randint(2, 9), r.choice([r.randint(14, 40), n]), r.choice([n, r.randint(1, 40)])
            if not g.wild: m = min(m, 40); p = min(p, 40); n = r.randint(3, 16) if g.near else max(n, m, p)
            z = r.choice([0, 0, 1, 2, *([-1, 100, 1 << 21, -(1 << 40), (1 << 62) + 1, 1 << 62, 1 << 62, 1 << 61] if g.wild else [])])
            size = 1700; start = lambda: r.choice([0, 1700, 3400, *([r.randint(0, 3400), r.randint(1650, 1750), 1] if r.random() < .4 else [])])
            w = [f"sub(x, {start()}, {size if not g.wild else r.choice([size, 900, 300])})" for _ in range(3)]
            calls.append(f"work({', '.join(w)}, {n}, {h}, {m}, {p}, {z}); show(x);")
        val = {"f32": "f32((i * 37) % 101) / 70.0", "f64": "f64((i * 37) % 101) / 70.0", "i64": "(i * 2654435761) >> 7", "u32": "(i * 2654435761) & 4294967295"}[t]
        prt = {"f32": "let q: i64 = i64(x[i] * 64.0);", "f64": "let q: i64 = bits(x[i]);", "i64": "let q: i64 = x[i];", "u32": "let q: i64 = x[i];"}[t]
        if t == "f64": prt = "let q: i64 = i64(x[i] * 1024.0);"
        return f"""fn work[r](c: [{t}]@r, a: [{t}]@r, b: [{t}]@r, n: i64, h: i64, m: i64, p: i64, z: i64) {{
    {text}
}}
fn show[r](x: [{t}]@r) uses write {{ var s: i64 = 0; for i in 0..len(x) {{ {prt} s = ((s * 31) + q) ^ lshr(s, 20); }} print_int(s); print(" "); }}
fn main() -> i64 uses write {{
  region r {{
    let x: [{t}]@r = new(r, [{t}], 5100);
    for i in 0..5100 {{ x[i] = {val}; }}
    {(chr(10) + '    ').join(calls)}
  }}
  return 0;
}}
"""

def job(a):
    seed, tmp, orecs, ts = a; text = Gen(seed).program(); src = f"{tmp}/n{seed}.ore"; open(src, "w").write(text); res = []; made = {}
    for t, k in [(ts[0], "plain"), (ts[0], "never")] + [(t, "always") for t in ts]:
        out = f"{tmp}/n{seed}.{len(res)}"; env = dict(os.environ, OREC=orecs[k])
        b = subprocess.run([f"{ROOT}/tools/ore", "build", "-t", t, "-o", out, src], capture_output=True, text=True, env=env)
        if b.returncode: return seed, "build", f"{t}: {b.stdout + b.stderr}"[:300], 0
        if t == ts[0]: made[k] = open(out, "rb").read()
        try: p = subprocess.run((["qemu-aarch64"] if t.startswith("arm64") else []) + [out], capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired: return seed, "slow", t, 0
        res.append((p.returncode, p.stdout if p.returncode == 0 else "", p.stderr)); os.unlink(out)
    new = made["never"] != made["always"]
    if any(x != res[0] for x in res): return seed, "differs", str([(x[0], x[1][:80], x[2][:80]) for x in res]), new
    os.unlink(src); return seed, "stop" if res[0][0] else "ok", "", new

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; first = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    ts = sys.argv[3:] or ["x86_avx512 linux", "x86_avx2 linux", "arm64 linux"]
    tmp = tempfile.mkdtemp(prefix="nests."); least = "const TILEMIN: i64 = 32768;"; c = {}; many = 0
    orecs = {"plain": plain(tmp), "always": changed(tmp, "always", least, "const TILEMIN: i64 = 1;"), "never": changed(tmp, "never", "  if st < 0 { return 0 - 1; }", "  if st < 60000 { return 0 - 1; }")}
    with cf.ThreadPoolExecutor(os.cpu_count()) as ex:
        for seed, k, why, new in ex.map(job, [(s, tmp, orecs, ts) for s in range(first, first + n)]):
            c[k] = c.get(k, 0) + 1; many += new
            if k not in ("ok", "stop"): print(f"{tmp}/n{seed}.ore {k}: {why}")
    bad = n - c.get("ok", 0) - c.get("stop", 0)
    print(f"{n - bad}/{n} random loop nests agree with the compiler without optimizer on {', '.join(ts)}; {many} got a second form, {c.get('stop', 0)} stopped with an error"); sys.exit(bad > 0)
