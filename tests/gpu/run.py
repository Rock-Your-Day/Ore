#!/usr/bin/env python3
"""Runs each kernel on the CPU and through Vulkan and compares the results bit for bit."""
import os, subprocess, sys, tempfile
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here))
t = tempfile.mkdtemp() + "/"; ore = root + "/tools/ore"; rng = np.random.default_rng(1)
subprocess.run(["cc", "-O2", "-o", t + "vk", here + "/vk_run.c", "-lvulkan"], check=True)
subprocess.run([ore, "build", "-t", "spirv", "-o", t + "k.spv", here + "/kernels.ore"], check=True)
subprocess.run(["spirv-val", "--target-env", "vulkan1.2", t + "k.spv"], check=True); print("ok  spirv-val")
subprocess.run([ore, "build", "-o", t + "cpu", here + "/kernels.ore", here + "/cpu.ore"], check=True)
bad = 0
def go(num, name, k, n, items, arrays):
    global bad
    head = np.array([num, k, n, items] + [len(a) for a in arrays], np.int64)
    cpu = subprocess.run([t + "cpu"], input=head.tobytes() + b"".join(a.tobytes() for a in arrays), stdout=subprocess.PIPE, check=True).stdout
    args = []
    for i, a in enumerate(arrays): a.tofile(f"{t}{i}.bin"); args.append(f"s:{t}{i}.bin:{a.itemsize}")
    r = subprocess.run([t + "vk", t + "k.spv", name, str(items)] + args + [f"i:{k}", f"i:{n}"], capture_output=True, text=True)
    if r.returncode: print("BAD", name, r.stdout, r.stderr); bad = 1; return
    gpu = b"".join(open(f"{t}{i}.bin", "rb").read() for i in range(len(arrays)))
    same = gpu == cpu; bad |= not same
    print("ok " if same else "BAD", f"{name}: {items} items, {len(cpu)} bytes", "identical" if same else "DIFFER", "|", r.stderr.strip().replace("\n", ", "))
f = lambda n: rng.standard_normal(n).astype(np.float32)
go(0, "matmul", 96, 128, 200 * 128, [np.zeros(200 * 128, np.float32), f(200 * 96), f(96 * 128)])
go(1, "vector", 0, 0, 4096, [np.zeros(4096, np.float32), f(4096), f(4096)])
b = rng.integers(0, 256, 6000).astype(np.uint8)
go(2, "integers", 0, 0, 3000, [np.zeros(3000, np.int64), b, np.zeros(3000, np.int32)])
np.zeros(3000, np.int64).tofile(t + "0.bin"); b.tofile(t + "1.bin")
r = subprocess.run([t + "vk", t + "k.spv", "faulty", "3000", f"s:{t}0.bin:8", f"s:{t}1.bin:1", "i:0", "i:0"], capture_output=True, text=True)
ok = r.returncode == 134 and "index out of bounds" in r.stdout; bad |= not ok
print("ok " if ok else "BAD", "out-of-bounds read on the GPU is caught:", r.stdout.strip())
sys.exit(1 if bad else 0)
