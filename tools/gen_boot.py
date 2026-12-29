#!/usr/bin/env python3
"""Turns boot/bare_x86.s and boot/bare_arm.s into compiler/08_bare.ore: the bytes of each line next to its text.
Needs llvm-mc. The generated file is committed; building the compiler does not need this script."""
import re, struct, subprocess, sys, tempfile
out = ["//@compiler/08_bare.ore", "// Made from boot/bare_x86.s and boot/bare_arm.s by tools/gen_boot.py.",
       "// Labels are offsets from the start of the code below; the table at 'info' follows it (see 08_entry)."]
def section(elf, want):
    shoff, = struct.unpack_from("<Q", elf, 40); n, names = struct.unpack_from("<HH", elf, 60)
    sh = [struct.unpack_from("<IIQQQQIIQQ", elf, shoff + 64 * i) for i in range(n)]
    s = sh[names][4]
    return [h for h in sh if elf[s + h[0]:elf.index(b"\0", s + h[0])].decode() in want], sh
def one(path, triple, fn, prefix, keep, mark):
    lines = open(path).read().split("\n"); src = []; n = 0
    for l in lines:
        m = re.match(r"((?:\w+:)?)\s*(.*)$", l)
        if m[1]: src.append(m[1])
        src.append(f".Lq{n} = ."); src.append(f".globl line{n}\nline{n} = .Lq{n}"); n += 1; src.append(m[2])
    src.append(f".globl line{n}\nline{n} = .")
    with tempfile.NamedTemporaryFile(suffix=".o") as o:
        subprocess.run(["llvm-mc", "-triple", triple, "-filetype=obj", "-o", o.name], input="\n".join(src), text=True, check=True); elf = open(o.name, "rb").read()
    (text,), sh = section(elf, [".text"]); code = bytearray(elf[text[4]:text[4] + text[5]])
    (sym,), _ = section(elf, [".symtab"]); st = sh[sym[6]][4]; at = {}; syms = []
    for i in range(sym[5] // 24):
        nm, info, oth, shn, v, size = struct.unpack_from("<IBBHQQ", elf, sym[4] + 24 * i); name = elf[st + nm:elf.index(b"\0", st + nm)].decode(); at[name] = v; syms.append((shn == 0xfff1, v))
    rel = {}
    for r in section(elf, [".rela.text"])[0]:
        for i in range(r[5] // 24):
            off, info, add = struct.unpack_from("<QQq", elf, r[4] + 24 * i); kind = info & 0xffffffff; fixed, v = syms[info >> 32]
            assert kind in (10, 11) or (kind == 12 and fixed), (hex(off), kind, fixed, v, add, r)
            if fixed: struct.pack_into("<H" if kind == 12 else "<I", code, off, v + add)
            else: rel[off] = v + add
    for k in keep: out.append(f"const {prefix}_{k.upper()}: i64 = {at[k]};")
    out.append(f"const {prefix}_END: i64 = {len(code)};"); out.append(f"fn {fn}() {{"); out.append("  let base: i64 = CBASE + CN0;")
    for i, l in enumerate(lines):
        a, b = at[f"line{i}"], at[f"line{i + 1}"]; t = re.sub(r"\s+", " ", l).strip(); e = []
        while a < b:
            if a in rel: e.append(f"e4(base + {rel[a]});" if rel[a] >= 0 else f"e4(base - {-rel[a]});"); a += 4; continue
            k = min([b - a, 4] + [r - a for r in rel if r > a]); c = code[a:a + k]
            e.append(f"e4({struct.unpack('<I', c)[0]});" if k == 4 else f"e{k}({', '.join(map(str, c))});"); a += k
        if e or t.startswith(mark + " ----"): out.append(("  " + " ".join(e)).ljust(46) + " // " + t.lstrip("#/ ") if e else "  // " + t.lstrip("#/ "))
    out.append("}")
one("boot/bare_x86.s", "x86_64", "x_bare", "XB", ["start64", "second", "machine", "fault", "wake", "low", "low_end"], "#")
one("boot/bare_arm.s", "aarch64", "a_bare", "AB", ["second", "machine", "fault"], "//")
open("compiler/08_bare.ore", "w").write("\n".join(out) + "\n")
