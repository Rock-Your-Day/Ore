#!/usr/bin/env python3
"""Differential fuzzer: random programs are evaluated by Python and by compiled Ore; any
difference is a compiler bug. Usage: tests/fuzz.py [count] [seed] [target ...]"""
import concurrent.futures as cf, os, random, re, subprocess, sys, tempfile
import struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gpu"))
import spirv_eval
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = (1 << 64) - 1
def w(x): x &= M; return x - (1 << 64) if x >> 63 else x
def dv(a, b):
    q = abs(a) // abs(b); return w(-q if (a < 0) != (b < 0) else q)
def rm(a, b): return w(a - dv(a, b) * b) if b != -1 else 0
def shl(a, b): return w(a << (b & 63))
def shr(a, b): return a >> (b & 63)
def lshr(a, b): return w((a & M) >> (b & 63))
def f32(x):
    try: return struct.unpack("<f", struct.pack("<f", x))[0]
    except OverflowError: return float("inf") if x > 0 else float("-inf")
def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
def fmin(a, b): return a if a < b else b
def fmax(a, b): return a if a > b else b
class G:
    def __init__(s, seed): s.r = random.Random(seed); s.n = 0
    def const(s):
        r = s.r
        return r.choice([0, 1, -1, 2, 3, 7, 8, 16, 63, 64, 255, -128, 1000, 2**31 - 1, -2**31, 2**31, 2**40 + 5, 2**63 - 1, -2**63 + 1, r.randint(-99, 99)])
    def e(s, vs, d):
        """returns (ore, python)"""
        r = s.r
        if d == 0 or r.random() < .2:
            if vs and r.random() < .7: v = r.choice(vs); return v, v
            c = s.const(); return str(c), f"({c})"
        k = r.randrange(16)
        a, pa = s.e(vs, d - 1); b, pb = s.e(vs, d - 1)
        A, B = f"({a})" if " " in a else a, f"({b})" if " " in b else b
        if k < 7:
            op = "+-*&|^+"[k]; return f"{A} {op} {B}", f"w({pa} {op} {pb})"
        if k == 7: return f"{A} << {B}", f"shl({pa}, {pb})"
        if k == 8: return f"{A} >> {B}", f"shr({pa}, {pb})"
        if k == 9: return f"lshr({a}, {b})", f"lshr({pa}, {pb})"
        if k == 10:
            c = r.choice([2, 3, 4, 7, -1, -5, 16, 10]); o, f = r.choice([("/", "dv"), ("%", "rm")]); return f"{A} {o} {c}", f"{f}({pa}, {c})"
        if k == 11: return f"{A} / ({B} | 1)", f"dv({pa}, w({pb} | 1))"
        if k == 12: o = r.choice(["min", "max"]); return f"{o}({a}, {b})", f"{o}({pa}, {pb})"
        if k == 13: c, pc = s.c(vs, d - 1); return f"i64({c})", f"int({pc})"
        if k == 14: return f"G[{B} & 15]", f"G[{pb} & 15]"
        return f"g({a}, {b})", f"g({pa}, {pb})"
    def c(s, vs, d):
        r = s.r; a, pa = s.e(vs, d); b, pb = s.e(vs, d)
        A, B = f"({a})" if " " in a else a, f"({b})" if " " in b else b
        op = r.choice(["<", "<=", ">", ">=", "==", "!="]); x, px = f"{A} {op} {B}", f"({pa} {op} {pb})"
        if d > 0 and r.random() < .35:
            y, py = s.c(vs, d - 1); o, p = r.choice([("&&", "and"), ("||", "or")]); return f"({x}) {o} ({y})", f"({px} {p} {py})"
        return x, px
    def body(s, vs, ms, depth, ind, loop):
        r = s.r; o, p = [], []; sp, pp = "  " * ind, "    " * ind
        vs = list(vs)
        for _ in range(r.randint(2, 5)):
            k = r.randrange(9)
            if k < 2:
                s.n += 1; v = f"v{s.n}"; a, pa = s.e(vs, 3); m = r.random() < .5
                o.append(f"{sp}{'var' if m else 'let'} {v}: i64 = {a};"); p.append(f"{pp}{v} = {pa}"); vs.append(v)
                if m: ms = ms + [v]
            elif k < 4 and ms:
                v = r.choice(ms); a, pa = s.e(vs, 3); o.append(f"{sp}{v} = {a};"); p.append(f"{pp}{v} = {pa}")
            elif k == 4:
                i, pi = s.e(vs, 1); a, pa = s.e(vs, 2)
                o.append(f"{sp}G[({i}) & 15] = {a};"); p.append(f"{pp}G[{pi} & 15] = {pa}")
            elif k < 7 and depth:
                c, pc = s.c(vs, 2); a, pa = s.body(vs, ms, depth - 1, ind + 1, loop); b, pb = s.body(vs, ms, depth - 1, ind + 1, loop)
                o += [f"{sp}if {c} {{"] + a + [f"{sp}}} else {{"] + b + [sp + "}"]; p += [f"{pp}if {pc}:"] + pa + [f"{pp}else:"] + pb
            elif depth and k == 7:
                s.n += 1; v = f"k{s.n}"; lo, hi, st = r.randint(-3, 5), r.randint(-3, 12), r.choice([1, 1, 2, 5])
                a, pa = s.body(vs + [v], ms, depth - 1, ind + 1, True)
                dyn = r.random() < .5
                H = f"({hi} + (x & 3))" if dyn else str(hi); PH = f"({hi} + (x & 3))"  if dyn else str(hi)
                o += [f"{sp}for {v} in {lo}..{H}{f' step {st}' if st > 1 else ''} {{"] + a + [sp + "}"]; p += [f"{pp}for {v} in range({lo}, {PH}, {st}):"] + pa
            elif loop and k == 8:
                c, pc = s.c(vs, 1); j = r.choice(["break", "continue"]); o.append(f"{sp}if {c} {{ {j}; }}"); p.append(f"{pp}if {pc}: {j}")
        if ms: v = r.choice(ms); o.append(f"{sp}{v} = {v} + 1;"); p.append(f"{pp}{v} = w({v} + 1)")
        else: p.append(pp + "pass")
        return o, p
    def fe(s, d):
        r = s.r
        if d == 0: v = r.choice("pqr"); return v, v
        if r.random() < .15: c = r.choice([0.5, 1.0, -2.0, 3.25, 0.1]); return str(c), f"f32({c})"
        a, pa = s.fe(d - 1); b, pb = s.fe(d - 1); A, B = f"({a})" if " " in a else a, f"({b})" if " " in b else b
        k = r.randrange(7)
        if k < 3: op = "+-*"[k]; return f"{A} {op} {B}", f"f32({pa} {op} {pb})"
        if k == 3: return f"{A} / (abs({b}) + 1.0)", f"f32({pa} / f32(abs({pb}) + 1.0))"
        if k == 4: return f"sqrt(abs({a}))", f"f32(abs({pa}) ** 0.5)"
        if k == 5: o = r.choice(["min", "max"]); return f"{o}({a}, {b})", f"f{o}({pa}, {pb})"
        return f"abs({a})", f"abs({pa})"
def gen(seed):
    g = G(seed); ore, py = ["//@fuzz.ore", "global G: [i64: 16];"], ["G = [0] * 16"]
    ge, pge = G(seed + 10**6).e(["a", "b"], 2)
    while "g(" in ge or "G[" in ge: seed += 1; ge, pge = G(seed + 10**6).e(["a", "b"], 2)
    ore.append(f"fn g(a: i64, b: i64) -> i64 {{ return {ge}; }}"); py.append(f"def g(a, b): return {pge}")
    for f in range(3):
        o, p = g.body(["x", "y", "z", "t"], ["t"], 3, 1, False)
        ore += [f"fn f{f}(x: i64, y: i64, z: i64) -> i64 {{", "  var t: i64 = 0;"] + o + ["  return t;", "}"]
        py += [f"def f{f}(x, y, z):", "    t = 0"] + p + ["    return t"]
    fl = [g.fe(4) for _ in range(3)]
    for i, (o, p) in enumerate(fl):
        ore.append(f"fn h{i}(p: f32, q: f32, r: f32) -> f32 {{ return {o}; }}"); py.append(f"def h{i}(p, q, r): return {p}")
    ore.append("fn main() -> i64 uses write {"); py.append("out = []")
    for f in range(3):
        for _ in range(3):
            a = [g.const() for _ in range(3)]; s = ", ".join(map(str, a))
            ore.append(f"  print_int(f{f}({s})); print(\"\\n\");"); py.append(f"out.append(f{f}({s}))")
    for i in range(3):
        a = [g.r.choice([0.0, 1.5, -3.0, 100.0, 0.3333, 12345.678]) for _ in range(3)]
        ore.append(f"  print_int(bits(h{i}({a[0]}, {a[1]}, {a[2]}))); print(\"\\n\");"); py.append(f"out.append(bits(h{i}(*map(f32, {a}))))")
    ore.append("  for i in 0..16 { print_int(G[i]); print(\"\\n\"); }\n  return 0;\n}"); py.append("out += G")
    return "\n".join(ore) + "\n", "\n".join(py)
def kernel(src):
    """The same program as a GPU kernel: the global becomes a parameter and output goes to a slice."""
    src = src.replace("global G: [i64: 16];\n", ""); n = 0; out = []
    for l in src.split("\n"):
        if l.startswith("fn main("): l = "kernel fn go[s, o](id: i64, G: [i64]@s, out: [i64]@o) {"
        elif l == "  return 0;": continue
        elif l.startswith("fn h"): pass
        elif l.startswith("fn "): l = re.sub(r"^fn (\w+)\(", r"fn \1[s](G: [i64: 16]@s, ", re.sub(r"\bg\((?!a: )", "g(G, ", l))
        else: l = re.sub(r"\b(g|f\d)\(", r"\1(G, ", l)
        l = re.sub(r'print_int\((.*)\); print\("\\n"\);', lambda m: f"out[@] = {m[1]};", l)
        if "out[@]" in l:
            if l.startswith("  for i"): l = l.replace("@", f"{n} + i")
            else: l = l.replace("@", str(n)); n += 1
        if l.startswith("kernel"): l = l.replace("G: [i64]@s", "g0: [i64]@s") + "\n  let G: [i64: 16]@s = fix(g0, [i64: 16]);"
        out.append(l)
    return "\n".join(out)
def gpu(seed, ore, exp, tmp):
    f = f"{tmp}/{seed}"; open(f + ".g.ore", "w").write(kernel(ore)); n = len(exp.split())
    b = subprocess.run([root + "/tools/ore", "build", "-t", "spirv", "-o", f + ".spv", f + ".g.ore"], capture_output=True, text=True)
    if b.returncode: return b.stderr
    b = subprocess.run(["spirv-val", "--target-env", "vulkan1.2", f + ".spv"], capture_output=True, text=True)
    if b.returncode: return b.stderr
    # first a strict interpreter, then the driver: a crash of the driver alone is not our bug
    G, O, T = bytearray(128), bytearray(8 * n), bytearray(4)
    try: spirv_eval.run(open(f + ".spv", "rb").read(), "go", [1 << 32, 0, 1, 1 << 33, 16, 1 << 34, n] + [0] * 9, [(1 << 32, T), (1 << 33, G), (1 << 34, O)])
    except spirv_eval.Bad as e: return f"interpreter: {e}"
    got = [str(x) for x in struct.unpack(f"<{n}q", O)]
    if got != exp.split() or any(T): return f"interpreter differs at {next((i for i, (a, b) in enumerate(zip(got, exp.split())) if a != b), '?')}"
    open(f + ".G", "wb").write(bytes(128)); open(f + ".O", "wb").write(bytes(8 * n))
    r = subprocess.run([tmp + "/vk", f + ".spv", "go", "1", f"s:{f}.G:8", f"s:{f}.O:8"], capture_output=True, text=True, timeout=60)
    got = [str(x) for x in struct.unpack(f"<{n}q", open(f + ".O", "rb").read())]
    if r.returncode < 0: return "driver crash"
    if r.returncode or got != exp.split(): return f"rc={r.returncode} {r.stdout}{r.stderr} first difference at {next((i for i, (a, b) in enumerate(zip(got, exp.split())) if a != b), '?')}"
    for x in (".g.ore", ".spv", ".G", ".O"): os.remove(f + x)
RUN = {"x86_avx512 linux": [], "x86_avx2 linux": [], "arm64 linux": ["qemu-aarch64", "-cpu", "max"]}
def one(seed, targets, tmp):
    ore, py = gen(seed); env = dict(w=w, dv=dv, rm=rm, shl=shl, shr=shr, lshr=lshr, f32=f32, bits=bits, fmin=fmin, fmax=fmax)
    exec(py, env); exp = "".join(f"{x}\n" for x in env["out"]); src = f"{tmp}/{seed}.ore"; open(src, "w").write(ore)
    for t in targets:
        if t == "spirv":
            e = gpu(seed, ore, exp, tmp)
            if e: return seed, t, e
            continue
        out = f"{tmp}/{seed}.out"
        b = subprocess.run([root + "/tools/ore", "build", "-t", t, "-H", "65536", "-o", out, src], capture_output=True, text=True)
        if b.returncode: return seed, t, b.stderr
        r = subprocess.run(RUN[t] + [out], capture_output=True, text=True, timeout=60)
        if r.stdout != exp or r.returncode: return seed, t, f"rc={r.returncode} {r.stderr} line {next((i for i, (a, b) in enumerate(zip(r.stdout.split(), exp.split())) if a != b), '?')}"
        os.remove(out)
    os.remove(src)
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; s0 = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    ts = sys.argv[3:] or list(RUN); tmp = tempfile.mkdtemp(); bad = crash = 0
    if "spirv" in ts: subprocess.run(["cc", "-O2", "-o", tmp + "/vk", root + "/tests/gpu/vk_run.c", "-lvulkan"], check=True)
    with cf.ProcessPoolExecutor(os.cpu_count()) as ex:
        for r in ex.map(one, range(s0, s0 + n), [ts] * n, [tmp] * n, chunksize=4):
            if r and r[2] == "driver crash": crash += 1; continue
            if r: bad += 1; print("MISMATCH", *r, tmp) if bad < 6 else None
    if crash: print(f"{crash} programs crashed the Vulkan driver after the interpreter had confirmed the module")
    print(f"{n - bad - crash}/{n} random programs agree on {', '.join(ts)}"); sys.exit(bad > 0)
