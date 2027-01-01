#!/usr/bin/env python3
"""Random loops, written once with 'for' and once with 'while', and made once more by a compiler without its optimizer
stage. The compiler turns only the first kind into vector code. Any difference in results, or in where and why a program
stops, is a mistake of the vector stage or the optimizer.
Usage: tests/fuzz_loops.py [count] [seed] [target ...]"""
import concurrent.futures as cf, glob, os, random, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuzz import RUN, root
ARR = {"a": "i64", "b": "i64", "x": "f64", "y": "f64", "s": "f32", "t": "f32", "u": "u8", "w": "i32", "e": "i8", "h": "u32"}
def plain(tmp):
    """a compiler that leaves out compiler/06_opt.ore's work, writes no loops out and gives registers out only once"""
    text = "target x86_avx2 linux;\nconst HEAP_BYTES: i64 = 65536;\n" + "".join(open(f).read() for f in [root + "/lib/rt.ore", root + "/lib/bare.ore", root + "/lib/wasi.ore", root + "/lib/windows.ore", root + "/lib/darwin.ore", *sorted(glob.glob(root + "/compiler/*.ore"))])
    a = text.index("fn optimize() {"); b = text.index("\n}\n", a)
    text = text[:a] + "fn optimize() {\n  var i: i64 = 0;\n  while i < NI { IX[i] = 0 - 2; i = i + 1; }" + text[b:]
    for head, what in (("fn several(times: i64) -> i64 {", "return 1;"), ("fn unrolls(d: i64, st: i64) -> bool {", "return 1 == 0;"), ("fn reload() -> bool {", "return 1 == 0;")):
        assert text.count(head) == 1; text = text.replace(head, head + " if NI >= 0 { " + what + " }")
    with open(tmp + "/plain", "wb") as f: subprocess.run([root + "/build/orec"], input=text.encode(), stdout=f, check=True)
    os.chmod(tmp + "/plain", 0o755); return tmp + "/plain"
class G:
    def __init__(g, seed):
        r = g.r = random.Random(seed); g.n = 0
        k = r.random()
        g.types = ["f32"] if k < .25 else ["f64", "i64"] if k < .6 else ["i64"] if k < .8 else ["f64"] if k < .9 else ["f32", "f64", "i64"]
        g.arrs = [a for a, t in ARR.items() if (t if t in ("f32", "f64") else "i64") in g.types]
        g.wild = r.random() < .15       # indexes that may be out of range
        g.lanes = r.random() < .6       # lanes may part
    def name(g): g.n += 1; return f"v{g.n}"
    def index(g, ix, store=False):
        r = g.r; k = r.random(); i = ix[0]
        if k < .55: return i
        if k < .8: return f"{i} + {r.choice([1, 2, 3, 8, 20])}"
        if len(ix) > 1 and k < .97 and not store: return ix[-1] if r.random() < .7 else f"{ix[-1]} + {r.randint(0, 3)}"
        if g.wild: return r.choice([f"{i} - 1", f"({i} * 2) & 31", f"{i} + k", "k", f"(k * 3) + {i}", f"{i} - k", f"{i} + 60"])
        return i if store else r.choice([i, str(r.randint(0, 20)), "k"])
    def e(g, t, vs, ix, d):
        r = g.r; own = [v for v, vt in vs if vt == t]; k = r.random()
        if d == 0 or k < .15:
            c = r.random()
            if own and c < .5: return r.choice(own)
            if c > .9 and t in ("f64", "i64") and not g.wild: return f"q[({g.index(ix)}) & 31].{r.choice('ki') if t == 'i64' else 'x'}"
            arrs = [a for a in g.arrs if (ARR[a] if ARR[a] in ("f32", "f64") else "i64") == t]
            if arrs and c < .85: return f"{r.choice(arrs)}[{g.index(ix)}]"
            if t == "i64": return r.choice([*ix, *ix, "k", "0", "1", "3", "255", "-7", "4611686018427387904", str(r.randint(-99, 99))])
            return r.choice(["0.0", "1.0", "0.5", "2.0", "-3.25", "1.0e10", "0.1"])
        a = g.e(t, vs, ix, d - 1); b = g.e(t, vs, ix, d - 1)
        if t == "i64":
            k = r.randrange(15)
            if k < 6: return f"({a}) {'+-+*&|'[k]} ({b})"
            if k == 6: return f"({a}) ^ ({b})"
            if k == 7: return f"({a}) {r.choice(['<<', '>>'])} {r.randint(1, 62)}"
            if k == 8: return f"lshr({a}, {r.randint(1, 63)})"
            if k == 9: return f"({a}) {r.choice(['<<', '>>'])} (({b}) & 15)"
            if k == 10: return f"{r.choice(['min', 'max'])}({a}, {b})"
            if k == 11: return f"({a}) {r.choice('/%')} {r.choice([2, 4, 1024, -8, 3, 10])}"
            if k == 12 and "f64" in g.types: return f"i64({g.e('f64', vs, ix, d - 1)})"
            if k == 13: return f"i64({g.c(vs, ix, d - 1)})"
            return f"({a}) + {r.randint(1, 9)}"
        k = r.randrange(11)
        if k < 6: return f"({a}) {'+-*+-*'[k]} ({b})"
        if k == 6: return f"({a}) / ({b})"
        if k == 7: return f"sqrt(abs({a}))"
        if k == 8: return f"{r.choice(['min', 'max'])}({a}, {b})"
        if k == 9 and "i64" in g.types and t == "f64": return f"f64({g.e('i64', vs, ix, d - 1)})"
        if k == 10: return f"-({a})" if r.random() < .5 else f"abs({a})"
        return a
    def c(g, vs, ix, d):
        t = g.r.choice(g.types); return f"({g.e(t, vs, ix, d)}) {g.r.choice(['<', '<=', '>', '>=', '==', '!='])} ({g.e(t, vs, ix, d)})"
    def head(g, i, lo, hi):          # 'for' and 'while' form
        return g.pick(f"for {i} in {lo}..{hi} {{", f"var {i}: i64 = {lo}; while {i} < {hi} {{")
    def pick(g, a, b): return f"\1{a}\2{b}\3"
    def body(g, vs, ix, depth, loops):
        r = g.r; o = []; vs = list(vs)
        for _ in range(r.randint(1, 4)):
            k = r.random(); t = r.choice(g.types); mut = [v for v in vs if v[0][0] == "m"]
            if k < .22: v = g.name(); m = "m" + v if r.random() < .5 else v; o.append(f"{'var' if m != v else 'let'} {m}: {t} = {g.e(t, vs, ix, 2)};"); vs.append((m, t))
            elif k < .5:
                a = r.choice(g.arrs); st = ARR[a] if ARR[a] in ("f32", "f64") else "i64"; o.append(f"{a}[{g.index(ix, True)}] = {g.e(st, vs, ix, 2)};")
            elif k < .62 and mut: v, vt = r.choice(mut); o.append(f"{v} = {g.e(vt, vs, ix, 2)};")
            elif k < .72 and "i64" in g.types:
                q = r.choice(["r0", "r1"]); a = g.e("i64", vs, ix, 2)
                o.append(f"{q} = {q} {g.red[q]} ({a});" if len(g.red[q]) == 1 else f"{q} = {g.red[q]}({q}, {a});")
            elif k < .84 and depth and g.lanes:
                o.append(f"if {g.c(vs, ix, 1)} {{"); o += g.body(vs, ix, depth - 1, loops)
                if loops and r.random() < .3: o.append(r.choice(["break;", g.pick("continue;", f"{ix[-1]} = {ix[-1]} + 1; continue;")]) if len(ix) > 1 else g.pick("continue;", f"{ix[-1]} = {ix[-1]} + 1; continue;"))
                elif r.random() < .4: o.append("} else {"); o += g.body(vs, ix, depth - 1, loops)
                o.append("}")
            elif k < .87 and depth and len(ix) < 3:
                # as an insertion sort does it: the test looks at the element before
                j = "j" + g.name(); o.append(f"var {j}: i64 = {r.choice(['7', 'k', '20', ix[-1]])}; while {j} > 0 {{")
                it = [f"({j} - 1)", *ix][:3]; vs2 = list(vs)
                for _ in range(r.randint(0, 2)): v = g.name(); t2 = r.choice(g.types); o.append(f"let {v}: {t2} = {g.e(t2, vs2, it, 1)};"); vs2.append((v, t2))
                o.append(f"if {g.c(vs, it, 1)} {{ break; }}")
                for v, t2 in vs2[len(vs):]:
                    a = [a for a in g.arrs if (ARR[a] if ARR[a] in ("f32", "f64") else "i64") == t2]
                    if a: o.append(f"{r.choice(a)}[{j}] = {v};")
                if r.random() < .5: o.append(f"q[{j} & 31] = q[({j} - 1) & 31];")
                o += g.body(vs2, it, 0, False); o.append(f"{j} = {j} - 1; }}")
            elif k < .89: o.append(f"q[({g.index(ix)}) & 31] = q[({g.index(ix)}) & 31];")
            elif depth and len(ix) < 3:
                j = "j" + g.name(); o.append(g.head(j, r.choice(["0", "0", "1", "k"]), r.choice(["3", "k", "7", "hi", "20"])))
                o += g.body(vs, ix + [j], depth - 1, True); o.append(g.pick("}", f"{j} = {j} + 1; }}"))
        return o or ["r0 = r0 + 1;"]
    def program(g):
        r = g.r; g.red = {q: r.choice(["+", "+", "-", "^", "|", "&", "min", "max"]) for q in ("r0", "r1")}
        vs = [("p", t) for t in g.types[:1]] ; lines = [g.head("i", "lo", "hi")] + g.body(vs, ["i"], 2, True) + [g.pick("}", "i = i + 1; }")]
        sig = ", ".join(f"{a}: [{t}]@r" for a, t in ARR.items()) + ", q: [P]@r"
        calls = []
        for _ in range(6):
            n = r.choice([0, 1, 3, 5, 8, 9, 16, 17, 31, 40]); lo = r.choice([0, 0, 0, 1, 2]); off = [r.choice([0, 0, 64, 64, 1, 5, 8, 16]) for _ in range(4)]
            if g.wild and r.random() < .5: n = r.choice([62, 63, 64, 70]); lo = r.choice([0, -1, 3])
            c = lambda a, o: f"sub({a}0, {o}, 64)"
            calls.append(f"  show(o, go(a0, {c('a', off[0])}, x0, {c('x', off[1])}, s0, {c('s', off[2])}, u0, w0, e0, h0, q0, {lo}, {n}, {r.choice([0, 1, 2, 5, 16])}, {'1.5' if g.types[0] != 'i64' else '9'}), a0, x0, s0, u0, w0, e0, h0, q0); print(o);")
        calls = [re.sub(r"go\(a0,", "go(sub(a0, 0, 64),", x).replace("x0, sub(x0", "sub(x0, 0, 64), sub(x0").replace("s0, sub(s0", "sub(s0, 0, 64), sub(s0") for x in calls]
        return "\n".join(["use io, text;", "struct P { k: i64, i: i64, x: f64 }",
            f"fn go[r]({sig}, lo: i64, hi: i64, k: i64, p: {g.types[0]}) -> i64 {{", "  var r0: i64 = 5; var r1: i64 = -9;", *["  " + l for l in lines], "  return (r0 * 31) + r1;", "}",
            "fn add_[o, r](o: list [u8]@o, h: i64) { add_int(o, h); push(o, ' '); }",
            "fn show[o, r](o: list [u8]@o, h: i64, a: [i64]@r, x: [f64]@r, s: [f32]@r, u: [u8]@r, w: [i32]@r, e: [i8]@r, h_: [u32]@r, q: [P]@r) {",
            "  add_(o, h); var c: i64 = 0; var i: i64 = 0;",
            "  while i < len(a) { c = (c * 31) + a[i]; i = i + 1; } add_(o, c); c = 0; i = 0;",
            "  while i < len(x) { if x[i] == x[i] { c = (c * 31) + bits(x[i]); } i = i + 1; } add_(o, c); c = 0; i = 0;",
            "  while i < len(s) { if s[i] == s[i] { c = (c * 31) + bits(s[i]); } i = i + 1; } add_(o, c); c = 0; i = 0;",
            "  while i < len(u) { c = (((c * 31) + u[i]) * 31) + ((w[i] * 31) + e[i]); i = i + 1; } add_(o, c); c = 0; i = 0;",
            "  while i < 64 { c = (c * 31) + h_[i]; if i < 32 { c = ((c * 31) + q[i].k) + (q[i].i * 7); if q[i].x == q[i].x { c = c ^ bits(q[i].x); } } i = i + 1; } add_(o, c); push(o, '\\n');", "}",
            "fn main() -> i64 uses write { region r {", "  let o: list [u8]@r = new(r, list [u8]);",
            "  let a0: [i64]@r = new(r, [i64], 128); let x0: [f64]@r = new(r, [f64], 128); let s0: [f32]@r = new(r, [f32], 128);",
            "  let u0: [u8]@r = new(r, [u8], 64); let w0: [i32]@r = new(r, [i32], 64); let e0: [i8]@r = new(r, [i8], 64);",
            "  let h0: [u32]@r = new(r, [u32], 64); let q0: [P]@r = new(r, [P], 32);",
            f"  var z: i64 = {r.randint(1, 2**40)}; var i: i64 = 0;",
            "  while i < 128 { z = z ^ (z << 13); z = z ^ lshr(z, 7); z = z ^ (z << 17); a0[i] = z >> ((i * 7) & 63); x0[i] = f64(z >> 40) / 1024.0; s0[i] = f32(z >> 50) / 16.0; if (i & 31) == 17 { x0[i] = 0.0 / 0.0; s0[i] = 1.0 / 0.0; }",
            "    if i < 64 { u0[i] = z; w0[i] = z >> 9; e0[i] = z >> 3; h0[i] = z >> 5; } if i < 32 { q0[i] = P(z >> 11, i, x0[i]); } i = i + 1; }", *calls, "} return 0; }", ""])
def form(text, k): return re.sub("\1(.*?)\2(.*?)\3", lambda m: m[k], text)
def job(a):
    seed, target, tmp = a; text = G(seed).program(); res = []; big = 0
    for k in (1, 2, 3):
        src = f"{tmp}/{seed}-{k}-{target.replace(' ', '-')}.ore"; out = src[:-4]; open(src, "w").write(form(text, k % 3 + (k == 3)))
        b = subprocess.run([root + "/tools/ore", "build", "-t", target, "-o", out, src], capture_output=True, text=True, env=dict(os.environ, **({"OREC": tmp + "/plain"} if k == 3 else {})))
        if b.returncode: res.append(("build", re.sub(r"\S*\.ore", "", b.stderr))); continue
        r = subprocess.run(RUN[target] + [out], capture_output=True, timeout=60); res.append((r.returncode, r.stdout, r.stderr)); big = os.path.getsize(out) - big
        os.remove(out)
    ok = res[0] == res[1] == res[2]
    if ok:
        for k in "123": os.remove(src.replace("-3-", f"-{k}-"))
    return seed, target, ok, res, big
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1; ts = sys.argv[3:] or [t for t in RUN if "linux" in t]
    tmp = tempfile.mkdtemp(); plain(tmp); bad = built = stop = 0
    with cf.ThreadPoolExecutor(os.cpu_count()) as ex:
        for s, t, ok, res, big in ex.map(job, [(seed + i, t, tmp) for i in range(n) for t in ts]):
            built += res[0][0] == "build"; stop += res[0][0] not in ("build", 0)
            if not ok: bad += 1; print(f"DIFFERENT seed {s} on {t}: {tmp}/{s}-1-{t.replace(' ', '-')}.ore\n  for   {res[0]}\n  while {res[1]}\n  plain {res[2]}"[:1500])
            elif res[0][0] == "build" and "-v" in os.environ.get("FUZZ", ""): print(s, res[0][1][:200])
    print(f"{n - bad}/{n} random loops agree with their plain forms on {', '.join(ts)}; {stop} runs stopped with an error, {built} did not compile"); sys.exit(bad > 0)
