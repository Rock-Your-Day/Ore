#!/usr/bin/env python3
"""Compiles every example in docs/SPEC.md for every target family."""
import os, re, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t = tempfile.mkdtemp(); bad = 0
blocks = re.findall(r"```ore\n(.*?)```", open(root + "/docs/SPEC.md").read(), re.S)
for i, b in enumerate(blocks):
    libs = [f"{root}/{l}" for l in re.findall(r"^//\+ (\S+)$", b, re.M)]
    b = re.sub(r"^//\+ .*\n", "", b, flags=re.M)
    if "fn main(" not in b: b += "fn main() -> i64 { return 0; }\n"
    src = f"{t}/{i}.ore"; open(src, "w").write(b)
    for target in ("x86_avx2 linux", "x86_avx512 bare", "arm64 linux", "riscv64 linux", "x86_sse2 windows", "wasm wasi", "arm64 macos") + (("spirv",) if "kernel fn" in b else ()):
        r = subprocess.run([root + "/tools/ore", "build", "-H", "1048576", "-t", target, "-o", t + "/x"] + libs + [src], capture_output=True, text=True)
        if r.returncode: bad += 1; print("BAD", target, r.stderr, b)
print(f"{len(blocks)} examples, {bad} failures"); sys.exit(1 if bad else 0)
