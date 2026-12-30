#!/usr/bin/env python3
"""The ten programs of bench/lang as WebAssembly in Node, Ore next to Rust; checks that both give the same output. Needs
Rust's wasm32-wasip1 target. Usage: wasm.py [-r RUNS] [-o RESULTS.json]. Nothing else should run meanwhile."""
import argparse, json, os, random, statistics as st, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here)); lang = root + "/bench/lang/"; T = tempfile.mkdtemp() + "/"
A = argparse.ArgumentParser(); A.add_argument("-r", type=int, default=5); A.add_argument("-o", default=here + "/speed.json"); A = A.parse_args()
TASKS = {"nbody": 5000000, "spectral": 2500, "fannkuch": 10, "mandel": 2000, "trees": 18, "words": None, "sort": 5000000, "sha": 30000000, "matmul": 1000, "mandel_par": 4000}
g = random.Random(7); seen = set()          # the same text as in bench/lang/run.py
while len(seen) < 100000: seen.add("".join(g.choices("etaoinshrdlucmfwypvbgkjqxz", weights=range(26, 0, -1), k=g.randint(2, 10))))
v = sorted(seen); g.shuffle(v); acc = []; s = 0.0
for i in range(len(v)): s += 1 / (i + 3); acc.append(s)
w = g.choices(v, cum_weights=acc, k=10000000)
with open(T + "text", "w") as f:
    for i in range(0, len(w), 12): f.write(" ".join(w[i:i + 12]) + "\n")
R = {"date": time.strftime("%Y-%m-%d"), "runs": A.r, "seconds": {}}
for t, size in TASKS.items():
    subprocess.run([root + "/tools/ore", "build", "-t", "wasm wasi", "-H", "2000000000", "-o", T + "ore", lang + t + ".ore"], check=True); langs = ["ore"]
    if t != "mandel_par":                   # Rust has no threads there, and its program stops
        subprocess.run(["rustc", "--edition", "2021", "-C", "opt-level=3", "-C", "target-feature=+simd128", "--target", "wasm32-wasip1", "-o", T + "rust", lang + t + ".rs"], check=True); langs.append("rust")
    seconds = {l: [] for l in ("ore", "rust")}; outputs = set()
    for _ in range(A.r):
        for l in langs:
            b = time.perf_counter(); p = subprocess.run(["node", root + "/tools/wasm.mjs", T + l] + ([str(size)] if size else []), stdin=None if size else open(T + "text"), capture_output=True)
            seconds[l].append(round(time.perf_counter() - b, 4)); outputs.add((p.returncode, p.stdout))
    if len(outputs) != 1 or p.returncode: sys.exit(f"{t}: the outputs differ")
    R["seconds"][t] = seconds; print(f"{t:11}" + "  ".join(f"{l} {st.median(seconds[l]):.3f}" for l in langs), flush=True)
json.dump(R, open(A.o, "w"), indent=1)
