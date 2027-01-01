#!/usr/bin/env python3
"""Whether the files of a release are what this source builds: the checksums, the version in each package, each compiler
the same bytes as ./bootstrap.sh --hosts made here, each other file the same as here, and packing again the same bytes.
release.py DIRECTORY VERSION, after ./bootstrap.sh --hosts in a checkout of the tag."""
import hashlib, os, subprocess, sys, tarfile, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) != 3: sys.exit(__doc__)
dist, version = sys.argv[1], sys.argv[2]
HOSTS = {"linux-x86_64": "orec", "linux-arm64": "orec-arm64", "macos-arm64": "orec-macos"}
bad = 0; n = 0
def check(name, ok, info=""):
    global bad, n; n += 1; bad += not ok; print("ok  " if ok else "FAIL", name, "" if ok else str(info)[:800], flush=True)
def read(*path):
    with open(os.path.join(*path), "rb") as f: return f.read()
def sha(data): return hashlib.sha256(data).hexdigest()
def sums(name): return dict(reversed(l.split()) for l in read(dist, name).decode().splitlines())

# what may be the name of a release
for name, is_one in (("v2027.01.31", True), ("v2027.01.31.2", True), ("v2027.01.31-rc1", True), ("v2024.02.29", True), ("dev", True),
                     ("v2027.02.29", False), ("v2027.13.01", False), ("v2027.1.31", False), ("v2027.01.31.0", False), ("2027.01.31", False),
                     ("v2027-01-31", False), ("v0.1.0", False), ("v2027.01.31 x", False), ("v2027.01.31-", False)):
    r = subprocess.run([sys.executable, f"{root}/tools/package.py", "--check", name], capture_output=True)
    check(f"{name!r} is {'a' if is_one else 'no'} version", (r.returncode == 0) == is_one, r.stderr)
wanted = sorted(f"ore-{h}.tar.gz" for h in HOSTS) + ["SHA256SUMS", "compilers.sha256"]
check("exactly the files of a release", sorted(os.listdir(dist)) == sorted(wanted), sorted(os.listdir(dist)))
listed = sums("SHA256SUMS")
check("every package has its checksum", listed == {f"ore-{h}.tar.gz": sha(read(dist, f"ore-{h}.tar.gz")) for h in HOSTS}, listed)
built = {c: read(root, "build", c) for c in HOSTS.values()}
check("the listed compilers are the ones this source builds", sums("compilers.sha256") == {c: sha(b) for c, b in built.items()}, sums("compilers.sha256"))
for host, compiler in HOSTS.items():
    with tarfile.open(os.path.join(dist, f"ore-{host}.tar.gz")) as tar:
        files = {m.name: tar.extractfile(m).read() for m in tar.getmembers()}
    check(f"{host}: says {version}", files.get("VERSION") == f"{version}\n".encode(), files.get("VERSION"))
    check(f"{host}: its compiler is the one this source builds", files.get(f"build/{compiler}") == built[compiler])
    differ = [p for p, data in files.items() if p != "VERSION" and not p.startswith("build/") and data != read(root, p)]
    check(f"{host}: every other file is the one of this source", not differ and {"tools/ore", "install.sh", "lib/rt.ore", "docs/SPEC.md", "LICENSE", "NOTICE"} <= set(files), differ)
again = tempfile.mkdtemp()
subprocess.run([sys.executable, f"{root}/tools/package.py", version, again], check=True, capture_output=True)
check("packing this source again gives the same bytes", all(read(again, f) == read(dist, f) for f in wanted))
print(f"{n} checks, {bad} failures"); sys.exit(bad > 0)
