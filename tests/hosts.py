#!/usr/bin/env python3
"""The compiler, built for every machine it can run on, must give the same bytes everywhere, for itself and for programs
of every target. Usage: tests/hosts.py"""
import concurrent.futures as cf, glob, hashlib, os, subprocess, sys, tempfile, time
from targets import RUN
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); tmp = tempfile.mkdtemp(); fails = 0
read = lambda names: "".join(open(f"{root}/{n}").read() for n in names)
rt = ["lib/rt.ore", "lib/bare.ore", "lib/wasi.ore", "lib/windows.ore"]
head = lambda t, heap: f"target {t};\nconst HEAP_BYTES: i64 = {heap};\n"
self = lambda t: head(t, 65536) + read(rt + [os.path.relpath(f, root) for f in sorted(glob.glob(root + "/compiler/*.ore"))])
def compile(run, text): return subprocess.run(run, input=text.encode(), capture_output=True, check=True).stdout
kinds = list(RUN) + ["x86_sse2 bare", "arm64 bare"]
want = [compile([root + "/build/orec"], self("x86_sse2 linux"))]
def one(t):
    exe = f"{tmp}/{t.replace(' ', '-')}" + (".exe" if "windows" in t else ".wasm" if "wasm" in t else "")
    open(exe, "wb").write(compile([root + "/build/orec"], self(t))); os.chmod(exe, 0o755); a = time.time()
    got = compile(RUN[t] + [exe], self("x86_sse2 linux")); took = time.time() - a
    return t, got == want[0], took, all(compile(RUN[t] + [exe], self(k)) == compile([root + "/build/orec"], self(k)) for k in kinds)
with cf.ThreadPoolExecutor(3) as ex:
    for t, same, took, all_ in ex.map(one, list(RUN)):
        print(f"{'ok ' if same and all_ else 'BAD'} the compiler as {t} gives the same bytes ({took:.1f} s for itself), also for {len(kinds)} targets"); fails += not (same and all_)
sys.exit(fails > 0)
