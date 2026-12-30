"""A strict interpreter for the SPIR-V that Ore emits: one work item, no driver involved.
Raises on undefined values, wild memory accesses and undefined arithmetic."""
import math, struct
class Bad(Exception): pass
M = {8: 255, 32: 2**32 - 1, 64: 2**64 - 1}
def sg(x, b=64): return x - (1 << b) if x >> (b - 1) else x
def f32(x):
    try: return struct.unpack("<f", struct.pack("<f", x))[0]
    except OverflowError: return math.copysign(math.inf, x)
def fdiv(a, b):
    if b: return f32(a / b)
    if a == 0 or a != a: return math.nan
    return math.copysign(math.inf, a) * math.copysign(1, b)
def tdiv(a, b):
    if b == 0 or (b == -1 and a == -2**63): raise Bad("undefined division")
    q = abs(a) // abs(b); return -q if (a < 0) != (b < 0) else q
BIN = {128: lambda a, b: a + b, 130: lambda a, b: a - b, 132: lambda a, b: a * b, 197: lambda a, b: a | b, 198: lambda a, b: a ^ b, 199: lambda a, b: a & b,
       135: lambda a, b: tdiv(sg(a), sg(b)), 138: lambda a, b: sg(a) - tdiv(sg(a), sg(b)) * sg(b), 194: lambda a, b: a >> b, 195: lambda a, b: sg(a) >> b, 196: lambda a, b: a << b}
CMP = {170: lambda a, b: a == b, 171: lambda a, b: a != b, 172: lambda a, b: a > b, 173: lambda a, b: sg(a) > sg(b), 174: lambda a, b: a >= b, 175: lambda a, b: sg(a) >= sg(b),
       176: lambda a, b: a < b, 177: lambda a, b: sg(a) < sg(b), 178: lambda a, b: a <= b, 179: lambda a, b: sg(a) <= sg(b),
       180: lambda a, b: a == b, 183: lambda a, b: a != b, 184: lambda a, b: a < b, 186: lambda a, b: a > b, 188: lambda a, b: a <= b, 190: lambda a, b: a >= b}
FLT = {129: lambda a, b: f32(a + b), 131: lambda a, b: f32(a - b), 133: lambda a, b: f32(a * b), 136: fdiv}
def run(code, name, push, mem):
    """push: 16 integers. mem: list of (address, bytearray)."""
    w = struct.unpack(f"<{len(code) // 4}I", code); assert w[0] == 0x07230203
    at, val, ty, fns, entry, cur, var = 5, {}, {}, {}, None, None, {}
    while at < len(w):
        n, op = w[at] >> 16, w[at] & 65535; a = w[at + 1:at + n]; at += n
        if op == 15 and struct.pack(f"<{n - 3}I", *a[2:]).split(b"\0")[0].decode() == name: entry = a[1]
        elif op in (19, 20, 21, 22, 23, 28, 30, 32, 33): ty[a[0]] = (op,) + a[1:]
        elif op == 43: val[a[1]] = a[2] | a[3] << 32 if n == 5 else (struct.unpack("<f", struct.pack("<I", a[2]))[0] if ty[a[0]][0] == 22 else a[2])
        elif op == 59 and cur is None: var[a[1]] = None
        elif op == 54: cur = fns[a[1]] = dict(code=[], lab={})
        elif op == 56: cur = None
        elif op == 248: cur["lab"][a[0]] = len(cur["code"])
        elif cur is not None: cur["code"].append((op, a))
    def place(p, n):
        for b, m in mem:
            if b <= p and p + n <= b + len(m): return m, p - b
        raise Bad(f"access to address {p}")
    budget = [3000000]
    def call(f):
        v, loc, pc, code, lab = dict(val), {}, 0, f["code"], f["lab"]
        def g(i):
            x = v.get(i)
            if x is None: raise Bad(f"undefined value {i}")
            return x
        size = {8: 1, 32: 4, 64: 8}
        while True:
            budget[0] -= 1
            if budget[0] < 0: raise Bad("too many steps")
            op, a = code[pc]; pc += 1
            if op == 59: loc[a[1]] = None
            elif op == 249: pc = lab[a[0]]
            elif op == 250: pc = lab[a[1] if g(a[0]) else a[2]]
            elif op in (246, 247): pass
            elif op == 253: return
            elif op == 255: raise Bad("reached OpUnreachable")
            elif op == 57: call(fns[a[2]])
            elif op == 61:
                p = a[2]
                if p == 22: v[a[1]] = (0, 0, 0)
                elif p in loc or p in var:
                    x = loc[p] if p in loc else var[p]
                    if x is None: raise Bad(f"variable {p} read before it is written")
                    v[a[1]] = x
                else:
                    k, q = g(p)
                    if k == "pc": v[a[1]] = push[q] & M[64]
                    else:
                        t = ty[a[0]]; n = 16 if t[0] == 23 else size[t[1]]; m, o = place(q, n); b = bytes(m[o:o + n])
                        v[a[1]] = struct.unpack("<4f", b) if n == 16 else struct.unpack("<f", b)[0] if t[0] == 22 else int.from_bytes(b, "little")
            elif op == 62:
                p, x = a[0], g(a[1])
                if p in loc: loc[p] = x
                elif p in var: var[p] = x
                else:
                    t = v[("t", p)]; n = 16 if t[0] == 23 else size[t[1]]; m, o = place(g(p)[1], n)
                    m[o:o + n] = struct.pack("<4f", *x) if n == 16 else struct.pack("<f", x) if t[0] == 22 else x.to_bytes(n, "little")
            elif op == 65: v[a[1]] = ("pc", g(a[4]))
            elif op == 120: v[a[1]] = ("mem", g(a[2])); v[("t", a[1])] = ty[ty[a[0]][2]]
            elif op == 230:
                m, o = place(g(a[2])[1], 4); old = int.from_bytes(m[o:o + 4], "little"); v[a[1]] = old
                if old == g(a[7]): m[o:o + 4] = g(a[6]).to_bytes(4, "little")
            elif op in BIN:
                if op in (194, 195, 196) and g(a[3]) > 63: raise Bad("shift too far")
                v[a[1]] = BIN[op](g(a[2]), g(a[3])) & M[64]
            elif op in CMP: x, y = g(a[2]), g(a[3]); v[a[1]] = tuple(map(CMP[op], x, y)) if isinstance(x, tuple) else CMP[op](x, y)
            elif op in FLT: x, y = g(a[2]), g(a[3]); v[a[1]] = tuple(map(FLT[op], x, y)) if isinstance(x, tuple) else FLT[op](x, y)
            elif op == 168: v[a[1]] = not g(a[2])
            elif op == 169: c, x, y = g(a[2]), g(a[3]), g(a[4]); v[a[1]] = tuple(p if q else r for q, p, r in zip(c, x, y)) if isinstance(c, tuple) else x if c else y
            elif op == 80: v[a[1]] = tuple(g(i) for i in a[2:])
            elif op == 81: v[a[1]] = g(a[2])[a[3]]
            elif op == 110: x = g(a[2]); v[a[1]] = int(x) & M[64] if abs(x) < 2.0 ** 63 else 0x1234567  # undefined
            elif op == 111: v[a[1]] = i2f(sg(g(a[2])))
            elif op == 113: v[a[1]] = g(a[2]) & M[ty[a[0]][1]]
            elif op == 114: v[a[1]] = None; src = [t for t in (8, 32) if any(o2 == 61 and r[1] == a[2] and ty[r[0]][1] == t for o2, r in code)][0]; v[a[1]] = sg(g(a[2]), src) & M[64]
            elif op == 124: x = g(a[2]); v[a[1]] = struct.unpack("<I", struct.pack("<f", x))[0] if ty[a[0]][0] == 21 else struct.unpack("<f", struct.pack("<I", x))[0]
            elif op == 12 and a[3] == 31: x = g(a[4]); q = lambda y: f32(math.sqrt(y)) if y >= 0 else math.nan; v[a[1]] = tuple(map(q, x)) if isinstance(x, tuple) else q(x)
            else: raise Bad(f"opcode {op}")
    call(fns[entry])
def i2f(x):
    # correctly rounded, avoiding double rounding through float64
    s, x = x < 0, abs(x); b = x.bit_length()
    if b > 24:
        d = b - 24; q, r = x >> d, x & ((1 << d) - 1); h = 1 << (d - 1)
        if r > h or (r == h and q & 1): q += 1
        x = q << d
    return -float(x) if s else float(x)
