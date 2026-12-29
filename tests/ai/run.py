#!/usr/bin/env python3
"""Scores AI-written solutions: tests/ai/run.py DIR LANG [NAME...]   (LANG: ore, py, rs)
DIR holds NAME.LANG for each task. A task passes if it compiles and every hidden test gives the expected
output (trailing spaces and blank lines at the end are ignored). Prints failures and the total."""
import sys, os, subprocess, tempfile, concurrent.futures as cf
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, "../.."); sys.path.insert(0, here)
from tasks import TASKS
d, lang = sys.argv[1:3]; only = sys.argv[3:]
norm = lambda s: "\n".join(l.rstrip() for l in s.rstrip().split("\n"))
tmp = tempfile.mkdtemp()
def build(name):
    src = os.path.join(d, f"{name}.{lang}")
    if not os.path.exists(src): return None, "missing"
    if lang == "py": return ["python3", src], ""
    out = os.path.join(tmp, name)
    if lang == "rs": c = ["rustc", "--edition", "2021", "-O", "-A", "warnings", "-o", out, src]
    else: c = [os.path.join(root, "tools/ore"), "build", "-o", out] + [os.path.join(root, "lib", l) for l in LIBS if "main(" not in l] + [src]
    p = subprocess.run(c, capture_output=True, text=True)
    return ([out], "") if p.returncode == 0 else (None, "compile: " + next((l for l in p.stderr.split("\n") if "rror" in l or ": E" in l), p.stderr[:200]))
LIBS = os.environ.get("ORE_LIBS", "").split()        # round 1 needed "math.ore io.ore" here
def check(t):
    name, _, solve, inputs = t
    cmd, why = build(name)
    if not cmd: return name, why
    for k, i in enumerate(inputs):
        want = norm(str(solve(i)))
        try: p = subprocess.run(cmd, input=i.encode(), capture_output=True, timeout=20)
        except subprocess.TimeoutExpired: return name, f"test {k}: too slow"
        got = norm(p.stdout.decode("latin1"))
        if p.returncode: return name, f"test {k}: exit code {p.returncode}: {p.stderr.decode('latin1').strip()[-160:]}"
        if got != want:
            a, b = got.split("\n"), want.split("\n"); n = next((j for j in range(max(len(a), len(b))) if a[j:j+1] != b[j:j+1]), 0)
            return name, f"test {k}: line {n + 1}: got {a[n:n+1]} want {b[n:n+1]}"[:300]
    return name, ""
todo = [t for t in TASKS if not only or t[0] in only]
with cf.ThreadPoolExecutor(4) as ex: res = list(ex.map(check, todo))
for n, w in res:
    if w: print(f"FAIL {n}: {w}")
print(f"{sum(not w for _, w in res)}/{len(res)} passed ({sum(w.startswith('compile') for _, w in res)} did not compile)")
