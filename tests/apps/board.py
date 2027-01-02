#!/usr/bin/env python3
"""examples/board: the web page and the API, random changes against the same board kept in Python, and what it must
withstand: requests from other sites, bad input, damaged files, many callers at once, and being killed while it saves.
board.py [SEED]"""
import calendar, concurrent.futures as cf, copy, http.client, json, os, random, shutil, subprocess, sys, threading, time
from _common import T, root, build, check, done, start
seed = int(sys.argv[1]) if len(sys.argv) > 1 else int(time.time()); rnd = random.Random(seed); print("seed", seed)
program = build("board"); web = root + "/examples/board/web"
class Board:
    def __init__(self, name, web_=web):
        self.dir = f"{T}/{name}"; self.file = self.dir + "/board.json"; self.web = web_; self.start()
    def start(self):
        self.p = start([program, "0", self.dir, self.web], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        line = self.p.stdout.readline().decode()
        self.port = int(line.split(":")[2].split("/")[0]) if line.startswith("board on ") else None
        if self.port is None: self.p.wait()
    def stop(self):
        self.p.kill(); self.p.wait(); return self.p.stderr.read().decode()
    def ask(self, method, path, body=None, headers=None):
        """(status, what came back: parsed if it is JSON)"""
        h = dict(headers or {})
        if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False); h.setdefault("Content-Type", "application/json")
        if isinstance(body, str): body = body.encode()
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            c.request(method, path, body, h); r = c.getresponse(); data = r.read(); self.head = r.headers
        finally: c.close()
        if data and r.headers["Content-Type"] == "application/json": data = json.loads(data)
        return r.status, data
    def board(self): return self.ask("GET", "/api/board")[1]
    def text(self): return open(self.file, "rb").read() if os.path.exists(self.file) else None

# ---- a new board, and its page ----
b = Board("new")
first = b.board()
check("a new board has three columns and no cards", first == {"version": 1, "next": 4, "columns": [{"id": 1, "name": "To do"}, {"id": 2, "name": "Doing"}, {"id": 3, "name": "Done"}], "cards": []}, first)
check("the data directory is made, and nothing is written yet", os.path.isdir(b.dir) and b.text() is None)
for path, name, kind in (("/", "index.html", "text/html; charset=utf-8"), ("/app.js", "app.js", "text/javascript; charset=utf-8"), ("/style.css", "style.css", "text/css; charset=utf-8"), ("/icon.svg", "icon.svg", "image/svg+xml"), ("/?from=a-bookmark", "index.html", "text/html; charset=utf-8")):
    status, data = b.ask("GET", path)
    check(f"{path} is {name}", status == 200 and data == open(f"{web}/{name}", "rb").read() and b.head["Content-Type"] == kind, (status, b.head["Content-Type"]))
    check(f"{path} may run and load only what comes from here", "default-src 'self'" in b.head["Content-Security-Policy"] and "frame-ancestors 'none'" in b.head["Content-Security-Policy"] and b.head["X-Content-Type-Options"] == "nosniff", b.head)
status, data = b.ask("HEAD", "/")
check("HEAD of the page", status == 200 and data == b"" and int(b.head["Content-Length"]) == os.path.getsize(web + "/index.html"), (status, data, b.head))
for path in ("/nothing", "/../README.md", "/web/app.js", "//app.js", "/%2e%2e/4_main.ore", "/4_main.ore", "/app.js/", "/api", "/api/", "/api/nothing", "/api/board/x", "/api/cards/1/2/3"):
    status, data = b.ask("GET", path)
    check(f"{path}: not found", status == 404 and "error" in data, (status, data))
check("the page takes only GET", b.ask("POST", "/", {})[0] == 405 and b.ask("DELETE", "/app.js")[0] == 405)
# only files that a browser can use are served, and no link leads out
os.makedirs(T + "/web2/more"); open(T + "/web2/index.html", "w").write("<p>mine</p>"); open(T + "/web2/notes.txt", "w").write("secret"); open(T + "/web2/more/a.js", "w").write("1"); open(T + "/outside.html", "w").write("secret"); os.symlink(T + "/outside.html", T + "/web2/out.html")
w = Board("web2-data", T + "/web2")
check("another web directory is served", w.ask("GET", "/")[1] == b"<p>mine</p>")
check("but not other kinds of files, directories or links", [w.ask("GET", p)[0] for p in ("/notes.txt", "/more/a.js", "/a.js", "/out.html")] == [404] * 4)
w.stop()
r = subprocess.run([program, "0", T + "/none", T + "/web2/more"], capture_output=True, text=True, timeout=30)
check("a directory without index.html is no web directory", r.returncode == 2 and "index.html" in r.stderr, (r.returncode, r.stderr))
for a in ([], ["x", T + "/d", web], ["70000", T + "/d", web]):
    check(f"arguments {a[:1]} are refused", subprocess.run([program, *a], capture_output=True, timeout=30).returncode == 2)

# ---- only from this machine's own page ----
port = b.port; add = {"column": 1, "title": "from elsewhere"}
for host, good in ((f"127.0.0.1:{port}", True), (f"localhost:{port}", True), ("evil.example", False), (f"evil.example:{port}", False), (f"127.0.0.1.evil.example:{port}", False), ("127.0.0.1:1", False), ("127.0.0.1", False), (f"localhostx:{port}", False)):
    status, data = b.ask("GET", "/api/board", headers={"Host": host})
    check(f"Host {host!r}: {'answered' if good else 'refused'}", status == (200 if good else 403), (status, data))
for origin in ("http://evil.example", "null", f"https://127.0.0.1:{port}", "http://127.0.0.1:1", f"http://127.0.0.1.evil.example:{port}"):
    status, data = b.ask("POST", "/api/cards", add, headers={"Origin": origin})
    check(f"Origin {origin!r}: refused", status == 403, (status, data))
for kind in ({}, {"Content-Type": "text/plain"}, {"Content-Type": "application/x-www-form-urlencoded"}):
    status, data = b.ask("POST", "/api/cards", json.dumps(add), headers=kind)
    check(f"a change sent as {kind.get('Content-Type', 'nothing')}: refused", status == 415, (status, data))
check("none of these changed anything", b.board() == first and b.text() is None)
status, data = b.ask("POST", "/api/cards", add, headers={"Origin": f"http://localhost:{port}", "Host": f"localhost:{port}"})
check("the page itself may", status == 201 and len(data["cards"]) == 1, (status, data))
before = b.board(); saved = b.text()

# ---- bad input changes nothing ----
card = before["cards"][0]["id"]
bad = [("POST", "/api/cards", "not JSON", 400), ("POST", "/api/cards", "[1]", 400), ("POST", "/api/cards", "", 400), ("POST", "/api/cards", {"title": "x"}, 400), ("POST", "/api/cards", {"column": 9, "title": "x"}, 400),
       ("POST", "/api/cards", {"column": 1.5, "title": "x"}, 400), ("POST", "/api/cards", {"column": "1", "title": "x"}, 400), ("POST", "/api/cards", {"column": 1}, 400), ("POST", "/api/cards", {"column": 1, "title": "   "}, 400),
       ("POST", "/api/cards", {"column": 1, "title": 5}, 400), ("POST", "/api/cards", {"column": 1, "title": "x" * 201}, 400), ("POST", "/api/cards", {"column": 1, "title": "two\nlines"}, 400), ("POST", "/api/cards", {"column": 1, "title": "bell\x07"}, 400),
       ("POST", "/api/cards", {"column": 1, "title": "x", "text": "y" * 4001}, 400), ("POST", "/api/cards", {"column": 1, "title": "x", "text": "\x00"}, 400), ("POST", "/api/cards", {"column": 1, "title": "x", "text": ["y"]}, 400),
       ("POST", "/api/cards", {"column": 1, "title": "x", "due": "2027-02-29"}, 400), ("POST", "/api/cards", {"column": 1, "title": "x", "due": "2027-1-1"}, 400), ("POST", "/api/cards", {"column": 1, "title": "x", "due": "tomorrow"}, 400),
       ("POST", "/api/cards", {"column": 1, "title": "x", "label": "pink"}, 400), ("POST", "/api/cards", b'{"column":1,"title":"\xff"}', 400), ("POST", "/api/cards", b'{"column":1,"title":"\xc0\xaf"}', 400),
       ("PATCH", f"/api/cards/{card}", {"title": "x"}, 400), ("PATCH", f"/api/cards/{card}", {"version": 1, "title": ""}, 400), ("PATCH", f"/api/cards/{card}", {"version": 7, "title": "x"}, 409), ("PATCH", "/api/cards/999", {"version": 1}, 404),
       ("POST", f"/api/cards/{card}/move", {"column": 9}, 400), ("POST", f"/api/cards/{card}/move", {"column": 1, "before": "x"}, 400), ("POST", f"/api/cards/{card}/move", {"column": 2, "before": 999}, 409), ("POST", f"/api/cards/{card}/move", {}, 400),
       ("DELETE", "/api/cards/999", None, 404), ("DELETE", "/api/cards/abc", None, 404), ("DELETE", "/api/cards", None, 405), ("PATCH", "/api/cards", {}, 405), ("POST", f"/api/cards/{card}", {}, 405), ("DELETE", "/api/board", None, 405), ("POST", "/api/board", {}, 405),
       ("POST", "/api/columns", {"name": ""}, 400), ("POST", "/api/columns", {"name": "n" * 41}, 400), ("POST", "/api/columns", {"name": 1}, 400), ("PATCH", "/api/columns/1", {}, 400), ("PATCH", "/api/columns/99", {"name": "x"}, 404),
       ("POST", "/api/columns/1/move", {"before": 99}, 409), ("DELETE", "/api/columns/1", None, 409), ("DELETE", "/api/columns/99", None, 404), ("POST", "/api/cards", b'{"column":1,"title":"x","text":"' + b"y" * 70000 + b'"}', 413)]
for method, path, body, want in bad:
    status, data = b.ask(method, path, body, headers={"Content-Type": "application/json"} if body is not None else None)
    check(f"{method} {path} {str(body)[:40]!r}: {want}", status == want, (status, data))
check("none of that changed anything", b.board() == before and b.text() == saved)
b.stop()

# ---- random changes, compared with the same board kept here ----
LETTERS = ["a", "B", "7", " ", "é", "日", "🎉", "<", ">", "&", '"', "'", "\\", "/", "{", "}", ":", ",", ";", "%", "+", "?", "=", "#"]
def words(most): return "".join(rnd.choice(LETTERS) for _ in range(rnd.randint(1, most)))
def title(): return ("t" + words(20)).strip()
def body(): return "".join(rnd.choice(LETTERS + ["\n", "\t"]) for _ in range(rnd.randint(0, 60)))
def day(): return rnd.choice(["", "", f"{rnd.randint(1900, 2100)}-{rnd.randint(1, 12):02}-{rnd.randint(1, 28):02}", "2028-02-29"])
m = copy.deepcopy(first)
def strip(x): return {**x, "cards": [{k: v for k, v in c.items() if k not in ("created", "updated")} for c in x["cards"]]}
def change():
    """one change: (method, path, body, status that must come back); the model is changed if it is accepted"""
    cards, columns = m["cards"], m["columns"]
    kind = rnd.choices(["add", "edit", "move", "delete", "column", "rename", "shift", "drop"], [30, 20, 25, 8, 4, 4, 5, 4])[0]
    column = rnd.choice(columns)["id"]
    if kind == "add" or (kind in ("edit", "move", "delete") and not cards):
        c = {"id": m["next"], "column": column, "version": 1, "title": title(), "text": body(), "due": day(), "label": rnd.choice(["", "red", "amber", "green", "blue", "purple"])}
        cards.append(c); m["next"] += 1
        return "POST", "/api/cards", {k: c[k] for k in ("column", "title", "text", "due", "label")}, 201
    c = rnd.choice(cards) if cards else None
    if kind == "edit":
        stale = rnd.random() < 0.15
        new = {k: v for k, v in (("title", title()), ("text", body()), ("due", day()), ("label", rnd.choice(["", "red", "blue"]))) if rnd.random() < 0.5}
        sent = {"version": c["version"] + (1 if stale else 0), **new}
        if not stale: c.update(new); c["version"] += 1
        return "PATCH", f"/api/cards/{c['id']}", sent, 409 if stale else 200
    if kind == "move":
        there = [x for x in cards if x["column"] == column]
        before = rnd.choice([None, None] + [x["id"] for x in there] + [x["id"] for x in cards if x["column"] != column][:1])
        sent = {"column": column} if before is None else {"column": column, "before": before}
        target = next((x for x in cards if x["id"] == before), None)
        if target and target["column"] != column: return "POST", f"/api/cards/{c['id']}/move", sent, 409
        c["column"] = column
        if before != c["id"]:
            cards.remove(c); cards.insert(cards.index(target) if target else len(cards), c)
        return "POST", f"/api/cards/{c['id']}/move", sent, 200
    if kind == "delete":
        cards.remove(c); return "DELETE", f"/api/cards/{c['id']}", None, 200
    if kind == "column":
        name = "c" + words(8).strip()
        if len(columns) >= 12 or len(name.encode()) > 40: return "POST", "/api/columns", {"name": name}, 413 if len(name.encode()) <= 40 else 400
        columns.append({"id": m["next"], "name": name}); m["next"] += 1
        return "POST", "/api/columns", {"name": name}, 201
    k = rnd.choice(columns)
    if kind == "rename":
        k["name"] = "r" + "".join(rnd.choice("abc é") for _ in range(6)).strip()
        return "PATCH", f"/api/columns/{k['id']}", {"name": k["name"]}, 200
    if kind == "shift":
        before = rnd.choice([None] + [x["id"] for x in columns])
        if before != k["id"]:
            target = next((x for x in columns if x["id"] == before), None)
            columns.remove(k); columns.insert(columns.index(target) if target else len(columns), k)
        return "POST", f"/api/columns/{k['id']}/move", {} if before is None else {"before": before}, 200
    refused = len(columns) == 1 or any(x["column"] == k["id"] for x in cards)
    if not refused: columns.remove(k)
    return "DELETE", f"/api/columns/{k['id']}", None, 409 if refused else 200
b = Board("random"); wrong = None
for i in range(700):
    method, path, sent, want = change()
    status, data = b.ask(method, path, sent)
    if status < 300: m["version"] += 1
    now = data if status < 300 else b.board()
    if status != want or strip(now) != strip(m): wrong = (i, method, path, sent, status, want, data, m); break
check(f"700 random changes give the board that Python has", wrong is None, wrong)
full = b.board()
check("the file holds what the API says", json.loads(b.text()) == full)
b.stop(); b.start()
check("the same board after a restart", b.board() == full)
v = full["version"]
check("since this version: unchanged", b.ask("GET", f"/api/board?since={v}")[1] == {"version": v, "unchanged": True})
for since in (v - 1, v + 1, "x", "", "99999999999999999999"):
    check(f"since {since!r}: the whole board", b.ask("GET", f"/api/board?since={since}")[1] == full)
stamp = full["cards"][0]["created"] if full["cards"] else "2027-01-01T00:00:00Z"
check("cards say when they were made, in UTC", len(stamp) == 20 and stamp.endswith("Z") and abs(time.time() - calendar.timegm(time.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ"))) < 600, stamp)
b.stop()

# ---- many at once ----
b = Board("crowd")
with cf.ThreadPoolExecutor(12) as ex: got = list(ex.map(lambda i: b.ask("POST", "/api/cards", {"column": 1 + i % 3, "title": f"card {i}"})[0], range(120)))
now = b.board()
check("120 cards from 12 callers at once: all there, none twice", got == [201] * 120 and sorted(c["title"] for c in now["cards"]) == sorted(f"card {i}" for i in range(120)) and len({c["id"] for c in now["cards"]}) == 120 and now["version"] == 121, (set(got), len(now["cards"]), now["version"]))
b.stop()

# ---- killed while it saves ----
b = Board("killed"); confirmed = []; lost = []; broken = None
for turn in range(8):
    stop = threading.Event()
    def writes():
        k = 0
        while not stop.is_set():
            name = f"{turn}-{threading.get_ident()}-{k}"; k += 1
            try:
                if b.ask("POST", "/api/cards", {"column": 1, "title": name, "text": "x" * 500})[0] == 201: confirmed.append(name)
            except (OSError, http.client.HTTPException): return
    threads = [threading.Thread(target=writes) for _ in range(3)]
    for t in threads: t.start()
    time.sleep(rnd.uniform(0.05, 0.25)); b.stop(); stop.set()
    for t in threads: t.join()
    b.start()
    if b.port is None: broken = b.p.stderr.read(); break
    there = {c["title"] for c in b.board()["cards"]}; lost += [n for n in confirmed if n not in there]
    if len(there) > 350: break
check(f"killed {turn + 1} times while saving: the file is whole, and all {len(confirmed)} confirmed cards are in it", broken is None and not lost and len(confirmed) > 0, (broken, lost[:5]))
b.stop()

# ---- a file that is not a board is never written over ----
good = {"version": 3, "next": 10, "columns": [{"id": 1, "name": "a"}], "cards": [{"id": 2, "column": 1, "version": 1, "title": "t", "text": "", "due": "", "label": "", "created": "2027-01-01T00:00:00Z", "updated": "2027-01-01T00:00:00Z"}]}
def with_(**more): return json.dumps({**good, **more})
def card_(**more): return with_(cards=[{**good["cards"][0], **more}])
os.makedirs(T + "/damaged")
for what, text in (("nothing", ""), ("no JSON", "{"), ("cut off", with_()[:-10]), ("a list", "[]"), ("no columns", with_(columns=[])), ("no version", with_(version=0)), ("two cards with one number", with_(cards=good["cards"] * 2)),
                   ("a card in no column", card_(column=7)), ("a number that is not given out yet", card_(id=10)), ("a day that is not", card_(due="2027-02-30")), ("a label that is not", card_(label="pink")), ("a card without a title", card_(title="")), ("a time that is not", card_(created="now"))):
    open(T + "/damaged/board.json", "w").write(text)
    r = subprocess.run([program, "0", T + "/damaged", web], capture_output=True, text=True, timeout=30)
    check(f"a file with {what}: says so and leaves it", r.returncode == 1 and "is not a board" in r.stderr and open(T + "/damaged/board.json").read() == text, (r.returncode, r.stdout, r.stderr))
open(T + "/damaged/board.json", "w").write(with_())
b = Board("damaged")
check("a good file written by hand is taken", b.board() == good, b.board())
open(b.file, "w").write("spoiled while it runs")
for method, path, sent in (("GET", "/api/board", None), ("POST", "/api/cards", {"column": 1, "title": "x"}), ("DELETE", "/api/cards/2", None)):
    status, data = b.ask(method, path, sent)
    check(f"spoiled while it runs: {method} says so", status == 500 and "damaged" in data["error"], (status, data))
check("and the file is left as it is", open(b.file).read() == "spoiled while it runs" and b.ask("GET", "/")[0] == 200)
b.stop()

# ---- a full board ----
os.makedirs(T + "/full")
full = {"version": 1, "next": 1000, "columns": [{"id": i, "name": "n" * 40} for i in range(1, 13)], "cards": [{**good["cards"][0], "id": 100 + i, "column": 1 + i % 12, "title": '"' * 200, "text": '\\' * 4000} for i in range(500)]}
open(T + "/full/board.json", "w").write(json.dumps(full))
b = Board("full")
started_ = time.time(); now = b.board(); took = time.time() - started_
check(f"the largest board there can be is read and sent ({os.path.getsize(b.file) // 1000000} MB, {took:.2f} s)", now == full and took < 5, took)
check("no card more", b.ask("POST", "/api/cards", {"column": 1, "title": "x"})[0] == 413)
check("no column more", b.ask("POST", "/api/columns", {"name": "x"})[0] == 413)
for i in range(30): status = b.ask("POST", f"/api/cards/{100 + i}/move", {"column": 1 + (i + 1) % 12})[0]
check("cards still move on it, one request after another", status == 200 and b.board()["version"] == 31)
b.stop()

# ---- the page's script ----
if shutil.which("node"):
    r = subprocess.run(["node", "--check", web + "/app.js"], capture_output=True, text=True)
    check("app.js is JavaScript that can be read", r.returncode == 0, r.stderr)
done()
