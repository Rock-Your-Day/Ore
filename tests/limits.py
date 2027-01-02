#!/usr/bin/env python3
"""The limits of the compiler. For each row of the tables under "Limits" in docs/SPEC.md, a program within the limit
builds, and one past it stops with error 22 and the words of that row. tests/limits.py [WORDS_OF_A_ROW ...]"""
import concurrent.futures as cf, os, re, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = open(f"{root}/docs/SPEC.md", encoding="utf-8").read().split("\n## Limits\n")[1].split("\n## ")[0]
rows = {what: int(n.replace(",", "")) for n, what in re.findall(r"^\| ([0-9][0-9,]*) \| (.+?) \|$", spec, re.M)}

def each(n, text, sep=""): return sep.join(text.format(i=i) for i in range(n))
def main(body, uses=""): return f"fn main() -> i64 {uses}{{\nvar x: i64 = 0;\n{body}return x;\n}}\n"
EMPTY = "fn main() -> i64 { return 0; }\n"
def statements(n): return main(each(n, "x = x + {i};\n"))
def structs_of(n, k=100, name="S"):                      # n fields in all, k to a struct
    return "".join(f"struct {name}{s} {{ {', '.join(f'a{i}: i64' for i in range(min(k, n - s * k)))} }}\n" for s in range((n + k - 1) // k))
def enums_of(n, k=100, values=""):                       # n cases in all, k to an enum
    return "".join(f"enum E{s} {{ {', '.join(f'C{s}x{i}{values}' for i in range(min(k, n - s * k)))} }}\n" for s in range((n + k - 1) // k))
def case_parts(n):                                       # n parts in all: cases of one enum that share 100 of them
    b = "struct B { " + ", ".join(f"a{i}: i64" for i in range(100)) + " }\n"
    return b + "".join(f"enum E{s} {{ {', '.join(f'C{s}x{i}(B)' for i in range(min(10, n // 100 - s * 10)))} }}\n" for s in range((n // 100 + 9) // 10)) + EMPTY
def nested(n, head, inner="x = x + 1;\n"): return main("".join(head.format(i=i) for i in range(n)) + inner + "}\n" * n)
def generics(n):                                         # n instances of a function with 16 type parameters
    g = "fn g[" + ", ".join(f"T{i}: type" for i in range(16)) + "](" + ", ".join(f"a{i}: T{i}" for i in range(16)) + ") { }\n"
    calls = [f"g({', '.join('0.5' if (k >> i) & 1 else '1' for i in range(16))});\n" for k in range(n)]
    return g + "".join(f"fn h{s}() {{\n{''.join(calls[s:s + 100])}}}\n" for s in range(0, n, 100)) + EMPTY
def parallel_calls(n):                                   # n calls, in a program with a parallel block
    return ("fn g() { }\n" + "".join(f"fn h{s}() {{\n{'g();' * min(500, n - s * 500)}\n}}\n" for s in range((n + 499) // 500))
            + "fn main() -> i64 { parallel i in 0..2 { g(); } return 0; }\n")
def passed(n):                                           # n regions handed over in calls, 16 at a time
    names = ", ".join(f"r{i}" for i in range(16))
    g = f"fn g[{names}]({', '.join(f'a{i}: [i64]@r{i}' for i in range(16))}) {{ }}\n"
    call = f"g({', '.join('a' for i in range(16))});\n"
    return (g + "".join(f"fn h{s}[r](a: [i64]@r) {{\n{call * min(500, (n + 15) // 16 - s * 500)}}}\n" for s in range(((n + 15) // 16 + 499) // 500))
            + "fn main() -> i64 { parallel i in 0..2 { } return 0; }\n")
def pending(n):                                          # n arguments of calls inside one another, 15 before each inner call
    d = n // 15 + 1
    return ("fn g(" + ", ".join(f"a{i}: i64" for i in range(16)) + ") -> i64 { return a0 + a15; }\n"
            + main("x = " + ("g(" + "x, " * 15) * d + "x" + ")" * d + ";\n"))
def captures(n):                                         # n outside variables used by blocks, 300 to a block
    return "".join(f"fn q{s}() {{\n{each(k, 'let a{i}: i64 = {i};' + chr(10))}parallel i in 0..2 {{ var t: i64 = 0;\n{each(k, 't = t + a{i};' + chr(10))}}}\n}}\n"
                   for s in range((n + 299) // 300) for k in [min(300, n - s * 300)]) + EMPTY
def copies(n):                                           # n bytes of outside values in one block, 8 each
    k = (n + 7) // 8                                     # the values must not be known while compiling
    return main("for k in 0..9 { x = x + k; }\n" + each(k, "let a{i}: i64 = x + {i};\n")
                + "parallel i in 0..2 { var t: i64 = 0;\n" + each(k, "t = t + a{i};\n") + "}\n")
def open_blocks(n):                                      # n variables kept track of: 1,000 in scope times the blocks around
    return main(each(1000, "let a{i}: i64 = {i};\n") + "if x == 0 {\n" * (n // 1000) + "x = 1;\n" + "}\n" * (n // 1000))
def values_at_once(n):                                   # n values that are all needed after the last call
    k = n // 8
    return ("struct W { " + ", ".join(f"a{j}: i64" for j in range(8)) + " }\nfn mk(i: i64) -> W {\nvar x: i64 = i;\n"
            + "x = (x * 3) + 1;\n" * 100 + "return W(" + "x, " * 7 + "x); }\n"
            + main(each(k, "let w{i}: W = mk({i});\n") + "".join("x = x + " + " + ".join(f"w{i}.a{j}" for j in range(8)) + ";\n" for i in range(k))))
def wide(n): return "struct W { " + ", ".join(f"a{i}: i64" for i in range(n)) + " }\n"
def wasm_args(n):
    return (wide(n) + "fn g(w: W) -> i64 {\nvar x: i64 = w.a0;\n" + "x = (x * 3) + w.a1;\n" * 300 + "return x;\n}\n"
            + main(f"let w: W = W({', '.join('1' for i in range(n))});\nx = g(w) + g(w);\n"))
def results(n): return wide(n) + f"fn g(v: i64) -> W {{ return W({', '.join('v' for i in range(n))}); }}\n"
def kernel(body): return "kernel fn k[a](i: i64, out: [i64]@a) {\n" + body + "}\n" + EMPTY
def gpu_args(n):
    return (wide(n) + "fn g(w: W) -> i64 {\nvar x: i64 = w.a0;\n" + "x = (x * 3) + w.a1;\n" * 300 + "return x; }\n"
            + kernel(f"let w: W = W({', '.join('i' for j in range(n))}); out[i] = g(w) + g(w);\n"))
def generic_regions(n):                                  # a generic function whose arguments hold n different regions
    k = (n + 1) // 2                                     # a view of views has two regions, and the last one may have one
    g = "fn g[" + ", ".join(f"T{i}: type" for i in range(k)) + "](" + ", ".join(f"a{i}: T{i}" for i in range(k)) + ") { }\n"
    body = "".join(f"region r{i} {{\n" for i in range(n))
    body += "".join(f"let v{i}: [[u8]@r{2 * i}]@r{2 * i + 1} = new(r{2 * i + 1}, [[u8]@r{2 * i}], 1);\n" for i in range(n // 2))
    if n % 2: body += f"let v{k - 1}: [u8]@r{n - 1} = new(r{n - 1}, [u8], 1);\n"
    return g + main(body + "g(" + ", ".join(f"v{i}" for i in range(k)) + ");\n" + "}\n" * n)
def far_code(n):                                         # about n bytes of code after a function with a parallel block
    big = "".join(f"fn h{s}(v: i64) -> i64 {{\nvar y: i64 = v;\n" + "y = y % (v / y);\n" * 600 + "return y;\n}\n" for s in range(n // 22000 + 3))
    return "fn first() { parallel i in 0..2 { } }\n" + big + main("first();\n" + each(n // 22000 + 3, "x = h{i}(x);\n"))
def many_types(n):                                       # 56 to a function: views of views, each of its own region
    params = ", ".join(f"a{i}: " + "[" * 8 + e + "]@r" * 8 for i, e in enumerate(["u8", "i8", "i32", "u32", "i64", "f32", "f64"]))
    return "".join(f"fn q{s}[r]({params}) {{ }}\n" for s in range(n // 56 + 1)) + EMPTY
def global_bytes(n): return f"global B: [u8: {n}];\n" + main("x = B[0];\n")

# what a row says: the largest size that is tried within the limit (None: the limit itself), the program, target, driver options
X, A, W, S = "x86_avx2 linux", "arm64 linux", "wasm wasi", "spirv"
CASES = {
    "parameters": (None, lambda n: "fn g(" + each(n, "a{i}: i64", ", ") + ") { }\n" + EMPTY),
    "regions of one function": (None, lambda n: "fn g[" + each(n, "r{i}", ", ") + "](" + each(min(n, 16), "a{i}: [i64]@r{i}", ", ") + ") { }\n" + EMPTY),
    "type parameters of a struct or enum": (None, lambda n: "struct S[" + each(n, "T{i}: type", ", ") + "] { a: T0 }\n" + EMPTY),
    "cases in one enum": (None, lambda n: enums_of(n, n) + EMPTY),
    "different values in one enum": (None, lambda n: "enum E { A(" + each(n, "i64", ", ") + ") }\n" + EMPTY),
    "dimensions": (None, lambda n: "global T: [u8: " + ", ".join("1" * n) + "];\n" + EMPTY),
    "elements in one array": (None, lambda n: f"global T: [u8: {n}];\n" + EMPTY),
    "split clauses on one parallel block": (None, lambda n: "fn g[r](a: [i64]@r) { parallel i in 0..2 " + each(n, "split s{i}: [i64]@p{i} = a step 1", " ") + " { } }\n" + EMPTY),
    "bytes of outside values in one parallel block": (3800, copies),

    "values in one function": (38000, lambda n: statements(n // 2 + 100)),
    "regions in the parameters of one function": (None, generic_regions),
    "values in one table": (None, lambda n: f"global T: [i64: {n}] = [" + ", ".join("7" * n) + "];\n" + EMPTY),
    "instructions in one function": (45000, lambda n: main("if x == 1 { x = 2; }\n" + each(n // 5, "else if x == {i} {{ x = 2; }}\n"))),
    "names in scope at once": (2000, lambda n: main(each(n, "let a{i}: i64 = x + {i};\n"))),
    "loops in one function": (4000, lambda n: main(each(n, "for i in 0..1 {{ x = x + i; }}\n"))),
    "loops inside one another": (None, lambda n: nested(n, "for a{i} in 0..1 {{\n")),
    "regions inside one another": (None, lambda n: nested(n, "region r{i} {{\n")),
    "values in one match and the matches around it": (None, lambda n: main("match x {\n" + each(n, "{i} {{ x = 1; }}\n") + "else { }\n}\n")),
    "variables to keep track of in open blocks": (50000, lambda n: open_blocks(n + 1000)),
    "arguments of calls inside one another": (3700, pending),
    "bytes for the values of one function": (50000, lambda n: values_at_once(n // 8 + 24), X),
    "bytes for the values of one function on ARM64 and RISC-V": (24000, lambda n: values_at_once(n // 8 + 200), A),
    "values kept in memory at once in one function": (7000, lambda n: values_at_once(n + 600), W),
    "places to jump to in one function": (40000, lambda n: main("let b: bool = x == 1;\nif 1 == 2 {\n" + "if b { }\n" * (n // 2 + 50) + "}\n")),
    "parts of struct values in one function": (150000, lambda n: wide(200) + "fn g(w: W) { }\n" + main(f"g(W({', '.join('x' for i in range(200))}));\n" * (n // 200 + 1))),

    "different names": (15000, lambda n: each(n, "const c{i}: i64 = 1;\n") + EMPTY),
    "words and signs in the source": (450000, lambda n: "".join(f"fn q{s}() {{ var x: i64 = 0;\n" + "x = ((((x))));\n" * 500 + "}\n" for s in range(n // 6000 + 1)) + EMPTY),
    "bytes of source": (3600000, lambda n: "// " + "x" * n + "\n" + EMPTY),
    "bytes of globals with a value at the start": (7800000, lambda n: f'global B: [u8: {n}] = "x";\n' + EMPTY),
    "functions, with those of the libraries": (3500, lambda n: each(n, "fn q{i}() {{ }}\n") + EMPTY),
    "functions, with the libraries, parallel blocks": (3500, lambda n: each(n // 2 + 1, "fn q{i}() {{ parallel i in 0..2 {{ }} }}\n") + EMPTY),
    "globals": (3800, lambda n: each(n, "global g{i}: i64;\n") + EMPTY),
    "structs and enums": (900, lambda n: each(n, "struct S{i} {{ a: i64 }}\n") + EMPTY),
    "fields in all structs": (8000, lambda n: structs_of(n) + EMPTY),
    "values in all structs and enums": (15000, lambda n: wide(100) + each(n // 100 + 1, "struct T{i} {{ a: W }}\n") + EMPTY),
    "cases in all enums": (4000, lambda n: enums_of(n) + EMPTY),
    "values in all enum cases": (8000, lambda n: enums_of(n // 4 + 1, 60, "(i64, i64, i64, i64)") + EMPTY),
    "parts of values in all enum cases": (16000, lambda n: case_parts(n + 99)),
    "different types": (45000, many_types),
    "type arguments of generic types and functions": (12000, lambda n: generics(n // 48 + 2)),
    "declarations in packages": (8000, "package"),
    "packages": (None, "packages"),
    "outside names and parts of their values used by parallel blocks": (30000, lambda n: captures(n // 2 + 10)),   # two each
    "calls in a program with parallel blocks": (55000, parallel_calls),
    "regions handed over in calls": (180000, passed),
    "calls in the program": (55000, lambda n: "fn g(a: i64) -> i64 {\nvar x: i64 = a;\n" + "x = (x * 3) + 1;\n" * 200 + "return x;\n}\n" + "".join(f"fn h{s}() {{\nvar y: i64 = 1;\n" + "y = g(y);\n" * 500 + "}\n" for s in range(n // 500 + 1)) + main(each(n // 500 + 1, "h{i}();\n"))),

    "values in the parameters of one function on WebAssembly": (None, wasm_args, W),
    "values in one result on WebAssembly": (None, lambda n: results(n) + main("let w: W = g(x);\nx = w.a0;\n"), W),
    "bytes of globals and payload on WebAssembly": (3000000000, global_bytes, W),
    "constants in a GPU program": (8000, lambda n: kernel("var x: i64 = i;\n" + each(n, "x = x ^ {i}000;\n") + "out[i] = x;\n"), S),
    "values in one result in a GPU program": (None, lambda n: results(n) + kernel("let w: W = g(i); out[i] = w.a0;\n"), S),
    "values in the parameters of one function in a GPU program": (None, gpu_args, S),
    "bytes of code and globals on bare x86-64": (1900000000, global_bytes, "x86_avx2 bare"),
    "bytes of code, globals and payload on Windows": (2000000000, global_bytes, "x86_avx2 windows"),
    "bytes of payload on macOS": (7900000, "payload", "arm64 macos"),
    "bytes of code between a parallel block and the code that starts it, on ARM64": (700000, far_code, A),
    "addresses in global values on macOS": (60000, lambda n: "".join(f"global T{s}: [[u8]@static: 1000] = [" + ", ".join(['"a"'] * 1000) + "];\n" for s in range((n + 999) // 1000)) + EMPTY, "arm64 macos"),
}

def build(src, target, cwd, *options):
    open(f"{cwd}/p.ore", "w").write(src)
    r = subprocess.run([f"{root}/tools/ore", "build", "-t", target, *options, "-o", "out", "p.ore"], cwd=cwd, capture_output=True, text=True, errors="replace", timeout=900)
    return r.returncode, r.stderr.strip()[:300]

def program(how, n, cwd):
    """the source and driver options of a program of size n"""
    if how == "payload":
        open(f"{cwd}/pay", "wb").write(bytes(n))
        return f"global B: [u8: {n}] = payload;\n" + EMPTY, ["-p", "pay"]
    if how in ("package", "packages"):              # n packages, or n declarations, 1,000 to a package with the same names
        sizes = [1] * n if how == "packages" else [min(1000, n - k) for k in range(0, n, 1000)]
        for k, size in enumerate(sizes):
            os.makedirs(f"{cwd}/{how}{k}_{n}")
            open(f"{cwd}/{how}{k}_{n}/a.ore", "w").write("".join(f"const c{i}: i64 = 1;\n" for i in range(size)))
            subprocess.run([f"{root}/tools/ore", "add", f"{how}{k}", f"{how}{k}_{n}"], cwd=cwd, check=True, capture_output=True)
        return f"use {', '.join(f'{how}{k}' for k in range(len(sizes)))};\n" + EMPTY, []
    return how(n), []

def check(what):
    limit = rows[what]; under, how, *target = CASES[what]; target = target[0] if target else X
    under = limit if under is None else under
    with tempfile.TemporaryDirectory() as d:
        src, options = program(how, under, d); code, said = build(src, target, d, *options)
        if code: return f"{what}: {under:,} should build, but: {said}"
    with tempfile.TemporaryDirectory() as d:
        src, options = program(how, limit + 1, d); code, said = build(src, target, d, *options)
        if not code: return f"{what}: {limit + 1:,} built, so the limit in docs/SPEC.md is too low"
        words = f"more than {limit:,} {what.removesuffix(' on ARM64 and RISC-V')}"
        if "E22 compiler limit exceeded" not in said or words not in said: return f"{what}: {limit + 1:,} should say '{words}', but: {said}"

only = sys.argv[1:]
bad = [f"docs/SPEC.md has a limit that tests/limits.py does not try: {w}" for w in rows if w not in CASES]
bad += [f"docs/SPEC.md does not list a limit that tests/limits.py tries: {w}" for w in CASES if w not in rows]
todo = [w for w in rows if w in CASES and (not only or any(o in w for o in only))]
with cf.ThreadPoolExecutor(4) as ex:
    for what, said in zip(todo, ex.map(check, todo)):
        if said: bad.append(said); print("FAIL " + said, flush=True)
        elif only: print("ok   " + what, flush=True)
for b in bad:
    if b.startswith("docs/"): print("FAIL " + b)
print(f"{len(todo)} limits, {len(bad)} wrong"); sys.exit(bool(bad) or not todo)
