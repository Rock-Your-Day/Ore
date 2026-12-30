#!/usr/bin/env python3
"""Eight programs that were written after the work on Ore's optimizer was finished, to see how far its results carry over from
the ten programs of bench/lang. Checks that all give the same output. Usage: run.py [-r RUNS] [-o RESULTS.json]. Nothing else
should run meanwhile."""
import argparse, json, math, os, statistics as st, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here)); T = tempfile.mkdtemp() + "/"
A = argparse.ArgumentParser(); A.add_argument("-r", type=int, default=7); A.add_argument("-o", default=here + "/results.json"); A = A.parse_args()
TASKS = {"sieve": 60000000, "queens": 15, "life": 1500, "edit": 12000, "machine": 10000000, "equations": 1300, "graph": 2000000, "digits": 5000000}
BUILD = {"ore": (".ore", [root + "/tools/ore", "build", "-H", "2000000000"]), "rust": (".rs", ["rustc", "--edition", "2021", "-C", "opt-level=3", "-C", "target-cpu=native"]),
         "gcc": (".c", ["gcc", "-O3", "-march=native"]), "clang": (".c", ["clang", "-O3", "-march=native"])}
R = {"date": time.strftime("%Y-%m-%d"), "runs": A.r, "tasks": {}}
for t, size in TASKS.items():
    seconds = {l: [] for l in BUILD}; outputs = set()
    for l, (end, cmd) in BUILD.items(): subprocess.run(cmd + ["-o", f"{T}{t}.{l}", f"{here}/{t}{end}"] + (["-lm"] if end == ".c" else []), check=True)
    for _ in range(A.r):
        for l in BUILD:
            b = time.perf_counter(); p = subprocess.run(["taskset", "-c", "1", f"{T}{t}.{l}", str(size)], capture_output=True); seconds[l].append(round(time.perf_counter() - b, 5)); outputs.add((p.returncode, p.stdout))
    if len(outputs) != 1 or p.returncode: sys.exit(f"{t}: the outputs differ: {outputs}")
    R["tasks"][t] = {"size": size, "seconds": seconds}; print(f"{t:10}" + "  ".join(f"{l} {st.median(v):.3f}" for l, v in seconds.items()), flush=True)
for l in BUILD: print(l, round(math.exp(st.mean(math.log(st.median(x["seconds"][l]) / st.median(x["seconds"]["gcc"])) for x in R["tasks"].values())), 3), "of the time of gcc")
json.dump(R, open(A.o, "w"), indent=1)
