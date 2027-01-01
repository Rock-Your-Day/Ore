"""The targets that can be run on this machine, and the command that goes in front of a program for each of them."""
import os, shutil, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
if sys.platform == "darwin":
    RUN = {"wasm wasi": ["node", os.path.dirname(here) + "/tools/wasm.mjs"]}
    if os.uname().machine == "arm64": RUN["arm64 macos"] = []
else:
    RUN = {"x86_avx512 linux": [], "x86_avx2 linux": [], "x86_sse2 linux": ["qemu-x86_64", "-cpu", "qemu64,-sse3,-cx16,-svm"], "arm64 linux": ["qemu-aarch64", "-cpu", "max"], "riscv64 linux": ["qemu-riscv64", "-cpu", "sifive-u54"],
           "wasm wasi": ["node", os.path.dirname(here) + "/tools/wasm.mjs"]}
# Windows programs run in Wine, if it is there. (Ubuntu's Wine needs the folder /run/user/NUMBER.)
if shutil.which("wine"):
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["wineserver", "-p30"], **quiet); subprocess.run(["wine", "cmd", "/c", "exit"], **quiet)       # stays for a while: its start takes seconds
    RUN.update({t + " windows": ["env", "WINEDEBUG=-all", "wine"] for t in ["x86_sse2", "x86_avx2", "x86_avx512"]})
if sys.platform != "darwin" and os.path.exists("/proc/cpuinfo"):
    if "avx512f" not in open("/proc/cpuinfo").read(): [RUN.pop("x86_avx512 " + o, 0) for o in ["linux", "windows"]]
TEST_ENV = {"ORE_TEST_SET": "a value \u00e9", "ORE_TEST_EMPTY": ""}       # for tests/ok/env.ore
def build(src, target, out):
    """makes a program of tests/: "//+ lib/x.ore" in it adds library files, "//$ text" is appended to it as its payload"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); text = open(src).read(); extra = [root + "/" + l[4:] for l in text.splitlines() if l.startswith("//+ ")]
    pay = [l[4:] for l in text.splitlines() if l.startswith("//$ ")]; more = []
    if pay: open(out + ".p", "w").write(pay[0]); more = ["-p", out + ".p"]
    heap = "67108864" if "bare" in target else "268435456"
    return subprocess.run([root + "/tools/ore", "build", "-t", target, "-H", heap] + more + ["-o", out] + extra + [src], capture_output=True, text=True)
