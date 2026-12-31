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
# Values held in registers around a call into libSystem must survive it, as they survive a Linux system call.
kept = tmp + "/kept.ore"
open(kept, "w").write(r"""global ARGS: [i64: 6];
fn main() -> i64 uses write, sys {
  var a0: i64 = 1;
  var a1: i64 = 2;
  var a2: i64 = 3;
  var a3: i64 = 4;
  var a4: i64 = 5;
  var a5: i64 = 6;
  var a6: i64 = 7;
  var a7: i64 = 8;
  var a8: i64 = 9;
  var a9: i64 = 10;
  var a10: i64 = 11;
  var a11: i64 = 12;
  var a12: i64 = 13;
  var a13: i64 = 14;
  var f0: f64 = 1.5;
  var f1: f64 = 2.5;
  var f2: f64 = 3.5;
  var f3: f64 = 4.5;
  var f4: f64 = 5.5;
  var f5: f64 = 6.5;
  var f6: f64 = 7.5;
  var f7: f64 = 8.5;
  var f8: f64 = 9.5;
  var f9: f64 = 10.5;
  var f10: f64 = 11.5;
  var f11: f64 = 12.5;
  var f12: f64 = 13.5;
  var f13: f64 = 14.5;
  for k in 0..50 {
    // sched_yield straight from this function, so that the values below are in registers around the call
    if OS == 4 { raw { let _: i64 = rt_machine(6, addr(ARGS)); } }
    a0 = a0 + 1;
    a1 = a1 + 2;
    a2 = a2 + 3;
    a3 = a3 + 4;
    a4 = a4 + 5;
    a5 = a5 + 6;
    a6 = a6 + 7;
    a7 = a7 + 8;
    a8 = a8 + 9;
    a9 = a9 + 10;
    a10 = a10 + 11;
    a11 = a11 + 12;
    a12 = a12 + 13;
    a13 = a13 + 14;
    f0 = f0 + 1.0;
    f1 = f1 + 1.0;
    f2 = f2 + 1.0;
    f3 = f3 + 1.0;
    f4 = f4 + 1.0;
    f5 = f5 + 1.0;
    f6 = f6 + 1.0;
    f7 = f7 + 1.0;
    f8 = f8 + 1.0;
    f9 = f9 + 1.0;
    f10 = f10 + 1.0;
    f11 = f11 + 1.0;
    f12 = f12 + 1.0;
    f13 = f13 + 1.0;
  }
  print_int(a0 + a1 + a2 + a3 + a4 + a5 + a6 + a7 + a8 + a9 + a10 + a11 + a12 + a13); print(" "); print_f64(f0 + f1 + f2 + f3 + f4 + f5 + f6 + f7 + f8 + f9 + f10 + f11 + f12 + f13, 1); print("\n");
  return 0;
}
""")
ok(run(build(kept, "kept"))[:2] == (0, "5355 812.0\n"), "registers survive system calls", run(build(kept, "kept")))
if shutil.which("dyld_info"):
    plain = tmp + "/plain.ore"
    open(plain, "w").write('fn main() -> i64 uses write { print("x\\n"); return 0; }\n')
    exe = build(plain, "plain")
    imports = subprocess.run(["dyld_info", "-imports", exe], capture_output=True, text=True).stdout
    ok("_write" in imports and "_read" not in imports and "_close" not in imports and "_clock_gettime" not in imports, "imports follow permissions", imports)
print(f"{n - bad}/{n} macOS checks passed")
sys.exit(bad > 0)
