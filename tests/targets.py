"""The targets that can be run on this machine, and the command that goes in front of a program for each of them."""
import os, shutil
RUN = {"x86_avx512 linux": [], "x86_avx2 linux": [], "x86_sse2 linux": ["qemu-x86_64", "-cpu", "qemu64,-sse3,-cx16,-svm"], "arm64 linux": ["qemu-aarch64", "-cpu", "max"], "riscv64 linux": ["qemu-riscv64", "-cpu", "sifive-u54"],
       "wasm wasi": ["node", os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/tools/wasm.mjs"]}
# Windows programs run in Wine, if it is there. (Ubuntu's Wine needs the folder /run/user/NUMBER.)
if shutil.which("wine"):
    import subprocess
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["wineserver", "-p30"], **quiet); subprocess.run(["wine", "cmd", "/c", "exit"], **quiet)       # stays for a while: its start takes seconds
    RUN.update({t + " windows": ["env", "WINEDEBUG=-all", "wine"] for t in ["x86_sse2", "x86_avx2", "x86_avx512"]})
if "avx512f" not in open("/proc/cpuinfo").read(): [RUN.pop("x86_avx512 " + o, 0) for o in ["linux", "windows"]]
