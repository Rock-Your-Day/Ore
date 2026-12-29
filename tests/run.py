#!/usr/bin/env python3
"""Runs every program in tests/ok on every target and checks every program in tests/bad fails
with the expected error or trap. Usage: tests/run.py [target ...]"""
import concurrent.futures as cf, glob, os, re, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
avx512 = "avx512f" in open("/proc/cpuinfo").read()
X86BARE = "qemu-system-x86_64 -M microvm,isa-serial=on,acpi=off -cpu max -m 256 -smp 4 -nodefaults -no-user-config -display none -serial stdio -no-reboot -device isa-debug-exit,iobase=0x501,iosize=1 -kernel".split()
ARMBARE = "qemu-system-aarch64 -M virt -cpu max -m 256 -smp 4 -nodefaults -display none -serial stdio -no-reboot -kernel".split()
T = {"x86_avx512 linux": [], "x86_avx2 linux": [], "arm64 linux": ["qemu-aarch64", "-cpu", "max"],
     "x86_avx2 bare": X86BARE, "arm64 bare": ARMBARE}
if not avx512: del T["x86_avx512 linux"]
want = sys.argv[1:] or list(T)
tmp = tempfile.mkdtemp()
def build(src, target, out):
    # "//+ lib/x.ore" adds library files, "//$ text" is appended to the program as its payload
    text = open(src).read(); extra = [root + "/" + l[4:] for l in text.splitlines() if l.startswith("//+ ")]
    pay = [l[4:] for l in text.splitlines() if l.startswith("//$ ")]; more = []
    if pay: open(out + ".p", "w").write(pay[0]); more = ["-p", out + ".p"]
    heap = "67108864" if "bare" in target else "268435456"
    return subprocess.run([root + "/tools/ore", "build", "-t", target, "-H", heap] + more + ["-o", out] + extra + [src], capture_output=True, text=True)
def job(a):
    src, target = a
    text = open(src).read(); out = f"{tmp}/{os.path.basename(src)}-{target.replace(' ', '-')}"
    exp = "".join(l[4:] + "\n" for l in text.splitlines() if l.startswith("//= "))
    bad = re.findall(r"^//! (.*)$", text, re.M)
    b = build(src, target, out)
    if bad and bad[0].startswith("E"):
        ok = b.returncode == 1 and re.search(rf": {bad[0]} ", b.stderr) is not None
        return ok, src, target, b.stderr or "(compiled)"
    if b.returncode: return False, src, target, b.stderr
    r = subprocess.run(T[target] + [out], capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
    so = r.stdout.decode(errors="replace").replace("\r", ""); se = r.stderr.decode(errors="replace")
    os.remove(out)
    if bad: return bad[0] in se + so, src, target, so + se
    return so == exp, src, target, f"--- got\n{so}{se}--- want\n{exp}"
jobs = [(s, t) for t in want for s in sorted(glob.glob(root + "/tests/ok/*.ore"))]
jobs += [(s, t) for t in want if "bare" in t for s in sorted(glob.glob(root + "/tests/bare/*.ore"))]
jobs += [(s, want[0]) for s in sorted(glob.glob(root + "/tests/bad/*.ore"))]
fails = 0
with cf.ThreadPoolExecutor(os.cpu_count()) as ex:
    for ok, s, t, msg in ex.map(job, jobs):
        if not ok: fails += 1; print(f"FAIL {os.path.relpath(s, root)} [{t}]\n{msg}")
print(f"{len(jobs) - fails}/{len(jobs)} passed"); sys.exit(fails > 0)
