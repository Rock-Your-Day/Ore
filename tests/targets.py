"""The targets that can be run on this machine, and the command that goes in front of a program for each of them."""
RUN = {"x86_avx512 linux": [], "x86_avx2 linux": [], "arm64 linux": ["qemu-aarch64", "-cpu", "max"], "riscv64 linux": ["qemu-riscv64", "-cpu", "sifive-u54"]}
if "avx512f" not in open("/proc/cpuinfo").read(): del RUN["x86_avx512 linux"]
