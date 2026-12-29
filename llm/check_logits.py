#!/usr/bin/env python3
"""Compares the model in Ore with the one in reference.py: check_logits.py PROGRAM MODEL [RUNNER...]
PROGRAM is llm/logits_main.ore. Ore rounds what goes into each layer to 8 bits, so results are close, not equal."""
import subprocess, sys, os, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from reference import Model
prog, path, run = sys.argv[1], sys.argv[2], sys.argv[3:]
m = Model(path); vocab = m.g.info["token_embd.weight"][0][1]; rng = np.random.default_rng(3)
names = m.g.meta["tokenizer.ggml.tokens"]; ids = [names.index(w) for w in "The Ġcapital Ġof ĠFrance Ġis ĠParis . ĠThe Ġcapital Ġof ĠItaly Ġis ĠRome . ĠThe Ġcapital Ġof ĠJapan Ġis".split()]
at = len(ids) - 1; ids += [int(x) for x in rng.integers(0, vocab // 2, 50)] + ids      # more than one batch
want = m.run(ids); res = []
for first in (1, 7, len(ids)):
    o = subprocess.run(run + [prog, path, str(first), *map(str, ids)], capture_output=True); assert o.returncode == 0, o.stderr
    res.append(o.stdout); got = np.frombuffer(o.stdout, np.float32).reshape(len(ids), vocab)
    p, q = (np.exp(x - x.max(-1, keepdims=True)) for x in (want, got.astype(np.float64))); p /= p.sum(-1, keepdims=True); q /= q.sum(-1, keepdims=True)
    kl = (p * np.log(p / np.maximum(q, 1e-300) + 1e-300)).sum(-1); c = [np.corrcoef(a, b)[0, 1] for a, b in zip(want, got)]
    print(f"first {first}: same best word {np.mean(want.argmax(-1) == got.argmax(-1)):.2f}, divergence mean {kl.mean():.5f} max {kl.max():.5f}, lowest correlation {min(c):.6f}; after 'Japan is': {names[got[at].argmax()]}")
print("split of the prompt changes nothing:", res[0] == res[1] == res[2], hashlib.sha256(res[0]).hexdigest()[:16])
