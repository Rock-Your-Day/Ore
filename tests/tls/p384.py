#!/usr/bin/env python3
"""lib/sha384.ore and lib/p384.ore against hashlib, OpenSSL and, given a copy, Project Wycheproof:
  p384.py [DIRECTORY with *_test.json from github.com/C2SP/wycheproof testvectors_v1] [TARGET]"""
import base64, hashlib, json, os, random, shutil, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, root + "/tests")
from targets import RUN
wyche = sys.argv[1] if len(sys.argv) > 1 else ""; target = sys.argv[2] if len(sys.argv) > 2 else ""
tmp = tempfile.mkdtemp(); prog = tmp + "/p384"; R = random.Random(5)
subprocess.run([root + "/tools/ore", "build"] + (["-t", target] if target else []) + ["-o", prog, root + "/tests/tls/p384.ore"], check=True)
b64 = lambda b: base64.b64encode(b).decode() or "-"
ask = []; want = []; what = []
def case(name, line, out): ask.append(line); want.append(out); what.append(name)
for n in list(range(0, 270)) + [1000, 65536]:
    d = R.randbytes(n); case(f"sha384 {n}", "h " + b64(d), b64(hashlib.sha384(d).digest()))
def verify(name, public, hash_, sign, good): case(name, f"v {b64(public)} {b64(hash_)} {b64(sign)}", "ok" if good else "no")
def raw(der):
    at = 2 if der[1] < 128 else 2 + (der[1] & 127); out = b""
    for _ in range(2):
        n = der[at + 1]; out += int.from_bytes(der[at + 2:at + 2 + n], "big").to_bytes(48, "big"); at += 2 + n
    return out
if shutil.which("openssl"):
    ssl = lambda *a, **k: subprocess.run(["openssl", *a], check=True, capture_output=True, **k).stdout
    for i in range(12):
        k = f"{tmp}/k{i}.pem"; ssl("genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-384", "-out", k)
        public = ssl("pkey", "-in", k, "-pubout", "-outform", "der")[-97:]
        msg = R.randbytes(R.randrange(200)); open(tmp + "/m", "wb").write(msg); size = 384 if i % 2 == 0 else 256
        sign = raw(ssl("dgst", f"-sha{size}", "-sign", k, tmp + "/m")); hash_ = hashlib.new(f"sha{size}", msg).digest()
        verify(f"OpenSSL sha{size}", public, hash_, sign, True)
        flip = lambda b, i: b[:i] + bytes([b[i] ^ 1]) + b[i + 1:]
        verify("other hash", public, flip(hash_, 0), sign, False)
        verify("changed r", public, hash_, flip(sign, 47), False)
        verify("changed s", public, hash_, flip(sign, 95), False)
        verify("point not on the curve", flip(public, 96), hash_, sign, False)
        verify("r = 0", public, hash_, bytes(48) + sign[48:], False)
else:
    print("note: no openssl, signatures of OpenSSL not tried")
if wyche:
    for size in (256, 384):
        f = f"{wyche}/ecdsa_secp384r1_sha{size}_p1363_test.json"
        if not os.path.exists(f): continue
        for g in json.load(open(f))["testGroups"]:
            public = bytes.fromhex(g["publicKey"]["uncompressed"])
            for t in g["tests"]:
                sign = bytes.fromhex(t["sig"])
                verify(f"wycheproof sha{size} {t['tcId']}", public, hashlib.new(f"sha{size}", bytes.fromhex(t["msg"])).digest(), sign, t["result"] == "valid")
r = subprocess.run((RUN.get(target, []) if target else []) + [prog], input="\n".join(ask) + "\n", capture_output=True, text=True)
got = r.stdout.split("\n")[:-1]; bad = 0
if len(got) != len(ask): print("stopped after", len(got), "of", len(ask), r.stderr[-500:]); bad = 1
for name, w, g in zip(what, want, got):
    if w != g:
        bad += 1
        if bad < 12: print("BAD", name, "got", g, "want", w)
print(f"{len(got)} cases, {bad} wrong"); sys.exit(bad > 0)
