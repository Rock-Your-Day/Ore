#!/usr/bin/env python3
"""Puts the measured numbers into bench/README.md (between the marks) and draws bench/charts/*.svg.
Reads lang/results.json, bugs/results.json, http/results.json, unseen/results.json, port/results.json and port/speed.json, which the
run.py and wasm.py beside them write."""
import json, math, os, re, statistics as st
here = os.path.dirname(os.path.abspath(__file__)) + "/"; load = lambda p: json.load(open(here + p + "/results.json"))
R, BUGS, WEB, PORT = load("lang"), load("bugs"), load("http"), load("port"); T = R["tasks"]
LANGS = ["ore", "rust", "gcc", "clang", "go", "java", "node", "python"]
NAME = {"ore": "Ore", "rust": "Rust", "gcc": "C (gcc)", "clang": "C (clang)", "go": "Go", "java": "Java", "node": "JavaScript", "python": "Python", "c": "C", "checked": "C, checked build", "nginx": "nginx (C)"}
TASK = {"nbody": "`nbody` planets, 64-bit floats", "spectral": "`spectral` floats and whole-number division", "fannkuch": "`fannkuch` small arrays, many branches", "mandel": "`mandel` floats in registers", "trees": "`trees` making and freeing small objects", "words": "`words` text, hash map, sorting", "sort": "`sort` 5 million numbers, library", "sha": "`sha` SHA-256 written out", "matmul": "`matmul` matrix product, plain loops", "mandel_par": "`mandel_par` as `mandel`, four cores"}
med = lambda t, l, k="seconds": st.median(T[t]["langs"][l][k])
ratio = lambda t, l: med(t, l) / med(t, "gcc")
overall = {l: math.exp(sum(math.log(ratio(t, l)) for t in T) / len(T)) for l in LANGS}
def table(head, rows, left=1): return "\n".join(["| " + " | ".join(head) + " |", "|" + "|".join(["---"] * left + ["---:"] * (len(head) - left)) + "|"] + ["| " + " | ".join(r) + " |" for r in rows])
def best(cells, values, low=True):
    b = (min if low else max)(values); return [f"**{c}**" if v <= b * 1.03 and low or not low and v >= b * 0.97 else c for c, v in zip(cells, values)]
num = lambda x: f"{x:.2f}" if x < 10 else f"{x:.0f}"
B = {}
B["time"] = table(["Seconds, less is better"] + [NAME[l] for l in LANGS], [[TASK[t]] + best([num(med(t, l)) for l in LANGS], [med(t, l) for l in LANGS]) for t in T] + [["**Overall, C (gcc) = 1**"] + [f"**{num(overall[l])}**" for l in LANGS]])
B["memory"] = table(["Most memory held, MB"] + [NAME[l] for l in LANGS if l != "clang"], [[f"`{t}`"] + best([f"{med(t, l, 'kb') / 1024:.1f}" if med(t, l, 'kb') < 10240 else f"{med(t, l, 'kb') / 1024:.0f}" for l in LANGS if l != "clang"], [med(t, l, "kb") for l in LANGS if l != "clang"]) for t in T])
def size(l, n): b = R["hello"][l]["bytes"]; return f"{b[n] / 1024:,.0f} KB" if b else "-"
NEEDS = {"ore": "nothing", "rust": "C library, 2 MB", "gcc": "C library, 2 MB", "clang": "C library, 2 MB", "go": "nothing", "java": "Java, 287 MB here", "node": "Node, 124 MB", "python": "Python, over 100 MB"}
B["small"] = table([""] + [NAME[l] for l in LANGS], [
    ["Smallest program starts and ends in"] + [f"{R['hello'][l]['seconds'] * 1000:.1f} ms" for l in LANGS],
    ["... holding"] + [f"{R['hello'][l]['kb'] / 1024:.1f} MB" for l in LANGS],
    ["... program file"] + [size(l, "hello") for l in LANGS],
    ["`words`, program file"] + [size(l, "words") for l in LANGS],
    ["`words`, time to compile"] + [f"{T['words']['langs'][l]['compile'] * 1000:.0f} ms" if T["words"]["langs"][l]["compile"] else "-" for l in LANGS],
    ["The machine also needs"] + [NEEDS[l] for l in LANGS],
    ["Length of the ten programs, characters"] + [f"{sum(R['source']['gcc' if l == 'clang' else l].values()):,}" for l in LANGS]])
SIGN = {"refused": "🟢 refused", "warned": "🟡 warned", "stopped": "🔵 stopped", "silent": "🔴 **silent**", "harmless": "⚪ harmless", "impossible": "⚪ cannot happen"}
BL = ["ore", "rust", "c", "checked", "go", "java", "node", "python"]
count = lambda l, *k: sum(v[l][0] in k for v in BUGS.values())
B["bugs"] = table(["The mistake"] + [NAME[l] for l in BL], [[v["title"]] + [SIGN[v[l][0]] for l in BL] for v in BUGS.values()] + [["**Refused before the program runs**"] + [f"**{count(l, 'refused')}**" for l in BL], ["**Gone unnoticed**, of " + str(len(BUGS))] + [f"**{count(l, 'silent')}**" for l in BL]], left=9)
B["web"] = table(["Small file, 64 clients", "new connection each", "open connections", "memory"], [[NAME[n]] + [f"{st.median(r['close']):,.0f}/s", f"{st.median(r['keep']):,.0f}/s", f"{st.median(r['kb']) / 1024:.1f} MB"] for n, r in WEB.items()])
def travels(cell): n = sum(v == "same" for v in cell.values()); return "-" if all("no such target" in v for v in cell.values()) else f"**{n}**" if n == len(cell) else str(n)
B["port"] = table([f"Programs with the right answer, of {len(PORT['tasks'])}", "Ore", "Rust", "C", "Go"], [[m[0].upper() + m[1:]] + [travels(c[l]) for l in ("Ore", "Rust", "C", "Go")] for m, c in PORT["machines"].items()])
W = json.load(open(here + "port/speed.json"))["seconds"]
U = load("unseen")["tasks"]; UL = ["ore", "rust", "gcc", "clang"]; um = lambda t, l: st.median(U[t]["seconds"][l])
UNSEEN = {"sieve": "`sieve` crossing out in a large array", "queens": "`queens` recursion and bits", "life": "`life` arithmetic with bytes", "edit": "`edit` distance of two texts", "machine": "`machine` an interpreter, one `match` over an `enum`", "equations": "`equations` elimination, 64-bit floats", "graph": "`graph` jumping around in memory", "digits": "`digits` numbers to text and back"}
B["unseen"] = table(["Seconds, less is better"] + [NAME[l] for l in UL], [[UNSEEN[t]] + best([num(um(t, l)) for l in UL], [um(t, l) for l in UL]) for t in U] + [["**Overall, C (gcc) = 1**"] + [f"**{num(math.exp(st.mean(math.log(um(t, l) / um(t, 'gcc')) for t in U)))}**" for l in UL]])
B["wasm"] = table(["Seconds in Node, less is better", "Ore", "Rust"], [[f"`{t}`"] + (best([num(st.median(c[l])) for l in ("ore", "rust")], [st.median(c[l]) for l in ("ore", "rust")]) if c["rust"] else [num(st.median(c["ore"])), "does not run: no threads"]) for t, c in W.items()])
V = R["versions"]; short = {"gcc": re.search(r"\d+\.\d+\.\d+$", V["gcc"])[0], "clang": re.search(r"version ([\d.]+)", V["clang"])[1], "rust": V["rust"].split()[1], "go": V["go"].split()[2][2:], "java": V["java"].split()[1], "node": V["node"][1:], "python": V["python"].split()[1]}
B["versions"] = f"Measured {R['date']} on 4 cores of a shared {R['cpu']}. gcc {short['gcc']}, clang {short['clang']}, Rust {short['rust']}, Go {short['go']}, OpenJDK {short['java']}, Node {short['node']}, CPython {short['python']}."
p = here + "README.md"; s = open(p).read()
for k, v in B.items():
    s, n = re.subn(rf"(<!-- {k} -->\n).*?(<!-- end -->)", lambda m: m[1] + v + "\n" + m[2], s, flags=re.S)
    if n != 1: raise SystemExit(f"bench/README.md has {n} places for '{k}'")
open(p, "w").write(s)

# ---- charts: one file for light pages, one for dark ones ----
MODES = {"light": dict(bg="#ffffff", ink="#191919", soft="#666666", grid="#e4e4e4", other="#b4b4b4", ore="#257de0"), "dark": dict(bg="#191919", ink="#efefef", soft="#9c9c9c", grid="#333333", other="#6c6c6c", ore="#338ced")}
os.makedirs(here + "charts", exist_ok=True)
def svg(name, w, h, alt, draw):
    for mode, c in MODES.items():
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{alt}" font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif" font-size="13">', f'<rect width="{w}" height="{h}" rx="6" fill="{c["bg"]}"/>']
        draw(c, out.append); open(f"{here}charts/{name}-{mode}.svg", "w").write("\n".join(out + ["</svg>"]) + "\n")
def words(x, y, s, fill, anchor="start", size=13, bold=False): return f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" text-anchor="{anchor}" font-size="{size}"{" font-weight=" + chr(34) + "600" + chr(34) if bold else ""}>{s}</text>'
def speed(c, o):
    X0, X1 = 130, 700; lo, hi = math.log(0.12), math.log(500); x = lambda v: X0 + (math.log(v) - lo) / (hi - lo) * (X1 - X0); top, step = 92, 34
    o(words(20, 30, "Running time next to C, ten programs", c["ink"], size=16, bold=True)); o(words(20, 50, "Small dots: one program each. Large dot: all ten together (geometric mean). Further left is faster.", c["soft"]))
    order = sorted(LANGS, key=lambda l: overall[l]); bottom = top + step * len(order) - 14
    for v in (0.2, 0.5, 1, 2, 5, 10, 50, 100, 400):
        o(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{top - 18}" y2="{bottom}" stroke="{c["soft"] if v == 1 else c["grid"]}" stroke-width="1"/>'); o(words(x(v), bottom + 18, f"{v:g}x", c["soft"], "middle", 12))
    for i, l in enumerate(order):
        y = top + i * step; f = c["ore"] if l == "ore" else c["other"]
        o(words(X0 - 12, y + 4, NAME[l], c["ink"], "end", bold=l == "ore"))
        for t in T: o(f'<circle cx="{x(ratio(t, l)):.1f}" cy="{y}" r="4" fill="{f}" fill-opacity="0.55" stroke="{c["bg"]}" stroke-width="1"/>')
        o(f'<circle cx="{x(overall[l]):.1f}" cy="{y}" r="8" fill="{f}" stroke="{c["bg"]}" stroke-width="2"/>'); o(words(725, y + 4, num(overall[l]) + "x", c["ink"], bold=l == "ore"))
def safety(c, o):
    top, step, n = 100, 30, len(BUGS); panels = [(150, "Refused before the program runs", "refused"), (470, "Gone unnoticed: a wrong result, no message", "silent")]; unit = 15
    o(words(20, 30, f"{n} classic mistakes, written in every language", c["ink"], size=16, bold=True))
    order = sorted(BL, key=lambda l: (count(l, "silent"), -count(l, "refused")))
    for X, title, k in panels:
        o(words(X, 66, title, c["ink"], bold=True)); o(words(X, 83, "more is better" if k == "refused" else "less is better", c["soft"], size=12))
        o(f'<line x1="{X}" x2="{X}" y1="{top - 8}" y2="{top + step * len(order) - 8}" stroke="{c["soft"]}" stroke-width="1"/>')
        for i, l in enumerate(order):
            y = top + i * step; v = count(l, k); w = v * unit; f = c["ore"] if l == "ore" else c["other"]
            if v: o(f'<path d="M{X} {y}h{w - 4}a4 4 0 0 1 4 4v8a4 4 0 0 1 -4 4h{4 - w}z" fill="{f}"/>')
            o(words(X + w + 8, y + 13, str(v), c["ink"], bold=l == "ore"))
            if k == "refused": o(words(X - 12, y + 13, NAME[l], c["ink"], "end", bold=l == "ore"))
svg("speed", 780, 396, "Running time next to C: " + ", ".join(f"{NAME[l]} {num(overall[l])}" for l in LANGS), speed)
svg("safety", 780, 350, f"Of {len(BUGS)} mistakes refused and unnoticed: " + ", ".join(f"{NAME[l]} {count(l, 'refused')} and {count(l, 'silent')}" for l in BL), safety)
print("overall", {l: round(v, 3) for l, v in overall.items()})
