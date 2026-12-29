#!/usr/bin/env python3
"""lib/json.ore against Python: random values survive reading and writing, damaged text is judged the same."""
import json, os, random, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t = tempfile.mkdtemp(); r = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
open(t + "/j.ore", "w").write("""use json;
fn main() -> i64 uses read, write {
  region r {
    let in_: Reader@r = input(r);
    let o: list [u8]@r = new(r, list [u8]);
    while true {
      match next_line(in_) {
        None { break; }
        Some(l) { match parse_json(r, l) { Some(j) { add_json(o, j); } None { append(o, "bad"); } } push(o, '\\n'); }
      }
    }
    print(o);
  }
  return 0;
}
""")
def text(): return "".join(r.choice(["a", "b", " ", "\"", "\\", "/", "\n", "\t", "\x01", "é", "€", "😀", "{", "]", "\x7f"]) for _ in range(r.randint(0, 8)))
def val(d):
    k = r.randrange(9 if d else 6)
    if k == 0: return None
    if k == 1: return r.choice([True, False])
    if k == 2: return r.randint(-10**r.randint(0, 14), 10**r.randint(0, 14))
    if k == 3: return r.uniform(-1, 1) * 10.0 ** r.randint(-300, 300)
    if k < 6: return text()
    if k < 8: return [val(d - 1) for _ in range(r.randint(0, 5))]
    return {text(): val(d - 1) for _ in range(r.randint(0, 5))}
def damage(s):
    s = list(s)
    for _ in range(r.randint(1, 2)):
        i = r.randrange(len(s) + 1); k = r.randrange(3)
        if k == 0: s.insert(i, r.choice('{}[]",:0123eE+-.\\utfn \x02'))
        elif s: i %= len(s); s[i:i + 1] = [] if k == 1 else [r.choice('{}[]",:019eE+-.\\u ')]
    return "".join(s)
def norm(v): return None if isinstance(v, float) and abs(v) == float("inf") else float(v) if isinstance(v, int) and not isinstance(v, bool) else [norm(x) for x in v] if isinstance(v, list) else {k: norm(x) for k, x in v.items()} if isinstance(v, dict) else v
def half(s):                   # Python keeps lone surrogate halves, Ore replaces them
    return "".join("\ufffd" if 0xd800 <= ord(c) < 0xe000 else c for c in s)
def fix(v): return half(v) if isinstance(v, str) else [fix(x) for x in v] if isinstance(v, list) else {half(k): fix(x) for k, x in v.items()} if isinstance(v, dict) else v
def no(x): raise ValueError(x)
xs = []
for i in range(20000):
    s = json.dumps(val(4), ensure_ascii=r.random() < .5, separators=r.choice([(",", ":"), (", ", " : ")])).replace("\n", " ")
    xs.append(damage(s).replace("\n", " ").replace("\r", " ") if i % 2 else s)
xs += ["[" * 501 + "]" * 501, "[" * 400 + "]" * 400, "[" * 100000, "01", "-", "1.", "\"\\ud83d\"", "\"\\ud83d\\ude00\"", "\"\\ude00\"", "{\"a\":1,\"a\":2}", " [1 , 2 ] "]
subprocess.run([root + "/tools/ore", "build", "-o", t + "/j", t + "/j.ore"], check=True)
p = subprocess.run([t + "/j"], input="".join(x + "\n" for x in xs).encode("utf8", "surrogatepass"), capture_output=True)
out = p.stdout.decode("utf8", "surrogatepass").split("\n")[:-1]; bad = refused = 0
for x, g in zip(xs, out):
    if x.startswith("[" * 400):      # too deep for Python; Ore's limit is 500
        ok = g == (x if len(x) == 800 else "bad")
        if not ok: bad += 1; print("BAD", len(x), "deep brackets", g[:40])
        continue
    try: v = norm(fix(json.loads(x, parse_constant=no))); ok = g != "bad" and (norm(json.loads(g)) == v)
    except ValueError: ok = g == "bad"; refused += 1
    if not ok: bad += 1; print("BAD", repr(x)[:300], repr(g)[:300]) if bad < 6 else None
print(f"{len(xs)} texts, {refused} refused by both, {bad} wrong", p.stderr.decode()); sys.exit(bad > 0 or len(out) != len(xs))
