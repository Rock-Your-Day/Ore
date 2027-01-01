#!/usr/bin/env python3
"""examples/store: random requests against a Python dictionary, then what a database must survive: being killed while it
writes, a file that ends at any byte, damaged files, a full disk, and a second program on the same files.  store.py [SEED]"""
import http.client, json, os, random, resource, shutil, signal, socket, struct, subprocess, sys, threading, time
from urllib.parse import quote
from _common import T, build, check, done, start
seed = int(sys.argv[1]) if len(sys.argv) > 1 else int(time.time()); rnd = random.Random(seed); print("seed", seed)
program = build("store", None, "-H", "2000000000"); token = "0123456789abcdef0123456789abcdef"; open(f"{T}/token", "w").write(token + "\n")
class Store:
    def __init__(self, name, **more):
        self.dir = f"{T}/{name}"; os.makedirs(self.dir, exist_ok=True); self.log = self.dir + "/store.log"; self.more = more; self.start()
    def start(self, **more):
        self.p = start([program, "0", self.dir, f"{T}/token"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, **(more or self.more)); self.c = None
        line = self.p.stdout.readline().decode(); self.keys = None
        if line.startswith("store on "): self.port = int(line.split(":")[2].split("/")[0]); self.keys = int(line.split(" with ")[1].split()[0])
        else: self.p.wait()
    def stop(self, how=signal.SIGKILL):
        if self.c: self.c.close()
        self.p.send_signal(how); self.p.wait(); return self.p.stderr.read().decode()
    def again(self): err = self.stop(); self.start(); return err
    def ask(self, method, path, body=None, auth="Bearer " + token, **headers):
        """over one connection for as long as the server keeps it"""
        head = {k.replace("_", "-"): v for k, v in headers.items()}
        if auth: head["Authorization"] = auth
        if isinstance(body, (list, dict)): body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str): body = body.encode()
        for last in (False, True):
            try:
                if not self.c: self.c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
                self.c.request(method, path, body, head); r = self.c.getresponse(); raw = r.read(); self.head = r.headers; break
            except (http.client.RemoteDisconnected, BrokenPipeError, ConnectionResetError):
                self.c.close(); self.c = None           # it was idle and others were waiting; asked again once
                if last: raise
        if r.will_close: self.c.close(); self.c = None
        return r.status, json.loads(raw) if r.headers["Content-Type"] == "application/json" and method != "HEAD" else raw
    def put(self, key, value, **h): return self.ask("PUT", "/kv/" + quote(key, safe=""), value, **h)
    def get(self, key): return self.ask("GET", "/kv/" + quote(key, safe=""))
    def delete(self, key, **h): return self.ask("DELETE", "/kv/" + quote(key, safe=""), **h)
    def all(self):
        """every key and value, by pages"""
        out = {}; after = ""
        while True:
            s, page = self.ask("GET", f"/keys?limit=100&after={quote(after, safe='')}")
            for k in page["keys"]: out[k["key"]] = (self.get(k["key"])[1], k["version"])
            if not page["more"]: return out
            after = page["keys"][-1]["key"]

# ---- the interface ----
s = Store("one")
check("an empty store", s.keys == 0 and s.ask("GET", "/stats") == (200, {"keys": 0, "version": 0, "file_bytes": 0, "live_bytes": 0}) and s.get("a")[0] == 404 and s.ask("GET", "/keys") == (200, {"keys": [], "more": False}))
check("put: new, then replaced", s.put("a", b"one") == (201, {"version": 1}) and s.put("a", b"two") == (200, {"version": 2}))
check("get, with the version", s.get("a") == (200, b"two") and s.head["ETag"] == '"2"' and s.head["Content-Type"] == "application/octet-stream")
check("head", s.ask("HEAD", "/kv/a") == (200, b"") and s.head["Content-Length"] == "3" and s.ask("HEAD", "/kv/none")[0] == 404)
check("only if the version is still there", s.put("a", b"x", If_Match='"1"')[0] == 412 and s.put("a", b"three", If_Match='"2"') == (200, {"version": 3}) and s.delete("a", If_Match='"2"')[0] == 412 and s.put("none", b"", If_Match='"1"')[0] == 412)
check("only if it is new", s.put("a", b"x", If_None_Match="*")[0] == 412 and s.put("b", b"", If_None_Match="*") == (201, {"version": 4}) and s.get("b") == (200, b""))
check("delete", s.delete("a") == (200, {"version": 5}) and s.get("a")[0] == 404 and s.delete("a")[0] == 404)
odd = ["ünï/côdé", "漢字 🎉", "a/b/../c", "100%", "a b+c&d=e?f#g", "x" * 512, '"q\\']
check("keys of every kind", all(s.put(k, k.encode())[0] == 201 for k in odd) and all(s.get(k) == (200, k.encode()) for k in odd) and [k["key"] for k in s.ask("GET", "/keys")[1]["keys"]] == sorted(odd + ["b"], key=str.encode))
got = [s.ask("GET", "/kv/" + k)[0] for k in ("", "%", "%4", "%zz", "%ff", "%c3", "a%00b", "%0a", "x" * 513, "%ed%a0%80")]; check("keys that are refused", got == [400] * 10, got)
check("prefix, after and limit", [k["key"] for k in s.ask("GET", "/keys?prefix=" + quote("a"))[1]["keys"]] == ["a b+c&d=e?f#g", "a/b/../c"] and s.ask("GET", "/keys?limit=1&after=b")[1] == {"keys": [{"key": "x" * 512, "size": 512, "version": s.ask("GET", "/keys?prefix=xx")[1]["keys"][0]["version"]}], "more": True})
got = [s.ask("GET", "/keys?" + q)[0] for q in ("limit=0", "limit=1001", "limit=x", "after=%", "prefix=%zz", "limit=-5")]; check("wrong queries: 400", got == [400] * 6, got)
v = s.ask("GET", "/stats")[1]["version"]
check("a batch", s.ask("POST", "/batch", [{"check": "b", "version": 4}, {"check": "new", "version": 0}, {"put": "new", "value": "ñ"}, {"delete": "b"}, {"put": "two", "value": ""}, {"delete": "never there"}]) == (200, {"version": v + 1}) and s.get("new") == (200, "ñ".encode()) and s.get("b")[0] == 404 and s.get("two") == (200, b""))
before = s.all(); size = os.path.getsize(s.log)
check("a batch with a check that fails changes nothing", s.ask("POST", "/batch", [{"put": "new", "value": "no"}, {"check": "two", "version": 1}])[0] == 409)
wrong = ["{", "{}", "[]", "[1]", '[{"put":"a"}]', '[{"put":"a","value":5}]', '[{"put":"a","value":"x","delete":"b"}]', '[{"put":"","value":"x"}]', '[{"check":"a"}]', '[{"check":"a","version":-1}]', '[{"put":"a\\nb","value":"x"}]', '[{"put":"ok","value":"x"},{"delete":"' + "k" * 513 + '"}]', json.dumps([{"delete": "a"}] * 10001)]
got = [s.ask("POST", "/batch", b)[0] for b in wrong]; check("wrong batches: 400, and nothing of them happens", got == [400] * len(wrong) and s.all() == before and os.path.getsize(s.log) == size, got)
got = [s.ask(m, p)[0] for m, p in (("POST", "/kv/a"), ("PUT", "/keys"), ("GET", "/batch"), ("DELETE", "/stats"), ("GET", "/"), ("GET", "/kv"), ("GET", "/../token"))]; check("other methods and paths", got == [405] * 4 + [404] * 3, got)
got = [s.ask(m, p, auth=a)[0] for a in (None, "Bearer x", "Bearer " + token + "x", "Basic " + token) for m, p in (("GET", "/kv/new"), ("PUT", "/kv/new"), ("GET", "/nothing"))]; check("without the token: 401 for everything", got == [401] * 12, got)
got = [s.put("a", b"x", **{k: v})[0] for k, v in (("If_Match", "1"), ("If_Match", '"x"'), ("If_Match", '"'), ("If_None_Match", '"1"'))]; check("conditions that cannot be read: 400", got == [400] * 4, got)
big = rnd.randbytes(4194304); check("4 MB, and not a byte more", s.put("big", big)[0] == 201 and s.get("big") == (200, big) and s.put("big", big + b"x")[0] == 413 and s.get("big") == (200, big))
before = s.all(); s.again(); check("everything is there after a restart", s.all() == before and s.keys == len(before)); s.stop()

# ---- random requests and a dictionary; now and then the program is killed ----
s = Store("random"); model = {}; names = [f"k{i}" for i in range(25)] + ["deep/" + c for c in "abcé"]; wrong = []; version = 0
for i in range(900):
    k = rnd.choice(names); how = rnd.random(); now = model.get(k, (None, 0))[1]
    if how < .4:
        value = rnd.randbytes(rnd.choice([0, 1, 10, 300, 5000])); st, j = s.put(k, value)
        if st != (200 if now else 201) or j["version"] <= version: wrong.append((i, k, st, j))
        version = j["version"]; model[k] = (value, version)
    elif how < .5:
        st, j = s.delete(k)
        if st != (200 if now else 404): wrong.append((i, k, st, j))
        if now: version = j["version"]; del model[k]
    elif how < .65:
        entries = []; new = dict(model); good = True
        for _ in range(rnd.randint(1, 6)):
            k = rnd.choice(names); kind = rnd.randrange(4)
            if kind == 0: v = model.get(k, (0, 0))[1] + (rnd.random() < .15); entries.append({"check": k, "version": v}); good = good and v == model.get(k, (0, 0))[1]
            elif kind == 1: entries.append({"delete": k}); new.pop(k, None)
            else: t = rnd.choice(["", "text", "ü" * 50]); entries.append({"put": k, "value": t}); new[k] = (t.encode(), version + 1)
        st, j = s.ask("POST", "/batch", entries)
        if st != (200 if good else 409): wrong.append((i, entries, st, j))
        if st == 200: model = new; version = j["version"]
    elif how < .97:
        st, j = s.get(k)
        if (st, j) != ((200, model[k][0]) if now else (404, {"error": "there is no such key"})): wrong.append((i, k, st))
    else: s.again()
check("900 random requests with restarts: as a dictionary", not wrong and s.all() == model, wrong[:3])
s.stop()

# ---- killed while several clients write ----
lost = []; partly = []
for turn in range(6):
    s = Store("killed") if turn == 0 else s
    if turn: s.start()
    sure = [{} for _ in range(4)]; maybe = [{} for _ in range(4)]
    def write(n, port=s.port):
        i = 0
        while True:
            i += 1; k = f"t{turn}c{n}k{i % 20}"; maybe[n][k] = i          # two keys that change together
            try:
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                c.request("POST", "/batch", json.dumps([{"put": k, "value": str(i) + "x" * (i % 3000)}, {"put": k + "'", "value": str(i)}]), {"Authorization": "Bearer " + token}); r = c.getresponse(); r.read(); c.close()
                if r.status != 200: return
            except (OSError, http.client.HTTPException): return
            sure[n][k] = i
    threads = [threading.Thread(target=write, args=(n,)) for n in range(4)]
    for t in threads: t.start()
    time.sleep(.15 + rnd.random() * .25); s.p.kill(); s.p.wait(); s.p.stderr.close()
    for t in threads: t.join()
    s.start(); now = s.all()
    for n in range(4):
        for k, i in maybe[n].items():
            have = int(now[k][0].split(b"x")[0]) if k in now else 0; other = int(now[k + "'"][0]) if k + "'" in now else 0
            if have < sure[n].get(k, 0) or have > i: lost.append((k, have, sure[n].get(k), i))
            if have != other: partly.append((k, have, other))
    wrote = sum(len(x) for x in sure); s.stop()
check(f"killed 6 times while 4 clients write: nothing confirmed is lost ({wrote} keys in the last turn)", not lost and wrote > 0, lost[:3]); check("and every batch is there as a whole or not at all", not partly, partly[:3])

# ---- a file that ends anywhere in its last change, and damage ----
s = Store("torn"); s.put("first", b"1"); s.put("second", b"22"); before = s.all(); whole = os.path.getsize(s.log); s.ask("POST", "/batch", [{"put": "third", "value": "333"}, {"delete": "first"}]); after = s.all(); s.stop(); data = open(s.log, "rb").read(); wrong = []
def opened(content):
    open(s.log, "wb").write(content); s.start(); r = s.all() if s.keys is not None else None; more = s.put("more", b"m")[0] if r is not None else None
    if r is not None: s.stop(); s.start(); good = s.get("more") == (200, b"m"); s.stop(); return r, more == 201 and good
    err = s.p.stderr.read().decode(); return err, open(s.log, "rb").read() == content
for cut in range(whole, len(data)):
    if opened(data[:cut]) != (before, True): wrong.append(cut)
    if cut % 9 == 0 and opened(data[:cut] + bytes(rnd.randrange(1, 9000))) != (before, True): wrong.append((cut, "zeros"))
check(f"cut at each of the last {len(data) - whole} bytes: the change is gone as a whole, and the store goes on", not wrong, wrong[:5])
check("not cut: all of it", opened(data) == (after, True)); wrong = []
for at in sorted(rnd.sample(range(whole), 60)):
    hurt = bytearray(data); hurt[at] ^= 1 << rnd.randrange(8); err, same = opened(bytes(hurt))
    if not (isinstance(err, str) and "the file is damaged at byte" in err and same and s.p.returncode == 1): wrong.append((at, err, same))
check("one flipped bit before the last change: refused, and the file is left as it was", not wrong, wrong[:3])
check("a file of something else: refused, and left as it was", all("not one that this program wrote" in str(r[0]) and r[1] for r in map(opened, (b"hello\n" * 5, b"x", bytes(100)))))
check("half of the very first change: an empty store", opened(data[:30]) == ({}, True) and opened(data[:3]) == ({}, True))

# ---- old values are cleared away ----
s = Store("compact"); keep = {f"keep{i}": rnd.randbytes(200) for i in range(50)}
for k, v in keep.items(): s.put(k, v)
versions = {k: v[1] for k, v in s.all().items()}; most = 0
for i in range(24): s.put("big", bytes([i]) * 1000000); most = max(most, os.path.getsize(s.log))
st = s.ask("GET", "/stats")[1]; now = s.all()
check("24 MB written, never more than 8 MB kept", most < 8000000 and st["file_bytes"] < 8000000 and st["keys"] == 51 and st["version"] == 74, (most, st))
check("values and versions are as before", all(now[k] == (v, versions[k]) for k, v in keep.items()) and now["big"] == (bytes([23]) * 1000000, 74))
s.delete("big"); last = s.ask("GET", "/stats")[1]["version"]; s.again(); check("a version is never used again", s.put("x", b"")[1]["version"] == last + 1)
open(s.log + ".new", "wb").write(b"left behind by a crash"); before = s.all()
for i in range(8): s.put("big", bytes([i]) * 1000000)
check("a new file that a crash left unfinished does no harm", {k: v for k, v in s.all().items() if k != "big"} == before and not os.path.exists(s.log + ".new")); s.stop()

# ---- a full disk: a limit for the size of files does the same. macOS counts only the bytes of one call when a file is appended to ----
def small(): signal.signal(signal.SIGXFSZ, signal.SIG_IGN); resource.setrlimit(resource.RLIMIT_FSIZE, (300000, 300000))
s = Store("full", preexec_fn=small); s.put("a", b"small"); good = [s.put(f"v{i}", bytes(100000 if i < 2 else 400000))[0] for i in range(5)]; have = {k: v[0] for k, v in s.all().items()}
check("a full disk: 500, and what was there can be read", good == [201, 201, 500, 500, 500] and have == {"a": b"small", "v0": bytes(100000), "v1": bytes(100000)}, (good, list(have)))
check("what still fits is taken", s.put("b", b"fits")[0] == 201); s.stop(); s.start(preexec_fn=None, close_fds=True)
check("with room again all is well", {k: v[0] for k, v in s.all().items() if k != "b"} == have and s.put("v2", bytes(100000))[0] == 201, s.keys)

# ---- a second program on the same directory ----
t = Store("full"); a = s.put("s", b"from the first")[0]; b = t.put("t", b"from the second"); c = t.put("t", b"from the second"); d = s.put("s2", b"again"); e = s.put("s2", b"again")
both = {k: v[0] for k, v in s.all().items()}; s.stop(); t.stop(); s.start(); now = {k: v[0] for k, v in s.all().items()}
check("two programs on one directory notice each other and damage nothing", a == 201 and b[0] == 500 and c[0] == 201 and d[0] == 500 and e[0] == 201 and both == now and now["t"] == b"from the second" and now["s"] == b"from the first", (a, b, c, d, e))

# ---- nonsense ----
for i in range(80):
    try:
        with socket.create_connection(("127.0.0.1", s.port), 10) as c:
            c.sendall(rnd.choice([b"", b"PUT /kv/x HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer " + token.encode() + b"\r\nContent-Length: 50\r\n\r\n"]) + rnd.randbytes(rnd.randrange(1, 49))); c.shutdown(socket.SHUT_WR)
            while c.recv(65536): pass
    except OSError: pass
check("80 connections with nonsense or half a request: nothing changed", {k: v[0] for k, v in s.all().items()} == now); err = s.stop()
for a, want in (([], "usage"), (["x", T, f"{T}/token"], "bad port"), (["0", T, f"{T}/none"], "token file"), (["0", T], "usage")):
    r = subprocess.run([program, *a], capture_output=True, text=True, timeout=20); check(f"called with {a[:1]}...: {want}", r.returncode == 2 and want in r.stderr, r)
done()
