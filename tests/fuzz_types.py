#!/usr/bin/env python3
"""Random programs over 64-bit floats, structs, enums, lists and generic functions, evaluated by
Python and by compiled Ore on every target. Usage: tests/fuzz_types.py [count] [seed] [target ...]"""
import concurrent.futures as cf, os, random, struct, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuzz import w, dv, rm, shl, shr, RUN, root
def fb(x): return 0 if x != x else struct.unpack("<q", struct.pack("<d", x))[0]
def nar(b, x): x &= (1 << b) - 1; return x - (1 << b) if x >> (b - 1) else x
def fdiv(a, b): return a / (abs(b) + 1.0)
def fmul(a, b):
    try: return a * b
    except OverflowError: return float("inf")
def put(t, i, v): return t[:i] + (v,) + t[i + 1:]
ENV = dict(w=w, dv=dv, rm=rm, shl=shl, shr=shr, fb=fb, nar=nar, fdiv=fdiv, fmul=fmul, put=put, pick=lambda c, a, b: a if c else b)
SC = ["i64", "f64", "bool", "u8", "i8", "i32", "u32", "f32"]
class G:
    def __init__(s, seed):
        s.r = random.Random(seed); s.n = 0; s.st = {}; s.en = {}; r = s.r
        for i in range(r.randint(2, 3)): s.st[f"S{i}"] = [r.choice(SC[:7] + list(s.st) * 2) for _ in range(r.randint(1, 4))]
        for i in range(r.randint(1, 2)): s.en[f"E{i}"] = [[r.choice(SC[:7] + list(s.st)) for _ in range(r.choice([0, 1, 1, 2, 3]))] for _ in range(r.randint(2, 5))]
        s.st["S9"] = [r.choice(list(s.en) + ["i64"]) for _ in range(3)]
        s.types = ["i64", "f64", "bool"] + list(s.st) + list(s.en); s.fns = []
    def val(s, t): return "i64" if t in ("u8", "i8", "i32", "u32") else t
    def zero(s, t):
        if t in s.st: return "(" + "".join(s.zero(x) + "," for x in s.st[t]) + ")"
        if t in s.en: return "(0," + "".join(s.zero(x) + "," for x in s.en[t][0]) + ")"
        return {"f64": "0.0", "bool": "False"}.get(t, "0")
    def cut(s, t, p): return {"u8": f"({p} & 255)", "i8": f"nar(8, {p})", "i32": f"nar(32, {p})", "u32": f"({p} & 4294967295)"}.get(t, p)
    def e(s, t, vs, d):
        r = s.r; own = [v for v in vs if v[1] == t]
        if own and r.random() < (.65 if d == 0 else .25): v = r.choice(own); return v[0], v[0]
        # a field of some struct variable
        if r.random() < .3:
            c = [(f"{v[0]}.f{i}", f"{v[0]}[{i}]") for v in vs if v[1] in s.st for i, x in enumerate(s.st[v[1]]) if s.val(x) == t]
            c += [(f"{v[0]}.f{i}.f{j}", f"{v[0]}[{i}][{j}]") for v in vs if v[1] in s.st for i, x in enumerate(s.st[v[1]]) if x in s.st for j, y in enumerate(s.st[x]) if s.val(y) == t]
            if c: return r.choice(c)
        ls = [v for v in vs if v[1] == "[" + t]
        if ls and r.random() < .3:
            i, pi = s.e("i64", vs, 0); v = r.choice(ls)[0]; return f"{v}[({i}) & 3]", f"{v}[{pi} & 3]"
        if d and s.fns and r.random() < .15:
            f = [f for f in s.fns if f[2] == t]
            if f: f = r.choice(f); a = [s.e(x, vs, d - 1) for x in f[1]]; return f"{f[0]}({', '.join(x[0] for x in a)})", f"{f[0]}({', '.join(x[1] for x in a)})"
        if d and r.random() < .12:
            c, a, b = s.e("bool", vs, d - 1), s.e(t, vs, d - 1), s.e(t, vs, d - 1); return f"pick{'[f64]' if t == 'f64' else ''}({c[0]}, {a[0]}, {b[0]})", f"pick({c[1]}, {a[1]}, {b[1]})"
        if t in s.st:
            a = [s.e(s.val(x), vs, max(d - 1, 0)) for x in s.st[t]]
            return f"{t}({', '.join(x[0] for x in a)})", "(" + "".join(s.cut(x, y[1]) + "," for x, y in zip(s.st[t], a)) + ")"
        if t in s.en:
            k = r.randrange(len(s.en[t])); a = [s.e(s.val(x), vs, max(d - 1, 0)) for x in s.en[t][k]]
            return f"{t}.C{k}" + (f"({', '.join(x[0] for x in a)})" if a else ""), f"({k}," + "".join(s.cut(x, y[1]) + "," for x, y in zip(s.en[t][k], a)) + ")"
        if t == "i64":
            if d == 0: c = r.choice([0, 1, -1, 2, 5, 100, 255, 256, -129, 2**31, -2**40, 2**62, r.randint(-50, 50)]); return str(c), f"({c})"
            (a, pa), (b, pb) = s.e(t, vs, d - 1), s.e(t, vs, d - 1); k = r.randrange(9)
            if k < 6: op = "+-*&|^"[k]; return f"({a}) {op} ({b})", f"w({pa} {op} {pb})"
            if k == 6: c = r.choice([3, 7, -5, 8]); return f"({a}) / {c}", f"dv({pa}, {c})"
            if k == 7: c, pc = s.e("bool", vs, d - 1); return f"i64({c})", f"int({pc})"
            return f"-({a})", f"w(-{pa})"
        if t == "f64":
            if d == 0: c = r.choice(["0.1", "1.0", "-2.5", "1.0e10", "3.141592653589793", "-0.001", "1.0e-300"]); return c, f"({c})"
            (a, pa), (b, pb) = s.e(t, vs, d - 1), s.e(t, vs, d - 1); k = r.randrange(7)
            if k < 2: op = "+-"[k]; return f"({a}) {op} ({b})", f"({pa} {op} {pb})"
            if k == 2: return f"({a}) * ({b})", f"fmul({pa}, {pb})"
            if k == 3: return f"({a}) / (abs({b}) + 1.0)", f"fdiv({pa}, {pb})"
            if k == 4: i, pi = s.e("i64", vs, d - 1); return f"f64({i})", f"float({pi})"
            if k == 5: return f"-({a})", f"(-{pa})"
            return f"abs({a})", f"abs({pa})"
        if d == 0: return r.choice([("true", "True"), ("false", "False")])
        k = r.randrange(5)
        if k < 2: x = ["i64", "f64"][k]; (a, pa), (b, pb) = s.e(x, vs, d - 1), s.e(x, vs, d - 1); op = r.choice(["<", "<=", ">", ">=", "==", "!="]); return f"({a}) {op} ({b})", f"({pa} {op} {pb})"
        (a, pa), (b, pb) = s.e(t, vs, d - 1), s.e(t, vs, d - 1)
        if k == 2: return f"!({a})", f"(not {pa})"
        o, p = [("&&", "and"), ("||", "or")][k - 3]; return f"({a}) {o} ({b})", f"({pa} {p} {pb})"
    def new(s): s.n += 1; return f"v{s.n}"
    def body(s, vs, depth, ind):
        r = s.r; o, p = [], []; sp, pp = "  " * ind, "    " * ind; vs = list(vs)
        for _ in range(r.randint(2, 5)):
            k = r.randrange(10); var = [v for v in vs if v[2]]
            if k < 2:
                v = s.new(); t = r.choice(s.types); a, pa = s.e(t, vs, 3); m = r.random() < .7
                o.append(f"{sp}{'var' if m else 'let'} {v}: {t} = {a};"); p.append(f"{pp}{v} = {pa}"); vs.append((v, t, m))
            elif k < 4 and var:
                v, t, _ = r.choice(var); a, pa = s.e(t, vs, 3); o.append(f"{sp}{v} = {a};"); p.append(f"{pp}{v} = {pa}")
            elif k == 4:
                c = [v for v in var if v[1] in s.st]
                if c:
                    v, t, _ = r.choice(c); i = r.randrange(len(s.st[t])); f = s.st[t][i]; a, pa = s.e(s.val(f), vs, 2)
                    o.append(f"{sp}{v}.f{i} = {a};"); p.append(f"{pp}{v} = put({v}, {i}, {s.cut(f, pa)})")
            elif k < 7:
                c = [v for v in vs if v[1][0] == "["]
                if c:
                    v, t, _ = r.choice(c); a, pa = s.e(t[1:], vs, 2)
                    if r.random() < .5: o.append(f"{sp}push({v}, {a});"); p.append(f"{pp}{v}.append({pa})")
                    else: i, pi = s.e("i64", vs, 1); o.append(f"{sp}{v}[({i}) & 3] = {a};"); p.append(f"{pp}{v}[{pi} & 3] = {pa}")
            elif k == 7 and depth:
                (c, pc) = s.e("bool", vs, 2); a, pa = s.body(vs, depth - 1, ind + 1); b, pb = s.body(vs, depth - 1, ind + 1)
                o += [f"{sp}if {c} {{"] + a + [sp + "} else {"] + b + [sp + "}"]; p += [f"{pp}if {pc}:"] + pa + [f"{pp}else:"] + pb
            elif k == 8 and depth:
                v = s.new(); n = r.randint(1, 6); a, pa = s.body(vs + [(v, "i64", False)], depth - 1, ind + 1)
                o += [f"{sp}for {v} in 0..{n} {{"] + a + [sp + "}"]; p += [f"{pp}for {v} in range({n}):"] + pa
            elif k == 9 and depth:
                t = r.choice(list(s.en)); a, pa = s.e(t, vs, 1); q = s.new(); cs = list(range(len(s.en[t]))); r.shuffle(cs)
                some = r.random() < .4; o.append(f"{sp}match {a} {{"); p.append(f"{pp}{q} = {pa}")
                for j, c in enumerate(cs[:-1] if some else cs):
                    b = [s.new() for _ in s.en[t][c]]; x, px = s.body(vs + [(n, s.val(y), False) for n, y in zip(b, s.en[t][c])], depth - 1, ind + 2)
                    o += [f"{sp}  C{c}" + (f"({', '.join(b)})" if b else "") + " {"] + x + [sp + "  }"]
                    p += [f"{pp}{'el' if j else ''}if {q}[0] == {c}:"] + [f"{pp}    {n} = {q}[{i + 1}]" for i, n in enumerate(b)] + ["    " + l for l in []] + [l[4:] if False else l for l in s.fix(px, ind)]
                if some:
                    x, px = s.body(vs, depth - 1, ind + 2); o += [sp + "  else {"] + x + [sp + "  }"]; p += [pp + "else:"] + s.fix(px, ind)
                o.append(sp + "}")
        p.append(pp + "pass"); return o, p
    def fix(s, px, ind): return [l[4:] for l in px]       # match arms are one level deeper in Ore than in Python
    def show(s, t, v, pv, ind):
        sp = "  " * ind
        if t in s.st: return [x for i, y in enumerate(s.st[t]) for x in s.show(y, f"{v}.f{i}", f"{pv}[{i}]", ind)]
        if t in s.en: return [(f"{sp}show_{t}({v});", f"show_{t}({pv})")]
        if t == "f64": return [(f"{sp}showf({v});", f"out.append(fb({pv}))")]
        return [(f"{sp}print_int(i64({v})); print(\"\\n\");" if t == "bool" else f"{sp}print_int({v}); print(\"\\n\");", f"out.append(int({pv}))")]
def gen(seed):
    g = G(seed); r = g.r
    ore = ["fn pick[T: type](c: bool, a: T, b: T) -> T { if c { return a; } return b; }",
           'fn showf(x: f64) uses write { if x != x { print("0\\n"); } else { print_int(bits(x)); print("\\n"); } }']
    py = ["out = []"]
    for n, f in g.st.items():
        if n != "S9": ore.append(f"struct {n} {{ " + ", ".join(f"f{i}: {t}" for i, t in enumerate(f)) + " }")
    for n, c in g.en.items():
        ore.append(f"enum {n} {{ " + ", ".join(f"C{i}" + (f"({', '.join(x)})" if x else "") for i, x in enumerate(c)) + " }")
    ore.append("struct S9 { " + ", ".join(f"f{i}: {t}" for i, t in enumerate(g.st["S9"])) + " }")
    for n, c in g.en.items():
        ore.append(f"fn show_{n}(e: {n}) uses write {{\n  match e {{"); py.append(f"def show_{n}(e):\n    out.append(e[0])")
        for i, x in enumerate(c):
            q = [y for j, t in enumerate(x) for y in g.show(t, f"p{j}", f"e[{j + 1}]", 3)]
            ore += [f"    C{i}" + (f"({', '.join(f'p{j}' for j in range(len(x)))})" if x else "") + f" {{\n      print_int({i}); print(\"\\n\");"] + [y[0] for y in q] + ["    }"]
            py += [f"    if e[0] == {i}:"] + ["        " + y[1] for y in q] + ["        pass"]
        ore.append("  }\n}")
    for f in range(4):
        ps = [(g.new(), r.choice(g.types), False) for _ in range(r.randint(1, 5))]; t = r.choice(g.types)
        lt = r.choice(g.types); v = g.new(); vs = ps + [(v, "[" + lt, False)]
        o, p = g.body(vs, 3, 2); a, pa = g.e(t, vs, 3)
        ore += [f"fn f{f}({', '.join(f'{x[0]}: {x[1]}' for x in ps)}) -> {t} {{\n  region r {{\n    let {v}: list [{lt}]@r = new(r, list [{lt}]);\n    resize({v}, 4);"] + o + [f"    return {a};\n  }}\n}}"]
        py += [f"def f{f}({', '.join(x[0] for x in ps)}):\n    if 1:\n        {v} = [{g.zero(lt)}] * 4"] + p + [f"        return {pa}"]
        g.fns.append((f"f{f}", [x[1] for x in ps], t))
    ore.append("fn main() -> i64 uses write {")
    for i in range(10):
        f = g.fns[i % 4]; a = [g.e(x, [], 1) for x in f[1]]; v = g.new()
        ore.append(f"  let {v}: {f[2]} = {f[0]}({', '.join(x[0] for x in a)});"); py.append(f"{v} = {f[0]}({', '.join(x[1] for x in a)})")
        for x, y in g.show(f[2], v, v, 1): ore.append(x); py.append(y)
    ore.append("  return 0;\n}")
    return "\n".join(ore) + "\n", "\n".join(py)
def one(seed, targets, tmp):
    ore, py = gen(seed); env = dict(ENV); exec(py, env); exp = "".join(f"{x}\n" for x in env["out"]); src = f"{tmp}/{seed}.ore"; open(src, "w").write(ore)
    for t in targets:
        out = f"{tmp}/{seed}.out"
        b = subprocess.run([root + "/tools/ore", "build", "-t", t, "-H", "16777216", "-o", out, src], capture_output=True, text=True)
        if b.returncode: return seed, t, b.stderr
        r = subprocess.run(RUN[t] + [out], capture_output=True, text=True, timeout=60)
        if r.stdout != exp or r.returncode: return seed, t, f"rc={r.returncode} {r.stderr} line {next((i for i, (a, b) in enumerate(zip(r.stdout.split(), exp.split())) if a != b), '?')}"
        os.remove(out)
    os.remove(src)
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; s0 = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    ts = sys.argv[3:] or list(RUN); tmp = tempfile.mkdtemp(); bad = 0
    with cf.ProcessPoolExecutor(os.cpu_count()) as ex:
        for r in ex.map(one, range(s0, s0 + n), [ts] * n, [tmp] * n, chunksize=2):
            if r: bad += 1; print("MISMATCH", *r, tmp) if bad < 6 else None
    print(f"{n - bad}/{n} random typed programs agree on {', '.join(ts)}"); sys.exit(bad > 0)
