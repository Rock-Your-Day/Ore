#!/usr/bin/env python3
"""Apple Silicon macOS: arguments, signed payloads, permission-pruned imports, ASLR, files and network, the constants
of Apple's headers, and the programs in examples/ (through tests/io.py and tests/apps/).
Usage: tests/macos.py"""
import base64, glob, hashlib, os, shutil, socket, subprocess, sys, tempfile, threading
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
# What is imported follows what main declares, for every permission on its own and for none.
FILES = {"_openat", "_fstat", "_lseek", "_fsync", "_unlinkat", "_mkdirat", "_renameat", "_getattrlistbulk", "_fstatat", "_fchmod", "_fchown"}
NET = {"_socket", "_connect", "_bind", "_listen", "_accept", "_sendto", "_shutdown", "_getsockname", "_setsockopt", "_getsockopt", "_poll"}
BOTH = {"_close", "_fcntl"}
def imports(name, uses, body="", use="io"):
    src = f"{tmp}/{name}.ore"
    open(src, "w").write(f"use {use};\nfn main() -> i64 uses {uses} {{ {body} return 0; }}\n")
    out = subprocess.run(["dyld_info", "-imports", build(src, name)], capture_output=True, text=True, check=True).stdout
    return {w for w in out.split() if w.startswith("_")}
if shutil.which("dyld_info"):
    got = imports("none", "write", 'print("x\\n");')
    ok("_write" in got and not got & (FILES | NET | BOTH | {"_read", "_clock_gettime"}), "no permission for files or network: none of their functions", got)
    got = imports("files", "file", 'let f: own stream = open_read("x"); drop(f);')
    ok(FILES | BOTH <= got and not got & NET, "file: the functions for files, none for the network", got)
    got = imports("net", "net", 'let c: own stream = connect(ip(127, 0, 0, 1), 9, 1); drop(c);', "io, net")
    ok(NET | BOTH <= got and not got & FILES, "net: the functions for the network, none for files", got)
    got = imports("all", "file, net", 'let f: own stream = open_read("x"); drop(f); let c: own stream = connect(ip(127, 0, 0, 1), 9, 1); drop(c);', "io, net")
    ok(FILES | NET | BOTH <= got, "file and net: both", got)

def program(name, text):
    src = f"{tmp}/{name}.ore"; open(src, "w").write(text); return build(src, name)
# A stream used for something that main has no permission for answers -13; Linux would end the program.
exe = program("beyond", """use io, net;
fn main() -> i64 uses write, net {
  let l: own stream = listen(ip(127, 0, 0, 1), 0);
  borrow s: stream@b = l { print_int(file_size(s)); print(" "); print_int(seek(s, 0)); print(" "); print_int(sync(s)); print("\\n"); }
  drop(l);
  return 0;
}
""")
ok(run(exe)[:2] == (0, "-13 -13 -13\n"), "file calls in a program without file: not permitted, no crash", run(exe))
# Files and sockets are closed on exec. F_GETFD is 1; FD_CLOEXEC is 1.
exe = program("closed", """use io, net;
global ARGS: [i64: 8];
fn flag[s](on: stream@s) -> i64 uses sys {
  raw { ARGS[0] = stream_id(on) & 4294967295; ARGS[1] = 1; return rt_machine(12, addr(ARGS)) & 1; }
}
fn main() -> i64 uses write, file, net, sys {
  let f: own stream = open_new("%s/closed.txt");
  let door: own stream = listen(ip(127, 0, 0, 1), 0);
  borrow file_: stream@f1 = f { print_int(flag(file_)); }
  borrow listener: stream@l1 = door {
    print_int(flag(listener));
    let made: own stream = connect(ip(127, 0, 0, 1), local_port(listener), 2000);
    let taken: own stream = accept(listener, 2000);
    borrow one: stream@m1 = made { print_int(flag(one)); }
    borrow two: stream@t1 = taken { print_int(flag(two)); }
    drop(made); drop(taken);
  }
  print("\\n");
  drop(f); drop(door);
  return 0;
}
""" % tmp)
ok(run(exe)[:2] == (0, "1111\n"), "a file, a listener, a connection made and one accepted are all closed on exec", run(exe))
# Writing to a connection that the other side has closed is an error, not SIGPIPE.
server = socket.create_server(("127.0.0.1", 0)); port = server.getsockname()[1]
def hang_up():
    c = server.accept()[0]; c.close()
threading.Thread(target=hang_up, daemon=True).start()
exe = program("pipe", """use io, net;
fn main() -> i64 uses write, net {
  let c: own stream = connect(ip(127, 0, 0, 1), %d, 5000);
  var e: i64 = 0; var n: i64 = 0;
  borrow s: stream@b = c {
    while (e == 0) && (n < 100000) { e = send_all(s, "into a closed connection\\n"); n = n + 1; }
  }
  print_int(i64(e < 0)); print("\\n");
  drop(c);
  return 0;
}
""" % port)
got = run(exe); server.close()
ok(got[:2] == (0, "1\n"), "a closed connection gives an error instead of ending the program", got)
# The time limit of connect: an address that nobody answers (reserved for documentation).
exe = program("slow", """use io, net;
fn main() -> i64 uses write, net, clock {
  let start: i64 = clock();
  let c: own stream = connect(ip(192, 0, 2, 1), 80, 700);
  var e: i64 = 0;
  borrow s: stream@b = c { e = stream_error(s); }
  drop(c);
  print_int(e); print(" "); print_int((clock() - start) / 1000000); print("\\n");
  return 0;
}
""")
got = run(exe); e, ms = (got[1].split() + ["0", "0"])[:2]
# a network without that route says so at once: also right
ok(got[0] == 0 and ((e == "-11" and 600 <= int(ms) < 5000) or (e in ("-101", "-111", "-113") and int(ms) < 5000)), "connect gives up after its time limit", got)

# The numbers and layouts that lib/darwin.ore translates to, as Apple's headers have them.
HEADERS = r"""
#include <stddef.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#define IS(x, v) _Static_assert((x) == (v), #x)
IS(O_CREAT, 512); IS(O_EXCL, 2048); IS(O_NOCTTY, 131072); IS(O_TRUNC, 1024); IS(O_APPEND, 8); IS(O_CLOEXEC, 16777216); IS(O_NONBLOCK, 4);
IS(AT_FDCWD, -2); IS(AT_REMOVEDIR, 128); IS(F_GETFD, 1); IS(F_SETFD, 2); IS(F_GETFL, 3); IS(F_SETFL, 4); IS(FD_CLOEXEC, 1); IS(F_FULLFSYNC, 51);
IS(SOL_SOCKET, 65535); IS(SO_REUSEADDR, 4); IS(SO_NOSIGPIPE, 4130); IS(SO_SNDTIMEO, 4101); IS(SO_RCVTIMEO, 4102); IS(SO_ERROR, 4103);
IS(IPPROTO_TCP, 6); IS(TCP_NODELAY, 1); IS(POLLIN, 1); IS(POLLOUT, 4);
IS(EAGAIN, 35); IS(EINPROGRESS, 36); IS(ENOTCONN, 57);
IS(offsetof(struct stat, st_mode), 4); IS(offsetof(struct stat, st_uid), 16); IS(offsetof(struct stat, st_gid), 20); IS(offsetof(struct stat, st_mtimespec), 48); IS(offsetof(struct stat, st_size), 96); IS(sizeof(struct stat), 144);
IS(sizeof(struct timeval), 16); IS(offsetof(struct timeval, tv_usec), 8); IS(sizeof(((struct timeval *)0)->tv_usec), 4);
IS(offsetof(struct sockaddr_in, sin_len), 0); IS(offsetof(struct sockaddr_in, sin_family), 1); IS(offsetof(struct sockaddr_in, sin_port), 2); IS(sizeof(struct sockaddr_in), 16);
"""
if shutil.which("cc"):
    open(tmp + "/headers.c", "w").write(HEADERS)
    r = subprocess.run(["cc", "-fsyntax-only", tmp + "/headers.c"], capture_output=True, text=True)
    ok(r.returncode == 0, "the constants of lib/darwin.ore are those of Apple's headers", r.stderr)

# HTTPS between two Ore programs: examples/http.ore with a key, examples/fetch.ore with its pin.
if shutil.which("openssl"):
    web = tmp + "/web"; os.mkdir(web); open(web + "/index.html", "w").write("<h1>served over TLS</h1>")
    key, crt = tmp + "/k.pem", tmp + "/c.pem"
    subprocess.run(["openssl", "genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256", "-pkeyopt", "ec_param_enc:named_curve", "-out", key], check=True, capture_output=True)
    subprocess.run(["openssl", "req", "-x509", "-key", key, "-subj", "/CN=localhost", "-days", "2", "-out", crt], check=True, capture_output=True)
    pem = tmp + "/server.pem"; open(pem, "w").write(open(key).read() + open(crt).read())
    public = subprocess.run(["openssl", "x509", "-in", crt, "-pubkey", "-noout"], check=True, capture_output=True).stdout
    der = subprocess.run(["openssl", "pkey", "-pubin", "-outform", "DER"], input=public, check=True, capture_output=True).stdout
    pin = base64.b64encode(hashlib.sha256(der).digest()).decode()
    server = subprocess.Popen([build(root + "/examples/http.ore", "http"), "0", web, pem], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        port = server.stdout.readline().split(":")[2].strip("/\n")
        got = run(build(root + "/examples/fetch.ore", "fetch"), "localhost", port, "/", pin)
        ok(got[0] == 0 and got[1].endswith("<h1>served over TLS</h1>"), "HTTPS from examples/http.ore to examples/fetch.ore", got)
    finally:
        server.kill(); server.wait()

got = run(build(root + "/examples/hello.ore", "hello"))
ok(got[:2] == (0, "hello from ore\n"), "examples/hello.ore", got)
# Files and network against peers written in Python, and the programs in examples/ with their own tests.
def suite(*args):
    r = subprocess.run([sys.executable, *args], cwd=root, capture_output=True, text=True, timeout=900)
    ok(r.returncode == 0, " ".join(os.path.relpath(a, root) if a.startswith(root) else a for a in args), "\n".join((r.stdout + r.stderr).splitlines()[-25:]))
suite(root + "/tests/io.py", "arm64 macos")
suite(root + "/tests/deadlines.py", "arm64 macos")
# HTTPS to any server needs the date, which lib/webtls.ore only asks Linux for so far.
dated = run(program("date", 'use webtls;\nfn main() -> i64 uses write, net, clock { print_int(i64(web_time() > 0)); return 0; }\n'))[1] == "1"
for test in sorted(glob.glob(root + "/tests/apps/[!_]*.py")):
    if os.path.basename(test) in ("sites.py", "issues.py") and not dated:
        print(f"NOT TESTED: tests/apps/{os.path.basename(test)}, which needs web_time of lib/webtls.ore to answer on macOS")
        continue
    suite(test)
print(f"{n - bad}/{n} macOS checks passed")
sys.exit(bad > 0)
