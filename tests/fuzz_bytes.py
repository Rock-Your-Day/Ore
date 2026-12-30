#!/usr/bin/env python3
"""Random loops over bytes, made with the compiler and once more by a compiler without its optimizer stage: any difference
in results, or in where and why a program stops, is a mistake. Loops of this kind use lanes of 16 bits on x86_avx2,
x86_avx512 and arm64; the test fails if fewer than a third of the programs do. Views overlap, lie at odd places and are
written at fixed distances from each other. The memory distances in the code for AVX-512 are also read from the
instructions, so that this part is tested on processors without AVX-512 too.
Usage: tests/fuzz_bytes.py [count] [seed] [target ...]"""
import concurrent.futures as cf, os, random, subprocess, sys, tempfile
from fuzz_loops import RUN, plain, root
VIEWS = {"u8": ["U0", "U1", "U2", "U3"], "i8": ["I0", "I1", "I2", "I3"]}; ALL = VIEWS["u8"] + VIEWS["i8"]; SIZE = 320; LEN = 260
LENGTHS = [0, 1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 33, 47, 64, 65, 100, 129]
SEED = "r = ((r * 1103515245) + 12345) & 2147483647;"
class G:
    def __init__(g, seed): g.r = random.Random(seed)
    def index(g):
        k = g.r.random(); return "i" if k < .72 else f"i + {g.r.choice([1, 2, 3, 8, 15, 16, 17, 24, 31, 40])}" if k < .9 else g.r.choice(["(n - 1) - i", "0", "q", "i * 2"])
    def e(g, d):
        r = g.r; k = r.random()
        if d == 0 or k < .3:
            k = r.random()
            if g.t and k < .35: return r.choice(g.t)
            if k < .75: return f"{r.choice('xyz')}[{g.index()}]"
            if k < .92: return str(r.choice([0, 1, 2, 7, 127, 128, 200, 255, 256, 300, 1000, 32767, 32768, 40000]))
            return r.choice(["p", "(q & 127)"])
        if k < .8: return f"({g.e(d - 1)} {r.choice('++--&|^')} {g.e(d - 1)})"
        if k < .95: return f"i64({g.e(d - 1)} {r.choice(['==', '!=', '==', '!=', '<'])} {g.e(d - 1)})"
        return f"({g.e(d - 1)} {r.choice(['*', '<<', '>>'])} {r.randint(1, 3)})"
    def loop(g, k):
        r = g.r; g.t = []; ty = [r.choice(["u8"] * 3 + ["i8"]) for _ in "xyz"]; dt = r.choice(["u8"] * 9 + ["i8"]); b = []
        for j in range(r.choice([0, 0, 1, 2, 3, r.choice([6, 14, 24])])): b.append(f"let t{j}: i64 = {g.e(r.choice([1, 1, 2]))};"); g.t.append(f"t{j}")
        if len(g.t) > 5: b.append("d[i] = " + "(" * (len(g.t) - 1) + g.t[0] + "".join(f" {r.choice('+^|-')} {t})" for t in g.t[1:]) + ";")      # many values at once: not enough registers
        else: b.append(f"d[{'i' if r.random() < .8 else 'i + ' + str(r.choice([8, 16, 24, 40]))}] = {g.e(r.choice([1, 2, 2, 3]))};")
        if r.random() < .2: b.append(f"d[{r.choice(['i', 'i + 1', 'i + 16', 'i + 40'])}] = {g.e(1)};")
        if r.random() < .05: b.insert(r.randrange(len(b)), "s = s + x[i];")
        if r.random() < .05: b.insert(r.randrange(len(b)), f"if y[i] {r.choice(['==', '<'])} 9 {{ s = s + 1; }}")
        if r.random() < .01: b.append(f"assert(z[i] != {r.randrange(256)});")
        f = f"for i in {r.choice(['0..n'] * 6 + ['1..n', '(q & 3)..n'])} {{ {' '.join(b)} }}"
        if r.random() < .2: f = f"for j in 0..3 {{ {f} }}"
        return f"fn f{k}[a, b, c, e](d: [{dt}]@a, x: [{ty[0]}]@b, y: [{ty[1]}]@c, z: [{ty[2]}]@e, n: i64, p: i64, q: i64) -> i64 {{ var s: i64 = 0; {f} return s; }}\n", dt, ty
    def program(g):
        r = g.r; fs = ""; calls = ""; same = ", ".join(ALL)
        for k in range(8):
            f, dt, ty = g.loop(k); fs += f; o = [r.randrange(3) for _ in "xyz"]; over = r.random() < .35
            view = lambda t, j, at: f"sub({VIEWS[t][j]}, {r.choice(at)}, {LEN})"
            for n in r.sample(LENGTHS, 5):
                a = ", ".join([view(dt, o[0] if over and ty[0] == dt else 3, [0, 1, 2, 8, 15, 16, 17, 33])] + [view(t, j, [0, 0, 1, 3, 16]) for t, j in zip(ty, o)])
                calls += f"  mix({same}, {r.randint(1, 999)}); print_int(f{k}({a}, {n}, {r.choice([0, 1, 2, 200, 255, r.randrange(70000)])}, {r.randrange(250)})); print(\" \"); print_int(all({same})); print(\"\\n\");\n"
        rs = ", ".join("abcdefgh"); ps = ", ".join(f"{v.lower()}: [{t}]@{c}" for (v, t), c in zip([(v, t) for t in VIEWS for v in VIEWS[t]], "abcdefgh"))
        return (f"fn mix[{rs}]({ps}, k: i64) {{ var r: i64 = k; for i in 0..{SIZE} {{ " + " ".join(f"{SEED} {v.lower()}[i] = r >> 16;" for v in ALL) + " } }\n"
            f"fn all[{rs}]({ps}) -> i64 {{ var s: i64 = 7; for i in 0..{SIZE} {{ " + " ".join(f"s = ((s * 31) + {v.lower()}[i]) & 1152921504606846975;" for v in ALL) + " } return s; }\n"
            + fs + "fn main() -> i64 uses write {\n region r {\n" + "".join(f"  let {v}: [{t}]@r = new(r, [{t}], {SIZE});\n" for t in VIEWS for v in VIEWS[t]) + calls + " }\n return 0;\n}\n")
def make(target, out, src, orec=None):
    return subprocess.run([root + "/tools/ore", "build", "-t", target, "-o", out, src], capture_output=True, text=True, env=dict(os.environ, **({"OREC": orec} if orec else {})))
def narrow(code, target):
    """are there instructions that store the low bytes of lanes of 16 bits? vpmovwb, vpackuswb, xtn"""
    if "avx512" in target: return any(op == "vpmovwb" for op, _ in moves(code))
    if "avx2" in target: return any(code[i] == 0xC5 and code[i + 2] == 0x67 and code[i + 1] & 7 == 5 for i in range(len(code) - 3))
    if "arm64" in target: return any(code[i:i + 3] == b"\x28\x21\x0e" or (code[i + 3] == 0x0E and code[i + 2] == 0x21 and code[i + 1] & 0xFC == 0x28) for i in range(0, len(code) - 3, 4))
    return False
def moves(code):
    """(name, distance) of the AVX-512 moves between 16 bytes in memory and 16 lanes of 16 bits. A distance of one byte counts in steps of 16"""
    for i in range(len(code) - 12):
        if code[i] != 0x62 or code[i + 1] & 7 != 2 or code[i + 2] & 4 == 0 or (code[i + 3] >> 5) & 3 != 1: continue
        op = {(2, 0x30): "vpmovwb", (1, 0x30): "vpmovzxbw", (1, 0x20): "vpmovsxbw"}.get((code[i + 2] & 3, code[i + 4])); mod = code[i + 5] >> 6
        if not op or mod == 3: continue
        at = i + 6 + (code[i + 5] & 7 == 4)
        yield op, 0 if mod == 0 else int.from_bytes(code[at:at + 1], "little", signed=True) * 16 if mod == 1 else int.from_bytes(code[at:at + 4], "little", signed=True)
def distances(tmp):
    """the loop after the one with the bytes has lanes of 64 bits: the code for the bytes must not depend on it"""
    bad = 0
    for D in (0, 1, 8, 15, 16, 24, 40, 48, 128, 200, 2048, 4000):
        src = f"{tmp}/distance.ore"; at = f"i + {D}" if D else "i"
        open(src, "w").write(f"""fn move[a, b, c](d: [u8]@a, x: [u8]@b, y: [i8]@c, n: i64) {{ for i in 0..n {{ d[{at}] = x[{at}] + y[{at}]; }} }}
fn twice[a](w: [i64]@a, n: i64) {{ for i in 0..n {{ w[i] = w[i] + i; }} }}
fn main() -> i64 {{
  region r {{
    let d: [u8]@r = new(r, [u8], 5000); let x: [u8]@r = new(r, [u8], 5000); let y: [i8]@r = new(r, [i8], 5000); let w: [i64]@r = new(r, [i64], 99);
    move(d, x, y, 100); move(d, x, y, 99); twice(w, 99); twice(w, 98);
  }}
  return 0;
}}
"""); b = make("x86_avx512 linux", src + ".out", src); got = {} if b.returncode else dict.fromkeys(moves(open(src + ".out", "rb").read()))
        want = {(op, D) for op in ("vpmovwb", "vpmovzxbw", "vpmovsxbw")}
        if set(got) != want: bad += 1; print(f"WRONG DISTANCE for d[{at}] on AVX-512: want {sorted(want)}, the code has {sorted(got)} {b.stderr}")
    return bad
def job(a):
    seed, ts, tmp = a; src = f"{tmp}/{seed}.ore"; open(src, "w").write(G(seed).program()); res = []
    for t in ts:
        two = []
        for orec in (tmp + "/plain", None):
            out = f"{tmp}/{seed}.{t.replace(' ', '-')}"; b = make(t, out, src, orec)
            if b.returncode: two.append(("build", b.stderr)); continue
            r = subprocess.run(RUN[t] + [out], capture_output=True, timeout=60); two.append((r.returncode, r.stdout, r.stderr)); used = narrow(open(out, "rb").read(), t); os.remove(out)
        res.append((t, two[0] == two[1] and two[0][0] != "build", two, two[1][0] != "build" and used))
    return seed, src, res
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1; ts = sys.argv[3:] or [t for t in RUN if "linux" in t or "wasm" in t]
    tmp = tempfile.mkdtemp(prefix="bytes."); plain(tmp); bad = distances(tmp); stop = 0; used = dict.fromkeys(ts, 0)
    with cf.ThreadPoolExecutor(os.cpu_count()) as ex:
        for s, src, res in ex.map(job, [(seed + i, ts, tmp) for i in range(n)]):
            stop += res[0][2][0][0] != 0
            for t, ok, two, u in res:
                used[t] += u
                if not ok:
                    bad += 1; lines = [(x, y) for x, y in zip(*[str(k[1]).replace("\\n", "\n").split("\n") for k in two]) if x != y][:1]
                    print(f"DIFFERENT seed {s} on {t}: {src}\n  {lines} {two[0][2:]} {two[1][2:]}"[:900])
    lanes = {t: u for t, u in used.items() if any(k in t for k in ("avx", "arm64"))}
    for t, u in lanes.items():
        if u * 3 < n: bad += 1; print(f"NOT USED: only {u} of {n} programs have lanes of 16 bits on {t}")
    print(f"{n} random programs with loops over bytes on {', '.join(ts)}: {bad} mistakes; lanes of 16 bits in {', '.join(f'{u} ({t})' for t, u in lanes.items()) or 'none'}; {stop} stopped with an error"); sys.exit(bad > 0)
