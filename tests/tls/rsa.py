#!/usr/bin/env python3
"""lib/rsa.ore against OpenSSL: PKCS #1 v1.5 and PSS signatures, and bad signatures.
  rsa.py [target]"""
import hashlib, os, shutil, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, root + "/tests")
from targets import RUN
target = sys.argv[1] if len(sys.argv) > 1 else ""
if not shutil.which("openssl"):
    print("skipped: no openssl"); sys.exit(0)
if target and target not in RUN and target != "arm64 macos":
    print("skipped: cannot run " + target); sys.exit(0)
if target == "arm64 macos" and sys.platform != "darwin":
    print("skipped: macOS only"); sys.exit(0)
tmp = tempfile.mkdtemp(); prog = tmp + "/rsa"; total = 0
subprocess.run([root + "/tools/ore", "build"] + (["-t", target] if target else []) + ["-o", prog, root + "/tests/tls/rsa_verify.ore"], check=True)
run = RUN.get(target, []) if target else []
bad = 0
def check(good, what, got=""):
    global bad, total
    total += 1
    bad += not good
    print(("ok  " if good else "BAD ") + what + ("" if good else " " + str(got)))
def key(bits, exp=65537):
    k = f"{tmp}/key{bits}-{exp}.pem"
    subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", f"rsa_keygen_bits:{bits}", "-pkeyopt", f"rsa_keygen_pubexp:{exp}", "-out", k], check=True, capture_output=True)
    text = subprocess.run(["openssl", "rsa", "-in", k, "-noout", "-modulus"], check=True, capture_output=True, text=True).stdout.strip()
    n = bytes.fromhex(text.split("=", 1)[1])
    return k, n
def sign(k, msg, pss):
    m = tmp + "/msg"; s = tmp + "/sig"
    open(m, "wb").write(msg)
    cmd = ["openssl", "dgst", "-sha256", "-sign", k]
    if pss: cmd += ["-sigopt", "rsa_padding_mode:pss", "-sigopt", "rsa_pss_saltlen:32"]
    subprocess.run(cmd + ["-out", s, m], check=True, capture_output=True)
    return open(s, "rb").read()
def ask(k, n, e, sig, payload, mode):
    data = mode + bytes([len(n) >> 8, len(n) & 255, e >> 24, (e >> 16) & 255, (e >> 8) & 255, e & 255]) + n + sig + payload
    r = subprocess.run(run + [prog], input=data, capture_output=True, timeout=60)
    return r.stdout
for bits, exp in ((2048, 65537), (2049, 65537), (3072, 65537), (1024, 3)):
    k, n = key(bits, exp)
    msg = b"ore rsa test message\x00" + bytes(range(100))
    digest = hashlib.sha256(msg).digest()
    sig = sign(k, msg, False)
    check(ask(k, n, exp, sig, digest, b"P") == b"ok\n", f"PKCS #1 v1.5, {bits} bits, e={exp}")
    check(ask(k, n, exp, sig, bytes(32), b"P") == b"no\n", f"PKCS #1 wrong hash, {bits} bits")
    bad_sig = bytes([sig[0] ^ 1]) + sig[1:]
    check(ask(k, n, exp, bad_sig, digest, b"P") == b"no\n", f"PKCS #1 bad signature, {bits} bits")
    sig = sign(k, msg, True)
    check(ask(k, n, exp, sig, msg, b"S") == b"ok\n", f"PSS, {bits} bits, e={exp}")
    check(ask(k, n, exp, sig, msg + b"x", b"S") == b"no\n", f"PSS wrong message, {bits} bits")
    bad_sig = bytes([sig[0] ^ 1]) + sig[1:]
    check(ask(k, n, exp, bad_sig, msg, b"S") == b"no\n", f"PSS bad signature, {bits} bits")
print(f"{total - bad}/{total} RSA checks passed"); sys.exit(bad > 0)
