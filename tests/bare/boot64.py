#!/usr/bin/env python3
"""Checks the 64-bit entry point of bootable x86 images: QEMU starts a small shim that sets up the
state Firecracker documents (long mode, 1 GB mapped, stack at 0x8ff0) and jumps to the ELF entry."""
import os, struct, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); t = tempfile.mkdtemp()
# 32-bit code that builds page tables at 0x9000, enters long mode and jumps to the address in its last 4 bytes
SHIM = bytes.fromhex("""
c7050090000003a00000c7050490000000000000c70500a0000003b00000c70504a0000000000000b88300000031c98904cd
00b00000c704cd04b000000000000005000020004181f90002000075e0b8009000000f22d8b8200000000f22e0b9800000c0
31d2b8000100000f30b8010000800f22c00f0115c0002000ea83002000080066b810008ed88ec08ed0bcf08f0000bdf08f00
00be007000008b0425c6002000ffe09090900000000000000000ffff0000009baf00ffff00000093cf001700a80020004433
2211""")
def image(src, target):
    subprocess.run([root + "/tools/ore", "build", "-H", "16777216", "-t", target, "-o", t + "/k", src], check=True)
    b = bytearray(open(t + "/k", "rb").read()); entry = struct.unpack_from("<Q", b, 24)[0]
    # swap the image's own 32-bit PVH start for the shim, loaded at 2 MB through the unused program header
    shim = SHIM[:-4] + struct.pack("<I", entry); at = len(b); b += shim + bytes(-len(shim) % 4096)
    assert struct.unpack_from("<I", b, 64 + 56 * 2)[0] == 0                   # no payload, so header 3 is free
    struct.pack_into("<IIQQQQQQ", b, 64 + 56 * 2, 1, 5, at, 0x200000, 0x200000, len(shim), len(shim), 4096)
    note = struct.unpack_from("<Q", b, 64 + 56 * 4 + 8)[0]; struct.pack_into("<I", b, note + 16, 0x200000)
    open(t + "/i", "wb").write(b)
bad = 0
for src, want in (("examples/hello.ore", "hello from ore"), ("tests/ok/vector.ore", None)):
    image(root + "/" + src, "x86_avx2 bare")
    want = want or "\n".join(l[4:] for l in open(root + "/" + src) .read().split("\n") if l.startswith("//= "))
    r = subprocess.run("qemu-system-x86_64 -M microvm,isa-serial=on -cpu max -m 512 -nodefaults -no-user-config -display none -serial stdio -no-reboot -device isa-debug-exit,iobase=0x501,iosize=1 -kernel".split() + [t + "/i"], capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
    got = r.stdout.decode(errors="replace").replace("\r", "").strip(); ok = got == want.strip(); bad += not ok
    print("ok " if ok else "BAD", src, "through the 64-bit entry" if ok else repr(got) + r.stderr.decode())
sys.exit(1 if bad else 0)
