#!/usr/bin/env python3
"""Runs a trained model through lm/infer.ore and compares every probability with the independent
float64 model of check_grad.py, on each target. Usage: check_infer.py WEIGHTS TEXT"""
import hashlib, os, subprocess, sys, tempfile
import numpy as np
from check_grad import C, V, model, split
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t = tempfile.mkdtemp() + "/"
w = np.fromfile(sys.argv[1], np.float32); text = np.fromfile(sys.argv[2], np.uint8)
at = len(text) * 95 // 100; tok = text[at:at + C]                      # held-out text
want = model(split(w.astype(np.float64)), tok[None].astype(int))[0]
files = [f"{root}/{f}" for f in ("lib/math.ore", "lib/linalg.ore", "lm/model.ore", "lm/infer.ore", "lm/dump_infer.ore")]
bad, seen = 0, set()
for target, run in (("x86_avx512 linux", []), ("x86_avx2 linux", []), ("arm64 linux", ["qemu-aarch64", "-cpu", "max"])):
    subprocess.run([root + "/tools/ore", "build", "-t", target, "-p", sys.argv[1], "-o", t + "x", *files], check=True)
    out = subprocess.run(run + [t + "x"], input=tok.tobytes(), stdout=subprocess.PIPE, check=True).stdout
    got = np.frombuffer(out, np.float32).reshape(C, V); err = np.abs(got - want).max(); seen.add(out)
    ok = err < 1e-4 and (got.argmax(1) == want.argmax(1)).all(); bad += not ok
    print("ok " if ok else "BAD", f"{target}: largest probability difference {err:.1e}, same best guess at {(got.argmax(1) == want.argmax(1)).sum()}/{C} positions, output {hashlib.sha256(out).hexdigest()[:16]}")
print("ok  all targets give identical bits" if len(seen) == 1 else "BAD targets differ"); sys.exit(1 if bad or len(seen) != 1 else 0)
