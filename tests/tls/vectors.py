#!/usr/bin/env python3
"""lib/crypto.ore against OpenSSL (Python package 'cryptography') on random input, against the examples of the
RFCs, and against the Wycheproof collection of difficult cases if its directory is given:
  vectors.py [DIRECTORY with *_test.json from github.com/C2SP/wycheproof testvectors_v1] [TARGET]"""
import hashlib, hmac, json, os, random, subprocess, sys, tempfile
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, root + "/tests"); from targets import RUN; wyche = sys.argv[1] if len(sys.argv) > 1 else ""; target = sys.argv[2] if len(sys.argv) > 2 else ""
prog = tempfile.mkdtemp() + "/vectors"
subprocess.run([root + "/tools/ore", "build"] + (["-t", target] if target else []) + ["-o", prog, root + "/tests/tls/vectors.ore"], check=True)
R = random.Random(11); ask = []; want = []; what = []
def case(name, args, out, good=True, note=""):
    ask.append(name + " " + " ".join(a.hex() or "-" for a in args)); want.append((None if out is None else out.hex(), good)); what.append(note or name)
for n in list(range(0, 200)) + [1000, 65536]: d = R.randbytes(n); case("sha", [d], hashlib.sha256(d).digest())
for i in range(60):
    k, d = R.randbytes(R.choice([0, 1, 32, 63, 64, 65, 200])), R.randbytes(R.randrange(200)); case("hmac", [k, d], hmac.digest(k, d, "sha256"))
    s, f, n = R.randbytes(R.randrange(80)), R.randbytes(R.randrange(100)), R.choice([1, 12, 32, 33, 64, 500, 8160]); case("hkdf", [k or b"x", s, f, n.to_bytes(2, "big")], HKDF(hashes.SHA256(), n, s, f).derive(k or b"x"))
for n in list(range(0, 140)) + [255, 256, 257, 511, 512, 960, 1023, 1024, 1025, 1088, 4000, 16384, 65537]:
    k, v, a, d = R.randbytes(32), R.randbytes(12), R.randbytes(R.randrange(40)), R.randbytes(n); c = ChaCha20Poly1305(k).encrypt(v, d, a)
    case("seal", [k, v, a, d], c); case("open", [k, v, a, c[:-16], c[-16:]], d)
    b = bytearray(c); b[R.randrange(len(b))] ^= 1 << R.randrange(8); case("open", [k, v, a, bytes(b[:-16]), bytes(b[-16:])], bytes(b[:-16]), False)
for i in range(40):       # numbers near the ends of their pieces, for the carries
    k = bytes(R.choice([0, 255]) for _ in range(32)); v = bytes(12); d = bytes(R.choice([0, 255]) for _ in range(300)); c = ChaCha20Poly1305(k).encrypt(v, d, None); case("seal", [k, v, b"", d], c)
# AES-128-GCM runs on 32, 128, 256 or 512 blocks at a time, of which the first two are not for data
for n in list(range(0, 140)) + [m * 16 * 32 * v + e for v in (1, 4, 8, 16) for m in (1, 2) for e in (-33, -32, -31, -17, -16, -15, -1, 0, 1)] + [4000, 16384, 16385, 65537]:
    k, v, a, d = R.randbytes(16), R.randbytes(12), R.randbytes(R.choice([0, 5, 13, 16, 20, 32, 47])), R.randbytes(n); s = R.choice([0, 1, 255, 2 ** 32 - 1, 2 ** 32, R.randrange(2 ** 63)])
    case("aes", [k, v, a, d, s.to_bytes(8, "big")], AESGCM(k).encrypt(v[:4] + (int.from_bytes(v[4:], "big") ^ s).to_bytes(8, "big"), d, a))
    c = AESGCM(k).encrypt(v, d, a); case("aesopen", [k, v, a, c[:-16], c[-16:]], d)
    b = bytearray(c); b[R.randrange(len(b))] ^= 1 << R.randrange(8); case("aesopen", [k, v, a, bytes(b[:-16]), bytes(b[-16:])], bytes(b[:-16]), False)
for i in range(60):       # all bits of a byte equal
    k, v = (bytes(R.choice([0, 255]) for _ in range(j)) for j in (16, 12)); d = bytes(R.choice([0, 255]) for _ in range(300)); case("aes", [k, v, b"", d, bytes(8)], AESGCM(k).encrypt(v, d, None))
for i in range(150):
    a, b = x25519.X25519PrivateKey.generate(), x25519.X25519PrivateKey.generate(); s = a.private_bytes_raw()
    case("x", [s, b.public_key().public_bytes_raw()], a.exchange(b.public_key())); case("x", [s, bytes([9] + [0] * 31)], a.public_key().public_bytes_raw())
P = 2 ** 255 - 19
def ladder(k, u):      # the plain formula of RFC 7748
    k = int.from_bytes(k, "little") & ~7 & ~(1 << 255) | 1 << 254; u = int.from_bytes(u, "little") % 2 ** 255 % P; x2, z2, x3, z3 = 1, 0, u, 1
    for t in reversed(range(255)):
        if k >> t & 1: x2, z2, x3, z3 = x3, z3, x2, z2
        a, b, c, d = x2 + z2, x2 - z2, x3 + z3, x3 - z3; x3, z3 = (d * a + c * b) ** 2 % P, u * (d * a - c * b) ** 2 % P; e = a * a - b * b; x2, z2 = a * a * b * b % P, e * (a * a + 121665 * e) % P
        if k >> t & 1: x2, z2, x3, z3 = x3, z3, x2, z2
    return (x2 * pow(z2, P - 2, P) % P).to_bytes(32, "little")
for u in [0, 1, 2, 9, P - 1, P, P + 1, 2 ** 255 - 1, 2 ** 256 - 1, 2 ** 51 - 1, 2 ** 204, 2 ** 255 - 20] + [int.from_bytes(bytes(R.choice([0, 255]) for _ in range(32)), "little") for _ in range(60)]:
    for k in (R.randbytes(32), bytes(32), b"\xff" * 32): u8 = u.to_bytes(32, "little"); r = ladder(k, u8); case("x", [k, u8], r, r != bytes(32), f"x {u:x}")
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551; b32 = lambda v: v.to_bytes(32, "big")
def pub(d): return ec.derive_private_key(d, ec.SECP256R1()).public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
for d in [1, 2, 3, 15, 16, 17, N - 1, N - 2, N // 2, 2 ** 255] + [R.randrange(1, N) for _ in range(60)]: case("public", [b32(d)], pub(d))
for d in (0, N, N + 1, 2 ** 256 - 1): case("public", [b32(d)], None, False)
sign_at = len(ask)
for i in range(60): d = R.randrange(1, N); h = R.randbytes(32) if i > 3 else [bytes(32), b"\xff" * 32, b32(N), b32(N - 1)][i]; case("sign", [b32(d), h, R.randbytes(32)], None); want[-1] = (None, (d, h))
# RFC 6979, A.2.5
d = bytes.fromhex("C9AFA9D845BA75166B5C215767B1D6934E50C3DB36E89B127B8A622B120F6721")
for m, r in (("sample", "EFD48B2AACB6A8FD1140DD9CD45E81D69D2C877B56AAF991C34D0EA84EAF3716F7CB1C942D657C41D436C7A1B6E29F65F3E900DBB9AFF4064DC4AB2F843ACDA8"), ("test", "F1ABB023518351CD71D881567B1EA663ED3EFCF6C5132B354F28D3B0B7D38367019F4113742A2B14BD25926B49C649155F267E60D3814B4C0CC84250E46F0083")):
    case("sign", [d, hashlib.sha256(m.encode()).digest(), b""], bytes.fromhex(r), True, "RFC 6979")
for i in range(80):
    d = R.randrange(1, N); h = R.randbytes(32); r, s = utils.decode_dss_signature(ec.derive_private_key(d, ec.SECP256R1()).sign(h, ec.ECDSA(utils.Prehashed(hashes.SHA256())))); q = pub(d); g = b32(r) + b32(s)
    case("verify", [q, h, g], b""); k = i % 5
    if k == 0: g = b32(s) + b32(r)
    if k == 1: h = R.randbytes(32)
    if k == 2: q = pub(d % (N - 1) + 1)
    if k == 3: q = q[:-1] + bytes([q[-1] ^ 1])
    if k == 4: g = b32(r) + b32((s * 2) % N)
    case("verify", [q, h, g], b"", False)
load = lambda f: json.load(open(f"{wyche}/{f}_test.json"))["testGroups"]; H = bytes.fromhex
if wyche:
    for g in load("x25519"):
        for t in g["tests"]: r = H(t["shared"]); case("x", [H(t["private"]), H(t["public"])], r, r != bytes(32), f"wycheproof x25519 {t['tcId']}")
    for g in load("chacha20_poly1305"):
        for t in g["tests"]:
            if len(t["iv"]) != 24: continue
            v = t["result"] != "invalid"; case("open", [H(t["key"]), H(t["iv"]), H(t["aad"]), H(t["ct"]), H(t["tag"])], H(t["msg"]) if v else H(t["ct"]), v, f"wycheproof aead {t['tcId']}")
            if v: case("seal", [H(t["key"]), H(t["iv"]), H(t["aad"]), H(t["msg"])], H(t["ct"] + t["tag"]))
    for g in load("aes_gcm"):
        for t in g["tests"]:
            if (g["keySize"], g["ivSize"], g["tagSize"]) != (128, 96, 128): continue
            v = t["result"] == "valid"; case("aesopen", [H(t["key"]), H(t["iv"]), H(t["aad"]), H(t["ct"]), H(t["tag"])], H(t["msg"]) if v else H(t["ct"]), v, f"wycheproof aes {t['tcId']}")
            if v: case("aes", [H(t["key"]), H(t["iv"]), H(t["aad"]), H(t["msg"]), bytes(8)], H(t["ct"] + t["tag"]))
    for g in load("ecdsa_secp256r1_sha256_p1363"):
        for t in g["tests"]:
            if len(t["sig"]) == 128: case("verify", [H(g["publicKey"]["uncompressed"]), hashlib.sha256(H(t["msg"])).digest(), H(t["sig"])], b"", t["result"] == "valid", f"wycheproof ecdsa {t['tcId']}")
    for g in load("hkdf_sha256"):
        for t in g["tests"]:
            if t["size"] <= 8160: case("hkdf", [H(t["ikm"]), H(t["salt"]), H(t["info"]), t["size"].to_bytes(2, "big")], H(t["okm"]), True, f"wycheproof hkdf {t['tcId']}")
    for g in load("hmac_sha256"):
        for t in g["tests"]:
            if g["tagSize"] == 256 and t["result"] == "valid": case("hmac", [H(t["key"]), H(t["msg"])], H(t["tag"]), True, f"wycheproof hmac {t['tcId']}")
r = subprocess.run(RUN.get(target, []) + [prog], input="\n".join(ask) + "\n", capture_output=True, text=True)
got = r.stdout.splitlines(); bad = 0
if len(got) != len(ask): print("stopped after", len(got), "of", len(ask), ask[min(len(got), len(ask) - 1)][:200], r.stderr); bad = 1
for a, w, g, n in zip(ask, want, got, what):
    out, good = g.split(" ") if " " in g else ("", g)
    if isinstance(w[1], tuple):     # a signature with fresh random bytes: OpenSSL must accept it
        d, h = w[1]; s = H(out)
        try: ec.derive_private_key(d, ec.SECP256R1()).public_key().verify(utils.encode_dss_signature(int.from_bytes(s[:32], "big"), int.from_bytes(s[32:], "big")), h, ec.ECDSA(utils.Prehashed(hashes.SHA256()))); ok = True
        except Exception: ok = False
    else: ok = (w[0] is None or out == w[0]) and (good == "ok") == w[1]
    if not ok:
        bad += 1
        if bad < 12: print("BAD", n, a[:150], "\n  got ", g[:150], "\n  want", w[0] and w[0][:150], w[1])
print(f"{len(got)} cases, {bad} wrong"); sys.exit(bad > 0)
