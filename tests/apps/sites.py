#!/usr/bin/env python3
"""examples/sites.ore against HTTPS servers that are fine, broken in one way each, or not there."""
import os, socket, subprocess
from _common import CA, T, build, check, done, leaf, make, serve
program = build("sites")
ca = make("ca", ext=CA); other = make("other", ext=CA)
seen = []
def respond(method, path, headers, body):
    seen.append((method, path))
    if path == "/missing": return 404, b"no"
    if path == "/broken": return 500, b"no"
    if path == "/nohead" and method == "HEAD": return 405, b""
    return 200, b"x" * 100000
good = serve(make("good", by=ca, ext=leaf()), respond)
old = serve(make("old", by=ca, ext=leaf(), days=-1), respond)
name = serve(make("name", by=ca, ext=leaf("DNS:other.example.test")), respond)
unknown = serve(make("unknown", by=other, ext=leaf()), respond)
s = socket.socket(); s.bind(("127.0.0.1", 0)); closed = s.getsockname()[1]; s.close()
def run(text, *more):
    open(f"{T}/list.txt", "w").write(text)
    r = subprocess.run([program, f"{T}/list.txt", *(more or [ca[0]])], capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout.splitlines(), r.stderr
def is_line(line, state, status, site, why=""):
    words = line.split()
    return words[:2] == [state, status] and words[3:5] == ["ms", site] and " ".join(words[5:]) == why
want = [(f"localhost:{good}", "ok", "200", ""), (f"https://127.0.0.1:{good}/a?b=1", "ok", "200", ""), (f"localhost:{good}/missing", "FAIL", "404", ""),
        (f"localhost:{good}/broken", "FAIL", "500", ""), (f"localhost:{good}/nohead", "ok", "200", ""),
        (f"localhost:{old}", "FAIL", "-", "certificate expired or not yet valid"), (f"localhost:{name}", "FAIL", "-", "certificate is for another name"),
        (f"localhost:{unknown}", "FAIL", "-", "no trusted authority signed its certificate"), (f"localhost:{closed}", "FAIL", "-", "connection refused")]
code, out, err = run("# sites\n\n" + "".join(f"  {w[0]}  \r\n" for w in want))
check("one line per site, in the order of the file", code == 1 and len(out) == len(want) and all(is_line(l, w[1], w[2], w[0], w[3]) for l, w in zip(out, want)), (code, out, err))
check("the count of good ones", err.endswith("3 of 9 fine\n"), err)
check("HEAD, and GET only where HEAD is refused", ("GET", "/nohead") in seen and [m for m, p in seen if m == "GET"] == ["GET"] and ("HEAD", "/a?b=1") in seen, seen)
code, out, err = run(f"localhost:{good}\n127.0.0.1:{good}\n")
check("all fine: exit code 0", (code, len(out)) == (0, 2), (code, out, err))
code, out, err = run("".join(f"localhost:{good}/{i}\n" for i in range(200)))
check("200 sites", code == 0 and [l.split()[4] for l in out] == [f"localhost:{good}/{i}" for i in range(200)], (code, out[:3], err))
code, out, err = run("does-not-exist.invalid\n")
check("a name that does not exist", code == 1 and len(out) == 1 and out[0].startswith("FAIL    -"), (code, out, err))
for what, text in (("a port that is no number", "localhost:x\n"), ("a port out of range", "localhost:70000\n"), ("no host", ":443\n"), ("an empty list", "# nothing\n"), ("too many sites", "a\n" * 1001)):
    code, out, err = run(text)
    check(f"{what}: refused", code == 2 and out == [], (code, out, err))
code, out, err = run("bad host name\n")
check("a host name with spaces fails before any connection", code == 1 and out[0].endswith("not a usable host name or path"), (code, out, err))
r = subprocess.run([program, f"{T}/none.txt"], capture_output=True, text=True)
check("no list: exit code 2", r.returncode == 2 and r.stdout == "", (r.returncode, r.stderr))
open(f"{T}/empty.pem", "w").write("")
code, out, err = run(f"localhost:{good}\n", f"{T}/empty.pem")
check("no trusted certificates: nothing is checked", code == 2 and out == [], (code, out, err))
done()
