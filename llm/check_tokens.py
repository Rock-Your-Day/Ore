#!/usr/bin/env python3
"""Compares Ore's tokenizer with another one on made-up texts: check_tokens.py ORE_PROGRAM OTHER_PROGRAM MODEL [SEED]
Both read texts separated by zero bytes and print token numbers, one text per line. The other one can be a few
lines around the llama.cpp library."""
import random, subprocess, sys, glob, os
ore, other, model = sys.argv[1:4]; random.seed(int(sys.argv[4]) if len(sys.argv) > 4 else 1); root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
src = "\n".join(open(f, encoding="utf8").read() for f in glob.glob(root + "/docs/*.md") + glob.glob(root + "/lib/*.ore") + glob.glob(root + "/tests/*.py"))
bits = ["'s", "'S", "'ll", "'LL", "'re", "'Ve", "'", "''d", " ", "  ", "    ", "\n", "\r\n", "\n\n", "\t", "a", "I", "don", "Hello", " the", "123", "4", " 7", "٣", "²", "½", "é", "ß", "ǅ", "你好", "世", " 世界", "のは", "안녕", "ไทย", "עברית", "नमस्ते",
        "🙂", "👩‍👩‍👧", "\u00a0", "\u3000", "\u2028", "\u200b", ".", ",", "!!", "?!", " (", ")", "...", "—", "“", "<|im_end|>", "<|im_start|>", "<|endoftext|>", "_", "__init__", "=>", "$", "€", "\u0301", "\u0085", "\x01", "\x7f", "aaaaaaaaaaaaaaaaaaaaaaaaa"]
texts = [src[i:i + 2000] for i in range(0, len(src), 2000)]
texts += ["".join(random.choice(bits) for _ in range(random.randrange(1, 14))) for _ in range(20000)]
texts += ["".join(chr(random.choice([random.randrange(1, 128), random.randrange(1, 0x3000), random.randrange(0xe000, 0x1ffff)])) for _ in range(random.randrange(1, 12))) for _ in range(20000)]
data = "\0".join(texts).encode()
a, b = (subprocess.run([p, model], input=data, capture_output=True).stdout.decode().split("\n") for p in (ore, other))
a, b = ([l.strip() for l in x if l.strip() or True][:len(texts)] for x in (a, b)); bad = [i for i in range(len(texts)) if a[i:i + 1] != b[i:i + 1]]
print(f"{len(texts)} texts, {sum(len(x.split()) for x in b)} tokens, {len(bad)} differ")
for i in bad[:12]: print(repr(texts[i][:80]), a[i:i + 1], b[i:i + 1])
