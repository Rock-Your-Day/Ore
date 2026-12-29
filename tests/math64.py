#!/usr/bin/env python3
"""64-bit functions of lib/math.ore against Python's: largest error in units of the last digit, and equal bits on all targets."""
import math, os, random, struct, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t = tempfile.mkdtemp(); r = random.Random(3)
F = {"exp64": (math.exp, lambda: r.uniform(-740, 709), 2), "ln64": (math.log, lambda: math.exp(r.uniform(-700, 700)), 2), "ln64 near 1": (math.log, lambda: r.uniform(.7, 1.42), 3), "sin64": (math.sin, lambda: r.uniform(-1e4, 1e4), 2),
     "cos64": (math.cos, lambda: r.uniform(-10, 10), 2), "atan64": (math.atan, lambda: r.choice([r.uniform(-1, 1), r.uniform(-1e3, 1e3)]), 4),
     "floor": (lambda x: float(math.floor(x)), lambda: r.choice([r.uniform(-9, 9), float(r.randint(-5, 5)), 1e300, -0.0, 4503599627370495.5]), 0), "ceil": (lambda x: float(math.ceil(x)), lambda: r.uniform(-9, 9), 0),
     "round": (lambda x: math.copysign(math.floor(abs(x) + .5), x) if abs(x) < 2**52 else x, lambda: r.choice([r.uniform(-9, 9), r.randint(-9, 9) + .5, 0.25]), 0)}
N = 5000; src = "use math, text;\nfn main() -> i64 uses read, write {\n  region r {\n    let in_: Reader@r = input(r); let o: list [u8]@r = new(r, list [u8]);\n"
for n in F: src += f"    for i in 0..{N} {{ add_int(o, bits({n.split()[0]}(from_bits64(next_int_or(in_, 0))))); push(o, '\\n'); }}\n"
open(t + "/m.ore", "w").write(src + "    print(o);\n  }\n  return 0;\n}\n")
b = lambda x: struct.unpack("<q", struct.pack("<d", x))[0]; f = lambda i: struct.unpack("<d", struct.pack("<q", i))[0]
xs = [[g() for _ in range(N)] for _, g, _ in F.values()]; inp = "".join(f"{b(x)}\n" for l in xs for x in l); outs = []; bad = 0
for target, emu in (("x86_avx512 linux", []), ("x86_avx2 linux", []), ("arm64 linux", ["qemu-aarch64", "-cpu", "max"])):
    if "512" in target and "avx512f" not in open("/proc/cpuinfo").read(): continue
    subprocess.run([root + "/tools/ore", "build", "-t", target, "-o", t + "/m", t + "/m.ore"], check=True); outs.append(subprocess.run(emu + [t + "/m"], input=inp, capture_output=True, text=True).stdout)
o = [f(int(l)) for l in outs[0].split()]
for i, (n, (g, _, lim)) in enumerate(F.items()):
    e = max((abs(o[i * N + j] - g(x)) / math.ulp(g(x)), x) for j, x in enumerate(xs[i])); ok = e[0] <= lim; bad += not ok; print("ok " if ok else "BAD", f"{n}: largest error {e[0]:.2f} units of the last digit, at {e[1]!r}")
same = len(set(outs)) == 1; print("ok  identical on every target" if same else "BAD targets differ"); sys.exit(bad > 0 or not same)
