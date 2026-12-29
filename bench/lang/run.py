#!/usr/bin/env python3
"""The same programs in several languages: builds them, checks that all give the same output, and measures time,
memory, size and compile time. Usage: run.py [-r RUNS] [-o RESULTS.json] [--quick] [TASK ...]
Each task runs in all languages in turn, RUNS times (5; Python once, it takes minutes), so that disturbances hit everyone. Tasks for
one core are held on one core, runtime systems included. Nothing else should run meanwhile."""
import argparse, json, os, random, re, shutil, statistics as st, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here)); T = tempfile.mkdtemp() + "/"
A = argparse.ArgumentParser(); A.add_argument("-r", type=int, default=5); A.add_argument("-o", default=here + "/results.json"); A.add_argument("--quick", action="store_true"); A.add_argument("tasks", nargs="*"); A = A.parse_args()
env = {k: v for k, v in os.environ.items() if k not in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "GOFLAGS")}; env["GO111MODULE"] = "off"
TASKS = {"nbody": 5000000, "spectral": 2500, "fannkuch": 10, "mandel": 2000, "trees": 18, "words": None, "sort": 5000000, "sha": 30000000, "matmul": 1000, "mandel_par": 4000}
SMALL = {"nbody": 200000, "spectral": 300, "fannkuch": 8, "mandel": 300, "trees": 12, "words": None, "sort": 300000, "sha": 1000000, "matmul": 150, "mandel_par": 400}
if A.quick: TASKS = SMALL; A.r = 1
java = lambda n: "".join(p.capitalize() for p in n.split("_"))
BUILD = {     # name of the source file, output file, command
    "ore": (lambda n: n + ".ore", lambda s, o: [root + "/tools/ore", "build", "-H", "4000000000", "-o", o, s]),
    "gcc": (lambda n: n + ".c", lambda s, o: ["gcc", "-O3", "-march=native", "-fopenmp", "-o", o, s, "-lm"]),
    "clang": (lambda n: n + ".c", lambda s, o: ["clang", "-O3", "-march=native", "-fopenmp", "-o", o, s, "-lm"]),
    "rust": (lambda n: n + ".rs", lambda s, o: ["rustc", "--edition", "2021", "-C", "opt-level=3", "-C", "target-cpu=native", "-o", o, s]),
    "go": (lambda n: n + ".go", lambda s, o: ["go", "build", "-o", o, s]),
    "java": (lambda n: java(n) + ".java", lambda s, o: ["javac", "-d", T + "java", s]),
    "node": (lambda n: n + ".js", None), "python": (lambda n: n + ".py", None)}
LANGS = list(BUILD); COMMENT = {"python": "#"}
def start(l, n):
    if l == "java": return ["java", "-Xss64m", "-cp", T + "java", java(n)]
    if l in ("node", "python"): return [{"node": "node", "python": "python3"}[l], f"{here}/{'hello/' if n == 'hello' else ''}{BUILD[l][0](n)}"]
    return [f"{T}{n}.{l}"]
def measured(cmd, inp=None, core=None):
    f = open(inp, "rb") if inp else subprocess.DEVNULL
    r = subprocess.run((["taskset", "-c", str(core)] if core is not None else []) + [T + "measure"] + cmd, stdin=f, capture_output=True, env=env)
    if r.returncode: sys.exit(f"{cmd}: exit {r.returncode}\n{r.stderr.decode()[-2000:]}")
    ns, us, kb = map(int, r.stderr.split()[-3:]); return r.stdout, ns / 1e9, us / 1e6, kb
def build(l, n, times=1):
    """Compiles a copy that is new every time, so that no compiler can use what it kept."""
    name, cmd = BUILD[l]
    if not cmd: return None
    best = []
    for k in range(times):
        d = f"{T}src{k}/"; os.makedirs(d, exist_ok=True); s = d + name(n)
        open(s, "w").write(open(f"{here}/{'hello/' if n == 'hello' else ''}{name(n)}").read() + f"// {time.time_ns()}\n")
        best.append(measured(cmd(s, f"{T}{n}.{l}"))[1])
    return st.median(best)
def text(path, words):
    """Made-up text: 100,000 different words, a few of them very frequent, as in real languages."""
    g = random.Random(7); seen = set()
    while len(seen) < 100000: seen.add("".join(g.choices("etaoinshrdlucmfwypvbgkjqxz", weights=range(26, 0, -1), k=g.randint(2, 10))))
    v = sorted(seen); g.shuffle(v); acc = []; s = 0.0
    for i in range(len(v)): s += 1 / (i + 3); acc.append(s)
    w = g.choices(v, cum_weights=acc, k=words)
    with open(path, "w") as f:
        for i in range(0, words, 12): f.write(" ".join(w[i:i + 12]) + "\n")
subprocess.run(["gcc", "-O2", "-static", "-o", T + "measure", here + "/measure.c"], check=True); os.makedirs(T + "java")
version = lambda *c: next(l for l in subprocess.run(c, capture_output=True, text=True, env=env, stderr=None).stdout.split("\n") if l)
R = {"date": time.strftime("%Y-%m-%d"), "runs": A.r, "quick": A.quick, "cores": os.cpu_count(), "cpu": re.search(r"model name\s*: (.*)", open("/proc/cpuinfo").read())[1],
     "versions": {"gcc": version("gcc", "--version"), "clang": version("clang", "--version"), "rust": version("rustc", "--version"), "go": version("go", "version"), "java": version("java", "--version"), "node": version("node", "--version"), "python": version("python3", "--version")},
     "tasks": {}, "hello": {}, "source": {}}
text(T + "text", 200000 if A.quick else 10000000)
tasks = A.tasks or list(TASKS)
for n in tasks:
    data = {l: {"seconds": [], "cpu": [], "kb": []} for l in LANGS}; want = None
    for l in LANGS: data[l]["compile"] = build(l, n, 1 if A.quick else 3)
    if n == "matmul": data["ore library"] = {"seconds": [], "cpu": [], "kb": [], "compile": build("ore", "matmul_lib")}
    for k in range(A.r):
        for l in data:
            if l == "python" and k: continue
            cmd = [T + "matmul_lib.ore"] if l == "ore library" else start(l, n); size = TASKS[n]
            out, s, c, kb = measured(cmd + ([str(size)] if size else []), None if size else T + "text", None if n.endswith("_par") else 1)
            if want is None: want = out
            if out != want: sys.exit(f"{n}: {l} gives something else:\n{out[:300]}\n{want[:300]}")
            data[l]["seconds"].append(round(s, 5)); data[l]["cpu"].append(round(c, 5)); data[l]["kb"].append(kb)
    R["tasks"][n] = {"size": TASKS[n], "langs": data}
    print(f"{n:11}" + "".join(f"{l} {st.median(d['seconds']):.3f}  " for l, d in data.items()), flush=True)
for l in LANGS:
    c = build(l, "hello", 1 if A.quick else 5); r = [measured(start(l, "hello"), core=1) for _ in range(3 if A.quick else 40)]
    f = f"{T}hello.{l}"; big = None
    if l not in ("java", "node", "python"):
        big = {}
        for n in ("hello", "words"):
            if n == "words" and n not in tasks: continue
            p = f"{T}{n}.{l}"
            if l != "ore": subprocess.run(["strip", "-o", p + ".s", p], check=True); p += ".s"
            big[n] = os.path.getsize(p)
    R["hello"][l] = {"compile": c, "seconds": st.median(x[1] for x in r), "kb": st.median(x[3] for x in r), "bytes": big}
    print(f"hello {l}: starts in {R['hello'][l]['seconds'] * 1000:.2f} ms, {R['hello'][l]['kb']} KB, compiled in {c}, size {big}", flush=True)
def letters(l, n):
    """Characters of the program without comments and white space."""
    s = open(f"{here}/{BUILD[l][0](n)}").read(); s = re.sub(r"(?m)^\s*#(?!include|define|pragma).*$" if l == "python" else r"(?m)//.*$", "", s); return len(re.sub(r"\s", "", s))
R["source"] = {l: {n: letters(l, n) for n in TASKS} for l in LANGS if l != "clang"}
json.dump(R, open(A.o, "w"), indent=1); shutil.rmtree(T); print("written:", A.o)
