#!/usr/bin/env python3
"""Packs the compilers that ./bootstrap.sh --hosts built into one download for each system, each with the libraries,
tools/ore, the examples and the specification. The same sources give the same compilers, byte for byte, and on one
machine the same packages.  package.py VERSION DIRECTORY
                            package.py --check VERSION      only says whether it is a version
A version is the day of the release: v2027.01.31, then v2027.01.31.2 for a second one that day, with -rc1 or the like
behind it for a pre-release; or dev."""
import datetime, gzip, hashlib, io, os, re, sys, tarfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOSTS = {"linux-x86_64": "orec", "linux-arm64": "orec-arm64", "macos-arm64": "orec-macos"}       # as tools/ore looks for them
SHARED = ["tools/ore", "tools/wasm.mjs", "install.sh", "lib", "examples", "docs/SPEC.md", "README.md", "LICENSE", "NOTICE"]      # install.sh: ore update
def is_version(v):
    m = re.fullmatch(r"v(\d{4})\.(\d\d)\.(\d\d)(\.[1-9]\d*)?(-[0-9A-Za-z.]+)?", v, re.ASCII)
    if not m: return v == "dev"
    try: datetime.date(int(m[1]), int(m[2]), int(m[3]))          # a day that there is
    except ValueError: return False
    return True
if len(sys.argv) == 3 and sys.argv[1] == "--check": sys.exit(0 if is_version(sys.argv[2]) else f"package: {sys.argv[2]!r} is not a version such as v2027.01.31")
if len(sys.argv) != 3 or not is_version(sys.argv[1]): sys.exit(__doc__)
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
