#!/usr/bin/env python3
"""lib/x509.ore with certificates made by OpenSSL: every rule that refuses a chain, and damaged certificates.
  x509.py [HOW_MANY_DAMAGED] [SEED] [target]"""
import base64, os, random, shutil, subprocess, sys, tempfile, time
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, root + "/tests")
from targets import RUN
if not shutil.which("openssl"): print("skipped: no openssl"); sys.exit(0)
damaged = int(sys.argv[1]) if len(sys.argv) > 1 else 3000; R = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
target = sys.argv[3] if len(sys.argv) > 3 else ""
tmp = tempfile.mkdtemp(); prog = tmp + "/x509"
subprocess.run([root + "/tools/ore", "build"] + (["-t", target] if target else []) + ["-o", prog, root + "/tests/tls/x509.ore"], check=True)
UNREADABLE, EXPIRED, NOT_YET, NAME, UNKNOWN, USAGE, WEAK = -20001, -20002, -20003, -20004, -20005, -20006, -20007
EC = ("EC", "-pkeyopt", "ec_paramgen_curve:P-256"); EC384 = ("EC", "-pkeyopt", "ec_paramgen_curve:P-384")
RSA = ("RSA", "-pkeyopt", "rsa_keygen_bits:2048"); SMALL = ("RSA", "-pkeyopt", "rsa_keygen_bits:1024")
def ssl(*a): return subprocess.run(["openssl", *a], check=True, capture_output=True).stdout
serial = 0
def make(name, kind=EC, by=None, ext=(), sha=256, subject=None, days=30):
    """a certificate and its key; 'by' signs it, without it the certificate signs itself"""
    global serial; serial += 1
    key = f"{tmp}/{name}.key"; csr = f"{tmp}/{name}.csr"; crt = f"{tmp}/{name}.crt"; conf = f"{tmp}/{name}.ext"
    ssl("genpkey", "-algorithm", *kind, "-out", key)
    ssl("req", "-new", "-key", key, "-subj", subject or f"/CN={name}", "-out", csr)
    open(conf, "w").write("[x]\n" + "".join(e + "\n" for e in ext))
    sign = ["-CA", by["crt"], "-CAkey", by["key"]] if by else ["-signkey", key]
    ssl("x509", "-req", "-in", csr, *sign, f"-sha{sha}", "-days", str(days), "-set_serial", str(serial), "-extfile", conf, "-extensions", "x", "-out", crt)
    return {"crt": crt, "key": key, "der": ssl("x509", "-in", crt, "-outform", "der")}
CA = ("basicConstraints=critical,CA:TRUE", "keyUsage=critical,keyCertSign,cRLSign")
def san(names): return f"subjectAltName={names}"
LEAF = ("basicConstraints=critical,CA:FALSE", "keyUsage=critical,digitalSignature", "extendedKeyUsage=serverAuth")
ask = []; want = []; what = []
NOW = int(time.time()) + 60
b64 = lambda certs: ",".join(base64.b64encode(c if isinstance(c, bytes) else c["der"]).decode() for c in certs) or "-"
def case(name, chain, roots, expect, host="www.example.test", now=NOW):
    ask.append(f"{host} {now} {b64(chain)} {b64(roots)}"); want.append(expect); what.append(name)
names = san("DNS:www.example.test,DNS:*.wild.example.test,DNS:*.test,IP:10.1.2.3")
chains = {}
for label, kinds, sha in (("P-256", (EC, EC, EC), 256), ("P-384", (EC384, EC384, EC384), 384), ("RSA", (RSA, RSA, RSA), 256),
                          ("RSA SHA-384", (RSA, RSA, RSA), 384), ("mixed", (RSA, EC384, EC), 384), ("P-256 under P-384", (EC384, EC, EC), 256)):
    tag = label.replace(" ", "")
    r = make(f"root-{tag}", kinds[0], ext=CA, sha=sha); i = make(f"mid-{tag}", kinds[1], r, CA, sha); l = make(f"leaf-{tag}", kinds[2], i, LEAF + (names,), sha)
    chains[label] = (l, i, r)
    case(f"{label}: good", [l, i], [r], 0)
    case(f"{label}: without the intermediate", [l], [r], UNKNOWN)
    case(f"{label}: no trusted root", [l, i, r], [], UNKNOWN)
    bad = l["der"][:-3] + bytes([l["der"][-3] ^ 1]) + l["der"][-2:]
    case(f"{label}: damaged signature", [bad, i], [r], UNKNOWN)
l, i, r = chains["P-256"]; other = make("other-root", ext=CA)
case("an unrelated root", [l, i], [other], UNKNOWN)
case("more certificates than needed, any order after the first", [l, other, r, i], [other, r], 0)
case("several roots", [l, i], [other, chains["RSA"][2], r], 0)
# a root of the same name with another key
twin = make("twin", ext=CA, subject="/CN=root-P-256")
case("a root with the right name and another key", [l, i], [twin], UNKNOWN)
# names
for host, expect in (("www.example.test", 0), ("WWW.Example.TEST", 0), ("www.example.test.", 0), ("a.wild.example.test", 0), ("10.1.2.3", 0),
                     ("wild.example.test", NAME), ("a.b.wild.example.test", NAME), ("example.test", NAME), ("foo.test", NAME), ("xwww.example.test", NAME),
                     ("10.1.2.4", NAME), ("www.example.test.evil.org", NAME), ("*.wild.example.test", NAME)):
    case(f"host {host}", [l, i], [r], expect, host=host)
cn = make("cn-only", by=i, ext=LEAF, subject="/CN=www.example.test"); case("the name only in CN", [cn, i], [r], NAME)
ipname = make("ip-as-dns", by=i, ext=LEAF + (san("DNS:10.1.2.3"),)); case("an address written as a name", [ipname, i], [r], NAME, host="10.1.2.3")
# time
case("expired", [l, i], [r], EXPIRED, now=NOW + 40 * 86400)
case("not yet valid", [l, i], [r], NOT_YET, now=NOW - 40 * 86400)
brief = make("brief-mid", by=r, ext=CA, days=1); under = make("under-brief", by=brief, ext=LEAF + (names,))
case("intermediate within its time", [under, brief], [r], 0)
case("intermediate expired", [under, brief], [r], UNKNOWN, now=NOW + 5 * 86400)
# who may sign
def via(name, mid_ext, expect, leaf_ext=LEAF + (names,), mid_kind=EC, leaf_kind=EC):
    m = make(f"m-{len(ask)}", mid_kind, r, mid_ext); x = make(f"l-{len(ask)}", leaf_kind, m, leaf_ext)
    case(name, [x, m], [r], expect)
via("intermediate without CA:TRUE", ("basicConstraints=critical,CA:FALSE",), UNKNOWN)
via("intermediate without basic constraints", ("keyUsage=keyCertSign",), UNKNOWN)
via("intermediate that may not sign certificates", ("basicConstraints=critical,CA:TRUE", "keyUsage=critical,digitalSignature"), UNKNOWN)
via("intermediate without key usage", ("basicConstraints=critical,CA:TRUE",), 0)
via("intermediate for clients only", CA + ("extendedKeyUsage=clientAuth",), UNKNOWN)
via("intermediate with name constraints", CA + ("nameConstraints=permitted;DNS:other.test",), UNKNOWN)
via("intermediate with an unknown critical extension", CA + ("1.2.3.4=critical,ASN1:UTF8String:hello",), UNKNOWN)
via("leaf with an unknown critical extension", CA, UNREADABLE, leaf_ext=LEAF + (names, "1.2.3.4=critical,ASN1:UTF8String:hello"))
via("leaf with an unknown extension that is not critical", CA, 0, leaf_ext=LEAF + (names, "1.2.3.4=ASN1:UTF8String:hello"))
via("leaf for clients only", CA, USAGE, leaf_ext=("extendedKeyUsage=clientAuth", names))
via("leaf that may not sign handshakes", CA, USAGE, leaf_ext=("keyUsage=critical,keyEncipherment", names))
via("leaf without usages", CA, 0, leaf_ext=(names,))
via("leaf with a 1024-bit key", CA, WEAK, leaf_kind=SMALL)
via("intermediate with a 1024-bit key", CA, UNKNOWN, mid_kind=SMALL)
# a leaf used as a certificate authority
forged = make("forged", by=l, ext=LEAF + (names,)); case("signed by another server's certificate", [forged, l, i], [r], UNKNOWN)
# path length
top = make("top", ext=CA); one = make("one", by=top, ext=("basicConstraints=critical,CA:TRUE,pathlen:0",)); two = make("two", by=one, ext=CA)
direct = make("direct", by=one, ext=LEAF + (names,)); deep = make("deep", by=two, ext=LEAF + (names,))
case("path length 0: its own leaf", [direct, one], [top], 0)
case("path length 0: a further authority", [deep, two, one], [top], UNKNOWN)
# a long chain and a circle
line = [make("depth0", ext=CA)]
for k in range(1, 9): line.append(make(f"depth{k}", by=line[-1], ext=CA))
for k, expect in ((5, 0), (8, UNKNOWN)):
    x = make(f"at-depth{k}", by=line[k], ext=LEAF + (names,)); case(f"{k} intermediates", [x] + line[1:k + 1][::-1], [line[0]], expect)
a = make("ring-a", ext=CA); b = make("ring-b", by=a, ext=CA); a2 = make("ring-a2", by=b, ext=CA, subject="/CN=ring-a")
x = make("ring-leaf", by=a, ext=LEAF + (names,)); case("authorities that sign each other", [x, a2, b] * 4, [r], UNKNOWN)
case("nothing", [], [r], UNREADABLE)
case("not a certificate", [b"hello"], [r], UNREADABLE)
for k in (1, 2, 10, 100, len(l["der"]) - 1): case(f"cut off after {k} bytes", [l["der"][:k], i], [r], UNREADABLE)
case("bytes behind the certificate", [l["der"] + b"\0", i], [r], UNREADABLE)
# damage: never a crash, and a server's certificate that was changed is never accepted
def mutate(d):
    d = bytearray(d)
    for _ in range(R.choice([1, 1, 1, 2, 5])):
        k = R.randrange(len(d)); how = R.randrange(4)
        if how == 0: d[k] ^= 1 << R.randrange(8)
        elif how == 1: d[k] = R.choice([0, 1, 2, 3, 5, 6, 23, 24, 48, 127, 128, 129, 130, 131, 160, 163, 255])
        elif how == 2 and len(d) > 3: del d[k:k + R.randrange(1, 4)]
        else: d[k:k] = bytes([R.randrange(256)])
    return bytes(d)
for n in range(damaged):
    l_, i_, r_ = chains[R.choice(["P-256", "P-256", "RSA", "mixed"])]
    which = R.randrange(3)
    new = mutate((l_, i_, r_)[which]["der"])
    if new == (l_, i_, r_)[which]["der"]: continue
    certs = [l_["der"], i_["der"], r_["der"]]; certs[which] = new
    case(f"damaged {n}", certs[:2], certs[2:], "refused" if which == 0 else "any")
r_ = subprocess.run((RUN.get(target, []) if target else []) + [prog], input="\n".join(ask) + "\n", capture_output=True, text=True, timeout=900)
got = r_.stdout.split(); bad = 0
if len(got) != len(ask) or r_.returncode: print("stopped after", len(got), "of", len(ask), what[min(len(got), len(ask) - 1)], r_.stderr[-500:]); bad = 1
for name, w, g in zip(what, want, got):
    ok = True if w == "any" else int(g) != 0 if w == "refused" else int(g) == w
    if not ok:
        bad += 1
        if bad < 15: print("BAD", name, "got", g, "want", w)
print(f"{len(got)} cases, {bad} wrong"); sys.exit(bad > 0)
