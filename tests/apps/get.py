#!/usr/bin/env python3
"""examples/get.ore builds, and says what is wrong when it cannot fetch. The HTTPS it does is tested by tests/tls/web.py:
it always calls port 443, which a test cannot serve without rights of the system."""
import socket, subprocess
from _common import CA, T, build, check, done, make
program = build("get")
def run(*a):
    r = subprocess.run([program, *a], capture_output=True, timeout=60); return r.returncode, r.stdout, r.stderr.decode()
r = run(); check("no arguments: how to call it", r[0] == 2 and r[1] == b"" and r[2].startswith("usage: get HOST PATH"), r)
open(f"{T}/empty.pem", "w").write("")
r = run("localhost", "/", f"{T}/empty.pem"); check("no trusted certificates: nothing is sent", r[0] == 1 and r[1] == b"" and "no trusted certificates" in r[2], r)
ca = make("ca", ext=CA)
r = run("bad host", "/", ca[0]); check("a host name with a space: refused", r[0] == 1 and r[1] == b"" and r[2] == "error -10005\n", r)
s = socket.socket()
try: s.connect(("127.0.0.1", 443)); listening = True
except OSError: listening = False
s.close()
if not listening:
    r = run("localhost", "/", ca[0]); check("nothing listening: an error and no output", r[0] == 1 and r[1] == b"" and r[2] == "error -111\n", r)
done()
