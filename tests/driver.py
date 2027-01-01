#!/usr/bin/env python3
"""The run command owns its temporary program, and a correct printout alone does not pass tests/run.py."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder:
    work = Path(folder)
    tmp = work / "temporary files"
    tmp.mkdir()
    env = dict(os.environ, TMPDIR=str(tmp))
    good = root / "examples/hello.ore"
    fail = work / "status.ore"
    fail.write_text('//= done\nfn main() -> i64 uses write { print("done\\n"); return 9; }\n')
    broken = work / "broken.ore"
    broken.write_text("fn main(")

    def run(*args):
        return subprocess.run(args, cwd=work, env=env, capture_output=True, text=True, timeout=60)

    for target in ([], ["-t", "wasm wasi"]):
        for src, status, output in [(good, 0, "hello from ore\n"), (fail, 9, "done\n"), (broken, 1, "")]:
            p = run(root / "tools/ore", "run", *target, src)
            assert (p.returncode, p.stdout) == (status, output), p
            assert not list(tmp.iterdir()), (target, src, list(tmp.iterdir()))
        exe = work / ("kept.wasm" if target else "kept")
        p = run(root / "tools/ore", "run", *target, "-o", exe, fail)
        assert p.returncode == 9 and exe.is_file(), p

    # More memory than fits below the libraries of macOS is refused; such a program would not start.
    for heap, status in ((2000000000, 0), (2000000001, 1)):
        p = run(root / "tools/ore", "build", "-t", "arm64 macos", "-H", str(heap), "-o", work / "mac", good)
        assert p.returncode == status and ("at most -H 2000000000" in p.stderr) == bool(status), p

    # An isolated suite with a single positive fixture that prints its expected line, then fails.
    suite = work / "tests"
    (suite / "ok").mkdir(parents=True)
    shutil.copy(fail, suite / "ok")
    for name in ("run.py", "targets.py"):
        shutil.copy(root / "tests" / name, suite)
    for name in ("tools", "lib", "build"):
        (work / name).symlink_to(root / name, target_is_directory=True)
    p = run(sys.executable, suite / "run.py", "wasm wasi")
    assert p.returncode == 1 and "exit 9" in p.stdout and "0/1 passed" in p.stdout, p
print("native and WebAssembly runs clean up, explicit outputs stay, nonzero exits fail, too much memory for macOS is refused")
