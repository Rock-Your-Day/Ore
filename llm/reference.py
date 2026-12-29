#!/usr/bin/env python3
"""An independent model in NumPy, straight from the published architecture: llama (SmolLM2) and qwen3.
Reads GGUF files with 8-bit weights. Slow and simple on purpose; tests compare Ore's results with it."""
import struct, sys
import numpy as np
class GGUF:
    def __init__(self, path):
        self.f = np.memmap(path, np.uint8, "r"); self.p = 0
        assert bytes(self.f[:4]) == b"GGUF"; self.p = 4; v, nt, nk = self.u("I"), self.u("Q"), self.u("Q"); assert v == 3
        self.meta = {self.s(): self.val(self.u("I")) for _ in range(nk)}; self.info = {}
        for _ in range(nt):
            n = self.s(); dims = [self.u("Q") for _ in range(self.u("I"))]; self.info[n] = (dims, self.u("I"), self.u("Q"))
        a = self.meta.get("general.alignment", 32); self.base = (self.p + a - 1) // a * a
    def u(self, c): n = struct.calcsize("<" + c); x = struct.unpack("<" + c, bytes(self.f[self.p:self.p + n]))[0]; self.p += n; return x
    def s(self): n = self.u("Q"); x = bytes(self.f[self.p:self.p + n]); self.p += n; return x.decode("utf8", "surrogateescape")
    def val(self, t):
        if t == 8: return self.s()
        if t == 9: e = self.u("I"); n = self.u("Q"); return [self.val(e) for _ in range(n)]
        return self.u("BbHhIif?__QqdQ"[t] if t < 13 else "?")
    def tensor(self, n):
        dims, t, off = self.info[n]; at = self.base + off; cnt = int(np.prod(dims)); shape = dims[::-1]
        if t == 0: return np.frombuffer(self.f[at:at + 4 * cnt], np.float32).reshape(shape).astype(np.float64)
        if t == 1: return np.frombuffer(self.f[at:at + 2 * cnt], np.float16).reshape(shape).astype(np.float64)
        assert t == 8, f"{n}: type {t}"; b = np.frombuffer(self.f[at:at + cnt // 32 * 34], np.dtype([("s", "<f2"), ("q", "i1", 32)]))
        return (b["q"].astype(np.float32) * b["s"][:, None].astype(np.float32)).reshape(shape)
class Model:
    def __init__(self, path):
        g = self.g = GGUF(path); m = g.meta; a = self.arch = m["general.architecture"]; k = lambda n, d=None: m.get(f"{a}.{n}", d)
        self.layers, self.dim, self.heads, self.eps, self.base = k("block_count"), k("embedding_length"), k("attention.head_count"), k("attention.layer_norm_rms_epsilon"), k("rope.freq_base", 10000.)
        self.kv = k("attention.head_count_kv", self.heads); self.hd = k("attention.key_length", self.dim // self.heads); self.cache = [[] for _ in range(self.layers)]
        self.w = {}
    def t(self, n):
        if n not in self.w: self.w[n] = self.g.tensor(n).astype(np.float32)
        return self.w[n]
    def norm(self, x, n): return x / np.sqrt((x * x).mean(-1, keepdims=True) + self.eps) * self.t(n)
    def rope(self, x, pos):
        # pairs: neighbours (llama files) or halves (qwen3 files)
        h = self.hd // 2; ang = pos[:, None] / self.base ** (np.arange(h) / h); c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]; y = np.empty_like(x)
        a, b = (x[..., 0::2], x[..., 1::2]) if self.arch == "llama" else (x[..., :h], x[..., h:]); p, q = a * c - b * s, a * s + b * c
        if self.arch == "llama": y[..., 0::2], y[..., 1::2] = p, q
        else: y[..., :h], y[..., h:] = p, q
        return y
    def run(self, tokens, pos0=0):
        x = self.t("token_embd.weight")[tokens].astype(np.float64); n = len(tokens); pos = np.arange(pos0, pos0 + n)
        for l in range(self.layers):
            b = f"blk.{l}."; y = self.norm(x, b + "attn_norm.weight"); q, k, v = (y @ self.t(b + f"attn_{c}.weight").T for c in "qkv")
            q, k, v = q.reshape(n, self.heads, self.hd), k.reshape(n, self.kv, self.hd), v.reshape(n, self.kv, self.hd)
            if self.arch == "qwen3": q, k = self.norm(q, b + "attn_q_norm.weight"), self.norm(k, b + "attn_k_norm.weight")
            q, k = self.rope(q, pos), self.rope(k, pos); self.cache[l].append((k, v)); k, v = (np.concatenate([c[i] for c in self.cache[l]]) for i in (0, 1))
            r = self.heads // self.kv; k, v = np.repeat(k, r, 1), np.repeat(v, r, 1); s = np.einsum("ihd,jhd->hij", q, k) / np.sqrt(self.hd)
            s = np.where(np.arange(len(k))[None, None] <= pos[None, :, None], s, -np.inf); s = np.exp(s - s.max(-1, keepdims=True)); s /= s.sum(-1, keepdims=True)
            x = x + np.einsum("hij,jhd->ihd", s, v).reshape(n, -1) @ self.t(b + "attn_output.weight").T
            y = self.norm(x, b + "ffn_norm.weight"); g = y @ self.t(b + "ffn_gate.weight").T; x = x + (g / (1 + np.exp(-g)) * (y @ self.t(b + "ffn_up.weight").T)) @ self.t(b + "ffn_down.weight").T
        return self.norm(x, "output_norm.weight") @ self.t("output.weight" if "output.weight" in self.g.info else "token_embd.weight").T
if __name__ == "__main__":
    m = Model(sys.argv[1]); g = m.g
    for k, v in g.meta.items(): print(k, "=", (str(v)[:150] + f"... ({len(v)})") if isinstance(v, (list, str)) and len(str(v)) > 150 else v)
    for n in list(g.info)[:14] + list(g.info)[-3:]: print(n, g.info[n])
