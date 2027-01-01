#!/usr/bin/env python3
"""install.sh with the packages of tools/package.py, on this machine: install, run programs, build for other systems,
install again, update, a new version that does not run, and everything it has to refuse.  install.py DIRECTORY_OF_PACKAGES VERSION"""
import glob, hashlib, os, platform, shutil, subprocess, sys, tarfile, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) != 3: sys.exit(__doc__)
dist, version = os.path.abspath(sys.argv[1]), sys.argv[2]
host = {("Linux", "x86_64"): "linux-x86_64", ("Linux", "aarch64"): "linux-arm64", ("Darwin", "arm64"): "macos-arm64"}[(platform.system(), platform.machine())]
T = tempfile.mkdtemp(); bad = 0; n = 0
def check(name, ok, info=""):
    global bad, n; n += 1; bad += not ok; print("ok  " if ok else "FAIL", name, "" if ok else str(info)[:800], flush=True)
def run(*cmd, **kw): return subprocess.run(list(cmd), capture_output=True, text=True, timeout=300, **kw)
def install(home, source=dist, piped=False, **env):
    env = {**os.environ, "ORE_HOME": home, "ORE_RELEASE_URL": "file://" + source, **env}
    if piped: return run("sh", env=env, input=open(root + "/install.sh").read())          # as "curl ... | sh" does
    return run("sh", root + "/install.sh", env=env, stdin=subprocess.DEVNULL)

home = f"{T}/home/.ore"
r = install(home, piped=True)
check("install, with the script on standard input", r.returncode == 0 and "hello from ore\n" in r.stdout and f"Ore {version} is installed in {home}" in r.stdout, (r.returncode, r.stdout, r.stderr))
if bad: sys.exit(1)                       # nothing else can be tried
ore = home + "/tools/ore"
r = run("sh", "-c", "ore version", env={**os.environ, "PATH": f"{home}/tools:{os.environ['PATH']}"}, cwd=T)
check("found through PATH, and knows its version", r.stdout == version + "\n", (r.stdout, r.stderr))
for name in ("basics", "match", "parallel", "structs", "sorting", "generics"):
    src = f"{T}/{name}.ore"; shutil.copy(f"{root}/tests/ok/{name}.ore", src)
    want = "".join(l[4:] + "\n" for l in open(src).read().splitlines() if l.startswith("//= "))
    r = run(ore, "run", src, cwd=T, stdin=subprocess.DEVNULL)
    check(f"compiles and runs {name}.ore", want and r.stdout == want, (r.returncode, r.stdout, r.stderr))
examples = [[e] for e in sorted(glob.glob(home + "/examples/*.ore"))] + [sorted(glob.glob(d + "*.ore")) for d in sorted(glob.glob(home + "/examples/*/"))]
for target in ("x86_avx2 linux", "arm64 linux"):
    failed = [e[0] for e in examples if run(ore, "build", "-t", target, "-o", T + "/built", *e).returncode]
    check(f"every example builds for {target} with the packaged libraries", not failed and len(examples) > 8, failed)
def read(path): return open(path, "rb").read()
def write(path, text): open(path, "w").write(text)
def tree(top): return {os.path.relpath(os.path.join(d, f), top): (read(os.path.join(d, f)), os.stat(os.path.join(d, f)).st_mode) for d, _, names in os.walk(top) for f in names}
def release(name, change):
    """Another release: the package unpacked, changed by change(directory), and packed again with its checksum."""
    work, out = f"{T}/{name}.files", f"{T}/{name}"; os.makedirs(out); os.makedirs(work)
    with tarfile.open(f"{dist}/ore-{host}.tar.gz") as t: t.extractall(work, **({"filter": "fully_trusted"} if hasattr(tarfile, "fully_trusted_filter") else {}))
    change(work)
    with tarfile.open(f"{out}/ore-{host}.tar.gz", "w:gz") as t:
        for f in sorted(tree(work)): t.add(f"{work}/{f}", f)
    write(out + "/SHA256SUMS", f"{hashlib.sha256(read(f'{out}/ore-{host}.tar.gz')).hexdigest()}  ore-{host}.tar.gz\n")
    return out
before = tree(home)
r = install(home)
check("install again: the same files", r.returncode == 0 and tree(home) == before, (r.returncode, r.stdout, r.stderr))
write(home + "/mine.txt", "kept"); write(home + "/examples/mine.ore", "kept too"); write(home + "/lib/mine.ore", "and this"); os.makedirs(home + "/examples/more"); write(home + "/examples/more/a.txt", "x")
added = {f: v for f, v in tree(home).items() if f not in before}
r = install(home); after = tree(home)
check("files of mine stay, in its directories too", r.returncode == 0 and len(added) == 4 and after == {**before, **added}, (r.returncode, r.stdout, r.stderr, set(after) ^ set(before)))
# the next release: another version, a changed example and library, a new example, and one that is gone
def newer(d):
    write(d + "/VERSION", "v2099.01.01\n"); write(d + "/examples/new.ore", "// new\n"); os.remove(d + "/examples/README.md"); os.remove(d + "/examples/notes.ore")
    for f in ("examples/hello.ore", "lib/map.ore", "examples/get.ore"): write(f"{d}/{f}", read(f"{d}/{f}").decode() + "// the next version\n")
next_ = release("next", newer); want = tree(T + "/next.files")
def updated(at, mine):
    """The tree that an update must leave: the release, what was added, and changed files under their new names."""
    have = tree(at); have.pop(".ore-installed")
    return {k: v[0] for k, v in have.items()} == {**{k: v[0] for k, v in want.items()}, **mine}
ours = {f: v[0] for f, v in added.items()}
write(home + "/examples/hello.ore", "// my own hello\n"); write(home + "/examples/notes.ore", "// my own notes\n"); write(home + "/examples/new.ore", "// was here first\n")
r = install(home, next_)
check("an update: its files replaced or gone, mine kept, and what I changed is beside the new file", r.returncode == 0 and "Ore v2099.01.01 is installed" in r.stdout and "your version is now examples/hello.ore.mine\n" in r.stdout and
      updated(home, {**ours, "examples/hello.ore.mine": b"// my own hello\n", "examples/notes.ore": b"// my own notes\n", "examples/new.ore.mine": b"// was here first\n"}), (r.returncode, r.stdout, r.stderr, sorted(tree(home))))
write(home + "/examples/hello.ore", "// again\n")
r = install(home, next_)
check("changed a second time: both kept", r.returncode == 0 and read(home + "/examples/hello.ore.mine") == b"// my own hello\n" and read(home + "/examples/hello.ore.mine2") == b"// again\n", (r.returncode, r.stdout, r.stderr))
r = install(home)
check("back to the older version", r.returncode == 0 and run(ore, "version").stdout == version + "\n" and os.path.exists(home + "/examples/README.md"), (r.returncode, r.stdout, r.stderr))
# the first release, v2027.01.01, left an empty list
first = f"{T}/first"; install(first); write(first + "/.ore-installed", ""); write(first + "/lib/mine.ore", "x")
r = install(first, next_); left = {f: v[0] for f, v in tree(first).items() if f in ("examples/README.md", "examples/notes.ore")}
check("an update of the first release", r.returncode == 0 and updated(first, {"lib/mine.ore": b"x", **left}), (r.returncode, r.stdout, r.stderr, sorted(tree(first))))
# a new version that does not work must not cost anybody the old one
compiler = f"build/orec{dict(Linux={'x86_64': '', 'aarch64': '-arm64'}, Darwin={'arm64': '-macos'})[platform.system()][platform.machine()]}"
def crashes(d): write(f"{d}/{compiler}", "#!/bin/sh\nexit 1\n")
def damaged_library(d): write(d + "/lib/rt.ore", "fn nonsense(\n")
for name, change in ("a compiler that fails", crashes), ("a library that does not compile", damaged_library):
    source = release(name.replace(" ", "_"), change); before = tree(home)
    r = install(home, source)
    check(f"an update with {name}: refused, the old version is untouched", r.returncode == 1 and "nothing was changed" in r.stderr and tree(home) == before and "hello from ore\n" in run(ore, "run", home + "/examples/hello.ore").stdout, (r.returncode, r.stdout, r.stderr))
    r = install(T + "/never", source)
    check("the same as a first installation: nothing left behind", r.returncode == 1 and not os.path.exists(T + "/never"), (r.returncode, r.stderr))
check("nothing unfinished is left", not glob.glob(home + "/.new*"), os.listdir(home))
r = run("sh", root + "/install.sh", env={**os.environ, "ORE_HOME": "a place/ore", "ORE_RELEASE_URL": "file://" + dist}, cwd=T, stdin=subprocess.DEVNULL)
check("a relative directory with a space: the line for PATH is complete", r.returncode == 0 and any(f'export PATH="{t}/a place/ore/tools:$PATH"' in r.stdout for t in (T, os.path.realpath(T))), (r.returncode, r.stdout, r.stderr))
other = f"{T}/other"; os.makedirs(other + "/lib"); os.makedirs(other + "/build"); open(other + "/lib/precious", "w").write("data")
r = install(other)
check("a directory that is not mine is left alone", r.returncode == 1 and "was not made by this script" in r.stderr and sorted(os.listdir(other)) == ["build", "lib"] and open(other + "/lib/precious").read() == "data", (r.returncode, r.stderr))
os.mkdir(T + "/empty")
check("an empty directory is used", install(T + "/empty").returncode == 0)
open(T + "/afile", "w").write("data")
r = install(T + "/afile")
check("a file in the way is left alone", r.returncode == 1 and open(T + "/afile").read() == "data", (r.returncode, r.stderr))
damaged = f"{T}/damaged"; shutil.copytree(dist, damaged)
with open(f"{damaged}/ore-{host}.tar.gz", "r+b") as f:
    f.seek(5000); b = f.read(1); f.seek(5000); f.write(bytes([b[0] ^ 1]))
r = install(T + "/never", damaged)
check("a changed package: refused, nothing installed", r.returncode == 1 and "does not match its checksum" in r.stderr and not os.path.exists(T + "/never"), (r.returncode, r.stderr))
open(damaged + "/SHA256SUMS", "w").write("")
r = install(T + "/never", damaged)
check("no checksum listed: refused", r.returncode == 1 and "lists no checksum" in r.stderr and not os.path.exists(T + "/never"), (r.returncode, r.stderr))
r = install(T + "/never", T + "/nowhere")
check("nothing to download: an error", r.returncode == 1 and "cannot download" in r.stderr and not os.path.exists(T + "/never"), (r.returncode, r.stderr))
os.mkdir(T + "/fake"); open(T + "/fake/uname", "w").write('#!/bin/sh\ncase $1 in -s) echo Plan9;; *) echo mips;; esac\n'); os.chmod(T + "/fake/uname", 0o755)
r = install(T + "/never", PATH=f"{T}/fake:{os.environ['PATH']}")
check("a system without a package: says so", r.returncode == 1 and "no package for Plan9 on mips" in r.stderr, (r.returncode, r.stderr))
print(f"{n} checks, {bad} failures on {host}"); sys.exit(bad > 0)
