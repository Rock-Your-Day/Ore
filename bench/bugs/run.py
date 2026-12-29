#!/usr/bin/env python3
"""The same mistakes in several languages: which are refused when compiling, which stop the program, which go unnoticed?
Usage: run.py [-o RESULTS.json] [CASE ...]

Every program exists twice. What stands between « and ¦ is the mistake, what stands between ¦ and » the repair. The
repaired program must compile without a word and print "right"; so a refusal comes from the mistake and not from a slip of
the test. The program with the mistake is then judged by what happens:
  refused   the compiler does not accept it
  warned    it compiles with a warning, runs, and gives a wrong answer
  stopped   it is ended with an error while running
  silent    it runs to the end and gives a wrong answer, with no message at all
  harmless  it gives the right answer: the language takes care of it
A text instead of a program says why the mistake cannot be made in that language."""
import argparse, concurrent.futures as cf, json, os, re, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); T = tempfile.mkdtemp() + "/"
A = argparse.ArgumentParser(); A.add_argument("-o", default=os.path.dirname(os.path.abspath(__file__)) + "/results.json"); A.add_argument("cases", nargs="*"); A = A.parse_args()
env = {k: v for k, v in os.environ.items() if k not in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "GOFLAGS")}; env.update(GO111MODULE="off", GOCACHE=os.path.expanduser("~/.cache/go-build"))

FREED = "memory is given back by the language itself when nothing refers to it"
# What stands around the parts of a program: @TOP before main, @BODY in it. argc counts the program itself, so it is 1.
FRAME = {
"ore": "use io, text;\nfn say(ok: bool) uses write { if ok { print(\"right\\n\"); } else { print(\"wrong\\n\"); } }\n@TOP\nfn main() -> i64 uses @USES {\n  let argc: i64 = arg_count();\n@BODY\n  return 0;\n}\n",
"c": "#include <dirent.h>\n#include <pthread.h>\n#include <stdint.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#include <unistd.h>\nstatic void say(int ok) { puts(ok ? \"right\" : \"wrong\"); fflush(stdout); }\n@TOP\nint main(int argc, char **argv) {\n  (void)argc; (void)argv;\n@BODY\n}\n",
"rust": "fn say(ok: bool) { println!(\"{}\", if ok { \"right\" } else { \"wrong\" }); }\n@TOP\nfn main() {\n  let argc = std::env::args().count() as i64; let _ = argc;\n@BODY\n}\n",
"go": "package main\n\nimport (\"fmt\"; \"os\"@IMPORTS)\n\nfunc say(ok bool) { if ok { fmt.Println(\"right\") } else { fmt.Println(\"wrong\") } }\n@TOP\nfunc main() {\n\targc := len(os.Args); _ = argc\n@BODY\n}\n",
"java": "import java.nio.file.*;\nimport java.util.*;\nclass Main {\n  static void say(boolean ok) { System.out.println(ok ? \"right\" : \"wrong\"); }\n@TOP\n  public static void main(String[] args) {\n    int argc = args.length + 1;\n@BODY\n  }\n}\n",
"node": "const fs = require('node:fs'), argc = process.argv.length - 1;\nfunction say(ok) { console.log(ok ? 'right' : 'wrong'); }\n@TOP\nfunction main() {\n@BODY\n}\nmain();\n",
"python": "import os, sys, threading\nargc = len(sys.argv)\ndef say(ok): print(\"right\" if ok else \"wrong\")\n@TOP\ndef main():\n@BODY\nmain()\n"}

CASES = {
"index": ("Reading behind the end of an array", {
  "ore": ("read, write", "", "region r { let a: [i64]@r = new(r, [i64], 4); for i in 0..4 { a[i] = 5; } say(a[«3 + argc¦2 + argc»] == 5); }"),
  "c": ("", "int *a = malloc(4 * sizeof *a); for (int i = 0; i < 4; i++) a[i] = 5;\nsay(a[«3 + argc¦2 + argc»] == 5); free(a);"),
  "rust": ("", "let a = vec![5; 4]; say(a[(«3 + argc¦2 + argc») as usize] == 5);"),
  "go": ("", "a := []int{5, 5, 5, 5}; say(a[«3 + argc¦2 + argc»] == 5)"),
  "java": ("", "int[] a = {5, 5, 5, 5}; say(a[«3 + argc¦2 + argc»] == 5);"),
  "node": ("", "const a = [5, 5, 5, 5]; say(a[«3 + argc¦2 + argc»] === 5);"),
  "python": ("", "a = [5] * 4; say(a[«3 + argc¦2 + argc»] == 5)")}),
"free": ("Using memory after giving it back", {
  "ore": ("write", "", "let a: own [i64] = new(own, [i64], 4); borrow v: [i64]@b = a { v[0] = 5; }\n«drop(a);¦»\nvar x: i64 = 0; borrow v: [i64]@b = a { x = v[0]; }\n«¦drop(a);»\nsay(x == 5);"),
  "c": ("static void done(int *a) { free(a); }", "int *a = malloc(4 * sizeof *a); a[0] = 5;\n«done(a);¦»\nint x = a[0];\n«¦done(a);»\nsay(x == 5);"),
  "rust": ("", "let a = vec![5; 4];\n«drop(a);¦»\nlet x = a[0]; say(x == 5);"),
  "go": FREED, "java": FREED, "node": FREED, "python": FREED}),
"dangle": ("Returning a reference to memory that ends with the function", {
  "ore": ("write", "fn make(r: region) -> [i64]@r { region q { let a: [i64]@«q¦r» = new(«q¦r», [i64], 4); a[0] = 5; return a; } }", "region r { say(make(r)[0] == 5); }"),
  "c": ("static int *make(int k) { «int a[4];¦int *a = malloc(4 * sizeof *a);» a[0] = 4 + k; int *p = a; return p; }", "int *a = make(argc); say(a[0] == 5); «¦free(a);»"),
  "rust": ("fn make«<'a>() -> &'a [i32]¦() -> Vec<i32>» { let a = vec![5; 4]; «&a¦a» }", "say(make()[0] == 5);"),
  "go": FREED, "java": FREED, "node": FREED, "python": FREED}),
"leak": ("Forgetting to give memory back", {
  "ore": ("write", "fn work() -> i64 { let a: own [u8] = new(own, [u8], 1000000); var n: i64 = 0; borrow v: [u8]@b = a { n = len(v); } «¦drop(a);» return n; }", "var n: i64 = 0; for i in 0..2000 { n = n + work(); } say(n == 2000000000);"),
  "c": ("static char *volatile last;\nstatic long pages(void) { long all, used = 0; FILE *f = fopen(\"/proc/self/statm\", \"r\"); if (fscanf(f, \"%ld %ld\", &all, &used) != 2) used = 0; fclose(f); return used; }\nstatic void work(void) { char *a = malloc(1000000); memset(a, 1, 1000000); last = a; «¦free(a);» }",
        "for (int i = 0; i < 2000; i++) work();\nsay(pages() < 100000); last = 0;"),
  "rust": "memory is given back by the language itself when its owner ends", "go": FREED, "java": FREED, "node": FREED, "python": FREED}),
"close": ("Forgetting to close a file", {
  "ore": ("write, file", "fn work() uses file { let f: own stream = open_read(\"/dev/null\"); «¦drop(f);» }", "work(); say(true);"),
  "c": ("static int files(void) { int n = 0; DIR *d = opendir(\"/proc/self/fd\"); while (readdir(d)) n++; closedir(d); return n; }\nstatic void work(void) { FILE *f = fopen(\"/dev/null\", \"r\"); if (f && fgetc(f) != EOF) puts(\"?\"); «¦if (f) fclose(f);» }", "int n = files(); work(); say(files() == n);"),
  "rust": ("fn files() -> usize { std::fs::read_dir(\"/proc/self/fd\").unwrap().count() }\nfn work() { let _f = std::fs::File::open(\"/dev/null\").unwrap(); «¦» }", "let n = files(); work(); say(files() == n);"),
  "go": ("func files() int { d, _ := os.ReadDir(\"/proc/self/fd\"); return len(d) }\nfunc work() { f, err := os.Open(\"/dev/null\"); if err != nil { panic(err) }; f.Name(); «¦f.Close()» }", "f, _ := os.Open(\"/dev/null\"); f.Close(); n := files(); work(); say(files() == n)"),
  "java": ("  static int files() { return new java.io.File(\"/proc/self/fd\").list().length; }\n  static void work() { try { var f = new java.io.FileInputStream(\"/dev/null\"); f.read(); «¦f.close();» } catch (java.io.IOException e) { throw new RuntimeException(e); } }", "int n = files(); work(); say(files() == n);"),
  "node": ("const files = () => fs.readdirSync('/proc/self/fd').length;\nfunction work() { const f = fs.openSync('/dev/null'); fs.fstatSync(f); «¦fs.closeSync(f);» }", "const n = files(); work(); say(files() === n);"),
  "python": ("def files(): return len(os.listdir(\"/proc/self/fd\"))\ndef work():\n    f = open(\"/dev/null\"); f.read(); «¦f.close()»", "n = files(); work(); say(files() == n)")}),
"race": ("Two threads changing the same number without a lock", {
  "ore": ("write", "global N: [i64: 2];", "parallel i in 0..2 «¦split out: [i64]@p = flat(N) step 1» { for k in 0..5000000 { «N[0] = N[0] + 1;¦out[0] = out[0] + 1;» } }\nsay((N[0] + N[1]) == 10000000);"),
  "c": ("static volatile long n;\nstatic void *work(void *a) { for (long k = 0; k < 5000000; k++) «n++;¦__atomic_fetch_add(&n, 1, __ATOMIC_RELAXED);» return a; }", "pthread_t a, b; pthread_create(&a, 0, work, 0); pthread_create(&b, 0, work, 0); pthread_join(a, 0); pthread_join(b, 0); say(n == 10000000);"),
  "rust": ("«¦use std::sync::atomic::{AtomicU64, Ordering::Relaxed};»", "«let mut n = 0u64;¦let n = AtomicU64::new(0);»\nstd::thread::scope(|s| { for _ in 0..2 { s.spawn(|| for _ in 0..5000000 { «n += 1;¦n.fetch_add(1, Relaxed);» }); } });\nsay(«n¦n.into_inner()» == 10000000);"),
  "go": ("var n «int64¦atomic.Int64»", "var all sync.WaitGroup\nfor w := 0; w < 2; w++ { all.Add(1); go func() { defer all.Done(); for k := 0; k < 5000000; k++ { «n++¦n.Add(1)» } }() }\nall.Wait(); say(«n¦n.Load()» == 10000000)", '; "sync"«¦; "sync/atomic"»'),
  "java": ("  «static volatile int n;¦static final java.util.concurrent.atomic.AtomicInteger n = new java.util.concurrent.atomic.AtomicInteger();»\n  static void work() { for (int k = 0; k < 5000000; k++) «n++;¦n.incrementAndGet();» }", "var a = new Thread(Main::work); var b = new Thread(Main::work); a.start(); b.start();\ntry { a.join(); b.join(); } catch (InterruptedException e) { throw new RuntimeException(e); }\nsay(«n¦n.get()» == 10000000);"),
  "node": ("const { Worker, isMainThread, workerData } = require('node:worker_threads');", "if (!isMainThread) { const a = workerData; for (let k = 0; k < 50000000; k++) «a[0]++;¦Atomics.add(a, 0, 1);» return; }\nconst a = new Int32Array(new SharedArrayBuffer(4)); let left = 2;\nfor (let w = 0; w < 2; w++) new Worker(__filename, { workerData: a }).on('exit', () => { if (--left === 0) say(a[0] === 100000000); });"),
  "python": ("n = 0; lock = threading.Lock()\ndef step(x): return x + 1\ndef work():\n    global n\n    for _ in range(2000000):\n        «n = step(n)¦with lock: n = step(n)»", "t = [threading.Thread(target=work) for _ in range(2)]\nfor x in t: x.start()\nfor x in t: x.join()\nsay(n == 4000000)")}),
"null": ("Using the result of a search that found nothing", {
  "ore": ("read, write", "fn find(k: i64) -> Option[i64] { if k == 0 { return Option.Some(4); } return Option.None; }", "«let x: i64 = find(argc);¦var x: i64 = 0; match find(argc) { Some(v) { x = v; } None { x = 5; } }»\nsay(x == 5);"),
  "c": ("static int four = 4;\nstatic int *find(int k) { return k == 0 ? &four : NULL; }", "int *p = find(argc); say((«*p¦p ? *p : 5») == 5);"),
  "rust": ("fn find(k: i64) -> Option<i64> { if k == 0 { Some(4) } else { None } }", "let x: i64 = find(argc)«¦.unwrap_or(5)»; say(x == 5);"),
  "go": ("var four = 4\nfunc find(k int) *int { if k == 0 { return &four }; return nil }", "p, x := find(argc), 5; «x = *p¦if p != nil { x = *p }»; say(x == 5)"),
  "java": ("  static Integer find(int k) { return k == 0 ? 4 : null; }", "Integer p = find(argc); int x = «p¦p != null ? p : 5»; say(x == 5);"),
  "node": ("const find = k => k === 0 ? { value: 4 } : undefined;", "const x = find(argc)«.value¦?.value ?? 5»; say(x === 5);"),
  "python": ("def find(k): return [4] if k == 0 else None", "p = find(argc); x = «p[0]¦p[0] if p else 5»; say(x == 5)")}),
"error": ("Not looking whether an operation failed", {
  "ore": ("write, file", "", "«remove_file(\"/none/x\"); let gone: bool = true;¦let gone: bool = remove_file(\"/none/x\") == 0;»\nsay(!gone);"),
  "c": ("", "«remove(\"/none/x\"); int gone = 1;¦int gone = remove(\"/none/x\") == 0;»\nsay(!gone);"),
  "rust": ("", "«std::fs::remove_file(\"/none/x\"); let gone = true;¦let gone = std::fs::remove_file(\"/none/x\").is_ok();»\nsay(!gone);"),
  "go": ("", "«os.Remove(\"/none/x\"); gone := true¦gone := os.Remove(\"/none/x\") == nil»\nsay(!gone)"),
  "java": ("", "boolean gone = true;\n«Files.delete(Path.of(\"/none/x\"));¦try { Files.delete(Path.of(\"/none/x\")); } catch (java.io.IOException e) { gone = false; }»\nsay(!gone);"),
  "node": ("", "let gone = true;\n«fs.unlinkSync('/none/x');¦try { fs.unlinkSync('/none/x'); } catch { gone = false; }»\nsay(!gone);"),
  "python": ("", "gone = True\n«os.remove(\"/none/x\")¦try: os.remove(\"/none/x\")\nexcept OSError: gone = False»\nsay(not gone)")}),
"case": ("Forgetting one case of an enumeration", {
  "ore": ("read, write", "enum Color { Red, Green, Blue }\nfn code(c: Color) -> i64 { match c { Red { return 1; } Green { return 2; } «¦Blue { return 3; }» } }", "say(code(Color.Blue) == 3);"),
  "c": ("typedef enum { RED, GREEN, BLUE } Color;\nstatic int code(Color c) { switch (c) { case RED: return 1; case GREEN: return 2; «¦case BLUE: return 3;» } return 0; }", "say(code(RED) == 1 && code(BLUE) == 3);"),
  "rust": ("enum Color { Red, Green, Blue }\nfn code(c: &Color) -> i64 { match c { Color::Red => 1, Color::Green => 2, «¦Color::Blue => 3» } }", "say(code(&Color::Red) + code(&Color::Green) == 3 && code(&Color::Blue) == 3);"),
  "go": ("type Color int\nconst (Red Color = iota; Green; Blue)\nfunc code(c Color) int { switch c { case Red: return 1; case Green: return 2«¦; case Blue: return 3» }; return 0 }", "say(code(Blue) == 3)"),
  "java": ("  enum Color { RED, GREEN, BLUE }\n  static int code(Color c) { return switch (c) { case RED -> 1; case GREEN -> 2; «¦case BLUE -> 3;» }; }", "say(code(Color.BLUE) == 3);"),
  "node": ("const RED = 0, GREEN = 1, BLUE = 2;\nfunction code(c) { switch (c) { case RED: return 1; case GREEN: return 2; «¦case BLUE: return 3;» } }", "say(code(BLUE) === 3);"),
  "python": ("from enum import Enum\nclass Color(Enum): RED = 0; GREEN = 1; BLUE = 2\ndef code(c):\n    match c:\n        case Color.RED: return 1\n        case Color.GREEN: return 2\n        «¦case Color.BLUE: return 3»", "say(code(Color.BLUE) == 3)")}),
"unset": ("Using a variable that was not given a value on every way", {
  "ore": ("read, write", "", "var x: i64«¦ = 7»; if argc > 1 { x = 5; } say(x == 7);"),
  "c": ("", "int x«¦ = 7»; if (argc > 1) x = 5;\nsay(x == 7);"),
  "rust": ("", "«let x: i64; if argc > 1 { x = 5; }¦let x: i64 = if argc > 1 { 5 } else { 7 };» say(x == 7);"),
  "go": ("", "var x int«¦ = 7»; if argc > 1 { x = 5 }; say(x == 7)"),
  "java": ("", "int x«¦ = 7»; if (argc > 1) x = 5; say(x == 7);"),
  "node": ("", "let x«¦ = 7»; if (argc > 1) x = 5; say(x === 7);"),
  "python": ("", "«¦x = 7»\nif argc > 1: x = 5\nsay(x == 7)")}),
"typo": ("Misspelling a variable when changing it", {
  "ore": ("read, write", "", "var total: i64 = 4; if argc == 1 { «totl¦total» = total + 1; } say(total == 5);"),
  "c": ("", "int total = 4; if (argc == 1) «totl¦total» = total + 1;\nsay(total == 5);"),
  "rust": ("", "let mut total = 4; if argc == 1 { «totl¦total» = total + 1; } say(total == 5);"),
  "go": ("", "total := 4; if argc == 1 { «totl¦total» = total + 1 }; say(total == 5)"),
  "java": ("", "int total = 4; if (argc == 1) «totl¦total» = total + 1; say(total == 5);"),
  "node": ("", "let total = 4; if (argc === 1) «totl¦total» = total + 1; say(total === 5);"),
  "python": ("", "total = 4\nif argc == 1: «totl¦total» = total + 1\nsay(total == 5)")}),
"order": ("Expecting 'x << 2 + 3' to shift first", {
  "ore": ("read, write", "", "let x: i64 = argc; say((«x << 2 + 3¦(x << 2) + 3») == 7);"),
  "c": ("", "int x = argc; say((«x << 2 + 3¦(x << 2) + 3») == 7);"),
  "rust": ("", "let x = argc; let y = «x << 2 + 3¦(x << 2) + 3»; say(y == 7);"),
  "go": ("", "x := argc; y := «x << 2 + 3¦(x << 2) + 3»; say(y == 7)"),
  "java": ("", "int x = argc, y = «x << 2 + 3¦(x << 2) + 3»; say(y == 7);"),
  "node": ("", "const x = argc, y = «x << 2 + 3¦(x << 2) + 3»; say(y === 7);"),
  "python": ("", "x = argc; y = «x << 2 + 3¦(x << 2) + 3»; say(y == 7)")}),
"zero": ("Dividing a whole number by zero", {
  "ore": ("read, write", "", "say((10 / («argc - 1¦argc»)) == 10);"),
  "c": ("", "say(10 / («argc - 1¦argc») == 10);"),
  "rust": ("", "say(10 / («argc - 1¦argc») == 10);"),
  "go": ("", "say(10 / («argc - 1¦argc») == 10)"),
  "java": ("", "say(10 / («argc - 1¦argc») == 10);"),
  "node": ("", "say(10 / («argc - 1¦argc») === 10);"),
  "python": ("", "say(10 // («argc - 1¦argc») == 10)")}),
"hidden": ("A function that should only add numbers also writes a file", {
  "ore": ("write, file", "fn add(a: i64, b: i64) -> i64 { «let _: i64 = save_file(\"hidden\", \"x\");¦» return a + b; }", "let n: i64 = add(2, 3); let f: own stream = open_read(\"hidden\"); var none: bool = false; borrow s: stream@b = f { none = stream_error(s) != 0; } drop(f); say((n == 5) && none);"),
  "c": ("static int add(int a, int b) { «FILE *f = fopen(\"hidden\", \"w\"); if (f) fclose(f);¦» return a + b; }", "int n = add(2, 3); say(n == 5 && access(\"hidden\", F_OK) != 0);"),
  "rust": ("fn add(a: i64, b: i64) -> i64 { «let _ = std::fs::write(\"hidden\", \"x\");¦» a + b }", "let n = add(2, 3); say(n == 5 && !std::path::Path::new(\"hidden\").exists());"),
  "go": ("func add(a, b int) int { «_ = os.WriteFile(\"hidden\", nil, 0o600);¦» return a + b }", "n := add(2, 3); _, err := os.Stat(\"hidden\"); say(n == 5 && err != nil)"),
  "java": ("  static int add(int a, int b) { «new java.io.File(\"hidden\").mkdir();¦» return a + b; }", "int n = add(2, 3); say(n == 5 && !Files.exists(Path.of(\"hidden\")));"),
  "node": ("function add(a, b) { «fs.writeFileSync('hidden', '');¦» return a + b; }", "const n = add(2, 3); say(n === 5 && !fs.existsSync('hidden'));"),
  "python": ("def add(a, b):\n    «open(\"hidden\", \"w\").close()¦»\n    return a + b", "n = add(2, 3); say(n == 5 and not os.path.exists(\"hidden\"))")}),
"stale": ("Keeping a view of a list while the list grows", {
  "ore": ("write", "", "region r { let l: list [i64]@r = new(r, list [i64]); push(l, 1); let v: [i64]@r = flat(l); for i in 0..1000 { push(l, i); } l[0] = 7; say((«v[0]¦l[0] + (v[0] * 0)») == 7); }"),
  "c": ("", "int *a = malloc(4 * sizeof *a), *v = a; a[0] = 1;\nint *b = malloc(1000000); a = realloc(a, 100000 * sizeof *a); a[0] = 7;\nsay(«v[0]¦a[0]» == 7); «¦v = a; (void)v;» free(a); free(b);"),
  "rust": ("", "let mut l = vec![1]; «let v = &l[0];¦» for i in 0..1000 { l.push(i); } l[0] = 7; say(«*v¦l[0]» == 7);"),
  "go": ("", "l := []int{1}; v := l[:1]; for i := 0; i < 1000; i++ { l = append(l, i) }; l[0] = 7; say(«v[0]¦l[0] + v[0] * 0» == 7)"),
  "java": ("", "List<Integer> l = new ArrayList<>(List.of(1)), v = l.subList(0, 1); for (int i = 0; i < 1000; i++) l.add(i); l.set(0, 7); say(«v¦l».get(0) == 7);"),
  "node": "arrays have no views, and typed arrays cannot grow",
  "python": ("", "l = bytearray(b\"\\x01\"); v = memoryview(l); «¦v.release()»\nfor i in range(100): l.append(i)\nl[0] = 7; say(«v¦l»[0] == 7)")}),
"byte": ("Putting 300 into a byte", {
  "ore": ("read, write", "", "region r { let a: [u8]@r = new(r, [u8], 1); let n: i64 = «299¦99» + argc; a[0] = n; say(a[0] == n); }"),
  "c": ("", "unsigned char a[1]; int n = «299¦99» + argc; a[0] = n; say(a[0] == n);"),
  "rust": ("", "let mut a = [0u8; 1]; let n = «299¦99» + argc; a[0] = «n¦u8::try_from(n).unwrap()»; say(a[0] as i64 == n);"),
  "go": ("", "var a [1]byte; n := «299¦99» + argc; a[0] = «n¦byte(n)»; say(int(a[0]) == n)"),
  "java": ("", "byte[] a = new byte[1]; int n = «299¦99» + argc; a[0] = «n¦(byte) n»; say(a[0] == n);"),
  "node": ("", "const a = new Uint8Array(1), n = «299¦99» + argc; a[0] = n; say(a[0] === n);"),
  "python": ("", "a = bytearray(1); n = «299¦99» + argc; a[0] = n; say(a[0] == n)")}),
"overflow": ("Adding 1 to the largest number", {
  "ore": ("read, write", "", "let x: i64 = «9223372036854775806¦1000» + argc; let y: i64 = x + 1; say(y > 0);"),
  "c": ("", "int64_t x = «9223372036854775806¦1000» + argc, y = x + 1; char t[30]; snprintf(t, sizeof t, \"%lld\", (long long)y); say(t[0] != '-');"),
  "rust": ("", "let x: i64 = «9223372036854775806¦1000» + argc; let y = x + 1; say(y > 0);"),
  "go": ("", "x := «9223372036854775806¦1000» + argc; y := x + 1; say(y > 0)"),
  "java": ("", "long x = «9223372036854775806L¦1000L» + argc, y = x + 1; say(y > 0);"),
  "node": ("", "const x = «9007199254740991¦1000» + argc, y = x + 1; say(y > x);"),
  "python": ("", "x = «9223372036854775806¦1000» + argc; y = x + 1; say(y > x)")})}

def programs(lang, spec):
    if lang == "ore": uses, top, body = spec; more = ""
    else: top, body = spec[:2]; uses = ""; more = spec[2] if len(spec) > 2 else ""
    pad = {"ore": "  ", "python": "    ", "java": "    ", "go": "\t"}.get(lang, "  ")
    def pick(s, k): return re.sub(r"«([^¦»]*)¦([^»]*)»", lambda m: m[k], s, flags=re.S)
    for k in (1, 2):
        b = "\n".join(pad + l for l in pick(body, k).split("\n") if l.strip())
        yield FRAME[lang].replace("@TOP", pick(top, k)).replace("@BODY", b).replace("@USES", uses if "read" in uses else "read, " + uses).replace("@IMPORTS", pick(more, k))
def sh(cmd, d, t=60):
    try: r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, errors="replace", timeout=t, env=env, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired: return -99, "", "no end"
def attempt(lang, case, code, d):
    """Compiles and runs one program: (judgement, first words of the message)."""
    os.makedirs(d); name = {"ore": "x.ore", "c": "x.c", "checked": "x.c", "rust": "x.rs", "go": "x.go", "java": "Main.java", "node": "x.js", "python": "x.py"}[lang]; open(d + name, "w").write(code)
    san = "thread" if case == "race" else "address,undefined"
    build = {"ore": [[root + "/tools/ore", "build", "-o", "x", name]], "c": [["gcc", "-O2", "-Wall", "-Wextra", "-pthread", "-o", "x", name]], "checked": [["gcc", "-g", "-O1", "-Wall", "-Wextra", "-pthread", "-fsanitize=" + san, "-fno-sanitize-recover=all", "-o", "x", name]],
             "rust": [["rustc", "--edition", "2021", "-O", "-o", "x", name]], "go": [["go", "build", "-o", "x", name], ["go", "vet", name]], "java": [["javac", "-Xlint:all", name]]}.get(lang, [])
    note = ""
    for i, c in enumerate(build):
        r, o, e = sh(c, d)
        if r and i == 0: return "refused", first(lang, e + o)
        if (e + o).strip(): note = first(lang, e + o)
    for _ in range(20 if case == "race" else 1):        # a race may go well by luck: one wrong result is enough
        r, o, e = sh({"java": ["java", "-cp", ".", "Main"], "node": ["node", name], "python": ["python3", name]}.get(lang, ["./x"]), d)
        if r or "right" not in o: break
    if "right" in o and r == 0: return ("harmless" if not note else "warned, harmless"), note
    if r: return "stopped", first(lang, e) or {-11: "Segmentation fault", -8: "Floating point exception", -6: "Aborted"}.get(r, f"exit {r}")
    if "wrong" in o: return ("warned" if note else "silent"), note
    return "?", (o + e)[:200]
def first(lang, text):
    """The line that says what is wrong."""
    text = re.sub(r"\x1b\[[0-9;]*m", "", text); lines = [l.strip() for l in text.split("\n") if l.strip()]
    pat = {"ore": r"E\d+ |trap:", "c": r"error:|warning:", "checked": r"error:|warning:|ERROR:|runtime error:|WARNING:", "rust": r"^error|^warning|panicked", "go": r"^\./|^x\.go|^vet|^panic|^\S*x\.go:", "java": r"error:|warning:|Exception", "node": r"^\w*Error", "python": r"^\w*Error"}[lang]
    hit = [l for l in lines if re.search(pat, l)]; l = (hit or lines or [""])[0]
    if lang == "rust" and "panicked" in l and lines.index(l) + 1 < len(lines): l = lines[lines.index(l) + 1]
    return re.sub(r"^\S*?(x\.\w+|Main\.java):[\d:]*\s*", "", l).replace(T, "")[:160]
def judge(job):
    case, lang = job; spec = CASES[case][1]["c" if lang == "checked" else lang]
    if isinstance(spec, str): return case, lang, "impossible", spec
    bad, good = programs("c" if lang == "checked" else lang, spec); d = f"{T}{case}-{lang}-"
    g = attempt(lang, case, good, d + "good/")
    if g != ("harmless", ""): return case, lang, "TEST BROKEN", f"the repaired program: {g}"
    return (case, lang) + attempt(lang, case, bad, d + "bad/")
LANGS = ["ore", "rust", "c", "checked", "go", "java", "node", "python"]
which = A.cases or list(CASES); out = {c: {"title": CASES[c][0]} for c in which}
with cf.ThreadPoolExecutor(3) as ex:
    for case, lang, what, why in ex.map(judge, [(c, l) for c in which for l in LANGS]): out[case][lang] = [what, why]
broken = 0
for c in which:
    print(f"\n{c}: {out[c]['title']}")
    for l in LANGS: broken += out[c][l][0] in ("TEST BROKEN", "?"); print(f"  {l:8}{out[c][l][0]:12}{out[c][l][1]}")
if not A.cases: json.dump(out, open(A.o, "w"), indent=1, ensure_ascii=False)
print(f"\n{broken} broken tests"); sys.exit(broken > 0)
