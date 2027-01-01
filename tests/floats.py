#!/usr/bin/env python3
"""Reads and prints random 64-bit floats with lib/text.ore and compares with Python, which rounds exactly. Then the dates
of lib/date.ore: every day from 1600 to 2400, and random and damaged texts."""
import calendar, datetime, os, random, re, struct, subprocess, sys, tempfile
from fractions import Fraction
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t = tempfile.mkdtemp(); r = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
open(t + "/n.ore", "w").write("""use text;
fn main() -> i64 uses read, write {
  region r {
    let in_: Reader@r = input(r);
    let o: list [u8]@r = new(r, list [u8]);
    while true {
      match next_line(in_) {
        None { break; }
        Some(l) {
          let w: list [[u8]@r]@r = words(r, l);
          match to_f64(w[0]) {
            None { append(o, "none\\n"); }
            Some(v) { add_int(o, bits(v)); push(o, ' '); add_f64(o, v, int_or(w[1], 0)); push(o, ' '); add_number(o, v); push(o, '\\n'); }
          }
        }
      }
    }
    print(o);
  }
  return 0;
}
""")
def b2f(b): return struct.unpack("<d", struct.pack("<Q", b))[0]
def f2b(f): return struct.unpack("<q", struct.pack("<d", f))[0]
xs = []
for i in range(20000):
    k = i % 8
    if k == 0: x = repr(b2f(r.randint(0, (2047 << 52) - 1)))
    elif k == 1: x = f"{r.randint(0, 10**r.randint(1, 25))}.{r.randint(0, 10**r.randint(1, 25))}"
    elif k == 2: x = f"{r.randint(-99999, 99999) / 8}"
    elif k == 3: x = f"{r.randint(1, 10**19)}e{r.randint(-345, 300)}"
    elif k == 4: x = repr(r.uniform(-1000, 1000))
    elif k == 5: b = r.randint(0, 2046 << 52); f = (Fraction(b2f(b)) + Fraction(b2f(b + 1))) / 2; b = f; x = None
    elif k == 6: x = f"{r.randint(0, 10**6)}.{r.choice(['5', '25', '125', '375', '0', '05', '15', '995'])}"
    else: x = r.choice(["0", "-0", "1e400", "-1e400", "1e-400", "4.9e-324", "2.4703282292062327e-324", "2.4703282292062328e-324", "1.7976931348623157e308", "1.7976931348623159e308", "9007199254740993", "x", "", "1.", ".5", "1e", "1e5x", "--1", "2.2250738585072011e-308"])
    if x is None:
        # a number exactly in the middle between two floats, sometimes a little more or less
        n, d, e = f.numerator, f.denominator, 0
        while d % 2 == 0: d //= 2; n *= 5; e -= 1
        if len(str(n)) > 790: continue
        x = f"{n}{r.choice(['', '', '0001'])}e{e}"; 
        if x.split('e')[0].endswith('0001') and len(str(n)) < 780: x = f"{n}0001e{e - 4}"
        else: x = f"{n}e{e}"
    if x == "": x = "+"
    xs.append((x, r.choice([0, 1, 2, 2, 3, 6, 15])))
subprocess.run([root + "/tools/ore", "build", "-o", t + "/n", t + "/n.ore"], check=True)
out = subprocess.run([t + "/n"], input="".join(f"{a} {b}\n" for a, b in xs), capture_output=True, text=True).stdout.splitlines(); bad = 0; longer = 0
for (x, p), g in zip(xs, out):
    try: v = float(x)
    except ValueError: v = None
    if v is None: ok = g == "none"
    else:
        w = g.split(); ok = len(w) == 3 and w[0] == str(f2b(v)) and w[1] == f"{v:.{p}f}" and (float(w[2]) == v)
        if ok and abs(v) not in (0, float("inf")): longer += len(w[2].replace("-", "").replace(".", "").split("e")[0].strip("0")) > len(repr(v).replace("-", "").replace(".", "").split("e")[0].strip("0"))
    if not ok: bad += 1; print("BAD", x, p, g, v, None if v is None else f2b(v)) if bad < 8 else None
numbers = f"{len(xs)} numbers, {len(out)} answers, {bad} wrong, {longer} printed longer than needed"; failed = bad > 0 or len(out) != len(xs)
# ---- dates ----
def program(name, source):
    open(f"{t}/{name}.ore", "w").write(source); subprocess.run([root + "/tools/ore", "build", "-o", f"{t}/{name}", f"{t}/{name}.ore"], check=True); return f"{t}/{name}"
SHARED = """use date, text;
fn add_found[l](l: list [u8]@l, found: Option[i64]) { match found { Some(s) { add_int(l, s); } None { append(l, "no"); } } }
"""
every = program("days", SHARED + """fn main() -> i64 uses write {
  var day: i64 = -135140;                              // 1600-01-01
  while day <= 157419 {                                // 2400-12-31
    region r {
      let l: list [u8]@r = new(r, list [u8]);
      while (day <= 157419) && (len(l) < 100000) {
        var time: i64 = (day * 7919) % 86400;          // another time on every day
        if time < 0 { time = time + 86400; }
        let s: i64 = (day * 86400) + time;
        let a: list [u8]@r = new(r, list [u8]);
        add_date(a, s);
        let b: list [u8]@r = new(r, list [u8]);
        add_http_date(b, s);
        let d: Date = date_of(s);
        append(l, a); push(l, '|'); append(l, b); push(l, '|'); add_int(l, d.weekday); push(l, '|');
        add_found(l, parse_date(flat(a))); push(l, '|'); add_found(l, parse_http_date(flat(b))); push(l, '|');
        add_found(l, seconds_of(d.year, d.month, d.day, d.hour, d.minute, d.second)); push(l, '\\n');
        day = day + 1;
      }
      print(l);
    }
  }
  return 0;
}
""")
got = subprocess.run([every], capture_output=True, text=True, check=True).stdout.splitlines()
days_want = []
for day in range((datetime.date(1600, 1, 1) - datetime.date(1970, 1, 1)).days, (datetime.date(2400, 12, 31) - datetime.date(1970, 1, 1)).days + 1):
    time_ = day * 7919 % 86400; s = day * 86400 + time_
    d = datetime.datetime(1970, 1, 1) + datetime.timedelta(days=day, seconds=time_)
    days_want.append(f"{d.isoformat()}Z|{d.strftime('%a, %d %b %Y %H:%M:%S GMT')}|{d.isoweekday()}|{s}|{s}|{s}")
wrong = [(g, w) for g, w in zip(got, days_want) if g != w]
for g, w in wrong[:5]: print("BAD day", g, "want", w)
failed = failed or len(wrong) > 0 or len(got) != len(days_want)
# texts: right ones, ones with fields that are out of range, damaged ones and noise
DAYS = [b"Mon", b"Tue", b"Wed", b"Thu", b"Fri", b"Sat", b"Sun"]; MONTHS = [b"Jan", b"Feb", b"Mar", b"Apr", b"May", b"Jun", b"Jul", b"Aug", b"Sep", b"Oct", b"Nov", b"Dec"]
def moment(y, mo, d, h, mi, sec):
    """seconds since 1970 and the weekday, or None; Python has no year 0, which is like the year 400"""
    shift = 146097 * 86400 if y == 0 else 0
    try: x = datetime.datetime(y or 400, mo, d, h, mi, sec)
    except ValueError: return None
    return calendar.timegm(x.timetuple()) - shift, x.weekday()
def python_date(b):
    m = re.fullmatch(rb"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z", b)
    x = m and moment(*map(int, m.groups()))
    return x[0] if x else None
def python_http(b):
    m = re.fullmatch(rb"(Mon|Tue|Wed|Thu|Fri|Sat|Sun), ([0-9]{2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) ([0-9]{4}) ([0-9]{2}):([0-9]{2}):([0-9]{2}) GMT", b)
    x = m and moment(int(m[4]), MONTHS.index(m[3]) + 1, int(m[2]), int(m[5]), int(m[6]), int(m[7]))
    return x[0] if x and DAYS[x[1]] == m[1] else None
def text():
    y = r.choice([r.randint(0, 9999), r.randint(1890, 2110), r.choice([0, 1, 4, 100, 400, 1900, 2000, 2100, 2400, 9999])])
    if r.random() < 0.5: mo, d, h, mi, sec = r.randint(1, 12), r.randint(1, 31), r.randint(0, 23), r.randint(0, 59), r.randint(0, 59)
    else: mo, d, h, mi, sec = r.choice([0, 1, 2, 12, 13, 99]), r.choice([0, 1, 28, 29, 30, 31, 32]), r.choice([0, 23, 24, 99]), r.choice([0, 59, 60]), r.choice([0, 59, 60, 61])
    x = moment(y, mo, d, h, mi, sec)
    if r.random() < 0.5: return b"%04d-%02d-%02dT%02d:%02d:%02dZ" % (y, mo, d, h, mi, sec)
    day = DAYS[x[1]] if x and r.random() < 0.9 else r.choice(DAYS)
    return b"%s, %02d %s %04d %02d:%02d:%02d GMT" % (day, d, MONTHS[(mo - 1) % 12], y, h, mi, sec)
def damaged(b):
    b = bytearray(b)
    for _ in range(r.choice([1, 1, 1, 2, 3])):
        i = r.randrange(len(b) + 1); c = r.choice([r.choice(b"0123456789-+:. TZtz,GMTUC"), r.randrange(256)])
        k = r.randrange(5)
        if k == 0: b.insert(i, c)
        elif i == len(b): b.append(c)
        elif k == 1: del b[i]
        elif k == 2: b[i] = c
        elif k == 3: b[i:i + 2] = b[i:i + 2][::-1]
        else: del b[i:]
    return bytes(b).replace(b"\n", b"x").replace(b"\r", b"y")
texts = [b""]
texts += [b"%04d-02-29T12:00:00Z" % y for y in range(10000)]                                       # which years have it
texts += [b"%04d-%02d-%02dT00:00:00Z" % (y, mo, d) for y in (1900, 2000, 2027, 2028) for mo in range(14) for d in range(33)]      # how long months are
texts += [b"%s, 29 Feb %04d 12:00:00 GMT" % (w, y) for y in (1800, 1900, 2000, 2200, 2028) for w in DAYS]
for i in range(60000):
    k = i % 4
    if k < 2: texts.append(text())
    elif k == 2: texts.append(damaged(text()))
    else: texts.append(bytes(r.choice(b"0123456789-:TZ ,SunMonJaGMT") for _ in range(r.choice([20, 29, r.randrange(40)]))))
read = program("texts", SHARED + """fn main() -> i64 uses read, write {
  region r {
    let in_: Reader@r = input(r);
    let o: list [u8]@r = new(r, list [u8]);
    while true {
      match next_line(in_) {
        None { break; }
        Some(line) { add_found(o, parse_date(line)); push(o, ' '); add_found(o, parse_http_date(line)); push(o, '\\n'); }
      }
    }
    print(o);
  }
  return 0;
}
""")
got = subprocess.run([read], input=b"".join(x + b"\n" for x in texts), capture_output=True, check=True).stdout.decode().splitlines()
want = [" ".join("no" if x is None else str(x) for x in (python_date(b), python_http(b))) for b in texts]
wrong_texts = [(b, g, w) for b, g, w in zip(texts, got, want) if g != w]
for b, g, w in wrong_texts[:5]: print("BAD text", b, g, "want", w)
failed = failed or len(wrong_texts) > 0 or len(got) != len(want)
right = sum(w != "no no" for w in want)
print(f"{numbers}; {len(want)} date texts ({right} of them dates) and {len(days_want)} days, {len(wrong_texts) + len(wrong)} wrong"); sys.exit(failed)
