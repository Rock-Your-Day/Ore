#!/usr/bin/env python3
"""Packs the compilers that ./bootstrap.sh --hosts built into one download for each system, each with the libraries,
tools/ore, the examples and the specification. The same sources give the same compilers, byte for byte, and on one
machine the same packages.  package.py VERSION DIRECTORY        VERSION: v1.2.3, v1.2.3-suffix or dev"""
import gzip, hashlib, io, os, re, sys, tarfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOSTS = {"linux-x86_64": "orec", "linux-arm64": "orec-arm64", "macos-arm64": "orec-macos"}       # as tools/ore looks for them
SHARED = ["tools/ore", "tools/wasm.mjs", "lib", "examples", "docs/SPEC.md", "README.md", "LICENSE", "NOTICE"]
if len(sys.argv) != 3 or not re.fullmatch(r"dev|v\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?", sys.argv[1]): sys.exit(__doc__)
version, out = sys.argv[1], sys.argv[2]
def read(path):
    with open(os.path.join(root, path), "rb") as f: return f.read()
def below(path):
    if os.path.isfile(os.path.join(root, path)): return [path]
    return sorted(os.path.relpath(os.path.join(d, f), root) for d, _, names in os.walk(os.path.join(root, path)) for f in names if not f.startswith("."))
missing = [c for c in HOSTS.values() if not os.path.isfile(os.path.join(root, "build", c))]
if missing: sys.exit(f"package: build/{', build/'.join(missing)} missing; run ./bootstrap.sh --hosts first")
os.makedirs(out, exist_ok=True); sums = []; compilers = []
shared = [(p, read(p), 0o755 if p == "tools/ore" else 0o644) for top in SHARED for p in below(top)]
for host, compiler in HOSTS.items():
    program = read(f"build/{compiler}"); compilers.append(f"{hashlib.sha256(program).hexdigest()}  {compiler}\n")
    entries = [("VERSION", f"{version}\n".encode(), 0o644), (f"build/{compiler}", program, 0o755)] + shared
    packed = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=packed, mtime=0) as z, tarfile.open(fileobj=z, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for name, data, mode in sorted(entries):
            info = tarfile.TarInfo(name); info.size = len(data); info.mode = mode       # no times, no owners: nothing of this machine
            tar.addfile(info, io.BytesIO(data))
    name = f"ore-{host}.tar.gz"
    with open(os.path.join(out, name), "wb") as f: f.write(packed.getvalue())
    sums.append(f"{hashlib.sha256(packed.getvalue()).hexdigest()}  {name}\n")
    print(f"{name}  {len(packed.getvalue())} bytes, {len(entries)} files")
with open(os.path.join(out, "SHA256SUMS"), "w") as f: f.write("".join(sums))
with open(os.path.join(out, "compilers.sha256"), "w") as f: f.write("".join(compilers))
