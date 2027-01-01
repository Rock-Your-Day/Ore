#!/usr/bin/env python3
"""examples/query against SQLite: random tables and random queries must give the same answers. Then large files, every
way to write a CSV file, and what is refused.  query.py [QUERIES [SEED]]"""
import csv, io, json, math, os, random, re, sqlite3, subprocess, sys, time
from _common import T, build, check, done
count = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
seed = int(sys.argv[2]) if len(sys.argv) > 2 else int(time.time())
program = build("query", None, "-H", "2000000000"); rnd = random.Random(seed); print("seed", seed)
def run(sql, *form, stdin=None):
    r = subprocess.run([program, *form, sql], capture_output=True, input=stdin, cwd=T, timeout=120); return r.returncode, r.stdout.decode(), r.stderr.decode()
def ask(sql):
    code, out, err = run(sql, "-json")
    if code: raise RuntimeError(f"exit {code}: {err}")
    return json.loads(out, object_pairs_hook=lambda pairs: [v for _, v in pairs])

# ---- random tables ----
WORDS = ["tea", "Tea", "coffee", "cake", "a,b", 'say "hi"', "two\nlines", "ünïcode", "漢字", "🎉 party", " spaces ", "007", "12abc", "", "%", "x_y", "naïve", "zz", "a", "B"]
TYPES = {"id": "INTEGER", "n": "INTEGER", "m": "INTEGER", "x": "REAL", "y": "REAL", "t": "TEXT", "u": "TEXT", "d": "TEXT"}
def value(c, i):
    if c == "id": return i
    if rnd.random() < .12: return None
    if c == "n": return rnd.randint(-5, 5)
    if c == "m": return rnd.choice([0, 1, 10 ** 12, -10 ** 12, rnd.randint(-10 ** 6, 10 ** 6)])
    if c == "x": return rnd.randint(-8, 8) / 4
    if c == "y": return rnd.choice([rnd.uniform(-1000, 1000), rnd.uniform(-1, 1) * 1e-7, rnd.randint(-9, 9) * 1e15 + .5, 2.5])
    if c == "d": return f"2026-{rnd.randint(1, 12):02}-{rnd.randint(1, 28):02}"
    return rnd.choice(WORDS)
def cell(v, always):
    if v is None: return ""
    t = repr(v) if isinstance(v, float) else str(v)
    return '"' + t.replace('"', '""') + '"' if always or t == "" or any(c in t for c in ',"\n\r') else t
def table(name, columns, rows, db):
    """writes NAME.csv in one of the ways programs write it, and the same rows to SQLite"""
    data = [[value(c, i) for c in columns] for i in range(rows)]
    for k, c in enumerate(columns):          # the first row makes sure that no column is without any value, and x and y are real numbers
        if c != "id" and rows: data[0][k] = {"n": 3, "m": 7, "x": .25, "y": 1.5, "t": "tea", "u": "zz", "d": "2026-01-01"}[c]
    end = rnd.choice(["\n", "\r\n"]); always = rnd.random() < .3
    text = end.join(",".join(cell(v, always) for v in row) for row in [columns] + data) + rnd.choice(["", end, end + end])
    open(f"{T}/{name}.csv", "wb").write(rnd.choice([b"", b"\xef\xbb\xbf"]) + text.encode())
    db.execute(f"DROP TABLE IF EXISTS {name}"); db.execute(f"CREATE TABLE {name} ({', '.join(f'{c} {TYPES[c]}' for c in columns)})")
    db.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(columns))})", data)

# ---- random queries: every expression is made with a type, so that both sides accept it ----
class Maker:
    def __init__(self, columns): self.columns = columns          # (name as written, type)
    def column(self, kind):
        fit = [n for n, t in self.columns if t == kind]; return rnd.choice(fit) if fit else None
    def number(self, deep, kind=None):
        kind = kind or rnd.choice(["INTEGER", "REAL"]); k = rnd.random()
        if deep <= 0 or k < .4:
            c = self.column(kind)
            if c and rnd.random() < .8: return c
            return str(rnd.randint(0, 9)) if kind == "INTEGER" else f"{rnd.randint(0, 20) / 4}"
        a = self.number(deep - 1, kind); b = self.number(deep - 1, rnd.choice(["INTEGER", kind])); c = self.number(deep - 1, kind)
        if k < .7: return f"({a} {rnd.choice('+-*/' if kind == 'REAL' else '+-/%')} {b})"
        if k < .75: return f"(- {a})"
        if k < .8: return f"abs({a})"
        if k < .85: return f"coalesce({a}, {c})"
        if k < .9 and kind == "INTEGER": return f"length({self.text(deep - 1)})"
        return f"CASE WHEN {self.truth(deep - 1)} THEN {a} ELSE {c} END"
    def text(self, deep):
        c = self.column("TEXT"); k = rnd.random()
        if c and (deep <= 0 or k < .6): return c
        if k < .75: return "'" + rnd.choice(WORDS).replace("'", "''") + "'"
        if k < .9: return f"substr({self.text(deep - 1)}, {rnd.randint(1, 4)}, {rnd.randint(0, 4)})"
        return f"coalesce({self.text(deep - 1)}, {self.text(deep - 1)})"
    def truth(self, deep):
        k = rnd.random()
        if deep > 0 and k < .35: return f"({self.truth(deep - 1)} {rnd.choice(['AND', 'OR'])} {self.truth(deep - 1)})"
        if deep > 0 and k < .42: return f"NOT ({self.truth(deep - 1)})"
        if k < .55: return f"{self.number(deep - 1)} {rnd.choice(['=', '<>', '<', '<=', '>', '>=', '!='])} {self.number(deep - 1)}"
        if k < .7: return f"{self.text(deep - 1)} {rnd.choice(['=', '<>', '<', '<=', '>', '>='])} {self.text(deep - 1)}"
        if k < .78: return f"{rnd.choice([self.text, self.number])(deep - 1)} IS {rnd.choice(['', 'NOT '])}NULL"
        if k < .86: return f"{self.text(0)} {rnd.choice(['', 'NOT '])}LIKE '{rnd.choice(['%a%', 't__', '%', '_', '%é%', '2026-0%', '%-1_', 'TEA', '%%i%', ''])}'"
        if k < .93: return f"{self.number(deep - 1, 'INTEGER')} {rnd.choice(['', 'NOT '])}IN ({', '.join(rnd.choice([str(rnd.randint(-5, 5)), '2.5', 'NULL']) for _ in range(rnd.randint(1, 4)))})"
        return f"{self.number(deep - 1)} {rnd.choice(['', 'NOT '])}BETWEEN {self.number(0)} AND {self.number(0)}"
    def any(self, deep):                     # not a number by itself: in GROUP BY and ORDER BY that is a column of the result
        while True:
            e = rnd.choice([self.number, self.text, self.truth])(deep)
            if not re.fullmatch(r"[-( )\d]+", e): return e
    def aggregate(self):
        f = rnd.choice(["count(*)", "count", "sum", "avg", "min", "max"])
        if f == "count(*)": return f
        if f in ("sum", "avg"): return f"{f}({self.number(1)})"
        return f"{f}({rnd.choice([self.number, self.text])(1)})"
def query(maker, source, unique):
    where = f" WHERE {maker.truth(2)}" if rnd.random() < .7 else ""; order = ""; exact = False
    limit = f" LIMIT {rnd.randint(0, 12)}" + (f" OFFSET {rnd.randint(0, 9)}" if rnd.random() < .5 else "") if rnd.random() < .4 else ""
    way = lambda: rnd.choice(["", " ASC", " DESC"])
    if rnd.random() < .5:                    # with groups
        keys = [maker.any(1) for _ in range(rnd.randint(0, 2))]; parts = [maker.aggregate() for _ in range(rnd.randint(1, 3))]
        if rnd.random() < .3: parts.append(f"coalesce({maker.aggregate().replace('count(*)', 'sum(1)')}, NULL) IS NULL")
        sql = f"SELECT {', '.join(keys + parts)} FROM {source}{where}"
        if keys: sql += f" GROUP BY {', '.join(keys)}"
        if keys and rnd.random() < .4: sql += f" HAVING {rnd.choice(['count(*) > 1', 'min(n) < 3', 'max(t) IS NOT NULL OR count(n) = 0' if '.' not in source else 'count(*) < 9'])}" if source == "one" else " HAVING count(*) > 1"
        if keys and rnd.random() < .6: sql += " ORDER BY " + ", ".join(k + way() for k in keys); exact = True          # all keys: no two groups are equal
        return sql + (limit if exact or not keys else ""), exact or not keys
    parts = [maker.any(2) for _ in range(rnd.randint(1, 3))]
    if rnd.random() < .25:
        sql = f"SELECT DISTINCT {', '.join(parts)} FROM {source}{where}"
        if rnd.random() < .6: return sql + " ORDER BY " + ", ".join(p + way() for p in parts) + limit, True
        return sql, False
    sql = f"SELECT {', '.join(parts)} FROM {source}{where}"
    if rnd.random() < .6: return sql + " ORDER BY " + ", ".join([maker.any(1) + way() for _ in range(rnd.randint(0, 2))] + [u + way() for u in unique]) + limit, True
    return sql, False
def same(a, b, loose):
    if isinstance(b, float) and isinstance(a, int): a = float(a)          # JSON does not say which of the two it was
    return a == b or loose and isinstance(a, float) and isinstance(b, float) and math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)
def key(row): return [(0,) if v is None else (2, v) if isinstance(v, str) else (1, float(v)) for v in row]
def difference(sql, mine, theirs, exact):
    """"" or the first row that is not the same"""
    loose = "sum(" in sql or "avg(" in sql          # added in another order than in SQLite; everything else is equal to the last bit
    if len(mine) != len(theirs): return f"{len(mine)} rows, not {len(theirs)}"
    if not exact: mine = sorted(mine, key=key); theirs = sorted(theirs, key=key)
    return next((f"{a} and not {b}" for a, b in zip(mine, theirs) if len(a) != len(b) or not all(same(v, w, loose) for v, w in zip(a, b))), "")
def spelled(sql):                            # SQLite knows the tables by name, this program by file
    for n in ("one", "two"): sql = sql.replace(f"FROM {n}", f"FROM '{n}.csv'").replace(f"JOIN {n}", f"JOIN '{n}.csv'")
    return sql
db = sqlite3.connect(":memory:"); differ = []; filled = 0
for i in range(count):
    if i % 100 == 0:
        one = ["id", "n", "m", "x", "y", "t", "u", "d"]; rows = [40, 1, 300, 0, 3000, 5][i // 100 % 6]          # in turn: with bad luck most tables would be empty
        rnd.shuffle(one); two = ["id", "n", "t", "x"]; table("one", one, rows, db); table("two", two, rnd.choice([0, 3, 30, 200]) if rows < 3000 else 30, db)
        if rows == 0: one = None
    if one is None or rnd.random() < .3 and rows:
        left, right, on = "one", "two", rnd.choice(["one.n = two.n", "one.t = two.t", "two.id = one.n", "one.x = two.n", "one.n + 1 = two.n AND one.t <> two.t", "one.id = two.id AND two.x > 0"])
        if rows == 0: on = "one.n = two.n"
        maker = Maker([(f"{t}.{c}", TYPES[c]) for t, cs in (("one", ["id", "n", "x", "t", "d"]), ("two", ["id", "n", "t", "x"])) for c in cs])
        sql, exact = query(maker, f"one JOIN two ON {on}", ["one.id", "two.id"])
    else: sql, exact = query(Maker([(c, TYPES[c]) for c in one]), "one", ["id"])
    if rows == 0: continue                   # without any row every column of the file is NULL, of no type
    try: theirs = [list(r) for r in db.execute(sql)]
    except sqlite3.Error as e: print("SQLite refuses", sql, e); continue
    filled += len(theirs) > 0
    try: mine = ask(spelled(sql))
    except Exception as e: mine = None; wrong = str(e)
    if mine is not None: wrong = difference(sql, mine, theirs, exact)
    if wrong: differ.append(f"{sql}\n    {wrong}")
check(f"{count} random queries give what SQLite gives ({filled} with rows)", not differ and filled > count / 3, f"{len(differ)} differ\n" + "\n".join(differ[:4]))

# ---- a large file: more rows than one round of groups, lines of every length, quotes across the blocks that cores read ----
rows = 600000; r2 = random.Random(7); big = []
with open(f"{T}/big.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["id", "k", "g", "v", "s"])
    for i in range(rows):
        row = [i, r2.randrange(1000), f"g{r2.randrange(150000)}", r2.randrange(-4000, 4000) / 8, ("x" * (i % 37)) + ('"\n,' if i % 1000 == 0 else "")]; big.append(row); w.writerow(row)
db.execute("CREATE TABLE big (id INTEGER, k INTEGER, g TEXT, v REAL, s TEXT)"); db.executemany("INSERT INTO big VALUES (?, ?, ?, ?, ?)", [(*b[:4], b[4] or None) for b in big])
for sql in ("SELECT count(*), sum(id), sum(v), min(s), max(s), sum(length(s)) FROM big", "SELECT k, count(*), sum(v), min(g) FROM big WHERE v > -100 GROUP BY k ORDER BY k",
            "SELECT g, count(*), max(id) FROM big GROUP BY g ORDER BY g", "SELECT id, s FROM big WHERE s LIKE '%\n%' ORDER BY id DESC LIMIT 700", "SELECT id, g, v FROM big ORDER BY v DESC, g, id LIMIT 50000 OFFSET 1000",
            "SELECT a.k, count(*) FROM big a JOIN big b ON a.id = b.k GROUP BY a.k ORDER BY a.k", "SELECT DISTINCT k % 7, v > 0 FROM big ORDER BY 1, 2"):
    check("600000 rows: " + sql[:70].replace("\n", " "), not (d := difference(sql, ask(sql.replace("FROM big", "FROM 'big.csv'").replace("JOIN big", "JOIN 'big.csv'")), [list(r) for r in db.execute(sql)], True)), d)

# ---- forms of output, all read back ----
def file(name, text): open(f"{T}/{name}", "wb").write(text if isinstance(text, bytes) else text.encode())
file("forms.csv", 'a,"b ""c""",d\n1,"x, ""y""",\n2,"line\nbreak",0.1\n3,"",1e3\n')
code, out, _ = run("SELECT * FROM 'forms.csv'", "-csv"); check("CSV: read back by Python", list(csv.reader(io.StringIO(out))) == [["a", 'b "c"', "d"], ["1", 'x, "y"', ""], ["2", "line\nbreak", "0.1"], ["3", "", "1000"]], out)
code, out, _ = run("SELECT * FROM 'forms.csv'", "-json"); check("JSON: read back by Python", json.loads(out) == [{"a": 1, 'b "c"': 'x, "y"', "d": None}, {"a": 2, 'b "c"': "line\nbreak", "d": .1}, {"a": 3, 'b "c"': "", "d": 1000}], out)
code, out, _ = run("SELECT a, d, 'é' AS e FROM 'forms.csv' ORDER BY 1"); check("a table for people", out == "a     d  e\n-  ----  -\n1  null  é\n2   0.1  é\n3  1000  é\n", out)
file("bell.csv", "t\na\x1b[31mred\x07\n"); code, out, _ = run("SELECT t FROM 'bell.csv'"); check("a file cannot control the terminal", "\x1b" not in out and "\x07" not in out, out)
code, out, _ = run("-", "-csv", stdin=b"SELECT count(*) AS n\nFROM 'forms.csv';\n"); check("the query from standard input", (code, out) == (0, "n\n3\n"), (code, out))
file("tab.tsv", "a\tb\n1,5\tx y\n"); file("semi.csv", "a;b\n1;2\n"); file("one.column.csv", "a\n1\n\n2")
check("tabs, semicolons, one column", ask("SELECT * FROM 'tab.tsv'") == [["1,5", "x y"]] and ask("SELECT a + b AS c FROM 'semi.csv'") == [[3]] and ask("SELECT sum(a) AS s FROM 'one.column.csv'") == [[3]])
file("zip.csv", "zip,big,num\n01234,12345678901234567890,1\n99999,2,1.5\n"); check("numbers that would lose something stay texts", ask("SELECT zip, big, num + 1 AS n FROM 'zip.csv'") == [["01234", "12345678901234567890", 2], ["99999", "2", 2.5]])
file("empty.csv", "a,b\n"); check("no rows", ask("SELECT a, b FROM 'empty.csv'") == [] and ask("SELECT count(*), sum(a), min(b) FROM 'empty.csv'") == [[0, None, None]])
top = 9223372036854775807; check("whole numbers that do not fit are NULL, not wrong", ask(f"SELECT {top} + 1 AS a, {top} * 2 AS b, {top} - 1 AS c, sum({top}) AS d, 1 / 0 AS e, 1.0 / 0 AS f FROM 'forms.csv'")[0] == [None, None, top - 1, None, None, None])
check("halves go away from zero", ask("SELECT round(2.5) AS a, round(-2.5) AS b, round(1.005, 2) AS c, round(2.675, 2) AS d, round(0.125, 2) AS e, round(1e300, 3) AS f FROM 'forms.csv' LIMIT 1") == [[3, -3, 1, 2.68, .13, 1e300]], ask("SELECT round(2.5) AS a, round(-2.5) AS b, round(1.005, 2) AS c, round(2.675, 2) AS d, round(0.125, 2) AS e, round(1e300, 3) AS f FROM 'forms.csv' LIMIT 1"))

# ---- what is refused, with a message that helps ----
F = " FROM 'forms.csv'"
file("short.csv", "a,b\n1,2\n\n3\n"); file("quote.csv", 'a,b\n1,2"3\n'); file("after.csv", 'a\n"x"y\n'); file("open.csv", 'a\n"x\n'); file("nothing.csv", ""); file("blank.csv", "\n1\n"); file("twice.csv", "a,A\n1,2\n")
for what, sql, want in [
    ("a row that is too short", "SELECT * FROM 'short.csv'", "short.csv line 4: the first line has 2 columns"), ("a quote inside a cell", "SELECT * FROM 'quote.csv'", "quote.csv line 2: a quote where none can be"),
    ("text after a quote", "SELECT * FROM 'after.csv'", "after.csv line 2"), ("a quote that stays open", "SELECT * FROM 'open.csv'", "open.csv line 2"), ("an empty file", "SELECT * FROM 'nothing.csv'", "names of the columns"),
    ("no names", "SELECT * FROM 'blank.csv'", "names of the columns"), ("no file", "SELECT * FROM 'missing.csv'", "no such file"), ("a directory", "SELECT * FROM '.'", "cannot read ."), ("the same name twice", "SELECT a FROM 'twice.csv'", "more than one column"),
    ("no such column", "SELECT z" + F, "there is no column z; there are a"), ("no such table", "SELECT q.a" + F, "no table is called q"), ("no such function", "SELECT median(a)" + F, "there is no function median"),
    ("text as a number", "SELECT a + 'x'" + F, "a number is needed"), ("text against a number", "SELECT a" + F + " WHERE a = '1'", "is needed"), ("no condition", "SELECT a" + F + " WHERE a", "true or false is needed"),
    ("an aggregate in WHERE", "SELECT a" + F + " WHERE sum(a) > 1", "HAVING"), ("a column outside the groups", "SELECT a, count(*)" + F, "GROUP BY"), ("aggregates inside each other", "SELECT sum(count(*))" + F, "no meaning"),
    ("no end of a text", "SELECT 'a" + F, "not closed"), ("something behind the query", "SELECT a" + F + " nonsense more", "should end here"), ("no FROM", "SELECT 1", "from is missing"), ("FROM without quotes", "SELECT a FROM forms.csv", "single quotes"),
    ("a strange character", "SELECT a # b" + F, "no meaning"), ("ON without an equation", "SELECT x.a FROM 'forms.csv' x JOIN 'forms.csv' y ON x.a < y.a", "equation"), ("the same table name twice", "SELECT 1 FROM 'forms.csv' JOIN 'forms.csv' ON 1 = 1", "AS"),
    ("a number that is too large", "SELECT 99999999999999999999" + F, "too large"), ("a huge LIMIT with a sign", "SELECT a" + F + " LIMIT -1", "whole number"), ("parentheses without end", "SELECT " + "(" * 5000 + "1" + ")" * 5000 + F, "too many parentheses"), ("ORDER BY 9", "SELECT a" + F + " ORDER BY 9", "column of the result"), ("nothing", "", "select is missing")]:
    code, out, err = run(sql); check(f"refused: {what}", code == 1 and out == "" and want in err and err.startswith("query: "), (code, out, err))
r = subprocess.run([program], capture_output=True); check("no arguments: how to call it", r.returncode == 2 and r.stderr.startswith(b"usage: query"), r)

# random damage: an answer or a message, never a crash
crash = []; source = open(f"{T}/one.csv", "rb").read()[:3000] or b"id,n\n1,2\n"
pieces = "SELECT * , ( ) 'a' \"n\" n id t count(*) sum( FROM 'hurt.csv' WHERE AND OR NOT = < + - * / % CASE WHEN THEN ELSE END IN LIKE BETWEEN IS NULL GROUP BY HAVING ORDER LIMIT 3 JOIN ON 1.5 x. DISTINCT AS -1 substr( round( coalesce(".split(" ")
for i in range(500):
    b = bytearray(source)
    for _ in range(rnd.randint(0, 6)):
        if b: p = rnd.randrange(len(b)); b[p:p + rnd.randint(0, 3)] = rnd.choice([b'"', b",", b"\n", b"\r", b"", bytes([rnd.randrange(256)])])
    file("hurt.csv", bytes(b))
    sql = "SELECT * FROM 'hurt.csv' ORDER BY 1" if i % 2 else " ".join(rnd.choice(pieces) for _ in range(rnd.randint(1, 14))) if i % 4 else "SELECT " + " ".join(rnd.choice(pieces) for _ in range(rnd.randint(1, 5))) + " FROM 'hurt.csv'"
    r = subprocess.run([program, "-csv", sql], capture_output=True, cwd=T, timeout=60)
    if r.returncode not in (0, 1) or (r.returncode == 1 and not r.stderr.startswith(b"query: ")): crash.append((r.returncode, sql, r.stderr[:200]))
check("500 damaged files and queries: an answer or a message", not crash, crash[:3])
done()
