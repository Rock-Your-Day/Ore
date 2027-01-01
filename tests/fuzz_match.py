#!/usr/bin/env python3
"""Damaged 'match' statements. A match with many cases is read ahead and becomes a tree of tests; one with few cases is
compiled case by case. This compares the compiler with one that never makes the tree: the same programs must be refused,
with the same message, and the others must do the same.
Usage: tests/fuzz_match.py [count] [seed]"""
import collections, concurrent.futures as cf, glob, os, random, re, subprocess, sys, tempfile
from targets import RUN
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = next(t for t, how in RUN.items() if not how and "avx512" not in t)
WORDS = ["Op", ".", "Op.", "Wrong.", "A", "B", "G", "(", ")", "x", "y", ",", "{", "}", "0", "1", "5", "+", "-", "if", "else", "return", "_", "match", ";"]
def heads(toks):
    """the places of all tokens between the bodies of the cases"""
    out = []; stack = []; depth = 0
    for i, x in enumerate(toks):
        if x.isspace(): continue
        if x == "match": stack.append(None)
        elif x == "{":
            depth += 1
            if stack and stack[-1] is None: stack[-1] = depth
            elif stack and stack[-1] == depth - 1: out.append(i)
        elif x == "}":
            if stack and stack[-1] == depth: stack.pop()
            depth -= 1
        elif stack and stack[-1] == depth: out.append(i)
    return out
def damaged(toks, places, r):
    t = list(toks)
    for _ in range(r.choice([0, 1, 1, 1, 1, 1, 1, 2])):
        i = r.choice(places); k = r.random(); new = " ".join(r.choices(WORDS, k=r.choice([1, 1, 2, 3]))) + " "
        t[i] = new + t[i] if k < .4 else t[i] + " " + new if k < .5 else " " if k < .7 else new
    return "".join(t)
def linear(tmp):
    """a compiler that never makes the tree"""
    text = "target x86_avx2 linux;\nconst HEAP_BYTES: i64 = 65536;\n" + "".join(open(f).read() for f in [root + "/lib/rt.ore", root + "/lib/bare.ore", root + "/lib/wasi.ore", root + "/lib/windows.ore", root + "/lib/darwin.ore", *sorted(glob.glob(root + "/compiler/*.ore"))])
    text = text.replace("target x86_avx2 linux;", f"target {TARGET};", 1); assert text.count("(MP_N >= 4)") == 1; text = text.replace("(MP_N >= 4)", "(MP_N < 0)")
    with open(tmp + "/linear", "wb") as f: subprocess.run([root + "/build/orec"], input=text.encode(), stdout=f, check=True)
    os.chmod(tmp + "/linear", 0o755)
def job(a):
    seed, tmp, toks, places = a; src = f"{tmp}/{seed}.ore"; out = src[:-4]; open(src, "w").write(damaged(toks, places, random.Random(seed))); res = []
    for orec in (tmp + "/linear", root + "/build/orec"):
        b = subprocess.run([root + "/tools/ore", "build", "-t", TARGET, "-H", "1048576", "-o", out, src], capture_output=True, text=True, env=dict(os.environ, OREC=orec))
        if b.returncode: res.append(("refused", b.stderr)); continue
        try: r = subprocess.run([out], capture_output=True, text=True, timeout=5); res.append(("runs", r.returncode, r.stdout, r.stderr))
        except subprocess.TimeoutExpired: res.append(("runs", "without end"))
        os.remove(out)
    if res[0] == res[1]: os.remove(src)
    return src, res
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1; tmp = tempfile.mkdtemp(prefix="match."); linear(tmp)
    text = open(root + "/tests/ok/match.ore").read(); toks = re.findall(r"\s+|//[^\n]*|\w+|.", text[text.index("enum Op"):text.index("\n//= ")]); places = heads(toks); c = collections.Counter(); bad = 0
    with cf.ThreadPoolExecutor(os.cpu_count()) as ex:
        for src, (a, b) in ex.map(job, [(seed + i, tmp, toks, places) for i in range(n)]):
            c[a[0]] += 1
            if a != b: bad += 1; print(f"DIFFERENT {src}\n  case by case: {a}\n  tree:         {b}"[:700])
    if min(c["runs"], c["refused"]) * 20 < n: bad += 1; print("the damage is too large or too small")
    print(f"{n} damaged matches: {bad} mistakes; {c['refused']} refused, {c['runs']} still right"); sys.exit(bad > 0)
