#!/usr/bin/env python3
"""Score AI-written solutions in DIR, one NAME.LANG file per task.
Exit 0 if all selected tasks pass, 1 for a failed score and 2 for invalid arguments."""
import argparse, json, sys, os, subprocess, tempfile, concurrent.futures as cf
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, "../.."); sys.path.insert(0, here)
from tasks import TASKS

parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
parser.add_argument("directory", metavar="DIR")
parser.add_argument("lang", choices=("ore", "py", "rs"))
parser.add_argument("names", metavar="NAME", nargs="*", help="task names (default: all tasks)")
parser.add_argument("--json", action="store_true", help="print the totals and each task's result as JSON")
args = parser.parse_intermixed_args()

# Reject the entire selection before running any solution, even if some names match.
unknown = set(args.names) - {t[0] for t in TASKS}
if unknown:
    parser.error("unknown task names: " + ", ".join(sorted(unknown)))
if not os.path.isdir(args.directory):
    parser.error(f"expected a directory: {args.directory}")
todo = [t for t in TASKS if not args.names or t[0] in args.names]
if not todo:
    parser.error("no tasks to score")

norm = lambda s: "\n".join(l.rstrip() for l in s.rstrip().split("\n"))
def build(name):
    src = os.path.join(args.directory, f"{name}.{args.lang}")
    if not os.path.isfile(src): return None, "missing"
    if args.lang == "py": return [sys.executable, src], ""
    out = os.path.join(tmp, name)
    if args.lang == "rs": c = ["rustc", "--edition", "2021", "-O", "-A", "warnings", "-o", out, src]
    else: c = [os.path.join(root, "tools/ore"), "build", "-o", out] + [os.path.join(root, "lib", l) for l in LIBS if "main(" not in l] + [src]
    try: p = subprocess.run(c, capture_output=True, text=True, errors="replace")
    except OSError as e: return None, f"compile: {e}"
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
        except OSError as e: return name, f"test {k}: {e}"
        got = norm(p.stdout.decode("latin1"))
        if p.returncode: return name, f"test {k}: exit code {p.returncode}: {p.stderr.decode('latin1').strip()[-160:]}"
        if got != want:
            a, b = got.split("\n"), want.split("\n"); n = next((j for j in range(max(len(a), len(b))) if a[j:j+1] != b[j:j+1]), 0)
            return name, f"test {k}: line {n + 1}: got {a[n:n+1]} want {b[n:n+1]}"[:300]
    return name, ""

with tempfile.TemporaryDirectory() as tmp, cf.ThreadPoolExecutor(4) as ex:
    results = list(ex.map(check, todo))

passed = sum(not reason for _, reason in results)
compile_failures = sum(reason.startswith("compile:") for _, reason in results)
if args.json:
    print(json.dumps({
        "language": args.lang, "passed": passed, "total": len(results), "compile_failures": compile_failures,
        "results": [{"name": name, "passed": not reason, "reason": reason} for name, reason in results],
    }))
else:
    for name, reason in results:
        if reason: print(f"FAIL {name}: {reason}")
    print(f"{passed}/{len(results)} passed ({compile_failures} did not compile)")
sys.exit(0 if passed == len(results) else 1)
