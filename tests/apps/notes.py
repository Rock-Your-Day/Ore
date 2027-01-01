#!/usr/bin/env python3
"""examples/notes.ore against an HTTP client of Python: what each request does, what is refused, that notes survive a
restart, and that a damaged file is never written over.  notes.py [TARGET]"""
import concurrent.futures as cf, http.client, json, os, random, socket, subprocess, sys
from _common import T, build, check, done
program = build("notes", sys.argv[1] if len(sys.argv) > 1 else None)
token = "0123456789abcdef0123456789abcdef"
open(f"{T}/token", "w").write(token + "\nanother line\n")
data = f"{T}/data"; os.mkdir(data, 0o700); store = data + "/notes.json"
def start():
    p = subprocess.Popen([program, "0", data, f"{T}/token"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    line = p.stdout.readline().decode()
    if not line.startswith("notes on http://127.0.0.1:"): sys.exit(f"did not start: {line!r} {p.stderr.read()!r}")
    return p, int(line.split(":")[2].split("/")[0])
server, port = start()
def ask(method, path, body=None, auth="Bearer " + token, kind="application/json"):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    headers = {}
    if auth is not None: headers["Authorization"] = auth
    if body is not None:
        headers["Content-Type"] = kind
        if not isinstance(body, (bytes, str)): body = json.dumps(body)
        if isinstance(body, str): body = body.encode()
    c.request(method, path, body, headers); r = c.getresponse(); raw = r.read(); kind = r.headers.get("Content-Type"); c.close()
    return r.status, json.loads(raw) if kind == "application/json" else raw          # a request over 32 KB is refused by lib/http in text
for what, auth in (("no token", None), ("a wrong token", "Bearer " + "x" * len(token)), ("a longer token", "Bearer " + token + "x"), ("a shorter token", "Bearer " + token[:-1]), ("the token without Bearer", token), ("another scheme", "Basic " + token)):
    got = [ask("GET", "/notes", auth=auth), ask("POST", "/notes", {"text": "x"}, auth=auth), ask("GET", "/elsewhere", auth=auth)]
    check(f"{what}: 401 for everything", all(s == 401 for s, _ in got), got)
check("no file yet: no notes", ask("GET", "/notes") == (200, {"notes": []}) and not os.path.exists(store))
check("create", ask("POST", "/notes", {"text": "buy milk"}) == (201, {"id": 1, "text": "buy milk"}))
odd = 'quotes " and \\ and\nnew lines, tabs\t, ünïcode 漢字 🎉 and </script> \x01'
check("any text comes back as it went in", ask("POST", "/notes", json.dumps({"text": odd}, ensure_ascii=False)) == (201, {"id": 2, "text": odd}), ask("GET", "/notes/2"))
check("escaped in the request too", ask("POST", "/notes", '{"text":"a\\u0041\\ud83c\\udf89"}') == (201, {"id": 3, "text": "aA🎉"}))
check("read one", ask("GET", "/notes/1") == (200, {"id": 1, "text": "buy milk"}))
check("read all", ask("GET", "/notes") == (200, {"notes": [{"id": 1, "text": "buy milk"}, {"id": 2, "text": odd}, {"id": 3, "text": "aA🎉"}]}), ask("GET", "/notes"))
check("the file is JSON with the same", json.load(open(store, encoding="utf-8"))["next"] == 4)
check("delete", ask("DELETE", "/notes/3") == (200, {"deleted": 3}) and ask("GET", "/notes/3")[0] == 404 and ask("DELETE", "/notes/3")[0] == 404)
check("a number is never used again", ask("POST", "/notes", {"text": "next"}) == (201, {"id": 4, "text": "next"}))
got = [(p, ask("GET", p)[0]) for p in ("/", "/notes/", "/notes/0", "/notes/x", "/notes/1x", "/notes/-1", "/notes/999", "/notes/99999999999999999999", "/notes/../token", "/notes/%31", "/Notes", "/token")]
check("no other paths", all(s == 404 for _, s in got), got)
got = [(m, p, ask(m, p)[0]) for m, p in (("PUT", "/notes/1"), ("PATCH", "/notes/1"), ("DELETE", "/notes"), ("POST", "/notes/1"), ("PUT", "/notes"))]
check("no other methods", all(s == 405 for *_, s in got), got)
before = open(store, "rb").read()
bad = [("not JSON", "{", 400), ("no text", {"note": "x"}, 400), ("empty text", {"text": ""}, 400), ("a number as text", {"text": 5}, 400), ("a list", [1], 400), ("two values", '{"text":"a"} {}', 400), ("4001 bytes", {"text": "x" * 4001}, 413), ("40000 bytes", {"text": "x" * 40000}, 413), ("deeply nested", "[" * 20000, 400)]
for what, body, want in bad:
    s, j = ask("POST", "/notes", body)
    check(f"{what}: {want}", s == want, (s, j))
s, j = ask("POST", "/notes", {"text": "x"}, kind="text/plain")
check("another content type: 400", s == 400, (s, j))
check("nothing refused was written", open(store, "rb").read() == before)
check("4000 bytes are fine", ask("POST", "/notes", {"text": "y" * 4000})[0] == 201)
with cf.ThreadPoolExecutor(8) as ex: made = list(ex.map(lambda i: ask("POST", "/notes", {"text": f"c{i}"}), range(60)))
kept = {n["id"]: n["text"] for n in ask("GET", "/notes")[1]["notes"]}
check("60 at once: all kept, no number twice", all(s == 201 for s, _ in made) and len({j["id"] for _, j in made}) == 60 and all(kept[j["id"]] == j["text"] for _, j in made), made[:3])
rnd = random.Random(1)
for i in range(60):
    try:
        with socket.create_connection(("127.0.0.1", port), 10) as c:
            c.sendall(rnd.randbytes(rnd.randrange(1, 3000)) + b"\r\n\r\n"); c.shutdown(socket.SHUT_WR)
            while c.recv(65536): pass
    except OSError: pass
check("still there after junk", server.poll() is None and ask("GET", "/notes/1")[0] == 200)
server.kill(); server.wait(); server, port = start()
check("notes survive a restart", ask("GET", "/notes/1") == (200, {"id": 1, "text": "buy milk"}) and ask("POST", "/notes", {"text": "after"})[1]["id"] == max(kept) + 1)
for what, content in (("not JSON", b"{ broken"), ("empty", b""), ("another shape", b'{"next":2,"notes":{}}'), ("a number used twice ahead", b'{"next":1,"notes":[{"id":5,"text":"x"}]}'), ("a note without text", b'{"next":3,"notes":[{"id":1}]}')):
    open(store, "wb").write(content)
    got = [ask("GET", "/notes")[0], ask("POST", "/notes", {"text": "x"})[0], ask("DELETE", "/notes/1")[0]]
    check(f"a file that is {what}: 500, and left as it is", got == [500, 500, 500] and open(store, "rb").read() == content, got)
json.dump({"next": 1001, "notes": [{"id": i, "text": "n"} for i in range(1, 1001)]}, open(store, "w"))
check("1000 notes: no more", ask("POST", "/notes", {"text": "x"})[0] == 413 and len(ask("GET", "/notes")[1]["notes"]) == 1000)
server.kill(); server.wait()
open(f"{T}/short", "w").write("tooshort\n"); open(f"{T}/spaced", "w").write("sixteen or more but spaced\n")
for what, args in (("a short token", ["0", data, f"{T}/short"]), ("a token with spaces", ["0", data, f"{T}/spaced"]), ("no token file", ["0", data, f"{T}/missing"]), ("a bad port", ["x", data, f"{T}/token"]), ("too few arguments", ["0", data])):
    r = subprocess.run([program, *args], capture_output=True, timeout=30)
    check(f"{what}: does not start", r.returncode == 2 and r.stdout == b"", (r.returncode, r.stdout, r.stderr))
done()
