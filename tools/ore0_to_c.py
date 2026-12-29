#!/usr/bin/env python3
"""Independent second implementation of Ore0 (the bootstrap subset), by translation to C.

Used only to cross-check the bootstrap: a compiler built through this path and the C compiler
must produce the same bytes as the one grown from the hex seed. Nothing we ship depends on it."""
import re, sys
src = sys.stdin.read()
tok = re.compile(r"""\s+|//[^\n]*|(?P<n>[A-Za-z_]\w*)|(?P<i>0x[0-9a-f]+|\d+)|(?P<c>'(?:\\.|[^\\])')|(?P<s>"(?:\\.|[^"\\])*")|(?P<p>->|==|!=|<=|>=|&&|\|\||<<|>>|[-+*/%&|^<>=(){}\[\];:,])""")
T, pos = [], 0
while pos < len(src):
    m = tok.match(src, pos)
    if not m: sys.exit(f"ore0_to_c: bad character at {pos}: {src[pos:pos+20]!r}")
    pos = m.end()
    if m.lastgroup: T.append((m.lastgroup, m.group(m.lastgroup)))
T.append(("e", ""))
p = 0; arrays = {}; out = []; protos = []
def nx():
    global p; p += 1; return T[p-1][1]
def eat(x):
    if T[p][1] != x: sys.exit(f"ore0_to_c: expected {x!r} got {' '.join(t[1] for t in T[p-8:p+4])}")
    return nx()
def ty():
    if T[p][1] == "[":
        eat("["); e = nx(); eat(":"); n = nx(); eat("]"); return e, n
    return nx(), None
def prim():
    k, v = T[p]
    if v == "(": eat("("); e = expr(); eat(")"); return f"({e})"
    if k == "i": nx(); return v + "LL"
    if k == "c":
        nx(); b = v[1:-1]; b = {"\\n":10,"\\t":9,"\\r":13,"\\0":0,"\\\\":92,"\\'":39}.get(b) if b[0]=="\\" else ord(b)
        return f"{b}LL"
    nx()
    if T[p][1] == "(":
        eat("("); a = []
        while T[p][1] != ")":
            a.append(expr())
            if T[p][1] == ",": nx()
        eat(")")
        return f"o_{v}({', '.join(a)})"
    if T[p][1] == "[": eat("["); e = expr(); eat("]"); return f"o_{v}[{e}]"
    return f"(i64)o_{v}" if v in arrays else f"o_{v}"
def expr():
    e = prim()
    while T[p][1] in "+ - * / % & | ^ << >> == != < <= > >= && ||".split():
        op = nx(); r = prim()
        if op in ("+", "-", "*", "<<"): e = f"((i64)((u64)({e}) {op} (u64)({r})))"
        else: e = f"(({e}) {op} ({r}))"
    return e
def block():
    eat("{"); s = []
    while T[p][1] != "}": s.append(stmt())
    eat("}"); return "{ " + "\n".join(s) + " }"
cnt = 0
def stmt():
    global cnt
    v = T[p][1]
    if v in ("let", "var"):
        nx(); n = nx(); eat(":"); ty(); eat("="); e = expr(); eat(";")
        if n == "_": cnt += 1; n = f"_{cnt}"
        return f"i64 o_{n} = {e};"
    if v == "if":
        nx(); c = expr(); s = f"if ({c}) {block()}"
        if T[p][1] == "else": nx(); s += " else " + (stmt() if T[p][1] == "if" else block())
        return s
    if v == "while": nx(); c = expr(); return f"while ({c}) {block()}"
    if v == "return":
        nx()
        if T[p][1] == ";": nx(); return "return 0;"
        e = expr(); eat(";"); return f"return {e};"
    e = prim()
    if T[p][1] == "=": nx(); r = expr(); eat(";"); return f"{e} = {r};"
    eat(";"); return e + ";"
while T[p][0] != "e":
    k = nx()
    if k == "target":
        while nx() != ";": pass
    elif k == "const": n = nx(); eat(":"); ty(); eat("="); e = nx(); eat(";"); out.append(f"#define o_{n} {e}LL")
    elif k == "global":
        n = nx(); eat(":"); t, c = ty(); ct = {"u8": "unsigned char"}.get(t, "i64")
        if c: arrays[n] = 1
        d = f"static {ct} o_{n}" + (f"[{c if c.isdigit() else 'o_'+c}]" if c else "")
        if T[p][1] == "=": nx(); d += " = " + nx()
        eat(";"); out.append(d + ";")
    elif k == "fn":
        n = nx(); eat("("); a = []
        while T[p][1] != ")":
            a.append("i64 o_" + nx()); eat(":"); ty()
            if T[p][1] == ",": nx()
        eat(")")
        while T[p][1] != "{": nx()
        h = f"static i64 o_{n}({', '.join(a) or 'void'})"
        protos.append(h + ";"); out.append(h + " " + block()[:-1] + " return 0; }")
    else: sys.exit("ore0_to_c: unexpected " + k)
defs = [o for o in out if not o.startswith("static i64 o_") or "(" not in o.split("{")[0].split("=")[0]]
fns = [o for o in out if o not in defs]
print("#include <unistd.h>\n#include <stdlib.h>\ntypedef long long i64; typedef unsigned long long u64; static i64 slen;")
print("static i64 o_sub(i64 a, i64 o, i64 n) { slen = n; return a + o; }")
print("static i64 o_read(i64 f, i64 a) { return read(f, (void*)a, slen); }\nstatic i64 o_write(i64 f, i64 a) { return write(f, (void*)a, slen); }")
print("static i64 o_log(i64 a) { return write(2, (void*)a, slen); }\nstatic i64 o_exit(i64 c) { _exit(c); }")
print("\n".join(defs + protos + fns)); print("int main(void) { return o_main(); }")
