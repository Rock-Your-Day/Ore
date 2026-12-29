#!/usr/bin/env python3
"""Plants changes in the toolchain and checks that none of them leads to a different compiler
without ./bootstrap.sh --cross noticing. Usage: tests/tamper.py [mutations per stage]"""
import concurrent.futures as cf, hashlib, os, random, re, shutil, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
tmp = tempfile.mkdtemp(); rng = random.Random(1); bad = 0
def report(ok, what):
    global bad; bad += not ok; print("ok " if ok else "BAD", what)
def copy(name):
    d = f"{tmp}/{name}"; os.mkdir(d)
    for x in ("boot", "compiler", "lib", "tools", "bootstrap.sh"): (shutil.copytree if os.path.isdir(f"{root}/{x}") else shutil.copy)(f"{root}/{x}", f"{d}/{x}")
    return d
def build(d, env={}):
    """returns the hash of the finished compiler, or None if the bootstrap refused"""
    try: r = subprocess.run(["prlimit", "--cpu=5", "--fsize=50000000", "--as=2000000000", "sh", "bootstrap.sh", "--cross"], cwd=d, capture_output=True, timeout=30, stdin=subprocess.DEVNULL, env={**os.environ, **env})
    except subprocess.TimeoutExpired: return None
    return hashlib.sha256(open(d + "/build/orec", "rb").read()).hexdigest() if r.returncode == 0 else None

# the seed must be what its commented source says, according to a decoder that is not the seed
text = re.sub(r"[;#].*", "", open(root + "/boot/hex0.hex").read())
report(bytes.fromhex("".join(text.split())) == open(root + "/boot/hex0.seed", "rb").read(), "seed equals its commented hex, decoded by Python")
good = build(copy("good")); report(good is not None, f"clean build {good}")

def mutate(job):
    kind, i, pos, bit = job; d = copy(f"{kind}{i}")
    if kind == "seed":
        p = d + "/boot/hex0.seed"; b = bytearray(open(p, "rb").read()); b[pos % len(b)] ^= bit; open(p, "wb").write(b)
    elif kind == "stage1":
        # one hex digit of the assembler
        p = d + "/boot/stage1.hex"; s = open(p).read(); spots = [m.start() for l in re.finditer(r"^[^;#\n]*", s, re.M) for m in re.finditer(r"[0-9A-Fa-f]", l[0]) for m in [type("P", (), {"start": lambda self=None, a=l.start() + m.start(): a})()]]
        at = spots[pos % len(spots)]; s = s[:at] + format(int(s[at], 16) ^ (bit % 15 + 1), "X") + s[at + 1:]; open(p, "w").write(s)
    else:
        # one bit of the finished small compiler, as if the assembler had been subverted
        p = d + "/bootstrap.sh"; s = open(p).read(); a = "chmod +x $b/stage2\n"; assert a in s
        size = os.path.getsize(f"{tmp}/good/build/stage2")
        s = s.replace(a, a + f"python3 -c \"p='$b/stage2'; b=bytearray(open(p,'rb').read()); b[{pos % size}]^={bit}; open(p,'wb').write(b)\"\n"); open(p, "w").write(s)
    h = build(d); shutil.rmtree(d); return kind, h
jobs = [(k, i, rng.randrange(10**9), 1 << rng.randrange(8)) for k in ("seed", "stage1", "stage2") for i in range(n)]
res = {}
with cf.ThreadPoolExecutor(3) as ex:
    for kind, h in ex.map(mutate, jobs): res.setdefault(kind, []).append(h)
for k, v in res.items():
    refused, same = v.count(None), v.count(good); report(refused + same == len(v), f"{len(v)} corruptions of {k}: {refused} refused, {same} harmless (same final compiler), {len(v) - refused - same} UNNOTICED")

# a C compiler that quietly changes one constant of what it compiles
d = copy("cc"); open(d + "/evilcc", "w").write("#!/bin/sh\nfor f; do case $f in *.c) sed -i 's/4194304/4194305/' \"$f\";; esac; done\nexec cc \"$@\"\n"); os.chmod(d + "/evilcc", 0o755)
report(build(d, {"CC": d + "/evilcc"}) is None, "a subverted C compiler is noticed")
shutil.rmtree(tmp); sys.exit(1 if bad else 0)
