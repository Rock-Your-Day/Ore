#!/usr/bin/env python3
"""examples/search: random documents and questions against the same search written in Python from its description, then the
web page, which must stay a page whatever the documents and questions hold.  search.py [QUESTIONS [SEED]]"""
import html.parser, http.client, json, math, os, random, re, socket, subprocess, sys, threading, time
from urllib.parse import quote, quote_plus
from _common import T, build, check, done
count = int(sys.argv[1]) if len(sys.argv) > 1 else 400
seed = int(sys.argv[2]) if len(sys.argv) > 2 else int(time.time()); rnd = random.Random(seed); print("seed", seed)
program = build("search", None, "-H", "4000000000"); D = T + "/docs"; os.makedirs(D, exist_ok=True)

# ---- the same in Python ----
fold = dict(zip("àáâãäåæçèéêëìíîïðñòóôõöøùúûüýÿ", "aaaaaaaceeeeiiiidnoooooouuuuyy"))
def tokens(text, whole=True):
    out = []
    for m in re.finditer(r"[぀-ヿ㐀-鿿가-힣]|[^\W぀-ヿ㐀-鿿가-힣]+", text):
        w = "".join(fold.get(c, c) for c in m[0].lower()); out.append(single(w) if whole else w)
    return out
def single(w):
    b = w.encode()                                              # the lengths are in bytes
    if len(b) < 4 or b[-1:] != b"s": return w
    if w.endswith("ies"): return w if b[-4:-3] in (b"e", b"a") else w[:-3] + "y"
    if w.endswith("es"): return w if b[-3:-2] in (b"a", b"e", b"o") else w[:-1]
    return w if b[-2:-1] in (b"u", b"s") else w[:-1]
def sections(file, text):
    out = []; above = [""] * 7; start = 0; first = 1; head = 0; title = ""; code = False; at = 0
    size = lambda a, b: len(text[a:b].encode())
    lines = text.split("\n"); ends = text.endswith("\n")
    def close(upto):
        if text[start:upto].strip(" \t\r\n"): out.append((file, first, title, tokens(text[start:start + head]), tokens(text[start:upto])))
    for n, line in enumerate(lines, 1):
        l = line.removesuffix("\r")
        if l.startswith("```"): code = not code
        m = re.match(r"(#{1,6}) ", l) if not code else None
        if m or (size(start, at) >= 3000 and not l and not code): close(at); start = at; first = n; head = 0
        if m:
            k = len(m[1]); head = len(l); above[k] = l[k:].strip(" \t\r\n"); above[k + 1:] = [""] * (6 - k); title = " > ".join(a for a in above[1:] if a)
        at += len(line) + 1
    close(len(text)); return out
def parts(question):
    out = []
    for m in re.finditer(r'(-(?=\S))?(?:"([^"]*)"?|(\S+))', question):
        begin = m[2] is None and m[3].endswith("*"); w = tokens(m[2] if m[2] is not None else m[3], not begin)
        if w: out.append((w, begin, bool(m[1])))
    return out[:32]
def search(all, question, limit):
    n = len(all); mean = sum(len(s[4]) for s in all) / max(n, 1); score = [0.0] * n; have = [0] * n; out = [False] * n; needed = 0
    for words, begin, without in question:
        c = [0.0] * n
        for s, (_, _, _, head, text) in enumerate(all):
            for i in range(len(text) - len(words) + 1):
                if text[i:i + len(words) - 1] == words[:-1] and (text[i + len(words) - 1].startswith(words[-1]) if begin else text[i + len(words) - 1] == words[-1]): c[s] += 4 if i + len(words) - 1 < len(head) else 1
        if without: out = [a or b > 0 for a, b in zip(out, c)]; continue
        needed += 1; w = sum(x > 0 for x in c); rare = math.log(1 + (n - w + .5) / (w + .5))
        for s in range(n):
            if c[s]: have[s] += 1; score[s] += rare * c[s] * 2.2 / (c[s] + 1.2 * (.25 + .75 * len(all[s][4]) / mean))
    hits = [s for s in range(n) if not out[s] and have[s] and have[s] >= needed]; every = bool(hits)
    if not every: hits = [s for s in range(n) if not out[s] and have[s]]
    hits.sort(key=lambda s: (-score[s], s)); return every, len(hits), [(all[s][0], all[s][1], all[s][2], score[s]) for s in hits[:limit]]

# ---- random documents ----
vocabulary = "region regions memory class classes library libraries movies series gas bus buses glass x86-64 foo.bar snake_case a I 42 3.14 Größe groesse ÉTÉ été naïve Ελλάδα ελλάδα Привет привет 漢字 かな 한국 split view views parallel the of and boss ties tie eyes shoes toes is as us this x y z".split()
vocabulary += ["".join(rnd.choice("abcde") for _ in range(rnd.randint(2, 4))) + rnd.choice(["", "", "s", "es", "ies"]) for _ in range(60)]; weights = [1 / (i % 60 + 1) for i in range(len(vocabulary))]
words = lambda n: " ".join(w + rnd.choice(["", "", "", ",", ".", " -", "\n", "!", "*", "`"]) for w in rnd.choices(vocabulary, weights, k=n))
def document():
    o = []
    for _ in range(rnd.randint(0, 9)):
        k = rnd.random()
        if k < .45: o.append("#" * rnd.randint(1, 7) + rnd.choice([" ", " ", " ", "  ", ""]) + words(rnd.randint(0, 4)).replace("\n", " "))
        elif k < .55: o.append("```\n# not a heading\n\n" + words(rnd.choice([5, 5, 900])) + rnd.choice(["\n```", "\n```", ""]))
        elif k < .65: o.append(words(900))
        else: o.append(words(rnd.randint(1, 60)))
        o.append(rnd.choice(["", "", "\n", "\r"]))
    return "\n".join(o) + rnd.choice(["", "\n"])
def question():
    o = []
    for _ in range(rnd.randint(1, 4)):
        w = rnd.choices(vocabulary, weights)[0]; k = rnd.random()
        o.append(rnd.choice(["", "", "", "-"]) + (w if k < .6 else w[:rnd.randint(1, 4)] + "*" if k < .8 else '"' + " ".join(rnd.choices(vocabulary, weights, k=2)) + rnd.choice(['"', '"', ""])))
    return rnd.choice([" ", "  "]).join(o)
names = []; all = []
for i in range(30):
    name = f"{D}/{i}.md"; text = document(); open(name, "w", newline="").write(text); names.append(name); all += sections(name, text)
class Server:
    def __init__(self, files):
        self.p = subprocess.Popen([program, "0", *files], stdout=subprocess.PIPE, stderr=subprocess.PIPE); line = self.p.stdout.readline().decode(); self.port = int(line.split(":")[2].split("/")[0]); self.sections = int(line.split(" with ")[1].split()[0]); self.words = int(line.split(" and ")[1].split()[0])
    def get(self, path, method="GET", c=None):
        own = c is None; c = c or http.client.HTTPConnection("127.0.0.1", self.port, timeout=30); c.request(method, path); r = c.getresponse(); b = r.read().decode(); self.head = r.headers
        if own: c.close()
        return r.status, b
    def stop(self): self.p.kill(); self.p.wait(); return self.p.stderr.read().decode()
s = Server(names)
check("the same sections and words", s.sections == len(all) and s.words == len({w for x in all for w in x[4]}), (s.sections, len(all), s.words, len({w for x in all for w in x[4]})))
def differs(text, q, limit):
    every, n, hits = search(all, parts(q), limit); j = json.loads(text); got = [(h["file"], h["line"], h["title"], h["score"]) for h in j["hits"]]
    # equal scores up to rounding may come in another order
    same = len(got) == len(hits) and j["count"] == n and (n == 0 or j["every_word"] == every) and all_close(got, hits)
    return None if same else (q, limit, j["count"], n, [(g[0][-5:], g[1], g[3]) for g in got][:5], [(h[0][-5:], h[1], h[3]) for h in hits][:5])
def all_close(a, b):
    if [x[3] for x in a] != [round(x[3], 3) for x in b] and any(abs(x[3] - y[3]) > .00051 for x, y in zip(a, b)): return False
    edge = b[-1][3] if b else 0
    return sorted(x[:3] for x in a if abs(x[3] - edge) > .002) == sorted(y[:3] for y in b if abs(round(y[3], 3) - edge) > .002) if len(b) else True
wrong = []; some = 0
for i in range(count):
    q = question(); limit = rnd.choice([1, 3, 10, 100]); st, text = s.get(f"/search?q={rnd.choice([quote, quote_plus])(q, safe='')}&limit={limit}"); some += '"count":0' not in text
    d = (st, q) if st != 200 else differs(text, q, limit)
    if d: wrong.append(d)
check(f"{count} random questions, {some} with an answer: sections, order and scores as in Python", not wrong and some > count / 3, wrong[:2])
one = subprocess.run([program, "-json", "memory region", *names], capture_output=True, text=True); check("the same as a command", one.returncode == 0 and differs(one.stdout, "memory region", 10) is None and one.stdout == s.get("/search?q=memory+region")[1])

# a section is cut at the first empty line after 3000 bytes, and nowhere else
names2 = []; want = []
for i, n in enumerate((2998, 2999, 3000, 3001, 9000)):
    names2.append(f"{D}/long{i}.md"); text = "é" + "a" * (n - 3) + "\n\nb c\n\nd"; open(names2[-1], "w").write(text); want += [(names2[-1], 1)] + [(names2[-1], 2)] * (n >= 3000) + [(names2[-1], 4)] * (n in (2998, 2999))
t = Server(names2); got = [(h["file"], h["line"]) for h in json.loads(t.get("/search?limit=100&q=" + quote("éa* b d"))[1])["hits"]]; t.stop(); check("where long sections are cut", sorted(got) == want, (sorted(got), want))

# ---- many at once ----
ask = [f"/search?q={quote(question())}" for _ in range(40)]; want = [s.get(a)[1] for a in ask]; wrong = []
def client(k):
    c = None
    for i in range(150):
        try:
            c = c or http.client.HTTPConnection("127.0.0.1", s.port, timeout=30)
            if s.get(ask[(i * k) % 40], c=c)[1] != want[(i * k) % 40]: wrong.append(i)
        except (http.client.RemoteDisconnected, ConnectionError): c.close(); c = None
t = [threading.Thread(target=client, args=(k,)) for k in range(1, 9)]; [x.start() for x in t]; [x.join() for x in t]; check("8 clients at once: the same answers", not wrong, len(wrong))

# ---- the web interface ----
got = [s.get(p)[0] for p in ("/search?q=%", "/search?q=%zz", "/search?limit=0", "/search?q=a&limit=101", "/search?limit=x", "/search?q=" + "a" * 501, "/?q=%a")]; check("queries that are refused: 400", got == [400] * 7, got)
got = [s.get(*a)[0] for a in (("/x",), ("/searchx",), ("/../etc/passwd",), ("/", "POST"), ("/search", "DELETE"))]; check("other paths and methods", got == [404] * 3 + [405] * 2, got)
check("no question: an empty page and an empty list", s.get("/")[0] == 200 and "sections" not in s.get("/")[1] and json.loads(s.get("/search")[1])["count"] == 0 and json.loads(s.get("/search?q=" + quote('* " - -"" !?'))[1])["count"] == 0)
for i in range(60):
    try:
        with socket.create_connection(("127.0.0.1", s.port), 10) as c: c.sendall(rnd.choice([b"", b"GET /?q="]) + rnd.randbytes(rnd.randrange(1, 300)) + b"\r\n\r\n"); c.shutdown(socket.SHUT_WR); c.recv(65536)
    except OSError: pass
check("60 connections with nonsense, and it still answers", s.get(ask[0])[1] == want[0]); s.stop()

# ---- documents that attack the page ----
evil = '<script>alert(1)</script>'; file = f"{D}/a&<b>\"'.md"
open(file, "w").write(f'# Title {evil} "q" \'s\' &amp;\n\nbefore zebra {evil} <img src=x onerror=alert(2)> zebra\x00\x1b[31m "x" & end\n'); s = Server([file])
class Page(html.parser.HTMLParser):
    def __init__(self, text): super().__init__(); self.tags = []; self.text = []; self.value = None; self.marked = []; self.inside = ""; self.feed(text); self.close()
    def handle_starttag(self, tag, attrs):
        self.tags.append(tag); self.inside = tag
        if tag == "input": self.value = dict(attrs)["value"]
        if tag not in ("html", "meta", "form", "input", "p") and attrs: self.tags.append("attributes of " + tag)
    def handle_endtag(self, tag): self.inside = ""
    def handle_data(self, d): self.text.append(d); self.marked += [d] if self.inside == "mark" else []
fine = {"html", "meta", "title", "style", "form", "input", "p", "h2", "mark"}; wrong = []
for q in ("zebra", "script", '"><script>alert(3)</script>', "' onfocus=alert(4) x='", "zebra </title><script>", "&lt;script&gt; zebra", "zebra \xff\x00\n"):
    st, text = s.get("/?q=" + quote(q)); p = Page(text)
    if st != 200 or set(p.tags) - fine or p.value != q.replace("\x00", "\ufffd" if p.value and "\ufffd" in p.value else "\x00"): wrong.append((q, set(p.tags) - fine, p.value))
check("neither documents nor questions can add a tag to the page", not wrong, wrong)
p = Page(s.get("/?q=zebra")[1]); body = "".join(p.text); check("and all of it can be read, with the words marked", evil in body and file in body and f"Title {evil}" in body and p.marked == ["zebra", "zebra"], (p.marked, body[-300:]))
check("the browser is told to run nothing", "default-src 'none'" in s.head["Content-Security-Policy"] and s.head["X-Content-Type-Options"] == "nosniff" and s.head["Content-Type"] == "text/html; charset=utf-8")
j = json.loads(s.get("/search?q=zebra")[1]); check("JSON with every character", j["hits"][0]["file"] == file and evil in j["hits"][0]["text"], j); s.stop()
r = subprocess.run([program, "-q", "zebra", file], capture_output=True); check("no control characters for the terminal", r.returncode == 0 and b"\x1b" not in r.stdout and b"\0" not in r.stdout and b"1 section of 1" in r.stdout, r.stdout)

# ---- as a command ----
run = lambda *a: subprocess.run([program, *a], capture_output=True, text=True, timeout=60)
check("nothing found: status 1", run("-q", "nowhere_at_all", file).returncode == 1)
open(D + "/bytes", "wb").write(rnd.randbytes(20000) + b" needle\xff " + b"\xe2\x82"); open(D + "/empty", "w"); r = run("-json", "needle", D + "/bytes", D + "/empty")
check("a file that is no text, and an empty one", r.returncode == 0 and json.loads(r.stdout)["count"] == 1, r)
for a, want in ((["-q", "x"], "usage"), (["-q"], "usage"), ([], "usage"), (["x", file], "usage"), (["70000", file], "usage"), (["-q", "x", D + "/none"], "cannot read"), (["-q", "x", D], "cannot read")):
    r = run(*a); check(f"{' '.join(a[:2])[:20]!r}: {want}", r.returncode == 2 and want in r.stderr, r)
done()
