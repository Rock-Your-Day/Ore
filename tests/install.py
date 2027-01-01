#!/usr/bin/env python3
"""install.sh with the packages of tools/package.py, on this machine: install, run programs, build for other systems,
install again, and everything it has to refuse.  install.py DIRECTORY_OF_PACKAGES VERSION"""
import glob, os, platform, re, shutil, subprocess, sys, tempfile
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
for target in ("x86_avx2 linux", "arm64 linux"):
    failed = [e for e in sorted(glob.glob(home + "/examples/*.ore")) if run(ore, "build", "-t", target, "-o", T + "/built", e).returncode]
    check(f"every example builds for {target} with the packaged libraries", not failed and len(glob.glob(home + "/examples/*.ore")) > 3, failed)
open(home + "/mine.txt", "w").write("kept")
r = install(home)
check("install again: replaced, and a file of mine stays", r.returncode == 0 and open(home + "/mine.txt").read() == "kept", (r.returncode, r.stderr))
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
