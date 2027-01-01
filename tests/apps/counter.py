#!/usr/bin/env python3
"""Run the bottle counter with simulated sensor events. tests/elsewhere.py takes the same sample to ARM and Windows."""
import os, select, shutil, subprocess, tempfile, unittest
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[1]
sample = (here / "counter.in").read_bytes()
answer = (here / "counter.out").read_bytes()


class Counter(unittest.TestCase):
    def build(self, target=None):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        out = Path(work.name) / "counter"
        args = ["-t", target] if target else []
        subprocess.run([root / "tools/ore", "build", *args, "-o", out, root / "examples/counter.ore"],
                       check=True, timeout=60)
        return out

    def replay(self, cmd, events, expected):
        result = subprocess.run(cmd, input=events, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, expected)

    def hosted(self, cmd):
        self.replay(cmd, sample, answer)
        self.replay(cmd, b"", b"")
        self.replay(cmd, b"R\r\nR?+\x00+rq\xffQ++R", b"0\n0\n1\n2\n")
        self.replay(cmd, b"+" * 1025, b"".join(f"{i}\n".encode() for i in range(1, 1026)))

        # Send the next event only after the reply. Neither a newline nor EOF should be necessary.
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0) as p:
            try:
                for event, reply in [(b"+", b"1\n"), (b"+", b"2\n"), (b"R", b"0\n"), (b"+", b"1\n")]:
                    p.stdin.write(event)
                    for byte in reply:
                        self.assertTrue(select.select([p.stdout], [], [], 10)[0], f"no reply to {event!r}")
                        self.assertEqual(p.stdout.read(1), bytes([byte]))
                p.stdin.write(b"Q")
                self.assertEqual(p.wait(timeout=10), 0)
                self.assertEqual(p.stdout.read(), b"")
            finally:
                if p.poll() is None:
                    p.kill()

    def test_native(self):
        program = self.build()
        self.hosted([program])
        with open(os.devnull, "wb") as unreadable:
            self.assertEqual(subprocess.run([program], stdin=unreadable, timeout=10).returncode, 1)
        with open(os.devnull, "rb") as unwritable:
            self.assertEqual(subprocess.run([program], input=b"+", stdout=unwritable, timeout=10).returncode, 1)

    def test_wasi(self):
        self.hosted(["node", root / "tools/wasm.mjs", self.build("wasm wasi")])

    @unittest.skipUnless(shutil.which("qemu-system-aarch64"), "ARM64 VM needs qemu-system-aarch64")
    def test_arm64_vm(self):
        vm = ("qemu-system-aarch64 -M virt -cpu max -m 256 -smp 4 -nodefaults -no-user-config "
              "-display none -serial stdio -no-reboot -kernel").split()
        self.replay([*vm, self.build("arm64 bare")], sample, answer)


if __name__ == "__main__":
    unittest.main()
