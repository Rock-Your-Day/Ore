#!/usr/bin/env python3
"""Apple Silicon macOS: arguments, signed payloads, permission-pruned imports and ASLR.
Usage: tests/macos.py"""
import os, shutil, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); tmp = tempfile.mkdtemp(); bad = 0; n = 0
def ok(good, what, got=""):
    global bad, n
    n += 1
    print(("ok  " if good else "BAD ") + what + ("" if good else "\n" + str(got))); bad += not good
def build(src, name, *more):
    out = f"{tmp}/{name}"
    subprocess.run([root + "/tools/ore", "build", "-t", "arm64 macos", *more, "-o", out, src], check=True)
    return out
def run(exe, *args):
    r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout, r.stderr
if sys.platform != "darwin" or os.uname().machine != "arm64":
    print("skipped: Apple Silicon macOS only"); sys.exit(0)
args = tmp + "/args.ore"
open(args, "w").write('use io;\nfn main() -> i64 uses read, write { region r { print_int(arg_count()); print("\\n"); for i in 0..arg_count() { print(arg(r, i)); print("\\n"); } } return 0; }\n')
exe = build(args, "args")
code, out, err = run(exe, "one", "two words")
ok((code, out, err) == (0, "3\n" + exe + "\none\ntwo words\n", ""), "command line arguments", (code, out, err))
ok(subprocess.run(["codesign", "--verify", "--strict", exe]).returncode == 0, "ad-hoc signature", exe)
slide = root + "/tests/ok/macos_slide.ore"
exe = build(slide, "slide")
outs = [run(exe)[1] for _ in range(20)]
ok(outs == ["red tail global 7 const literal\n"] * 20, "static addresses under ASLR", outs[:2])
payload = tmp + "/payload.bin"
open(payload, "w").write("data carried by the program file")
exe = build(root + "/tests/ok/payload.ore", "payload", "-p", payload)
ok(run(exe)[:2] == (0, "data carried\n101\n"), "payload", run(exe))
ok(subprocess.run(["codesign", "--verify", "--strict", exe]).returncode == 0, "payload is inside the signature", exe)
if shutil.which("dyld_info"):
    plain = tmp + "/plain.ore"
    open(plain, "w").write('fn main() -> i64 uses write { print("x\\n"); return 0; }\n')
    exe = build(plain, "plain")
    imports = subprocess.run(["dyld_info", "-imports", exe], capture_output=True, text=True).stdout
    ok("_write" in imports and "_read" not in imports and "_close" not in imports and "_clock_gettime" not in imports, "imports follow permissions", imports)
print(f"{n - bad}/{n} macOS checks passed")
sys.exit(bad > 0)
