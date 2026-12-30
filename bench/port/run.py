#!/usr/bin/env python3
"""How far do programs travel? Builds the ten programs of bench/lang and one more, which shows the bits of a long
calculation, on this machine for every kind of machine that can be tried here, runs them there and compares the output.
Usage: run.py [-o RESULTS.json]"""
import argparse, concurrent.futures as cf, json, os, random, re, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here)); lang = root + "/bench/lang/"; T = tempfile.mkdtemp() + "/"
A = argparse.ArgumentParser(); A.add_argument("-o", default=here + "/results.json"); A = A.parse_args()
TASKS = {"nbody": 200000, "spectral": 300, "fannkuch": 8, "mandel": 300, "trees": 12, "words": None, "sort": 300000, "sha": 1000000, "matmul": 150, "mandel_par": 400, "bits": None}
env = dict(os.environ, WINEDEBUG="-all", GO111MODULE="off", CGO_ENABLED="0")
QX = "qemu-system-x86_64 -M microvm,isa-serial=on,acpi=off -cpu max -device isa-debug-exit,iobase=0x501,iosize=1"; QA = "qemu-system-aarch64 -M virt -cpu max"
VM = " -m 2048 -smp 2 -nodefaults -no-user-config -display none -serial stdio -no-reboot -kernel"
MACHINES = {     # name: how to run a file there; Ore target; C compiler; Rust target; Go system and processor
    "Linux, x86-64": ([], "x86_sse2 linux", "gcc -O3 -fopenmp", "x86_64-unknown-linux-gnu", "linux/amd64"),
    "Linux, ARM64": ("qemu-aarch64 -cpu max -L /usr/aarch64-linux-gnu", "arm64 linux", "aarch64-linux-gnu-gcc -O3 -fopenmp", "aarch64-unknown-linux-gnu", "linux/arm64"),
    "Linux, RISC-V": ("qemu-riscv64 -L /usr/riscv64-linux-gnu", "riscv64 linux", "riscv64-linux-gnu-gcc -O3 -fopenmp", "riscv64gc-unknown-linux-gnu", "linux/riscv64"),
    "Windows, x86-64": ("wine", "x86_sse2 windows", "x86_64-w64-mingw32-gcc -O3 -fopenmp -static", "x86_64-pc-windows-gnu", "windows/amd64"),
    "WebAssembly": (f"node {root}/tools/wasm.mjs", "wasm wasi", "clang --target=wasm32-wasi -O3 -msimd128 -z stack-size=8388608", "wasm32-wasip1", "wasip1/wasm"),
    "no system, x86-64": (QX + VM, "x86_sse2 bare", None, None, None),
    "no system, ARM64": (QA + VM, "arm64 bare", None, None, None)}
LINKER = {"aarch64-unknown-linux-gnu": "aarch64-linux-gnu-gcc", "riscv64gc-unknown-linux-gnu": "riscv64-linux-gnu-gcc"}
def build(l, m, src, out):
    run, ore, cc, rs, go = MACHINES[m]; more = {}
    if l == "Ore": cmd = [root + "/tools/ore", "build", "-t", ore, "-H", "1000000000", "-o", out, src]
    elif l == "C": cmd = cc and cc.split() + ["-o", out, src, "-lm"]
    elif l == "Rust": cmd = rs and ["rustc", "--edition", "2021", "-C", "opt-level=3", "--target", rs, "-o", out, src] + (["-C", "linker=" + LINKER[rs]] if rs in LINKER else [])
    else: cmd = go and ["go", "build", "-o", out, src]; more = go and dict(zip(("GOOS", "GOARCH"), go.split("/"))) or {}
    if not cmd: return "no such target"
    r = subprocess.run(cmd, capture_output=True, text=True, env=dict(env, **more)); return r.stderr[-300:] if r.returncode else ""
def execute(m, f, n):
    run = MACHINES[m][0]; run = run.split() if run else []; size = [str(TASKS[n])] if TASKS[n] else []
    cmd = run + [f] + (["-append", " ".join(["--"] + size)] if "no system" in m else size)
    try: r = subprocess.run(cmd, stdin=open(T + "text", "rb") if n == "words" else subprocess.DEVNULL, capture_output=True, env=env, timeout=30 if 'no system' in m else 120, cwd=T)
    except subprocess.TimeoutExpired: return "no end"
    return re.sub(r"exit 0\n$", "", (r.stdout if r.stdout else r.stderr[-300:]).decode(errors="replace").replace("\r", ""))
g = random.Random(7); words = ["".join(g.choices("etaoinshrdlu", k=g.randint(2, 6))) for _ in range(5000)]
open(T + "text", "w").write("\n".join(" ".join(g.choices(words, k=12)) for _ in range(5000)) + "\n")
EXT = {"Ore": "ore", "C": "c", "Rust": "rs", "Go": "go"}; R = {"date": time.strftime("%Y-%m-%d"), "tasks": list(TASKS), "machines": {m: {} for m in MACHINES}}; want = {}
for n in TASKS:
    # what is right: the Ore program on this machine
    e = build("Ore", "Linux, x86-64", f"{here if n == 'bits' else lang}/{n}.ore", T + n)
    if e: sys.exit(e)
    want[n] = execute("Linux, x86-64", T + n, n)
def machine(m):
    for l in EXT:
        cell = {}
        for n in TASKS:
            src = f"{here if n == 'bits' else lang}/{n}.{EXT[l]}"; out = f"{T}{n}-{l}-{re.sub('[^a-zA-Z0-9]', '', m)}.exe"
            e = build(l, m, src, out)
            if e: cell[n] = "not built: " + e; continue
            got = execute(m, out, n)
            cell[n] = "same" if got == want[n] else f"differs: {got[:200]}"
        R["machines"][m][l] = cell
    return m
with cf.ThreadPoolExecutor(4) as ex:                    # nothing is timed here
    for m in ex.map(machine, MACHINES):
        for l, cell in R["machines"][m].items(): print(f"{m:18} {l:5}", sum(v == "same" for v in cell.values()), "of", len(TASKS), *(f"\n      {n}: {v[-150:]!r}" for n, v in cell.items() if v != "same" and "no such" not in v), flush=True)
json.dump(R, open(A.o, "w"), indent=1)
