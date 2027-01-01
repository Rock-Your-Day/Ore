#!/usr/bin/env python3
"""Folder listings compared with what Python sees, on every target that can run here: an empty folder, 10,000 files,
names with spaces and non-English letters, a name that is not text, links and pipes, a missing folder, a file, and a
folder that changes while it is read. Usage: tests/folders.py [target ...]"""
import os, shutil, subprocess, sys, tempfile, threading, time
from targets import RUN as T
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); tmp = tempfile.mkdtemp(); fails = 0
def ok(good, what, got=""):
    global fails
    print(("ok  " if good else "BAD ") + what + ("" if good else f"\n{got}")); fails += not good
def touch(path): open(path, "wb").close()
def want(path):
    try:
        with os.scandir(os.fsencode(path)) as found: entries = list(found)
    except FileNotFoundError: return b"-2 0\n"
    except NotADirectoryError: return b"-20 0\n"
    def kind(e): return b"folder" if e.is_dir(follow_symlinks=False) else b"file" if e.is_file(follow_symlinks=False) else b"other"
    return b"0 %d\n" % len(entries) + b"".join(b"%s %s\n" % (kind(e), e.name) for e in sorted(entries, key=lambda e: e.name))
def setup(d, windows, through_links):
    """the folders of one run; windows leaves out what Windows does not have. Returns the names to list and notes"""
    os.makedirs(f"{d}/empty"); os.makedirs(f"{d}/many"); os.makedirs(f"{d}/names/inner"); os.makedirs(f"{d}/odd"); notes = []
    for i in range(10000): touch(f"{d}/many/{i:05d}" + "x" * (i % 40))
    for n in ["a file", "two  spaces", "-dash", "Zebra", "apple", "é", "Ünïcode.txt", "日本語", "Ω and ω", "face \U0001F600", "x" * 200, "inner/deep"]: touch(f"{d}/names/{n}")
    asked = ["empty", "many", "names", "names/inner", "names/nothing", "nothing/at/all", "names/apple"]
    touch(f"{d}/odd/plain"); os.makedirs(f"{d}/odd/folder")
    if not windows:
        os.symlink("plain", f"{d}/odd/link to a file"); os.symlink("folder", f"{d}/odd/link to a folder"); os.symlink("nowhere", f"{d}/odd/broken link"); os.mkfifo(f"{d}/odd/pipe")
        if through_links: asked += ["odd/link to a folder", "odd/link to a file"]
        try: touch(os.fsencode(f"{d}/odd/") + b"not text \xff\xfe")
        except OSError: notes.append("this file system takes no names that are not text")
    return asked + ["odd"], notes
def churn(folder, stop):
    """files come, are renamed and go all the time; each stays for a while, as some hosts look twice"""
    i = 0; live = []
    while not stop.is_set():
        for k in range(i, i + 10): touch(f"{folder}/new-{k}")
        for k in range(i, i + 5): os.rename(f"{folder}/new-{k}", f"{folder}/moved-{k}")
        live.append([f"{folder}/{'moved' if k < i + 5 else 'new'}-{k}" for k in range(i, i + 10)]); i += 10
        if len(live) > 30:
            for f in live.pop(0): os.remove(f)
        time.sleep(0.01)
targets = sys.argv[1:] or [t for t in T]
for t in targets:
    name = t.replace(" ", "-"); d = f"{tmp}/{name}"; exe = f"{tmp}/list-{name}"; windows = t.endswith("windows")
    env = dict(os.environ, LANG="C.UTF-8", LC_ALL="C.UTF-8") if windows else None        # Wine reads names in this encoding
    subprocess.run([root + "/tools/ore", "build", "-t", t, "-o", exe, root + "/tests/folders/list.ore"], check=True)
    def run(*a): return subprocess.run(T[t] + [exe, *a], capture_output=True, timeout=600, cwd=d, env=env)
    os.makedirs(d); asked, notes = setup(d, windows, not t.startswith("wasm"))     # Node before 20 cannot follow a link there
    for a in asked:
        r = run(a); out = r.stdout.replace(b"\r", b""); w = want(f"{d}/{a}")
        if out != w:
            g, w_ = out.split(b"\n"), w.split(b"\n"); at = next((i for i, (x, y) in enumerate(zip(g, w_)) if x != y), min(len(g), len(w_)))
            ok(False, f"{t}: {a}", f"exit {r.returncode} {r.stderr[-300:]!r}; {len(g)} lines, want {len(w_)}; first other line {at}: {g[at:at + 3]!r}, want {w_[at:at + 3]!r}")
        else: ok(True, f"{t}: {a}: {w.split(b'\n')[0].decode()}")
    os.makedirs(f"{d}/busy")
    for i in range(3000): touch(f"{d}/busy/stay-{i}")
    stop = threading.Event(); other = threading.Thread(target=churn, args=(f"{d}/busy", stop)); other.start()
    try: r = run("--changing", "busy", "3000", "60")
    finally: stop.set(); other.join()
    ok(r.stdout.replace(b"\r", b"") == b"wrong 0\nothers 1\n", f"{t}: 60 listings of a folder that changes meanwhile", f"{r.stdout!r} {r.stderr[-300:]!r}")
    for n in notes: print(f"--  {t}: {n}")
shutil.rmtree(tmp)
print(f"{fails} failures"); sys.exit(fails > 0)
