#!/usr/bin/env python3
"""Boots the model server with no operating system. Takes the arguments of the program, so that the same
checks run against it:  ARCH=x86|arm python3 llm/check_serve.py tests/bare/serve_vm.py MODEL.gguf [KEY.pem]
IMAGE is the bootable file built from llm/serve_main.ore; MEMORY is in MB."""
import ctypes, os, signal, socket, subprocess, sys
model, port = sys.argv[1], int(sys.argv[2]); arch = os.environ.get("ARCH", "x86")
key = sys.argv[5] if len(sys.argv) > 5 else None            # HTTPS: the PEM file is the second disk
if port == 0: s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
q = {"x86": "qemu-system-x86_64 -M microvm,isa-serial=on,acpi=off -cpu max -nodefaults -no-user-config -device isa-debug-exit,iobase=0x501,iosize=1", "arm": "qemu-system-aarch64 -M virt -cpu max -nodefaults"}[arch].split()
q += f"-m {os.environ.get('MEMORY', '1024')} -smp 4 -display none -serial stdio -no-reboot -global virtio-mmio.force-legacy=false".split()
disks = [model] + ([key] if key else [])
# QEMU puts the first device of its ARM machine at the highest address, so the last one becomes /dev/vda
for i, d in enumerate(disks if arch == "x86" else disks[::-1]): q += f"-drive file={d},format=raw,if=none,id=d{i},readonly=on -device virtio-blk-device,drive=d{i}".split()
q += f"-netdev user,id=n0,hostfwd=tcp:127.0.0.1:{port}-:80 -device virtio-net-device,netdev=n0 -kernel".split() + [os.environ["IMAGE"], "-append", "ip=10.0.2.15::10.0.2.2:255.255.255.0 -- /dev/vda 80 " + (sys.argv[3] if len(sys.argv) > 3 else "1024") + " 0.0.0.0" + (" /dev/vdb" if key else "")]
# the machine ends with this script, whatever ends it
p = subprocess.Popen(q, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True, preexec_fn=lambda: ctypes.CDLL(None).prctl(1, signal.SIGKILL))
for l in p.stdout: print(l.strip().replace("0.0.0.0:80", f"127.0.0.1:{port}"), flush=True)
