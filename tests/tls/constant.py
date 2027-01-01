#!/usr/bin/env python3
"""Whether lib/crypto.ore and lib/aes.ore do the same whatever the secret is: runs every operation with different secrets and
compares every instruction address and every memory address it used, in order. Needs valgrind. Usage: constant.py [TARGET]"""
import concurrent.futures as cf, hashlib, os, random, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); t = tempfile.mkdtemp(); R = random.Random(3)
target = sys.argv[1] if len(sys.argv) > 1 else "x86_avx2 linux"
subprocess.run([root + "/tools/ore", "build", "-t", target, "-H", "16777216", "-o", t + "/secret", root + "/tests/tls/secret.ore"], check=True)
def trace(a):
    op, i, secret = a; f = f"{t}/{op}{i}"; open(f, "wb").write(secret)
    p = subprocess.Popen(["setarch", "-R", "valgrind", "--tool=lackey", "--trace-mem=yes", "--log-fd=2", t + "/secret", op], stdin=open(f, "rb"), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    h = hashlib.sha256(); n = 0; rest = b""
    while True:
        b = p.stderr.read(1 << 20)
        if not b: break
        b = rest + b; k = b.rfind(b"\n") + 1; rest = b[k:]; b = b[:k]
        # valgrind's own messages carry its process number
        if b.startswith((b"==", b"--")) or b"\n==" in b or b"\n--" in b: b = b"".join(l + b"\n" for l in b.split(b"\n") if l and not l.startswith((b"==", b"--")))
        h.update(b); n += b.count(b"\n")
    return op, h.hexdigest(), n, p.stdout.read(), p.wait()
low = lambda b: b"\0" * 31 + bytes([b])
secrets = [R.randbytes(96), R.randbytes(96), low(1) + bytes(64), b"\x7f" + b"\xff" * 95]
ops = ["x25519", "public", "sign", "seal", "aes", "hmac", "leak"]; seen = {}; bad = 0
with cf.ThreadPoolExecutor(4) as ex:
    for op, h, n, out, code in ex.map(trace, [(o, i, s) for o in ops for i, s in enumerate(secrets)]):
        seen.setdefault(op, set()).add((h, n))
        if code or out != b"done\n": bad += 1; print("FAIL", op, code, out)
for op in ops:
    same = len(seen[op]) == 1; ok = same == (op != "leak"); bad += not ok
    print("ok  " if ok else "FAIL", op, "same" if same else "different", "steps for every secret:" if same else "steps:", ", ".join(str(n) for _, n in sorted(seen[op], key=lambda x: x[1])))
sys.exit(bad > 0)
