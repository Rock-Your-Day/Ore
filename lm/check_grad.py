#!/usr/bin/env python3
"""Checks lm/train.ore against an independent float64 implementation.
Usage: check_grad.py TEXT DUMP   (DUMP is the output of dump_grad.ore)"""
import sys
import numpy as np

V, L, H, HD, C, B = 128, 4, 6, 32, 128, 16
D, F, N = H * HD, 4 * H * HD, B * C
layer = [("g1", (D,)), ("qkv", (D, 3 * D)), ("out", (D, D)), ("g2", (D,)), ("up", (D, F)), ("down", (F, D))]
shapes = [("emb", (V, D)), ("pos", (C, D))] + [(f"{n}{l}", s) for l in range(L) for n, s in layer] + [("gf", (D,)), ("head", (D, V))]

def split(flat):
    out, at = {}, 0
    for n, s in shapes:
        k = int(np.prod(s)); out[n] = flat[at:at + k].reshape(s); at += k
    assert at == len(flat)
    return out

def norm(x, g): return x / np.sqrt((x * x).mean(-1, keepdims=True) + 1e-5) * g
def softmax(x): e = np.exp(x - x.max(-1, keepdims=True)); return e / e.sum(-1, keepdims=True)

def model(p, tok):
    x = p["emb"][tok] + p["pos"][:tok.shape[1]]
    T = tok.shape[1]
    mask = np.where(np.tril(np.ones((T, T))) == 1, 0.0, -np.inf)
    for l in range(L):
        q, k, v = np.split(norm(x, p[f"g1{l}"]) @ p[f"qkv{l}"], 3, -1)
        q, k, v = (a.reshape(*tok.shape, H, HD).transpose(0, 2, 1, 3) for a in (q, k, v))
        a = softmax(q @ k.transpose(0, 1, 3, 2) / np.sqrt(HD) + mask) @ v
        x = x + a.transpose(0, 2, 1, 3).reshape(*tok.shape, D) @ p[f"out{l}"]
        x = x + np.maximum(norm(x, p[f"g2{l}"]) @ p[f"up{l}"], 0) ** 2 @ p[f"down{l}"]
    return softmax(norm(x, p["gf"]) @ p["head"])

def loss(p, tok, tgt):
    q = model(p, tok)
    return -np.log(np.take_along_axis(q, tgt[..., None], -1)).mean(), q

if __name__ == "__main__":
    text = np.fromfile(sys.argv[1], np.uint8)
    d = np.fromfile(sys.argv[2], np.float32).astype(np.float64)
    npar = sum(int(np.prod(s)) for _, s in shapes)
    assert len(d) == 1 + 2 * npar + N * V, (len(d), npar)
    w, prob, g = d[1:1 + npar], d[1 + npar:1 + npar + N * V], d[1 + npar + N * V:]
    tok = text[np.arange(N) * 3].reshape(B, C).astype(int); tgt = text[np.arange(N) * 3 + 1].reshape(B, C).astype(int)
    l, q = loss(split(w), tok, tgt)
    bad = 0
    def report(name, got, want, tol):
        global bad
        err = abs(got - want) / max(abs(want), 1e-30); ok = err < tol; bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {name:8s} ore {got:+.7e}  reference {want:+.7e}  rel.err {err:.1e}")
    report("loss", d[0], l, 1e-5)
    print("largest probability difference", np.abs(prob.reshape(B, C, V) - q).max())
    bad += np.abs(prob.reshape(B, C, V) - q).max() > 1e-5
    # directional derivative of the reference loss, one parameter group at a time
    rng, at, eps = np.random.default_rng(0), 0, 1e-4
    for n, s in shapes:
        k = int(np.prod(s))
        # step along the gradient plus noise: large enough to measure, still tests the direction
        u = g[at:at + k] / np.linalg.norm(g[at:at + k]) + rng.standard_normal(k) / np.sqrt(k)
        t = np.zeros(npar); t[at:at + k] = u
        num = (loss(split(w + eps * t), tok, tgt)[0] - loss(split(w - eps * t), tok, tgt)[0]) / (2 * eps)
        report(n, g[at:at + k] @ u, num, 2e-3)
        at += k
    print("FAILED" if bad else "all checks passed"); sys.exit(1 if bad else 0)
