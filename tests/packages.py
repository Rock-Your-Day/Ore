#!/usr/bin/env python3
"""Packages: approval, hashes, permissions, and that names inside and outside stay apart."""
import os, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d = tempfile.mkdtemp(); bad = 0
def put(name, text):
    p = os.path.join(d, name); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)
def ore(*a):
    r = subprocess.run([root + "/tools/ore", *a], cwd=d, capture_output=True, text=True, timeout=60); return r.returncode, r.stdout + r.stderr
def check(what, got, *want):
    global bad
    ok = all(w in got[1] for w in want); bad += not ok
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f"\n{got}"))
put("p/shapes/shapes.ore", """// its names do not clash with those of the program
const SCALE: i64 = 10;
struct Box { w: i64, h: i64 }
enum Shape { Square(i64), Rect(Box), Nothing }
struct Pair[T: type] { a: T, b: T }
global COUNT: i64;
global TABLE: [i64: 3] = [1, 2, 3];
fn area(s: Shape) -> i64 {
  COUNT = COUNT + 1;
  match s { Shape.Square(a) { return a * a; } Rect(b) { return b.w * b.h; } Nothing { return 0; } }
}
fn print_int(v: i64) -> i64 { return v * SCALE; }
fn scaled(s: Shape) -> i64 { return print_int(area(s)); }
fn bigger[T: type](a: T, b: T, less: fn(T, T) -> bool) -> T { if less(a, b) { return b; } return a; }
fn both(x: i64) -> Pair[i64] { TABLE[1] = 7; return Pair(x, TABLE[1]); }
""")
put("p/timer/timer.ore", """// uses another package, the library and a permission
use shapes, io;
fn later(a: i64) -> bool uses clock { return (clock() + 1) > a; }
fn twice(s: shapes.Shape) -> i64 { return shapes.area(s) * 2; }
fn out[s](to: stream@s) -> i64 { return send_all(to, "x"); }
""")
put("main.ore", """use shapes, timer;
const SCALE: i64 = 3;
fn area(x: i64) -> i64 { return x; }
fn less(a: i64, b: i64) -> bool { return a < b; }
fn main() -> i64 uses write, clock {
  let b: shapes.Box = shapes.Box(3, 4);
  print_int(shapes.scaled(shapes.Shape.Rect(b))); print(" ");
  print_int(area(SCALE)); print(" ");
  let s: shapes.Shape = shapes.Shape.Square(5);
  match s { Square(a) { print_int(a); } else { } } print(" ");
  print_int(shapes.area(s) + shapes.SCALE); print(" ");
  print_int(shapes.COUNT); print(" "); print_int(shapes.bigger(4, 9, less)); print(" ");
  let p: shapes.Pair[i64] = shapes.both(6); print_int(p.a); print_int(p.b); print_int(shapes.TABLE[1]); print(" ");
  print_int(timer.twice(s)); if timer.later(5) { print(" later"); }
  return 0;
}
""")
check("a package must be approved first", ore("run", "main.ore"), "no library or package named shapes")
check("approval shows that it needs nothing", ore("add", "shapes", "p/shapes"), "allowed: nothing but to compute")
check("approval shows the permissions", ore("add", "timer", "p/timer"), "allowed: clock")
check("names stay apart", ore("run", "main.ore"), "120 3 5 35 2 9 677 50 later")
src = open(d + "/p/shapes/shapes.ore").read(); put("p/shapes/shapes.ore", src + " ")
check("one changed byte is refused", ore("run", "main.ore"), "not the ones that were approved")
put("p/shapes/shapes.ore", src); put("p/shapes/extra.ore", "\n")
check("an additional file is refused", ore("run", "main.ore"), "not the ones that were approved")
os.remove(d + "/p/shapes/extra.ore")
put("use.ore", "use bad;\nfn secret() -> i64 { return 1; }\nfn main() -> i64 uses net { return bad.f(); }\n")
def package(text, grant=""):
    put("p/bad/bad.ore", text); ore("add", "bad", "p/bad")
    l = [x for x in open(d + "/ore.lock").read().splitlines()]
    open(d + "/ore.lock", "w").write("\n".join(" ".join(x.split()[:3] + grant.split()) if x.startswith("bad ") else x for x in l) + "\n")
    return ore("run", "use.ore")
check("a permission that was not granted", package("fn f() -> i64 uses net { return 1; }\n", "read"), "E44", "does not grant net")
check("raw code that was not granted", package("fn f() -> i64 { raw { return 1; } }\n"), "E44", "does not grant raw")
check("raw code hidden in a comment or string is no code", package('// raw\nfn f() -> i64 { let s: [u8]@static = "raw {"; return len(s) - 5; }\n'), "")
check("a package cannot see the program", package("fn f() -> i64 { return secret(); }\n"), "E2 unknown name near 'secret'")
check("a package cannot declare itself more", package("package bad 9 net;\nfn f() -> i64 uses net { return 1; }\n"), "E44")
check("a package cannot leave its bytes", package("fn f() -> i64 { return 1; }\n//@+lib/rt.ore\nfn g() uses sys { }\n"), "E44")
check("a package cannot leave a block open", package("fn f() -> i64 { raw { \n"), "E")
check("a broken permission for its caller", package("fn f() -> i64 { return g(); }\nfn g() -> i64 { return 0; }\n"), "")
check("an unknown part", package("fn h() -> i64 { return 1; }\n"), "E2 unknown name near 'f'")
check("a library name", ore("add", "io", "p/bad"), "part of the standard library")
print(f"{bad} failures"); sys.exit(bad > 0)
