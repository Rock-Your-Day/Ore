#!/usr/bin/env python3
"""install.sh with the packages of tools/package.py, on this machine: install, run programs, build for other systems,
install again, update, a new version that does not run, and everything it has to refuse; then 'ore update' against
releases that a server here offers as GitHub does.  install.py DIRECTORY_OF_PACKAGES VERSION"""
import glob, hashlib, http.server, os, platform, pty, shutil, subprocess, sys, tarfile, tempfile, threading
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
# ---- ore update ----
releases, latest, asked = {}, [None], []          # tag -> directory of its files; the tag that /latest leads to
class Releases(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_HEAD(self): self.answer(False)
    def do_GET(self): self.answer(True)
    def answer(self, body):
        asked.append(self.path); p = self.path.split("/"); data = b""; status = 404
        if self.path == "/latest" and latest[0]: self.send_response(302); self.send_header("Location", "/tag/" + latest[0]); self.send_header("Content-Length", "0"); self.end_headers(); return
        if len(p) == 3 and p[1] == "tag": status = 200
        elif len(p) == 4 and p[1] == "download" and p[2] in releases and os.path.isfile(f"{releases[p[2]]}/{p[3]}"): status, data = 200, read(f"{releases[p[2]]}/{p[3]}")
        self.send_response(status); self.send_header("Content-Length", str(len(data))); self.end_headers()
        if body: self.wfile.write(data)
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Releases); threading.Thread(target=server.serve_forever, daemon=True).start()
web = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy", "ore_release_url", "ore_version", "ore_home")}
web["ORE_RELEASES"] = f"http://127.0.0.1:{server.server_port}"
def offer(tag, change=lambda d: None):
    def make(d): write(d + "/VERSION", tag + "\n"); change(d)
    releases[tag] = release("tag-" + tag, make)
def installed(tag, where):
    r = install(where, releases[tag]); assert r.returncode == 0, r.stderr
    return where + "/tools/ore"
def update(ore_, *a): asked.clear(); return run(ore_, "update", *a, env=web, cwd=T, stdin=subprocess.DEVNULL)
def answered(ore_, answer, *a):
    """ore update at a terminal, where somebody types 'answer'"""
    asked.clear(); here, there = pty.openpty()
    p = subprocess.Popen([ore_, "update", *a], stdin=there, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=web, cwd=T); os.close(there)
    os.write(here, answer.encode()); out = p.communicate(timeout=300)[0]; os.close(here); return p.returncode, out
def version_of(ore_): return run(ore_, "version").stdout
V1, V2, V3 = "v2099.01.02", "v2099.01.02.2", "v2099.02.01"
for tag in (V1, V2, V3): offer(tag)
def source_copy(d):
    os.makedirs(d + "/tools"); shutil.copy(root + "/tools/ore", d + "/tools/ore"); return d + "/tools/ore"
built = source_copy(f"{T}/from-source"); latest[0] = V3
for a in ([], [V2], ["-y"]):
    r = update(built, *a)
    check(f"built from source: update {' '.join(a)} says there are none, and asks nobody", (r.returncode, r.stdout, asked) == (0, "No updates: this copy of Ore was compiled from source.\n", []), (r.returncode, r.stdout, r.stderr, asked))
# which is newer: only VERSION differs, and nothing is asked at a terminal
looker = installed(V1, f"{T}/looker")
for have, newest_, says in ((V1, V1, "latest"), (V1, V2, "available"), (V2, V1, "newer"), (V2, V3, "available"), ("v2099.12.31", "v2100.01.01", "available"),
                            ("v2099.01.02.9", "v2099.01.02.10", "available"), (V1 + "-rc1", V1, "available"), ("v2099.01.03-rc1", V1, "newer"), (V2 + "-rc1", V1, "newer")):
    write(f"{T}/looker/VERSION", have + "\n"); latest[0] = newest_; r = update(looker)
    want_ = {"latest": f"You are running the latest version, {have}.\n", "newer": f"You are running {have}, which is newer than the latest release, {newest_}.\n",
             "available": f"You are running {have}. {newest_} is available.\nNothing was changed. To do it without being asked: ore update -y\n"}[says]
    check(f"running {have}, latest {newest_}: {says}", (r.returncode, r.stdout, asked) == (0, want_, ["/latest", "/tag/" + newest_]), (r.returncode, r.stdout, r.stderr, asked))
mine_ = f"{T}/updating"; ore_ = installed(V1, mine_); write(mine_ + "/lib/mine.ore", "kept"); latest[0] = V2
before = tree(mine_)
for typed in ("n\n", "\n", "no thanks\n"):
    code, out = answered(ore_, typed)
    check(f"asked, and answered {typed!r}: nothing changes", code == 0 and "Update? [y/N] " in out and "Nothing was changed." in out and tree(mine_) == before, (code, out))
code, out = answered(ore_, "y\n")
check("asked, and answered y: updated, my file kept", code == 0 and "Update? [y/N] " in out and f"Ore {V2} is installed" in out and version_of(ore_) == V2 + "\n" and read(mine_ + "/lib/mine.ore") == b"kept", (code, out))
latest[0] = V3; r = update(ore_, "-y")
check("-y updates without asking", r.returncode == 0 and "Update?" not in r.stdout and f"Ore {V3} is installed" in r.stdout and version_of(ore_) == V3 + "\n", (r.returncode, r.stdout, r.stderr))
check("and then it is the latest", update(ore_).stdout == f"You are running the latest version, {V3}.\n")
before = tree(mine_)
r = update(ore_, V1)
check("an older one by name: says so, and changes nothing unasked", r.returncode == 0 and f"{V1} is older than {V3}" in r.stdout and f"ore update -y {V1}\n" in r.stdout and tree(mine_) == before, (r.returncode, r.stdout, r.stderr))
code, out = answered(ore_, "y\n", V1)
check("goes back after y", code == 0 and "Go back? [y/N] " in out and version_of(ore_) == V1 + "\n", (code, out))
r = update(ore_, V3[1:])
check("a newer one by name, without the v and without a question", r.returncode == 0 and "?" not in r.stdout and version_of(ore_) == V3 + "\n", (r.returncode, r.stdout, r.stderr))
r = update(ore_, "-y", V2)
check("-y goes back without asking", r.returncode == 0 and version_of(ore_) == V2 + "\n", (r.returncode, r.stdout, r.stderr))
check("the one that is installed already", update(ore_, V2).stdout == f"You are running {V2} already.\n" and asked == [])
before = tree(mine_)
r = update(ore_, "v2099.03.03")
check("a release that there is not: an error", r.returncode == 1 and "there is no release v2099.03.03" in r.stderr and tree(mine_) == before, (r.returncode, r.stdout, r.stderr))
for a, says in (["newest"], "is not a version"), (["v2099.1.2"], "is not a version"), (["v2099.01.02/../x"], "is not a version"), (["v2099.01.02\nv2099.01.02"], "is not a version"), ([V1, V3], "takes one version"), (["--force"], "takes -y and a version"):
    r = update(ore_, *a)
    check(f"update {a!r} is refused", r.returncode == 1 and says in r.stderr and asked == [] and tree(mine_) == before, (r.returncode, r.stdout, r.stderr, asked))
latest[0] = None; r = update(ore_)
check("no latest release to be found: an error", r.returncode == 1 and "cannot find out the newest release" in r.stderr and tree(mine_) == before, (r.returncode, r.stdout, r.stderr))
offer("v2099.04.04", crashes); latest[0] = "v2099.04.04"; r = update(ore_, "-y")
check("an update to a version that does not run: refused, the old one stays", r.returncode == 1 and "nothing was changed" in r.stderr and tree(mine_) == before, (r.returncode, r.stdout, r.stderr))
# a development build has no newer or older
offer("dev"); ore_ = installed("dev", f"{T}/dev-build"); latest[0] = V3
r = update(ore_)
check("a development build: says so, and asks nobody", r.returncode == 0 and "This is a development build" in r.stdout and asked == [], (r.returncode, r.stdout, r.stderr, asked))
r = update(ore_, V1)
check("and a release by name replaces it", r.returncode == 0 and version_of(ore_) == V1 + "\n", (r.returncode, r.stdout, r.stderr))
# unpacked by hand: install.sh must not write into such a directory
by_hand = f"{T}/by-hand"; os.makedirs(by_hand)
with tarfile.open(f"{releases[V1]}/ore-{host}.tar.gz") as t: t.extractall(by_hand, **({"filter": "fully_trusted"} if hasattr(tarfile, "fully_trusted_filter") else {}))
latest[0] = V3; before = tree(by_hand); r = update(by_hand + "/tools/ore", "-y")
check("unpacked by hand: told how to install, nothing changed", r.returncode == 1 and f"{V3} is available" in r.stdout and "unpacked by hand" in r.stderr and f"ORE_VERSION={V3} sh" in r.stderr and tree(by_hand) == before, (r.returncode, r.stdout, r.stderr))
server.shutdown()
print(f"{n} checks, {bad} failures on {host}"); sys.exit(bad > 0)
