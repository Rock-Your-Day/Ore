"""The targets that can be run on this machine, and the command that goes in front of a program for each of them."""
import os
RUN = {"x86_avx512 linux": [], "x86_avx2 linux": [], "arm64 linux": ["qemu-aarch64", "-cpu", "max"], "riscv64 linux": ["qemu-riscv64", "-cpu", "sifive-u54"],
       "wasm wasi": ["node", os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/tools/wasm.mjs"]}
if "avx512f" not in open("/proc/cpuinfo").read(): del RUN["x86_avx512 linux"]
