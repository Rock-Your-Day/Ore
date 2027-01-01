#!/usr/bin/env python3
"""Compiles every example in docs/SPEC.md and README.md for every target family, and checks that the compiler still
answers what README.md says it answers."""
import os, re, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t = tempfile.mkdtemp(); bad = 0
readme = open(root + "/README.md", encoding="utf-8").read()
blocks = re.findall(r"```ore\n(.*?)```", open(root + "/docs/SPEC.md").read() + readme, re.S)
for i, b in enumerate(blocks):
    libs = [f"{root}/{l}" for l in re.findall(r"^//\+ (\S+)$", b, re.M)]
    b = re.sub(r"^//\+ .*\n", "", b, flags=re.M)
    if "fn main(" not in b: b += "fn main() -> i64 { return 0; }\n"
    src = f"{t}/{i}.ore"; open(src, "w").write(b)
    for target in ("x86_avx2 linux", "x86_avx512 bare", "arm64 linux", "riscv64 linux", "x86_sse2 windows", "wasm wasi", "arm64 macos") + (("spirv",) if "kernel fn" in b else ()):
        r = subprocess.run([root + "/tools/ore", "build", "-H", "1048576", "-t", target, "-o", t + "/x"] + libs + [src], capture_output=True, text=True)
        if r.returncode: bad += 1; print("BAD", target, r.stderr, b)
# the mistakes that README.md shows, and what it says the compiler answers
QUOTED = [
    ("use io;\nfn main() -> i64 uses write { let x: i64 = 2 + 3 * 4; print_int(x); return 0; }\n",
     "E21 mixed operators need parentheses near '*'; write (a op b) op c"),
    ('use io;\nfn score() -> i64 { let f: own stream = open_write("seen.log"); drop(f); return 1; }\nfn main() -> i64 uses write { print_int(score()); return 0; }\n',
     "E12 permission missing from 'uses' list near ')'; add file to 'uses' of score"),
    ("fn fill[r](a: [i64]@r, count: [i64]@r) {\n  parallel i in 0..len(a) split out: [i64]@p = a step 1 { out[0] = i; count[0] = count[0] + 1; }\n}\n"
     "fn main() -> i64 { region r { fill(new(r, [i64], 8), new(r, [i64], 1)); } return 0; }\n",
     "E34 shared with other cores: not allowed in a parallel block"),
]
for i, (source, said) in enumerate(QUOTED):
    src = f"{t}/quoted{i}.ore"; open(src, "w").write(source)
    r = subprocess.run([root + "/tools/ore", "build", "-o", t + "/x", src], capture_output=True, text=True)
    if r.returncode == 0 or said not in r.stderr or said not in readme: bad += 1; print("BAD quote:", said, "| compiler:", r.stderr.strip(), "| in README:", said in readme)
print(f"{len(blocks)} examples, {len(QUOTED)} quoted answers, {bad} failures"); sys.exit(1 if bad else 0)
