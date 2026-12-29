"""100 programming tasks. Each reads standard input and writes standard output. T(name, statement, solve, inputs):
'solve' is the reference in Python, 'inputs' are the hidden tests. An AI sees only name and statement."""
import random, string, math
from collections import Counter, deque, defaultdict
import heapq
TASKS = []
R = random.Random(20261229)
def T(name, text, solve, inputs): TASKS.append((name, " ".join(l.strip() for l in text.split("\n")).strip(), solve, [i if i.endswith("\n") or not i else i + "\n" for i in inputs]))
ints = lambda n, a, b: " ".join(str(R.randint(a, b)) for _ in range(n))
word = lambda a=1, b=8, al=string.ascii_lowercase: "".join(R.choice(al) for _ in range(R.randint(a, b)))
I = lambda t: list(map(int, t.split()))
nl = lambda xs: "\n".join(map(str, xs))
rows = lambda n, f: "\n".join(f(i) for i in range(n))

# ---- numbers ----
T("sum_numbers", "Input: integers separated by spaces or newlines, possibly none. Print their sum.", lambda t: sum(I(t)), ["1 2 3", "", "-5\n7 8\n\n-100", ints(500, -10**12, 10**12)])
T("min_max_avg", "Input: one or more integers. Print three lines: the smallest, the largest, and the average rounded toward negative infinity.", lambda t: nl([min(I(t)), max(I(t)), sum(I(t)) // len(I(t))]), ["5", "3 1 2", "-7 -8", "-1 0", ints(100, -1000, 1000)])
T("gcd_lcm", "Input: two positive integers up to 10^9. Print their greatest common divisor and least common multiple, separated by a space.", lambda t: f"{math.gcd(*I(t))} {math.lcm(*I(t))}", ["12 18", "7 13", "1000000000 999999999", "5 5"])
T("primes_below", "Input: an integer n (0 to 200000). Print every prime number less than n, one per line, then a line 'count K' with how many there are.", lambda t: nl([p for p in range(2, int(t)) if all(p % d for d in range(2, int(p**.5) + 1))] + [f"count {sum(1 for p in range(2, int(t)) if all(p % d for d in range(2, int(p**.5) + 1)))}"]), ["10", "0", "2", "3", "20000"])
def factor(t):
    n = int(t); m = n; f = []; d = 2
    while d * d <= n:
        while n % d == 0: f.append(d); n //= d
        d += 1
    if n > 1: f.append(n)
    return f"{m} = " + " * ".join(map(str, f))
T("factorize", "Input: an integer n from 2 to 10^12. Print n, then ' = ', then its prime factors in increasing order with repeats, joined by ' * '. Example: '12 = 2 * 2 * 3'.", factor, ["12", "97", "1024", "999999999989", "1000000000000"])
def fibm(t):
    a, b = 0, 1
    for _ in range(int(t.split()[0])): a, b = b, (a + b) % int(t.split()[1])
    return a % int(t.split()[1])
T("fib_mod", "Input: n (0 to 10^6) and m (1 to 10^9). Print the n-th Fibonacci number modulo m, where F(0)=0 and F(1)=1.", fibm, ["10 1000", "0 5", "1 1", "1000000 999999937"])
T("power_mod", "Input: three integers a, e, m with 0 <= a, e <= 10^18 and 1 <= m <= 2*10^9. Print a to the power e, modulo m.", lambda t: pow(*I(t)), ["2 10 1000", "0 0 1", "0 0 7", "123456789012345678 987654321098765432 1999999973"])
T("to_base", "Input: a non-negative integer n (below 2^62) and a base b (2 to 36). Print n in base b using digits 0-9 then lowercase letters.", lambda t: (lambda n, b: (lambda f: f(f, n))(lambda f, n: ("0123456789abcdefghijklmnopqrstuvwxyz"[n] if n < b else f(f, n // b) + "0123456789abcdefghijklmnopqrstuvwxyz"[n % b])))(*I(t)), ["255 16", "0 2", "35 36", "4611686018427387903 2", "123456789 7"])
def roman(t):
    out = []
    for n in I(t):
        s = ""
        for v, r in zip((1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1), "M CM D CD C XC L XL X IX V IV I".split()):
            while n >= v: s += r; n -= v
        out.append(s)
    return nl(out)
T("to_roman", "Input: integers from 1 to 3999. Print each as a Roman numeral (standard subtractive form), one per line.", roman, ["4 9 14 1994", "3999 1 40 90 400", ints(50, 1, 3999)])
def fromroman(t):
    v = dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000)
    return nl(sum(-v[c] if i + 1 < len(w) and v[w[i + 1]] > v[c] else v[c] for i, c in enumerate(w)) for w in t.split())
T("from_roman", "Input: valid Roman numerals (uppercase), one per line. Print the value of each on its own line.", fromroman, ["IV\nMCMXCIV", roman(ints(60, 1, 3999))])
def collatz(t):
    n = int(t); best = (0, 0)
    for i in range(1, n + 1):
        k, x = 1, i
        while x != 1: x = x // 2 if x % 2 == 0 else 3 * x + 1; k += 1
        if k > best[0]: best = (k, i)
    return f"{best[1]} {best[0]}"
T("collatz_longest", "The Collatz sequence of x: halve x if even, else 3x+1, until reaching 1. Input: n (1 to 100000). Print the starting number from 1 to n with the longest sequence (the smallest such number) and the sequence length counting both ends, separated by a space. The sequence of 1 has length 1.", collatz, ["1", "10", "1000", "30000"])
T("digit_stats", "Input: a non-negative integer with up to 1000 digits. Print the sum of its digits, then on a second line the count of each digit 0 to 9 separated by spaces.", lambda t: f"{sum(map(int, t.strip()))}\n" + " ".join(str(t.count(str(d))) for d in range(10)), ["0", "1234567890", "9" * 1000, "".join(R.choice("0123456789") for _ in range(777))])
T("big_add", "Input: two non-negative integers on separate lines, each up to 2000 digits, without leading zeros. Print their sum.", lambda t: sum(I(t)), ["1\n2", "0\n0", "9" * 2000 + "\n1", "123\n" + "9" * 300, str(R.getrandbits(5000)) + "\n" + str(R.getrandbits(4000))])
T("big_factorial", "Input: n from 0 to 300. Print n factorial exactly.", lambda t: math.factorial(int(t)), ["0", "5", "25", "100", "300"])
def money(t):
    n = int(t); out = []
    for c in (10000, 5000, 2000, 1000, 500, 100, 25, 10, 5, 1):
        if n >= c: out.append(f"{n // c} x {c}"); n %= c
    return nl(out) if out else "nothing"
T("make_change", "Input: an amount in cents (0 or more). Using coins/notes of 10000, 5000, 2000, 1000, 500, 100, 25, 10, 5 and 1 cents, always taking as many of the largest as possible, print one line 'COUNT x VALUE' per denomination used, largest first. If the amount is 0 print 'nothing'.", money, ["0", "41", "18794", "99999999"])
T("perfect_numbers", "Input: integers above 0. For each print 'perfect', 'abundant' or 'deficient' on its own line, comparing the sum of its divisors excluding itself with the number: equal, larger, smaller.", lambda t: nl((lambda s, n: "perfect" if s == n else "abundant" if s > n else "deficient")(sum(d for d in range(1, n) if n % d == 0), n) for n in I(t)), ["6 28 12 1", ints(40, 1, 5000), "496 8128"])
T("bits_report", "Input: integers from 0 to 2^62-1, one per line. For each print three values separated by spaces: the number of 1 bits, the position of the highest 1 bit (counting from 0, or -1 for the number 0), and the number of trailing zero bits (or -1 for the number 0).", lambda t: nl(f"{bin(n).count('1')} {n.bit_length() - 1} {(n & -n).bit_length() - 1}" for n in I(t)), ["0\n1\n8\n12", "\n".join(str(R.getrandbits(62) >> R.randrange(60)) for _ in range(50))])
T("clock_add", "Input: a time 'HH:MM:SS' (24-hour) and an integer number of seconds that may be negative, separated by a space. Print the resulting time in the same format, wrapping around midnight in both directions.", lambda t: (lambda s: f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}")((sum(int(x) * m for x, m in zip(t.split()[0].split(":"), (3600, 60, 1))) + int(t.split()[1])) % 86400), ["23:59:59 1", "00:00:00 -1", "12:30:00 1000000", "01:02:03 -987654321"])
def dow(t):
    import datetime
    out = []
    for d in t.split():
        y, m, dd = map(int, d.split("-"))
        try: out.append(datetime.date(y, m, dd).strftime("%A"))
        except ValueError: out.append("invalid")
    return nl(out)
T("day_of_week", "Input: dates 'YYYY-MM-DD' (years 1600 to 2999), one per line. For each print the English day name such as 'Monday', or 'invalid' if the date does not exist (check month, day and leap years; Gregorian rules).", dow, ["2026-12-29\n2024-02-29\n2023-02-29\n1900-02-29\n2000-02-29", "\n".join(f"{R.randint(1600, 2999)}-{R.randint(0, 13):02}-{R.randint(0, 32):02}" for _ in range(60))])
T("isqrt_check", "Input: integers from 0 to 4*10^18, one per line. For each print its integer square root (rounded down), a space, and 'yes' if it is a perfect square, else 'no'.", lambda t: nl(f"{math.isqrt(n)} {'yes' if math.isqrt(n)**2 == n else 'no'}" for n in I(t)), ["0\n1\n2\n3\n4", "4000000000000000000\n3999999996000000001\n3999999996000000000", "\n".join(str(R.randint(0, 2 * 10**9)**2 + R.randint(-1, 1) + 1) for _ in range(40))])

# ---- text ----
T("reverse_lines", "Print every input line with its characters reversed, keeping the order of the lines. Input is ASCII.", lambda t: nl(l[::-1] for l in t.splitlines()), ["abc\nhello world\n\nx", "\n".join(word(0, 60, string.printable[:95]) for _ in range(40)) + "\nend"])
T("word_count", "Count lines, words and bytes of the input like the Unix tool wc. Lines are newline characters; words are separated by spaces, tabs and newlines. Print the three numbers separated by single spaces.", lambda t: f"{t.count(chr(10))} {len(t.split())} {len(t)}", ["hello world", "a\n\n  b\tc \nd", "", "\n".join(" ".join(word() for _ in range(9)) for _ in range(300))])
T("caesar", "First line: a shift k from -1000 to 1000. All following lines: text. Print the text with letters shifted by k places in the alphabet, wrapping around and keeping case; other characters unchanged.", lambda t: nl("".join(chr((ord(c) - b + int(t.split("\n")[0])) % 26 + b) if c.isalpha() and (b := 65 if c.isupper() else 97) else c for c in l) for l in t.split("\n", 1)[1].splitlines()), ["3\nHello, World!", "-29\nabc XYZ\n\nzz 123", "1000\nThe quick brown fox"])
T("word_frequency", "Input: text. Words are maximal runs of ASCII letters, compared in lowercase. Print each distinct word and its count as 'word count', one per line, most frequent first, ties in alphabetical order.", lambda t: nl(f"{w} {c}" for w, c in sorted(Counter("".join(c if c.isalpha() else " " for c in t.lower()).split()).items(), key=lambda p: (-p[1], p[0]))), ["The cat and the dog. The END", " ".join(word(1, 2, "abcAB") for _ in range(2000)), "it's it"])
def pal(t): s = [c for c in t.lower() if c.isalnum()]; return s == s[::-1]
T("palindromes", "For each input line print 'yes' if it is a palindrome when ignoring case and every character that is not an ASCII letter or digit, else 'no'. An empty line counts as 'yes'.", lambda t: nl("yes" if pal(l) else "no" for l in t.splitlines()), ["A man, a plan, a canal: Panama\nhello\n\n!!\n12 21\n0P"])
def rle(t):
    out = []
    for l in t.splitlines():
        s = ""; i = 0
        while i < len(l):
            j = i
            while j < len(l) and l[j] == l[i]: j += 1
            s += (str(j - i) if j - i > 1 else "") + l[i]; i = j
        out.append(s)
    return nl(out)
T("run_length_encode", "Run-length encode each input line of letters: a run of the same letter becomes its length followed by the letter, but runs of length 1 become just the letter. Example: 'aaabcc' becomes '3ab2c'.", rle, ["aaabcc\nabc\na", "\n".join("".join(R.choice("abC") * R.randint(1, 15) for _ in range(9)) for _ in range(20))])
import re
T("run_length_decode", "Decode run-length encoded lines: a decimal count followed by a letter means the letter repeated; a letter without a count stands for itself. Example: '3ab2c' becomes 'aaabcc'.", lambda t: nl(re.sub(r"(\d+)([A-Za-z])", lambda m: int(m[1]) * m[2], l) for l in t.splitlines()), ["3ab2c\n12x\nq", rle("\n".join("".join(R.choice("abC") * R.randint(1, 15) for _ in range(9)) for _ in range(20)))])
def wrap(t):
    w = int(t.split("\n", 1)[0]); out = []; cur = ""
    for x in t.split("\n", 1)[1].split():
        if cur and len(cur) + 1 + len(x) > w: out.append(cur); cur = x
        else: cur = cur + " " + x if cur else x
    if cur: out.append(cur)
    return nl(out)
T("wrap_text", "First line: a width w. The rest is text. Rearrange its words into lines of at most w characters, joining words with single spaces and putting as many words on each line as fit. A word longer than w gets a line of its own.", wrap, ["10\nthe quick brown fox jumps over the lazy dog", "3\na bb cccc d e", "40\n" + "\n".join(" ".join(word(1, 12) for _ in range(12)) for _ in range(20))])
T("title_case", "Print the input text with the first letter of every word in uppercase and all other letters in lowercase. Words are runs of ASCII letters; any other character separates words and is kept unchanged.", lambda t: re.sub(r"[A-Za-z]+", lambda m: m[0].capitalize(), t.rstrip("\n")), ["hello wORLD, it's me\n2nd line-up", "A\n b  c"])
T("longest_common_prefix", "Input: words, one per line. Print the longest prefix shared by all of them, or an empty line if there is none.", lambda t: __import__("os").path.commonprefix(t.split()), ["flower\nflow\nflight", "a", "dog\ncar", "inter\ninter\ninterval"])
T("anagram_groups", "Input: lowercase words, one per line. Group words that are anagrams of each other. Print each group on one line, words separated by spaces in input order (repeats included); order the groups by their first word's position in the input.", lambda t: (lambda d: [d["".join(sorted(w))].append(w) for w in t.split()] and nl(" ".join(v) for v in d.values()))(defaultdict(list)), ["eat\ntea\ntan\nate\nnat\nbat", "a", "\n".join(word(2, 4, "abc") for _ in range(300))])
def csv(t):
    ls = [l.split(",") for l in t.splitlines()]; w = [max(len(r[i]) for r in ls) for i in range(len(ls[0]))]
    return nl(" | ".join(c.ljust(k) for c, k in zip(r, w)).rstrip() for r in ls)
T("align_columns", "Input: comma-separated lines, all with the same number of fields, no quoting. Print a table: every field padded with spaces on the right to the width of the longest field in its column, fields joined by ' | ', and no trailing spaces at the end of a line.", csv, ["name,age\nalice,30\nbob,4", "a", "\n".join(",".join(word(0, 9) for _ in range(5)) + "x" for _ in range(30))])
T("valid_brackets", "For each input line print 'ok' if all brackets ()[]{} in it are balanced and properly nested, otherwise the 1-based position of the first character that makes it wrong; if the line only lacks closing brackets print the position of the innermost (last) unclosed opening bracket. Other characters are ignored.", lambda t: nl(map(brackets, t.splitlines())), ["(a[b]{c})\n(]\n((x)\n)\n\nabc", "\n".join(word(0, 12, "()[]{}a") for _ in range(120)) + "\n()"])
def brackets(l):
    st = []
    for i, c in enumerate(l, 1):
        if c in "([{": st.append((c, i))
        elif c in ")]}":
            if not st or st[-1][0] != "([{"[")]}".index(c)]: return i
            st.pop()
    return st[-1][1] if st else "ok"
T("substring_count", "Input: two lines, a non-empty pattern and a text. Print how many times the pattern occurs in the text counting overlapping occurrences, then on a second line the 0-based positions separated by spaces (an empty line if none).", lambda t: (lambda p, s: (lambda q: f"{len(q)}\n{' '.join(map(str, q))}")([i for i in range(len(s) - len(p) + 1) if s.startswith(p, i)]))(*(t.split("\n") + [""])[:2]), ["aa\naaaa", "abc\nxyz", "long pattern\nshort", "ab\n" + word(500, 500, "ab")])
T("hex_dump", "Read all input bytes and print a hex dump: lines of up to 16 bytes, each line the offset as 8 hex digits, two spaces, then the bytes as two lowercase hex digits separated by single spaces.", lambda t: nl(f"{i:08x}  " + " ".join(f"{ord(c):02x}" for c in t[i:i + 16]) for i in range(0, len(t), 16)), ["hello world, this is a test", "a", "0123456789abcde", word(300, 300)])
T("morse_encode", "Input: a line of uppercase letters and spaces. Print the Morse code: letters separated by one space, words by ' / '. The code for A to Z: .- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --..", lambda t: " / ".join(" ".join(".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --..".split()[ord(c) - 65] for c in w) for w in t.split()), ["SOS", "HELLO WORLD", "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG"])
T("camel_to_snake", "Input: identifiers in camelCase or PascalCase (letters and digits), one per line. Print each in snake_case: before every uppercase letter except the first character insert '_', and lowercase everything.", lambda t: nl("".join(("_" if i and c.isupper() else "") + c.lower() for i, c in enumerate(w)) for w in t.split()), ["camelCase\nPascalCase\nx\nHTTPServer2Go"])
T("url_decode", "Decode URL-encoded lines: '+' becomes a space and '%XX' (two hex digits, either case) the byte with that value. Any other character, including a '%' not followed by two hex digits, stays as it is. Decoded bytes are printable ASCII.", lambda t: nl(re.sub(r"%([0-9A-Fa-f]{2})", lambda m: chr(int(m[1], 16)), l.replace("+", " ")) for l in t.splitlines()), ["a%20b+c\n100%\n%7e%7E%2G%zz\n%252b", "q=1%2B1%3D2&x=%22hi%22"])
def query(t):
    d = {}
    for p in t.strip().split("&"):
        k, _, v = p.partition("=")
        d[k] = v
    return nl(f"{k}: {d[k]}" for k in sorted(d))
T("parse_query", "Input: a URL query string such as 'b=2&a=1&b=3&flag'. Print one line 'key: value' for each distinct key in alphabetical (byte) order. If a key repeats the last value counts; a part without '=' has an empty value (print 'flag: ' with nothing after the space; trailing spaces are ignored when checking); only the first '=' of a part separates.", query, ["b=2&a=1&b=3&flag", "x=a=b", "&".join(f"{word(1, 2, 'abc')}={word(0, 5)}" for _ in range(100))])
def uniqsort(t): return nl(sorted(set(t.splitlines())))
T("sort_unique_lines", "Print the distinct input lines sorted by byte order.", uniqsort, ["b\na\nb\nB", "\n".join(word(0, 3, "abAB1") for _ in range(400)) + "\nz"])
T("center_text", "First line: width w. For every other line print it centered in w columns by adding spaces on the left only: floor((w - length) / 2) spaces, or none if the line is longer than w.", lambda t: nl(" " * max(0, (int(t.split("\n")[0]) - len(l)) // 2) + l for l in t.splitlines()[1:]), ["10\nhi\nabc\nlonger than ten", "21\n" + "\n".join(word(1, 25) for _ in range(20))])
T("pig_latin", "Input: lowercase words separated by single spaces on one line. Translate each word: if it starts with a vowel (a e i o u) append 'way'; otherwise move all letters before the first vowel to the end and append 'ay'; a word without vowels just gets 'ay'. Print the words separated by single spaces.", lambda t: " ".join((lambda i: w + "way" if i == 0 else w + "ay" if i < 0 else w[i:] + w[:i] + "ay")(next((i for i, c in enumerate(w) if c in "aeiou"), -1)) for w in t.split()), ["hello apple string my", " ".join(word(1, 7) for _ in range(60))])

# ---- records and maps ----
def bank(t):
    b = {}; out = []
    for l in t.splitlines():
        c, *a = l.split()
        if c == "open": out.append("exists" if a[0] in b else "ok"); b.setdefault(a[0], 0)
        elif a[0] not in b or (c == "move" and a[1] not in b): out.append("no account")
        elif c == "add": b[a[0]] += int(a[1]); out.append("ok")
        elif c == "take":
            if b[a[0]] < int(a[1]): out.append("insufficient")
            else: b[a[0]] -= int(a[1]); out.append("ok")
        elif c == "move":
            if b[a[0]] < int(a[2]): out.append("insufficient")
            else: b[a[0]] -= int(a[2]); b[a[1]] += int(a[2]); out.append("ok")
        else: out.append(str(b[a[0]]))
    return nl(out)
def bankin(n):
    k = lambda: word(1, 1, "abcdef")
    return "\n".join(R.choice([lambda: f"open {k()}", lambda: f"add {k()} {R.randint(1, 100)}", lambda: f"take {k()} {R.randint(1, 100)}", lambda: f"move {k()} {k()} {R.randint(1, 60)}", lambda: f"show {k()}"])() for _ in range(n))
T("bank", "Simulate bank accounts. Commands, one per line: 'open NAME' (prints 'ok', or 'exists'), 'add NAME AMOUNT' ('ok'), 'take NAME AMOUNT' ('ok' or 'insufficient' if the balance is too small), 'move FROM TO AMOUNT' ('ok' or 'insufficient'), 'show NAME' (prints the balance). New accounts hold 0. If any named account does not exist, every command except open prints 'no account'. Print one line per command.", bank, ["open a\nadd a 10\ntake a 11\ntake a 4\nshow a\nshow b\nopen a", bankin(300), bankin(300)])
def students(t):
    d = defaultdict(list)
    for l in t.splitlines(): n, s = l.split(); d[n].append(int(s))
    return nl(f"{n} {sum(v) / len(v):.2f} {max(v)}" for n, v in sorted(d.items(), key=lambda p: (-(sum(p[1]) / len(p[1])), p[0])))
T("average_scores", "Input lines: 'NAME SCORE' with integer scores 0 to 100. For each name print 'NAME AVERAGE BEST': the average with exactly 2 decimals and the highest score. Order by average, highest first, ties by name.", students, ["ann 90\nbob 80\nann 95", "\n".join(f"{word(1, 1, 'abcdefgh')} {R.randint(0, 100) & ~3}" for _ in range(64))])
T("inventory", "Input lines: 'in ITEM QTY PRICE' or 'out ITEM QTY' (integers). Stock of an item is used up first-in first-out. For each 'out' print the total cost of the units taken, or 'short' if there is not enough stock (then nothing is taken). At the end print 'left V' where V is the total cost of all remaining stock.", lambda t: inventory(t), ["in a 10 5\nin a 5 7\nout a 12\nout a 9\nout b 1", "\n".join(R.choice([f"in {word(1, 1, 'xy')} {R.randint(1, 20)} {R.randint(1, 9)}", f"out {word(1, 1, 'xyz')} {R.randint(1, 25)}"]) for _ in range(400))])
def inventory(t):
    q = defaultdict(deque); out = []
    for l in t.splitlines():
        a = l.split()
        if a[0] == "in": q[a[1]].append([int(a[2]), int(a[3])]); continue
        n = int(a[2]); c = 0; d = q[a[1]]
        if sum(x[0] for x in d) < n: out.append("short"); continue
        while n: k = min(n, d[0][0]); c += k * d[0][1]; d[0][0] -= k; n -= k; d[0][0] or d.popleft()
        out.append(c)
    return nl(out + [f"left {sum(a * b for d in q.values() for a, b in d)}"])
T("sort_people", "Input lines: 'NAME AGE CITY'. Print the lines sorted by city, then by age from oldest to youngest, then by name; print fields as 'CITY AGE NAME'.", lambda t: nl(f"{c} {a} {n}" for n, a, c in sorted((l.split() for l in t.splitlines()), key=lambda r: (r[2], -int(r[1]), r[0]))), ["bob 30 paris\nann 30 paris\ncid 41 rome\ndan 50 paris", "\n".join(f"{word(3, 5)} {R.randint(1, 99)} {R.choice(['rome', 'oslo', 'lima', 'bern'])}" for _ in range(200))])
def lru(t):
    from collections import OrderedDict
    ls = t.splitlines(); cap = int(ls[0]); d = OrderedDict(); out = []
    for l in ls[1:]:
        a = l.split()
        if a[0] == "get":
            if a[1] in d: d.move_to_end(a[1]); out.append(d[a[1]])
            else: out.append("-")
        else:
            d[a[1]] = a[2]; d.move_to_end(a[1])
            if len(d) > cap: d.popitem(last=False)
    return nl(out)
T("lru_cache", "First line: capacity c (1 or more). Then commands: 'put KEY VALUE' and 'get KEY' (words). Simulate a least-recently-used cache: get and put both make the key the most recent; when a put exceeds the capacity, the least recently used key is removed. For each get print the value or '-' if absent.", lru, ["2\nput a 1\nput b 2\nget a\nput c 3\nget b\nget c", "5\n" + "\n".join(R.choice([f"put {word(1, 1, 'abcdefghij')} {word()}", f"get {word(1, 1, 'abcdefghij')}"]) for _ in range(500))])
T("two_sum", "First line: a target. Second line: integers. Print the 0-based indexes i j of the pair with i < j whose values add up to the target, choosing the smallest j, then the smallest i for it. If there is none print 'none'.", lambda t: next((f"{i} {j}" for a, b in [(int(t.split("\n")[0]), I(t.split("\n")[1]))] for j in range(len(b)) for i in range(j) if b[i] + b[j] == a), "none"), ["9\n2 7 11 15", "1\n5", "6\n3 3 3", "77\n" + ints(300, -900, 900)])
T("majority", "Input: integers. If some value occurs in more than half of the positions print it, otherwise print 'none'.", lambda t: (lambda c, n: c[0][0] if c and c[0][1] * 2 > n else "none")(Counter(I(t)).most_common(1), len(I(t))), ["1 2 1", "1 2", "5", " ".join(["7"] * 60 + ["8"] * 59), " ".join(["7"] * 60 + ["8"] * 60)])
T("histogram", "Input: integers from 0 to 99. Group them into tens (0-9, 10-19, ..., 90-99) and print ten lines: the range as 'LO-HI' padded on the left with spaces to 5 characters, a space, and one '#' per number in the group. An empty group is the range alone, trailing spaces are ignored when checking.", lambda t: nl(f"{f'{k * 10}-{k * 10 + 9}':>5} " + "#" * sum(1 for x in I(t) if x // 10 == k) for k in range(10)), ["5 15 25 25 99", ints(120, 0, 99)])
def topo(t):
    es = [l.split() for l in t.splitlines()]; ns = sorted({x for e in es for x in e}); d = {n: 0 for n in ns}
    for e in es:
        if len(e) > 1: d[e[1]] += 1
    h = [n for n in ns if d[n] == 0]; out = []
    while h:
        n = heapq.heappop(h); out.append(n)
        for e in es:
            if len(e) > 1 and e[0] == n:
                d[e[1]] -= 1
                if d[e[1]] == 0: heapq.heappush(h, e[1])
    return " ".join(out) if len(out) == len(ns) else "cycle"
def dag(n, m):
    k = [f"t{i}" for i in range(n)]; R.shuffle(k); return "\n".join(" ".join(k[i] for i in sorted(R.sample(range(n), 2))) for _ in range(m))
T("task_order", "Input lines: 'A B' meaning task A must come before task B, or a single name for a task without constraints. Lines may repeat. Print all tasks in an order that respects every constraint, separated by spaces; whenever several tasks are possible next, take the alphabetically (byte order) smallest. If impossible print 'cycle'.", topo, ["shop cook\ncook eat\nread", "a b\nb a", "x", dag(20, 40), dag(8, 9)])
def phone(t):
    b = {}; out = []
    for l in t.splitlines():
        a = l.split()
        if a[0] == "add": b[a[1]] = a[2]
        elif a[0] == "del": out.append("deleted" if b.pop(a[1], None) else "unknown")
        else: m = sorted(k for k in b if k.startswith(a[1])); out += [f"{k} {b[k]}" for k in m] or ["nobody"]
    return nl(out)
T("phone_book", "Commands: 'add NAME NUMBER' stores or replaces (prints nothing); 'del NAME' prints 'deleted' or 'unknown'; 'find PREFIX' prints 'NAME NUMBER' for every name starting with the prefix in alphabetical order, or 'nobody'.", phone, ["add bob 1\nadd bill 2\nfind b\ndel bob\nfind b\ndel bob\nfind x", "\n".join(R.choice([f"add {word(1, 3, 'abc')} {R.randint(100, 999)}", f"find {word(1, 2, 'abc')}", f"del {word(1, 3, 'abc')}"]) for _ in range(300))])
def votes(t):
    bs = [l.split() for l in t.splitlines()]; out = []; live = sorted({c for b in bs for c in b})
    while True:
        c = {x: 0 for x in live}
        for b in bs:
            f = next((x for x in b if x in c), None)
            if f: c[f] += 1
        tot = sum(c.values()); best = max(live, key=lambda x: c[x])
        if c[best] * 2 > tot or len(live) == 1: return nl(out + [f"winner {best}"])
        lo = min(c.values()); w = max(x for x in live if c[x] == lo); live.remove(w); out.append(f"out {w}")
T("instant_runoff", "Each input line is a ballot: candidate names in order of preference (not always all candidates). Count each ballot for its first remaining candidate. If someone has more than half of the counted ballots, or only one candidate remains, print 'winner NAME' and stop. Otherwise remove the candidate with the fewest votes (among ties the alphabetically last), print 'out NAME', and count again. Candidates are all names that appear on any ballot.", votes, ["a b\na b\nb a\nc b", "\n".join(" ".join(R.sample(["ann", "bob", "cat", "dan", "eve"], R.randint(1, 5))) for _ in range(41))])
T("merge_intervals", "Input lines: 'START END' integers with START <= END. Merge intervals that overlap or touch (end equal to the next start) and print the result sorted, one 'START END' per line, then 'total N' with the sum of END - START.", lambda t: merge(t), ["1 3\n2 6\n8 10\n10 12", "5 5", "\n".join(f"{a} {a + R.randint(0, 30)}" for a in (R.randint(-1000, 1000) for _ in range(70)))])
def merge(t):
    m = []
    for a, b in sorted(tuple(I(l)) for l in t.splitlines()):
        if m and a <= m[-1][1]: m[-1][1] = max(m[-1][1], b)
        else: m.append([a, b])
    return nl([f"{a} {b}" for a, b in m] + [f"total {sum(b - a for a, b in m)}"])
T("group_totals", "Input: a header line 'region,product,amount' and data lines in that format (integer amounts, possibly negative). Print for each region in alphabetical order the line 'REGION TOTAL', followed by its products in alphabetical order as '  PRODUCT TOTAL' (two leading spaces). End with 'all TOTAL'.", lambda t: totals(t), ["region,product,amount\neu,pen,5\nus,ink,7\neu,ink,1\neu,pen,-2", "region,product,amount\n" + "\n".join(f"{R.choice(['eu', 'us', 'asia'])},{R.choice(['pen', 'ink', 'cap', 'box'])},{R.randint(-50, 500)}" for _ in range(200))])
def totals(t):
    d = defaultdict(Counter)
    for l in t.splitlines()[1:]: r, p, a = l.split(","); d[r][p] += int(a)
    out = []
    for r in sorted(d): out.append(f"{r} {sum(d[r].values())}"); out += [f"  {p} {d[r][p]}" for p in sorted(d[r])]
    return nl(out + [f"all {sum(sum(c.values()) for c in d.values())}"])
T("missing_ranges", "First line: N. Second line: distinct integers between 1 and N in any order, possibly none. Print the missing numbers from 1 to N as comma-separated ranges in increasing order, 'a-b' for two or more in a row and 'a' for a single one; print 'complete' if nothing is missing.", lambda t: missing(t), ["10\n2 3 7", "3\n1 2 3", "5\n", "200\n" + " ".join(map(str, R.sample(range(1, 201), 120)))])
def missing(t):
    n = int(t.split("\n")[0]); s = set(I(t.split("\n")[1])); out = []; i = 1
    while i <= n:
        if i in s: i += 1; continue
        j = i
        while j < n and j + 1 not in s: j += 1
        out.append(str(i) if i == j else f"{i}-{j}"); i = j + 1
    return ",".join(out) or "complete"
def lead(t):
    d = {}
    for l in t.splitlines():
        h, a, b, g = l.split(); a, b = int(a), int(b)
        for x, f, s in ((h, a, b), (g, b, a)): q = d.setdefault(x, [0, 0, 0]); q[0] += 3 * (f > s) + (f == s); q[1] += f - s; q[2] += f
    return nl(f"{i}. {n} {q[0]} {q[1]:+d} {q[2]}" for i, (n, q) in enumerate(sorted(d.items(), key=lambda p: (-p[1][0], -p[1][1], -p[1][2], p[0])), 1))
T("league_table", "Input lines: 'HOME HGOALS AGOALS AWAY'. A win gives 3 points, a draw 1 to both. Print the table sorted by points, then goal difference, then goals scored (all highest first), then name: 'RANK. TEAM POINTS DIFF GOALS' where RANK counts from 1 and DIFF always has a sign ('+3', '-2', '+0').", lead, ["reds 2 1 blues\nblues 0 0 lions", "\n".join("{} {} {} {}".format(*(lambda p: (p[0], R.randint(0, 5), R.randint(0, 5), p[1]))(R.sample(["a", "b", "c", "d", "e", "f"], 2))) for _ in range(40))])

# ---- algorithms ----
T("matrix_multiply", "Input: numbers n m, then n rows of m integers; then numbers m p, then m rows of p integers. Print the product matrix, n rows with values separated by spaces.", lambda t: mm(t), ["2 2\n1 2\n3 4\n2 2\n5 6\n7 8", "1 3\n1 2 3\n3 1\n4\n5\n6", f"12 9\n{rows(12, lambda i: ints(9, -99, 99))}\n9 14\n{rows(9, lambda i: ints(14, -99, 99))}"])
def mm(t):
    v = iter(I(t)); rd = lambda: (lambda n, m: [[next(v) for _ in range(m)] for _ in range(n)])(next(v), next(v)); a = rd(); b = rd()
    return nl(" ".join(str(sum(x * y for x, y in zip(r, c))) for c in zip(*b)) for r in a)
def spiral(t):
    ls = [l.split() for l in t.splitlines()]; out = []
    while ls: out += ls.pop(0); ls = [list(r) for r in zip(*ls)][::-1]
    return " ".join(out)
T("spiral", "Input: a rectangular grid of integers, one row per line, values separated by spaces. Print all values on one line in clockwise spiral order starting at the top left going right.", spiral, ["1 2 3\n4 5 6\n7 8 9", "1", "1 2 3 4", rows(7, lambda i: ints(5, 0, 99)), "1\n2\n3"])
def life(t):
    n = int(t.split("\n")[0]); g = t.splitlines()[1:]
    for _ in range(n): g = ["".join("#" if (k := sum(g[y + a][x + b] == "#" for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and 0 <= y + a < len(g) and 0 <= x + b < len(g[0]))) == 3 or k == 2 and g[y][x] == "#" else "." for x in range(len(g[0]))) for y in range(len(g))]
    return nl(g)
T("game_of_life", "First line: number of generations. Then a grid of '#' (alive) and '.' (dead). Apply Conway's Game of Life that many times; cells outside the grid are always dead. Print the final grid.", life, ["1\n.....\n..#..\n..#..\n..#..\n.....", "0\n#", "20\n" + rows(15, lambda i: word(20, 20, ".#"))])
def maze(t):
    g = t.splitlines(); s = next((y, r.index("S")) for y, r in enumerate(g) if "S" in r); q = deque([(s, 0)]); seen = {s}
    while q:
        (y, x), d = q.popleft()
        if g[y][x] == "E": return d
        for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            p = (y + a, x + b)
            if 0 <= p[0] < len(g) and 0 <= p[1] < len(g[0]) and g[p[0]][p[1]] != "#" and p not in seen: seen.add(p); q.append((p, d + 1))
    return "no path"
def mz(h, w): g = [[R.choice("...#") for _ in range(w)] for _ in range(h)]; g[0][0] = "S"; g[-1][-1] = "E"; return "\n".join(map("".join, g))
T("maze_steps", "Input: a rectangular maze with '#' walls, '.' open cells, one 'S' start and one 'E' exit. Moving up, down, left or right one cell at a time, print the fewest steps from S to E, or 'no path'.", maze, ["S.E", "S#E", "S..\n.#.\n..E", mz(20, 30), mz(25, 25), mz(8, 40)])
def dijk(t):
    ls = t.splitlines(); a, b = ls[0].split(); g = defaultdict(list)
    for l in ls[1:]: x, y, w = l.split(); g[x].append((y, int(w))); g[y].append((x, int(w)))
    h = [(0, a)]; d = {}
    while h:
        k, x = heapq.heappop(h)
        if x in d: continue
        d[x] = k
        for y, w in g[x]: heapq.heappush(h, (k + w, y))
    return d.get(b, "unreachable")
T("shortest_route", "First line: 'FROM TO' city names. Then lines 'A B DISTANCE': a two-way road (distances are positive integers). Print the length of the shortest route from FROM to TO, 0 if they are the same, or 'unreachable'.", dijk, ["a d\na b 1\nb c 2\nc d 3\na d 10", "a z\na b 1\ny z 1", "a a\na b 5", "c0 c29\n" + "\n".join(f"c{R.randrange(30)} c{R.randrange(30)} {R.randint(1, 50)}" for _ in range(80))])
def islands(t):
    g = [list(r) for r in t.splitlines()]; s = []
    for y in range(len(g)):
        for x in range(len(g[0])):
            if g[y][x] == "#":
                st = [(y, x)]; g[y][x] = "."; n = 0
                while st:
                    a, b = st.pop(); n += 1
                    for p, q in ((a, b + 1), (a + 1, b), (a, b - 1), (a - 1, b)):
                        if 0 <= p < len(g) and 0 <= q < len(g[0]) and g[p][q] == "#": g[p][q] = "."; st.append((p, q))
                s.append(n)
    return f"{len(s)} {max(s, default=0)}"
T("islands", "Input: a grid of '#' (land) and '.' (water). Print the number of islands (land connected horizontally or vertically) and the size of the largest, separated by a space; '0 0' if there is no land.", islands, ["##.\n..#\n#..", "...", rows(40, lambda i: word(60, 60, "#.")), "\n".join(["#" * 200] * 200)])
def lcs(a, b):
    d = [0] * (len(b) + 1)
    for x in a:
        p = 0
        for j, y in enumerate(b): q = d[j + 1]; d[j + 1] = p + 1 if x == y else max(d[j + 1], d[j]); p = q
    return d[-1]
T("lcs_length", "Input: two lines. Print the length of their longest common subsequence.", lambda t: lcs(*(t.split("\n") + [""])[:2]), ["ABCBDAB\nBDCABA", "abc\n", word(300, 300, "abcd") + "\n" + word(280, 280, "abcd")])
def edit(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p = d[0]; d[0] = i
        for j, y in enumerate(b, 1): q = d[j]; d[j] = min(d[j] + 1, d[j - 1] + 1, p + (x != y)); p = q
    return d[-1]
T("edit_distance", "Input: pairs of lines. For each pair print the Levenshtein distance (fewest single-character insertions, deletions and replacements) on its own line.", lambda t: nl(edit(a, b) for a, b in zip(t.splitlines()[::2], t.splitlines()[1::2])), ["kitten\nsitting\nabc\nabc\na\nb", "\n".join(word(1, 30, "abc") for _ in range(20))])
def knap(t):
    ls = t.splitlines(); d = [0] * (int(ls[0]) + 1)
    for l in ls[1:]:
        w, v = I(l)
        for c in range(len(d) - 1, w - 1, -1): d[c] = max(d[c], d[c - w] + v)
    return d[-1]
T("knapsack", "First line: capacity (0 to 10000). Then lines 'WEIGHT VALUE' (positive integers). Each item can be used at most once. Print the largest total value whose weight fits the capacity.", knap, ["10\n5 10\n4 40\n6 30\n3 50", "0\n1 1", "1000\n" + "\n".join(ints(2, 1, 100) for _ in range(100))])
T("coin_ways", "First line: an amount (0 to 5000). Second line: distinct coin values. Print in how many ways the amount can be made with unlimited coins, order not mattering. The answer fits in 63 bits.", lambda t: (lambda n, cs: ([d := [1] + [0] * n] + [d.__setitem__(i, d[i] + d[i - c]) for c in cs for i in range(c, n + 1)]) and d[n])(int(t.split("\n")[0]), I(t.split("\n")[1])) if 0 else ways(t), ["5\n1 2 5", "0\n3", "3\n2", "2000\n1 5 10 25 50 100"])
def ways(t):
    n = int(t.split("\n")[0]); d = [1] + [0] * n
    for c in I(t.split("\n")[1]):
        for i in range(c, n + 1): d[i] += d[i - c]
    return d[n]
def lis(t):
    a = I(t); L = [1] * len(a); P = [-1] * len(a)
    for i in range(len(a)):
        for j in range(i):
            if a[j] < a[i] and L[j] + 1 > L[i]: L[i] = L[j] + 1
    return max(L, default=0)
T("longest_increasing", "Input: integers. Print the length of the longest strictly increasing subsequence (0 if there are no numbers).", lis, ["10 9 2 5 3 7 101 18", "", "5 5 5", ints(500, -1000, 1000)])
T("max_subarray", "Input: one or more integers. Print the largest sum of a non-empty contiguous run.", lambda t: (lambda a: max(max(sum(a[i:j]) for j in range(i + 1, len(a) + 1)) for i in range(len(a))))(I(t)), ["-2 1 -3 4 -1 2 1 -5 4", "-5 -2 -9", "7", ints(150, -100, 100)])
T("next_permutation", "Input: integers. Print the next permutation in lexicographic order (treating equal values as equal); if it is the last one, print the first (sorted ascending). Values separated by spaces.", lambda t: nextp(I(t)), ["1 2 3", "3 2 1", "1 1 5", "1", "1 3 2 2 1"])
def nextp(a):
    i = len(a) - 2
    while i >= 0 and a[i] >= a[i + 1]: i -= 1
    if i < 0: return " ".join(map(str, sorted(a)))
    j = len(a) - 1
    while a[j] <= a[i]: j -= 1
    a[i], a[j] = a[j], a[i]; return " ".join(map(str, a[:i + 1] + a[:i:-1]))
T("n_queens", "Input: n (1 to 9). Print the number of ways to place n queens on an n by n board so that none attack each other, then the first solution in lexicographic order as the column (from 1) of the queen in each row separated by spaces, or 'none'.", lambda t: queens(int(t)), ["1", "2", "4", "6", "8", "9"])
def queens(n):
    s = []
    def go(c):
        if len(c) == n: s.append(c); return
        for x in range(1, n + 1):
            if all(x != y and abs(x - y) != len(c) - i for i, y in enumerate(c)): go(c + [x])
    go([]); return f"{len(s)}\n{' '.join(map(str, s[0])) if s else 'none'}"
def sudoku(t):
    g = [int(c) for c in t if c.isdigit()]
    def go():
        try: i = g.index(0)
        except ValueError: return True
        r, c = divmod(i, 9)
        for v in range(1, 10):
            if all(g[r * 9 + k] != v and g[k * 9 + c] != v and g[(r // 3 * 3 + k // 3) * 9 + c // 3 * 3 + k % 3] != v for k in range(9)):
                g[i] = v
                if go(): return True
        g[i] = 0; return False
    go(); return nl("".join(map(str, g[r * 9:r * 9 + 9])) for r in range(9))
T("sudoku", "Input: nine lines of nine digits, 0 for an empty cell; there is exactly one solution. Print the solved grid in the same format.", sudoku, ["530070000\n600195000\n098000060\n800060003\n400803001\n700020006\n060000280\n000419005\n000080079", "003020600\n900305001\n001806400\n008102900\n700000008\n006708200\n002609500\n800203009\n005010300"])
def unionf(t):
    ls = t.splitlines(); p = list(range(int(ls[0]))); out = []
    def f(x):
        while p[x] != x: x = p[x]
        return x
    for l in ls[1:]:
        c, a, b = l.split(); a, b = f(int(a)), f(int(b))
        if c == "join": p[a] = b
        else: out.append("yes" if a == b else "no")
    return nl(out + [str(sum(f(i) == i for i in range(len(p))))])
T("connected", "First line: n, for points 0 to n-1. Then commands 'join A B' (connect two points) and 'ask A B' (print 'yes' if they are connected directly or indirectly, else 'no'). At the end print the number of separate groups.", unionf, ["4\njoin 0 1\nask 0 1\nask 1 2\njoin 1 2\nask 0 2", "50\n" + "\n".join(f"{R.choice(['join', 'ask'])} {R.randrange(50)} {R.randrange(50)}" for _ in range(60))])
def med(t):
    s = []; out = []
    for x in I(t): s.append(x); s.sort(); n = len(s); out.append(f"{(s[(n - 1) // 2] + s[n // 2]) / 2:.1f}")
    return nl(out)
T("running_median", "Input: integers. After each one print the median of all numbers so far with exactly one decimal (the mean of the two middle values when the count is even).", med, ["5 15 1 3", "-1 -2", ints(300, -500, 500)])
T("top_k", "First line: k. Second line: integers. Print the k most frequent values from most to least frequent (ties: smaller value first), separated by spaces; if there are fewer distinct values print them all.", lambda t: " ".join(str(v) for v, _ in sorted(Counter(I(t.split("\n")[1])).items(), key=lambda p: (-p[1], p[0]))[:int(t.split("\n")[0])]), ["2\n1 1 1 2 2 3", "5\n4 4", "7\n" + ints(500, -30, 30)])
T("rotate_array", "First line: k (may be negative or larger than the count). Second line: integers. Print them rotated right by k places (left if negative).", lambda t: (lambda k, a: " ".join(map(str, a[-k % len(a):] + a[:-k % len(a)])))(int(t.split("\n")[0]), I(t.split("\n")[1])), ["2\n1 2 3 4 5", "-1\n1 2 3", "0\n9", "1000003\n" + ints(50, 0, 99)])
T("josephus", "Input: n and k (1 to 10000). People 1 to n stand in a circle; counting starts at person 1 and every k-th person is removed until one remains. Print the last three people removed or remaining in order (all of them if n < 3): the final survivor is the last value. Separate with spaces.", lambda t: josephus(*I(t)), ["7 3", "1 5", "2 1", "1000 7", "5 100"])
def josephus(n, k):
    a = list(range(1, n + 1)); i = 0; o = []
    while a: i = (i + k - 1) % len(a); o.append(a.pop(i))
    return " ".join(map(str, o[-3:]))
def pascal(t): return nl(" ".join(str(math.comb(i, j)) for j in range(i + 1)) for i in range(int(t)))
T("pascal_triangle", "Input: n (1 to 60). Print the first n rows of Pascal's triangle, values separated by single spaces.", pascal, ["1", "5", "60"])

# ---- parsers, machines ----
def calc(l):
    p = 0; s = l.replace(" ", "")
    def prim():
        nonlocal p
        if s[p] == "(": p += 1; v = add(); p += 1; return v
        if s[p] == "-": p += 1; return -prim()
        q = p
        while p < len(s) and s[p].isdigit(): p += 1
        return int(s[q:p])
    def mul():
        nonlocal p
        v = prim()
        while p < len(s) and s[p] in "*/":
            o = s[p]; p += 1; w = prim()
            if o == "*": v *= w
            else:
                if w == 0: raise ZeroDivisionError
                v = abs(v) // abs(w) * (1 if (v < 0) == (w < 0) else -1)
        return v
    def add():
        nonlocal p
        v = mul()
        while p < len(s) and s[p] in "+-": o = s[p]; p += 1; w = mul(); v = v + w if o == "+" else v - w
        return v
    try: return add()
    except ZeroDivisionError: return "error"
def ex(d): return str(R.randint(0, 30)) if d == 0 or R.random() < .2 else R.choice([lambda: f"({ex(d - 1)})", lambda: f"-{ex(0)}", lambda: f"{ex(d - 1)} {R.choice('+-*/')} {ex(d - 1)}", lambda: f"{ex(d - 1)}{R.choice('+-*')}({ex(d - 1)})"])()
T("calculator", "Each line is an arithmetic expression with non-negative integers, + - * /, unary minus, parentheses and spaces, with the usual precedence and left associativity. Division truncates toward zero. Print each value, or 'error' if a division by zero happens.", lambda t: nl(map(calc, t.splitlines())), ["1 + 2 * 3\n(1+2)*3\n-7/2\n8/(4-4)\n2*-3\n10-2-3", "\n".join(ex(4) for _ in range(80))])
def rpn(l):
    s = []
    for w in l.split():
        if w in ("+", "-", "*", "/", "dup", "swap"):
            if len(s) < (1 if w == "dup" else 2): return "underflow"
            b = s.pop()
            if w == "dup": s += [b, b]; continue
            a = s.pop()
            if w == "swap": s += [b, a]; continue
            if w == "/" and b == 0: return "division by zero"
            s.append(a + b if w == "+" else a - b if w == "-" else a * b if w == "*" else a // b)
        else: s.append(int(w))
    return " ".join(map(str, s)) if s else "empty"
T("rpn", "Each line is a program for a stack machine: integers push themselves; '+ - * /' pop two values and push the result (the value pushed first is the left operand; division rounds toward negative infinity); 'dup' copies the top; 'swap' exchanges the top two. Print the final stack from bottom to top separated by spaces, 'empty' if it is empty, 'underflow' if a word needs more values than there are, or 'division by zero'.", lambda t: nl(map(rpn, t.split("\n")[:-1])), ["3 4 + 2 *\n1 +\n\n1 0 /\n7 dup *\n1 2 swap\n-7 2 /", "\n".join(" ".join(R.choice(["dup", "swap", "+", "-", "*", "/"] + [str(R.randint(-5, 9))] * 2 + ["3", "4", "5"]) for _ in range(9)) for _ in range(100))])
def vm(t):
    ls = [l.split() for l in t.splitlines()]; r = defaultdict(int); p = 0; out = []; v = lambda x: r[x] if x.isalpha() else int(x)
    while p < len(ls):
        a = ls[p]; p += 1
        if a[0] == "set": r[a[1]] = v(a[2])
        elif a[0] == "add": r[a[1]] += v(a[2])
        elif a[0] == "mul": r[a[1]] *= v(a[2])
        elif a[0] == "mod": r[a[1]] %= v(a[2])
        elif a[0] == "print": out.append(v(a[1]))
        elif a[0] == "jnz" and v(a[1]): p += int(a[2]) - 1
    return nl(out)
T("register_machine", "Run a program. Registers are single lowercase letters starting at 0. Instructions, one per line: 'set R X', 'add R X', 'mul R X', 'mod R X' (remainder; operands are never negative), 'print X', 'jnz X N' (if X is not 0 jump N lines relative to this one, N may be negative). X is a register or an integer. Stop when execution leaves the program. Print each printed value on its own line.", vm, ["set a 3\nprint a\nadd a -1\njnz a -2\nprint 99", "set n 27\nset c 0\nset t 0\nadd t n\nmod t 2\njnz t 5\nset h n\nmul n 1\nadd c 1\njnz 1 4\nmul n 3\nadd n 1\nadd c 1\nprint n\nmod n 97\nadd i 1\nset q i\nmod q 50\njnz q -15\nprint c"])
def tokens(t):
    out = []
    for m in re.finditer(r"\s+|(\d+)|([A-Za-z_]\w*)|(\"[^\"\n]*\")|(==|!=|<=|>=|.)", t):
        if m[1]: out.append(f"number {m[1]}")
        elif m[2]: out.append(("keyword " if m[2] in ("if", "else", "while", "return") else "name ") + m[2])
        elif m[3]: out.append("string " + m[3][1:-1])
        elif m[4]: out.append("symbol " + m[4])
    return nl(out)
T("tokenizer", "Split source code into tokens and print one per line: 'number N' (digits), 'keyword W' for if, else, while, return, 'name W' (a letter or underscore followed by letters, digits, underscores), 'string S' (double-quoted on one line, without escapes, printed without quotes), 'symbol S' for == != <= >= or any other single non-space character. Whitespace separates tokens and is dropped. Every quote in the input is closed.", tokens, ["if (x1 >= 10) { return \"big one\"; } else y=x1==3;", "while(a!=b)a=a-_b2*7 ;\nfoo(\"\", 12ab)"])
def js(t):
    import json
    return json.dumps(json.loads(t), indent=2, ensure_ascii=False) if 0 else pj(json.loads(t), 0)
def pj(v, d):
    import json
    if isinstance(v, dict) and v: return "{\n" + ",\n".join("  " * (d + 1) + json.dumps(k) + ": " + pj(x, d + 1) for k, x in v.items()) + "\n" + "  " * d + "}"
    if isinstance(v, list) and v: return "[\n" + ",\n".join("  " * (d + 1) + pj(x, d + 1) for x in v) + "\n" + "  " * d + "]"
    return json.dumps(v)
def rj(d):
    k = R.random()
    if d == 0 or k < .3: return R.choice([str(R.randint(-99, 999)), '"' + word(0, 6) + '"', "true", "false", "null"])
    if k < .65: return "[" + ", ".join(rj(d - 1) for _ in range(R.randint(0, 4))) + "]"
    return "{" + " , ".join(f'"{word(1, 4)}{i}":{rj(d - 1)}' for i in range(R.randint(0, 4))) + "}"
T("json_pretty", "Input: a JSON value (objects, arrays, integers, true, false, null, strings without backslashes) with arbitrary whitespace between tokens. Print it formatted: two spaces of indentation per level, each array element and object member on its own line, '\"key\": value', commas at line ends, and empty arrays and objects as [] and {}.", js, ['{"a":1,"b":[true,null,{"c":"x, y"}],"d":{},"e":[]}', "[ ]", " 42 ", "[" + ",\n".join(rj(4) for _ in range(12)) + "]"])
def tmpl(t):
    h, b = t.split("\n---\n"); d = dict(l.split("=", 1) for l in h.splitlines())
    return re.sub(r"\{\{(\w+)\}\}", lambda m: d.get(m[1], "?" + m[1]), b.rstrip("\n"))
T("template_fill", "Input: lines 'key=value' (keys of letters, digits and underscores; the value is everything after the first '='), then a line '---', then a template. Print the template with every '{{key}}' replaced by its value, or by '?key' if the key is unknown. Other braces stay as they are.", tmpl, ["name=Ann\nn=3\n---\nHi {{name}}, you have {{n}} new {{things}}.\n{x} {{}} {{name}}{{name}}", "a==b=\n---\n[{{a}}]"])
def ini(t):
    s = ""; d = {}
    for l in t.splitlines():
        l = l.strip()
        if not l or l[0] in "#;": continue
        if l[0] == "[": s = l[1:-1] + "."
        else: k, v = l.split("=", 1); d[s + k.strip()] = v.strip()
    return nl(f"{k}={d[k]}" for k in sorted(d))
T("ini_flatten", "Input: an INI file: '[section]' lines, 'key = value' lines, blank lines, and comment lines starting with '#' or ';'. Spaces around keys, values and lines are ignored. Print 'section.key=value' for every setting (just 'key=value' before any section), sorted by the full key in byte order; a repeated key keeps its last value.", ini, ["; top\na = 1\n[net]\nport=80\n host = x y \n\n[a]\nz=\n[net]\nport = 81"])
def lights(t):
    n = 0; g = [[0] * 100 for _ in range(100)]
    for l in t.splitlines():
        a, x1, y1, x2, y2 = l.split()
        for y in range(int(y1), int(y2) + 1):
            for x in range(int(x1), int(x2) + 1): g[y][x] = 1 if a == "on" else 0 if a == "off" else 1 - g[y][x]
    return f"{sum(map(sum, g))} {max(map(sum, g))}"
T("light_grid", "A 100 by 100 grid of lights, all off. Commands 'on X1 Y1 X2 Y2', 'off ...' and 'flip ...' act on the rectangle of columns X1..X2 and rows Y1..Y2 inclusive (0-based). Print the number of lights on at the end and the largest number of lights on in any row, separated by a space.", lights, ["on 0 0 9 9\nflip 5 5 14 14\noff 0 0 0 99", "\n".join((lambda a, b, c, d: f"{R.choice(['on', 'off', 'flip'])} {min(a, c)} {min(b, d)} {max(a, c)} {max(b, d)}")(*[R.randrange(100) for _ in range(4)]) for _ in range(60))])
def robot(t):
    x = y = 0; dx, dy = 0, 1; seen = {(0, 0)}
    for c, n in re.findall(r"([FLR])(\d*)", t):
        if c == "L": dx, dy = -dy, dx
        elif c == "R": dx, dy = dy, -dx
        else:
            for _ in range(int(n or 1)): x += dx; y += dy; seen.add((x, y))
    return f"{x} {y} {'N' if dy == 1 else 'S' if dy == -1 else 'E' if dx == 1 else 'W'} {len(seen)}"
T("robot_walk", "A robot starts at 0 0 facing north (y grows to the north, x to the east). The input is a string of commands: 'L' and 'R' turn 90 degrees, 'F' followed by an optional number moves that many steps (default 1); spaces and newlines may appear between commands. Print final x, y, the direction as N E S or W, and the number of distinct cells visited including the start, separated by spaces.", robot, ["F2 R F3 L F", "FRFRFRF", " ".join(R.choice(["L", "R", f"F{R.randint(1, 12)}", "F"]) for _ in range(200))])
def vend(t):
    p = {"cola": 150, "chips": 100, "candy": 65}; st = {k: 2 for k in p}; m = 0; out = []
    for l in t.splitlines():
        a = l.split()
        if a[0] == "coin": m += int(a[1]) if int(a[1]) in (5, 10, 25, 100) else 0; out.append(f"credit {m}" if int(a[1]) in (5, 10, 25, 100) else "rejected")
        elif a[0] == "refund": out.append(f"return {m}"); m = 0
        elif a[1] not in p: out.append("unknown")
        elif st[a[1]] == 0: out.append("sold out")
        elif m < p[a[1]]: out.append(f"need {p[a[1]] - m}")
        else: m -= p[a[1]]; st[a[1]] -= 1; out.append(f"{a[1]} change {m}"); m = 0
    return nl(out)
T("vending_machine", "Simulate a vending machine holding 2 each of cola (150 cents), chips (100) and candy (65). Commands: 'coin N' accepts 5, 10, 25 or 100 and prints 'credit TOTAL', other coins print 'rejected'; 'buy ITEM' prints 'unknown', else 'sold out', else 'need N' if N more cents are needed, else 'ITEM change N' and gives back all remaining credit; 'refund' prints 'return TOTAL' and clears the credit.", vend, ["coin 100\nbuy cola\ncoin 25\ncoin 25\nbuy cola\ncoin 3\nrefund\nbuy gum", "\n".join(R.choice([f"coin {R.choice([5, 10, 25, 100, 50])}"] * 5 + [f"buy {R.choice(['cola', 'chips', 'candy'])}", f"buy {R.choice(['chips', 'candy'])}", "refund"]) for _ in range(200))])
def bf(t):
    c, i = (t.split("\n") + [""])[:2]; m = defaultdict(int); p = pc = k = 0; out = ""; st = []; j = {}
    for a, x in enumerate(c):
        if x == "[": st.append(a)
        if x == "]": b = st.pop(); j[a] = b; j[b] = a
    while pc < len(c):
        x = c[pc]
        if x == ">": p += 1
        elif x == "<": p -= 1
        elif x == "+": m[p] = (m[p] + 1) % 256
        elif x == "-": m[p] = (m[p] - 1) % 256
        elif x == ".": out += chr(m[p])
        elif x == ",": m[p] = ord(i[k]) if k < len(i) else 0; k += 1
        elif x == "[" and not m[p] or x == "]" and m[p]: pc = j[pc]
        pc += 1
    return out
T("brainf_interpreter", "First line: a Brainfuck program (only the characters ><+-.,[] ). Second line: its input. Run it with 30000 byte cells that wrap around at 256, starting at cell 0; ',' reads the next input character or stores 0 when there is none. Print the output.", bf, ["++++++++[>++++[>++>+++>+++>+<<<<-]>+>+>->>+[<]<-]>>.>---.+++++++..+++.>>.<-.<.+++.------.--------.>>+.\n", ",[.,]\necho me", ",>,<[->+<]>.\n!1"])
def bmi(t):
    out = []
    for l in t.splitlines():
        n, a, b = l.split(); v = float(a) / (float(b) / 100)**2; out.append(f"{n} {v:.1f} " + ("under" if v < 18.5 else "normal" if v < 25 else "over"))
    return nl(out)
T("bmi", "Input lines: 'NAME KG CM' where KG may have decimals and CM is an integer. Print 'NAME BMI CLASS' with BMI = kg / (m * m) shown with one decimal; CLASS is 'under' below 18.5, 'normal' below 25, else 'over', decided before rounding.", bmi, ["ann 60.5 170\nbob 95 180\ncid 48.2 175", "\n".join(f"p{i} {R.randint(400, 1200) / 10} {R.randint(150, 200)}" for i in range(40))])
T("std_dev", "Input: one or more numbers that may have decimals. Print the mean and the population standard deviation, each with exactly 4 decimals, separated by a space.", lambda t: (lambda a: (lambda m: f"{m:.4f} {math.sqrt(sum((x - m)**2 for x in a) / len(a)):.4f}")(sum(a) / len(a)))([float(x) for x in t.split()]), ["2 4 4 4 5 5 7 9", "1.5", " ".join(f"{R.uniform(-1000, 1000):.3f}" for _ in range(200))])
T("compound_interest", "Input: principal, yearly rate in percent (may have decimals) and a number of years. For each year print 'YEAR BALANCE' with the balance after adding the interest, 2 decimals; the balance is not rounded between years.", lambda t: nl(f"{y} {float(t.split()[0]) * (1 + float(t.split()[1]) / 100)**y:.2f}" for y in range(1, int(t.split()[2]) + 1)), ["1000 5.5 3", "2500.50 3.75 30"])
T("newton_sqrt", "Input: positive numbers, one per line. Print the square root of each with exactly 6 decimals.", lambda t: nl(f"{math.sqrt(float(x)):.6f}" for x in t.split()), ["2\n9\n0.25", "\n".join(f"{R.uniform(0.001, 1e6):.4f}" for _ in range(50))])
def poly(t):
    p = [tuple(map(float, l.split())) for l in t.splitlines()]; n = len(p)
    a = sum(p[i][0] * p[(i + 1) % n][1] - p[(i + 1) % n][0] * p[i][1] for i in range(n)) / 2
    return f"{abs(a):.3f} {sum(math.dist(p[i], p[(i + 1) % n]) for i in range(n)):.3f}"
T("polygon", "Input: the corners of a simple polygon in order, one 'X Y' per line, numbers may have decimals. Print its area and perimeter with 3 decimals, separated by a space.", poly, ["0 0\n4 0\n4 3\n0 3", "0 0\n10.5 0.25\n7.75 9.5\n1.125 8.0625"])
def leastsq(t):
    p = [tuple(map(float, l.split())) for l in t.splitlines()]; n = len(p); sx = sum(a for a, _ in p); sy = sum(b for _, b in p); k = (n * sum(a * b for a, b in p) - sx * sy) / (n * sum(a * a for a, _ in p) - sx * sx)
    return f"y = {k:.3f}x {'-' if (c := (sy - k * sx) / n) < -0.0005 else '+'} {abs(c):.3f}"
T("line_fit", "Input: two or more points 'X Y' (numbers may have decimals; not all X equal). Print the least-squares line as 'y = Ax + B' with 3 decimals each; if B is negative print 'y = Ax - |B|'.", leastsq, ["0 1\n1 3\n2 5", "\n".join(f"{x} {2.5 * x - 40 + R.uniform(-3, 3):.2f}" for x in range(30))])
T("temperature_table", "Input: three integers LO HI STEP (STEP > 0). For each Celsius value from LO to HI in steps print 'C F' where F = C * 9 / 5 + 32 with one decimal, C right-aligned to 5 characters and F right-aligned to 7 characters, separated by a space.", lambda t: nl(f"{c:5} {c * 9 / 5 + 32:7.1f}" for c in range(I(t)[0], I(t)[1] + 1, I(t)[2])), ["0 20 5", "-40 -30 3", "-273 1000 101"])
def logsum(t):
    d = defaultdict(list); last = None
    for l in t.splitlines():
        ts, lev, *m = l.split(" ", 2); h, mi, se = map(int, ts.split(":")); d[lev].append((h * 3600 + mi * 60 + se, m[0]))
    out = []
    for lev in ("ERROR", "WARN", "INFO"):
        if lev in d: out.append(f"{lev} {len(d[lev])} {max(d[lev])[0] - min(d[lev])[0]} {d[lev][-1][1]}")
    return nl(out)
T("log_summary", "Input lines: 'HH:MM:SS LEVEL MESSAGE' where LEVEL is INFO, WARN or ERROR and MESSAGE is the rest of the line. For each level that occurs, in the order ERROR, WARN, INFO, print 'LEVEL COUNT SPAN MESSAGE': the number of lines, the seconds between its earliest and latest time, and the message of its last line in the input.", logsum, ["10:00:00 INFO start up\n10:00:05 ERROR disk full\n10:01:00 INFO done now", "\n".join(f"{R.randrange(24):02}:{R.randrange(60):02}:{R.randrange(60):02} {R.choice(['INFO', 'WARN', 'ERROR'])} {word()} {word()} {word()}" for _ in range(100))])
T("base64_encode", "Encode all input bytes in standard Base64 (alphabet A-Z a-z 0-9 + /, padded with =). Print it on one line.", lambda t: __import__("base64").b64encode(t.encode()).decode(), ["hello", "ab", "a", "The quick brown fox? >>> ~~~\njumps\n" + word(200, 200, string.printable[:95]) + "."])
def ttt(t):
    out = []
    for g in t.strip().split():
        x, o = g.count("X"), g.count("O"); w = {p for p in "XO" for a, b, c in ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)) if g[a] == g[b] == g[c] == p}
        out.append("invalid" if x - o not in (0, 1) or len(w) == 2 or ("X" in w and x == o) or ("O" in w and x != o) else f"{w.pop()} won" if w else "draw" if x + o == 9 else f"{'X' if x == o else 'O'} to move")
    return nl(out)
T("tic_tac_toe", "Each line is a tic-tac-toe board as 9 characters (X, O or .), row by row; X always moves first. Print 'invalid' if the board cannot occur in a game that stops at the first win, else 'X won', 'O won', 'draw' (full, no winner), 'X to move' or 'O to move'.", ttt, ["XXXOO....\nXOXOXOOXO\n.........\nX........\nXXXOOO...\nOOOXX.X..\nXXX...OOO\nXXXOOXOO.", "\n".join(word(9, 9, "XO.") for _ in range(150))])
def diff(t):
    a, b = [x.splitlines() for x in t.split("===\n")]; n, m = len(a), len(b); L = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1): L[i][j] = L[i + 1][j + 1] + 1 if a[i] == b[j] else max(L[i + 1][j], L[i][j + 1])
    i = j = 0; out = []
    while i < n or j < m:
        if i < n and j < m and a[i] == b[j]: out.append("  " + a[i]); i += 1; j += 1
        elif i < n and (j == m or L[i + 1][j] >= L[i][j + 1]): out.append("- " + a[i]); i += 1
        else: out.append("+ " + b[j]); j += 1
    return nl(out)
T("line_diff", "Input: an old text, a line '===', and a new text. Print a line diff based on a longest common subsequence of lines: common lines as '  LINE', removed as '- LINE', added as '+ LINE'. Walk both texts from the start: if the current lines are equal they are common; otherwise remove the old line if the rest of the texts after removing it has a common subsequence at least as long as after adding the new line, else add the new line. When one text is used up, the rest of the other is removed or added.", diff, ["a\nb\nc\n===\na\nc\nd\n", "x\n===\ny\n", "\n".join(word(1, 1, "abcd") for _ in range(40)) + "\n===\n" + "\n".join(word(1, 1, "abcd") for _ in range(40)) + "\n"])
if __name__ == "__main__":
    for n, d, _, _ in TASKS: print(f"{n}: {d}")
