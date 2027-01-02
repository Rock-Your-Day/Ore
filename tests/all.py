#!/usr/bin/env python3
"""The checks every pull request has to pass; .github/workflows/checks.yml runs the same. First ./bootstrap.sh --cross.
Usage: tests/all.py [programs] [messages] [random] [--seed N]       all three groups without a name
Every tests/fuzz_*.py and tests/apps/*.py is found by itself. CLAUDE.md lists what some changes need beyond this."""
import glob, importlib.util, os, shutil, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__)); args = sys.argv[1:]; seed = int(time.time()) % 1000000 * 1000
if "--seed" in args: i = args.index("--seed"); seed = int(args[i + 1]); del args[i:i + 2]
COUNT = {"fuzz": 300, "fuzz_types": 150, "fuzz_loops": 150, "fuzz_rounds": 80, "fuzz_nests": 40, "fuzz_pairs": 80, "fuzz_parallel": 100, "fuzz_match": 800}      # how many programs; 60 for a new one
NEEDS = {"repo": ["git"], "deadlines": ["openssl"], "tls/constant": ["valgrind"], "tls/hostile": ["openssl", "py:cryptography"], "driver": ["node"], "wasm": ["node"], "run": ["qemu-aarch64", "qemu-riscv64", "qemu-x86_64", "qemu-system-x86_64", "qemu-system-aarch64", "node"]}
GROUPS = {"programs": [[n] for n in ("run", "driver", "bytes", "hosts", "io", "deadlines", "lock", "wasm", "math64", "floats", "tls/constant", "tls/rsa", "tls/p384", "tls/x509", "tls/web", "tls/hostile")],
          "messages": [[n] for n in ("errors", "docs", "literals", "packages", "limits", "ai/check", "repo")],
          "random": [[n, str(COUNT.get(n, 60)), str(seed)] for n in sorted(os.path.basename(f)[:-3] for f in glob.glob(here + "/fuzz*.py"))]}
GROUPS["programs"] += [[f"apps/{os.path.basename(f)[:-3]}"] for f in sorted(glob.glob(here + "/apps/[!_]*.py"))]      # the programs in examples/
if set(args) - set(GROUPS): sys.exit(__doc__)
sys.path.insert(0, here); from targets import RUN
if "x86_avx512 linux" not in RUN: print(("::warning title=No AVX-512::" if "GITHUB_ACTIONS" in os.environ else "") + "NOT TESTED: x86_avx512, which this processor cannot run. After changes to the optimizer or to compiler/07_x86.ore, run tests/all.py on one that can")
if "x86_sse2 windows" not in RUN: print("NOT TESTED: Windows, as there is no Wine; tests/elsewhere.py makes programs for a real one")
bad = []; start = time.time()
for g in args or GROUPS:
    for name, *more in GROUPS[g]:
        lack = [x for x in NEEDS.get(name, ["openssl"] if name.startswith("apps/") else []) if not (importlib.util.find_spec(x[3:]) if x.startswith("py:") else shutil.which(x))]; line = " ".join([f"tests/{name}.py"] + more)
        if lack: print(f"NOT TESTED: {line}, which needs {', '.join(lack)}"); bad.append(line); continue
        at = time.time(); r = subprocess.run([sys.executable, f"{here}/{name}.py"] + more, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        out = r.stdout.rstrip().split("\n")
        # the end, and from before it what one needs to repeat a failure: the seed and the first thing that went wrong
        first = next((i for i, x in enumerate(out[:-40]) if x.startswith("FAIL")), len(out)); early = [x for x in out[:-40] if x.startswith("seed")] + out[:-40][first:first + 12]
        if r.returncode: bad.append(line); print(f"FAIL {line}   exit {r.returncode}, {time.time() - at:.0f} s\n    " + "\n    ".join(x[:1500] for x in early + out[-40:]), flush=True)
        else: print(f"ok   {line}   {time.time() - at:.0f} s: {out[-1][:150]}", flush=True)
print(f"{'FAILED: ' + ', '.join(bad) if bad else 'all checks passed'}   ({time.time() - start:.0f} s)"); sys.exit(bool(bad))
