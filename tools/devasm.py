#!/usr/bin/env python3
"""Development helper for boot/*.s. Not part of the build or the trust chain.

  devasm.py table FILE.s   rewrite the '=mnemonic HEX' table, asking GNU as for missing encodings
  devasm.py asm FILE.s     independent reference assembler (bytes on stdout)
  devasm.py list FILE.s    commented hex listing in hex0 syntax (how boot/stage1.hex was made)"""
import re, subprocess, sys, tempfile
FIX = {"cmp_r8d,": "4181F8", "cmp_r12d,": "4181FC", "mov_ecx,[]": "8B0C25", "mov_[],eax": "890425", "mov_r8d,": "41B8", "mov_r9d,": "41B9", "mov_r13d,": "41BD", "mov_[],ebx": "891C25", "sub_edx,": "81EA", "call": "E8", "jmp": "E9", "jz": "0F84", "jnz": "0F85", "jl": "0F8C", "jge": "0F8D", "jle": "0F8E", "jg": "0F8F",
       "jb": "0F82", "jae": "0F83", "jbe": "0F86", "ja": "0F87", "cmp_al,": "3C", "cmp_eax,": "3D", "add_eax,": "05", "sub_eax,": "2D",
       "add_rax,": "4805", "sub_rax,": "482D", "cmp_ecx,": "81F9", "cmp_edx,": "81FA", "cmp_ebx,": "81FB", "cmp_dl,": "80FA", "push": "68",
       "mov_al,": "B0", "imul_eax,eax,": "69C0", "imul_ecx,ecx,": "69C9"}
for i, r in enumerate("eax ecx edx ebx esp ebp esi edi".split()): FIX[f"mov_{r},"] = f"{0xB8 + i:02X}"
for i, r in enumerate("rax rcx rdx rbx rsp rbp rsi rdi".split()):
    FIX[f"mov_{r},[]"] = f"488B{0x04 | i << 3:02X}25"; FIX[f"mov_[],{r}"] = f"4889{0x04 | i << 3:02X}25"
def toks(l):
    l = l.strip("\n"); out = []
    for t in l.split():
        if t.startswith(";"): break
        out.append(t)
    return out
def encode(ms):
    if not ms: return {}
    with tempfile.TemporaryDirectory() as d:
        open(d + "/a.s", "w").write(".intel_syntax noprefix\n" + "\n".join(f".balign 32\n{m.replace('_ptr_', ' ptr ').replace('_', ' ')}\nud2" for m in ms) + "\n")
        subprocess.run(["as", "-o", d + "/a.o", d + "/a.s"], check=True); subprocess.run(["objcopy", "-O", "binary", d + "/a.o", d + "/a.b"], check=True)
        b = open(d + "/a.b", "rb").read(); r = {}
        for i, m in enumerate(ms):
            c = b[i * 32:i * 32 + 32]; r[m] = c[:c.rindex(b"\x0f\x0b") if i < len(ms) else None].hex().upper()
        return r
def load(p): return open(p).read().split("\n")
def ishex(t): return re.fullmatch(r"([0-9A-F]{2})+", t)
def assemble(lines):
    mac, lab = {}, {}
    for ps in (0, 1):
        out = bytearray(); per = []
        for l in lines:
            s = len(out); t = toks(l); i = 0
            while i < len(t):
                x = t[i]
                if x[0] == ":":
                    if ps == 0: assert x[1:] not in lab, x; lab[x[1:]] = len(out)
                elif x[0] == "=": mac[x[1:]] = t[i + 1]; i += 1
                elif x[0] == "%": out += ((lab.get(x[1:], 0) if ps == 0 else lab[x[1:]]) - len(out) - 4).to_bytes(4, "little", signed=True)
                elif x[0] == "$": out += (0x400000 + (lab.get(x[1:], 0) if ps == 0 else lab[x[1:]])).to_bytes(4, "little")
                elif x[0] == "#": out += (int(x[1:]) & 0xFFFFFFFF).to_bytes(4, "little")
                elif x[0] == "'": out += x[1:2].encode()
                elif x in mac: out += bytes.fromhex(mac[x])
                else: assert ishex(x), (x, l); out += bytes.fromhex(x)
                i += 1
            per.append(bytes(out[s:]))
    return bytes(out), per
cmd, path = sys.argv[1:]; L = load(path)
if cmd == "asm": sys.stdout.buffer.write(assemble(L)[0])
elif cmd == "list":
    print("; Generated from boot/stage1.s by tools/devasm.py list; checked by bootstrap.sh, which rebuilds\n; stage1 from boot/stage1.s with this program and requires identical bytes.")
    for l, b in zip(L, assemble(L)[1]):
        if l.startswith("="): continue
        h = " ".join(f"{x:02X}" for x in b); print(f"{h:<30} ; {l.strip()}" if b else (f"; {l.strip()}" if l.strip() else ""))
elif cmd == "table":
    a = L.index("; BEGIN TABLE"); z = L.index("; END TABLE"); body = L[:a] + L[z + 1:]
    use = []
    for l in body:
        for t in toks(l):
            if t[0] in ":%$#'" or ishex(t) or t in use: continue
            use.append(t)
    enc = encode([u for u in use if u not in FIX]); enc.update({u: FIX[u] for u in use if u in FIX})
    w = max(map(len, use)); tab = [f"={u:<{w}} {enc[u]}" for u in sorted(use)]
    open(path, "w").write("\n".join(L[:a + 1] + tab + L[z:]))
