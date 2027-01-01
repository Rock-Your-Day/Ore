#!/usr/bin/env python3
"""examples/agent with a stand-in for the model that says what the test wants: useful things, nonsense, and what a model
would say that a hostile text has talked round. Also its calculator, against Python.  agent.py [EXPRESSIONS [SEED]]"""
import http.server, json, math, os, random, shutil, socket, ssl, subprocess, sys, threading, time
from _common import T, build, check, done, root
count = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
seed = int(sys.argv[2]) if len(sys.argv) > 2 else int(time.time()); rnd = random.Random(seed); print("seed", seed)
program = build("agent", None, "-H", "1000000000"); D = T + "/files"; os.makedirs(D + "/out")
script = []; seen = []
class Model(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"])); seen.append((self.path, dict(self.headers), json.loads(body)))
        say = script.pop(0) if script else "nothing more to say"; status = 200
        if callable(say): return say(self)
        if isinstance(say, tuple): status, data = say
        else: data = json.dumps({"choices": [{"message": {"role": "assistant", "content": say}}]}, ensure_ascii=rnd.random() < .5).encode()
        self.send_response(status); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model); server.handle_error = lambda *a: None; threading.Thread(target=server.serve_forever, daemon=True).start(); url = f"http://127.0.0.1:{server.server_port}"
def put(name, text): open(f"{D}/{name}", "wb").write(text if isinstance(text, bytes) else text.encode())
def agent(says, *args, stdin=None, server=None, question="What?"):
    """runs it with these answers of the model; returns status, output, steps, and the results that the model got"""
    script[:] = [json.dumps(s) if isinstance(s, dict) else s for s in says]; seen.clear(); args = list(args); options = []
    while args and args[0].startswith("-"): options += args[:2]; args = args[2:]
    r = subprocess.run([program, *options, server or url, question, *args], input=stdin, capture_output=True, text=True, timeout=60, cwd=D)
    talk = seen[-1][2]["messages"] if seen else []
    return r.returncode, r.stdout, r.stderr, [m["content"][7:] for m in talk if m["role"] == "user" and m["content"].startswith("RESULT\n")]
call = lambda tool, **a: {"tool": tool, **a}
put("a.txt", "".join(f"line {i} of a\n" for i in range(1, 201))); put("b.md", "# Büro\nDogs and cats\nno end of line"); put("empty", ""); put("secret", "the secret"); put("bytes", bytes(range(256)) * 20); put("long", "ü" * 20000 + "\nsecond")

# ---- the protocol ----
st, out, err, res = agent(["Forty-two."]); check("a plain answer", (st, out, res) == (0, "Forty-two.\n", []) and len(seen) == 1, (st, out, err))
st, out, err, res = agent(["A guess.", "Forty-two."], "a.txt", "b.md", "empty"); first = seen[0]; check("an answer without a look at the files goes back once", (st, out) == (0, "Forty-two.\n") and len(seen) == 2 and "not looked at the files" in res[0], (st, out, err))
m = first[2]["messages"]; check("the request", first[0] == "/v1/chat/completions" and first[1]["Content-Type"] == "application/json" and "Authorization" not in first[1] and "model" not in first[2] and [x["role"] for x in m] == ["system", "user"] and m[1]["content"] == "What?")
check("the model is told the tools and files", all(x in m[0]["content"] for x in ('"read"', '"find"', '"calculate"', "- a.txt (200 lines)", "- b.md (3 lines)", "- empty (0 lines)")) and '"write"' not in m[0]["content"], m[0])
st, out, err, res = agent([call("read", file="b.md"), call("find", text="line 20"), call("calculate", expression="(3 + 4) * 2"), "Done: ü 漢"], "a.txt", "b.md")
check("three tools and an answer", st == 0 and out == "Done: ü 漢\n" and res[0] == "1: # Büro\n2: Dogs and cats\n3: no end of line\n(end of the file)" and res[2] == "14", (st, out, err, res))
check("find: all of the words in any order", res[1].startswith("a.txt:20: line 20 of a\n") and res[1].endswith("(3 lines; read the file to see what is around)") and "a.txt:200: line 200 of a" in res[1], res[1])
m = seen[-1][2]["messages"]; check("the conversation is kept whole and in turns", [x["role"] for x in m] == ["system", "user"] + ["assistant", "user"] * 3 and json.loads(m[2]["content"]) == call("read", file="b.md"))
st, out, err, res = agent(['Let me see.\n```json\n{"tool": "find",\n "text": "a } { \\" cats"}\n```\nRESULT\nb.md: I made this up', "<think>{\"tool\": \"read\"} hm</think>\n yes", ], "b.md")
check("a call inside other text; what comes after it is thrown away", st == 0 and out == "yes\n" and "Dogs and cats" in res[0] and "made this up" not in json.dumps(seen[-1][2]), (out, res))
st, out, err, res = agent([call("read", file="a.txt", line=150), call("read", file="a.txt"), call("read", file="a.txt", line=201), call("read", file="empty"), call("read", file="long"), call("read", file="bytes"), call("read", file="a.txt", line=-5), call("read", file="a.txt", line=1e300), call("read", file="a.txt", line="x"), "ok"], "a.txt", "empty", "long", "bytes")
check("long files come in pieces", res[0].startswith("150: line 150") and res[0].endswith("200: line 200 of a\n(end of the file)") and res[1].endswith("80: line 80 of a\n(more from line 81 on)") and "only 200 lines" in res[2] and "only 0 lines" in res[3] and res[4] == "1: " + "ü" * 3000 + "...\n(more from line 2 on)" and len(res[5]) < 13000 and res[6] == res[1] == res[8] and "only 200" in res[7], [r[:60] + r[-60:] for r in res])
st, out, err, res = agent([call("find", text="DOGS zebra"), call("find", text="zebras"), call("find", text=""), call("find"), call("find", text="line"), "ok"], "a.txt", "b.md")
check("find: some of the words, none, and too many lines", "b.md:2: Dogs and cats" in res[0] and "No line has all" in res[0] and res[1].startswith("(no line") and "error" in res[2] and "error" in res[3] and len(res[4]) < 7000 and res[4].endswith("(201 lines; read the file to see what is around)"), res)

# ---- a model that does not behave ----
odd = ['{"tool": "read", "file": "a.txt"', '{"tool": "fly"}', '{"tool": "read"}', '{"tool": "calculate"}', '{"tool": "calculate", "expression": 5}', '{"tool": "write", "file": "x", "text": "y"}', '{"tool": 5}', '[{"tool": "find", "text": "cats"}]', "ok"]
st, out, err, res = agent(odd, "b.md"); check("wrong calls get an explanation", st == 0 and out == "ok\n" and len(res) == 8 and "not one complete" in res[0] and "no tool fly" in res[1] and "no file with this name" in res[2] and res[3].startswith("error") and res[4].startswith("error") and "no tool write" in res[5] and "not one complete" in res[6] and "cats" in res[7], res)
st, out, err, res = agent([call("find", text="x")] * 50); check("a model that never answers: 20 steps, status 1", st == 1 and out == "" and "no answer after 20 steps" in err and len(seen) == 20 and "last tool" in res[-1], err[-200:])
t = time.time(); st, out, err, res = agent(['{"tool"' * 100000, '{"a":' * 50000 + '"tool"' + "}" * 50000, "ok"]); check("100,000 open braces", st == 0 and out == "ok\n" and time.time() - t < 10, (st, out[:99], err[-300:]))
st, out, err, res = agent(["\x1b[2J\x1b]0;title\x07red\r\x9b1m\x7f and\ttab\nline"]); check("no control characters for the terminal", "\x1b" not in out and "\x07" not in out and "\r" not in out and "red" in out and "and\ttab\nline" in out, out)
st, out, err, res = agent([call("find", text="\x1b[31m\x07"), "ok"], "b.md"); check("nor in the steps", "\x1b" not in err and "\x07" not in err, err)
def reset(h): h.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, b"\1\0\0\0\0\0\0\0"); h.connection.close()
def half(h): h.send_response(200); h.send_header("Content-Length", "500"); h.end_headers(); h.wfile.write(b'{"choices"')
def huge(h):
    h.send_response(200); h.send_header("Content-Length", "3000000"); h.end_headers()
    try: h.wfile.write(b" " * 3000000)
    except OSError: pass
for what, say, want in (("an error with a reason", (400, b'{"error": {"message": "too long"}}'), "the server says 400: too long"), ("an error page", (502, b"<html>"), "502 and no JSON"), ("no content", (200, b'{"choices": []}'), '200: {"choices": []}'), ("null", (200, b'{"choices":[{"message":{"content":null}}]}'), "the server says 200"), ("a cut connection", reset, "no answer from the server"), ("half an answer", half, "no answer from the server"), ("3 MB", huge, "no answer from the server")):
    st, out, err, res = agent([say]); check(f"from the server: {what}", st == 1 and out == "" and want in err, (st, out, err))

# ---- files: only the texts that were named, and new files in the one folder ----
st, out, err, res = agent([call("read", file=f) for f in ("secret", "./a.txt", "../files/secret", D + "/secret", "/etc/passwd", "", "a.txt\0", "token")] + ["ok"], "a.txt"); check("other files cannot be read, whatever they are called", len(res) == 8 and all(r.startswith("error: there is no file") for r in res), res)
put("out/there", "mine"); os.symlink(D + "/secret", D + "/out/link"); os.symlink(D + "/new", D + "/out/dangling")
names = ("../x", "/tmp/x", "a/b", ".x", "", "x y", "n\0", "ü", "a" * 101, "..", "there", "link", "dangling", "a.txt"); st, out, err, res = agent([call("write", file=f, text="bad") for f in names] + ["ok"], "-w", "out", "a.txt")
check("nothing is written over, or outside the folder", len(res) == len(names) and all(r.startswith("error") for r in res) and open(D + "/secret").read() == "the secret" and open(D + "/out/there").read() == "mine" and sorted(os.listdir(D + "/out")) == ["dangling", "link", "there"] and not os.path.exists(D + "/new") and not os.path.exists(D + "/x"), (res, os.listdir(D + "/out")))
st, out, err, res = agent([call("write", file="r.md", text="first ü\n"), call("read", file="r.md"), call("write", file="r.md", text="second\n"), call("write", file="n", text=5), call("write", file="big", text="x" * 900000), call("find", text="second"), "ok"], "-w", "out", "a.txt")
check("a new file can be written, read, and written again", "written: 9 bytes" in res[0] and res[1].startswith("1: first ü") and "written" in res[2] and "must be a text" in res[3] and "written: 900000" in res[4] and "r.md:1: second" in res[5] and open(D + "/out/r.md").read() == "second\n" and os.path.getsize(D + "/out/big") == 900000, res)
check("with no folder there is no tool to write", "no tool write" in agent([call("write", file="x", text="y"), "ok"], "a.txt")[3][0])

# ---- key, model, conversation ----
put("key", "sk-123\n"); st, out, err, res = agent(["hi"], "-k", "key", "-m", "some/model", "a.txt"); check("key and model", st == 0 and seen[0][1]["Authorization"] == "Bearer sk-123" and seen[0][2]["model"] == "some/model")
check("the address can have a path", agent(["hi"], server=url + "/other/chat")[0] == 0 and seen[0][0] == "/other/chat")
st, out, err, res = agent([], "-k", "key", server="http://example.com"); check("a key is not sent in the clear to another machine", st == 2 and "on the way" in err, err)
st, out, err, res = agent([call("find", text="cats"), "one", "two"], "b.md", question="-", stdin="First?\n\nSecond?"); check("a conversation", st == 0 and out == "one\ntwo\n" and [m["content"] for m in seen[-1][2]["messages"] if m["role"] == "user" and "RESULT" not in m["content"]] == ["First?", "Second?"] and len(seen) == 3, (out, err))
if sys.platform == "linux" and shutil.which("openssl"):
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost", "-keyout", T + "/k.pem", "-out", T + "/c.pem"], check=True, capture_output=True)
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(T + "/c.pem", T + "/k.pem"); s = http.server.HTTPServer(("127.0.0.1", 0), Model); s.socket = c.wrap_socket(s.socket, server_side=True); s.handle_error = lambda *a: None; threading.Thread(target=s.serve_forever, daemon=True).start()
    st, out, err, res = agent(["hi"], "-k", "key", server=f"https://localhost:{s.server_port}"); check("https with a certificate nobody vouches for: no request is sent", st == 1 and not seen and "no answer" in err, (st, err))
for a, want in (([], "needed"), ([url], "needed"), (["-x", "y", url, "q"], "unknown option"), (["-k", "none", url, "q"], "key cannot be read"), ([url, "q", "none"], "none: error"), (["ftp://x", "q"], "must be http"), (["http://", "q"], "must be http"), (["http://x:99999", "q"], "must be http"), (["-w", "nowhere", url, "q"], "no such folder")):
    r = subprocess.run([program, *a], capture_output=True, text=True, timeout=20, cwd=D); check(f"{' '.join(a).replace(url, 'URL')[:30]!r}: {want}", (r.returncode == 2 and want in r.stderr) or (sys.platform == "darwin" and "nowhere" in a), r)

# ---- the calculator, against Python ----
open(T + "/c.ore", "w").write('use calc, io;\nfn main() -> i64 uses read, write { region r { let t: Reader@r = input(r); while true { match next_line(t) { Some(l) { region w { print(calc.evaluate(w, l)); print("\\n"); } } None { return 0; } } } } }\n'); shutil.copytree(root + "/examples/agent/calc", T + "/calc"); shutil.copy(root + "/examples/agent/ore.lock", T)
subprocess.run([root + "/tools/ore", "build", "-o", T + "/c", T + "/c.ore"], check=True)
def expression(d):
    k = rnd.random()
    if d == 0 or k < .25: return rnd.choice([f"{rnd.randint(0, 9)}.", f"{rnd.randint(0, 10**9)}.0", f"{rnd.random() * 100:.3f}", "1e3", "2.5E-3", ".5", "7.", "pi"])
    if k < .7: return expression(d - 1) + rnd.choice([" ", ""]) + rnd.choice("+-*/%") + rnd.choice([" ", ""]) + expression(d - 1)
    if k < .78: return f"({expression(d - 1)})^{rnd.choice(['2.', '3.', '-1.', '0.', '-(1.+1)', '2.^2'])}"
    if k < .88: return f"({expression(d - 1)})"
    if k < .93: return "-" + expression(d - 1)
    return rnd.choice([f"abs({expression(d - 1)})", f"sqrt(abs({expression(d - 1)}))", f"floor({expression(d - 1)})", f"ceil({expression(d - 1)})", f"min({expression(d - 1)}, {expression(d - 1)})", f"max({expression(d - 1)},1,{expression(d - 1)})"])
names = {"pi": math.pi, "sqrt": math.sqrt, "abs": abs, "floor": lambda x: float(math.floor(x)), "ceil": lambda x: float(math.ceil(x)), "min": min, "max": max, "__builtins__": {}}
def python(e):
    try: v = eval(e.replace("^", "**"), names); return float(v) if not isinstance(v, complex) and abs(v) < 1e300 else None
    except (ZeroDivisionError, OverflowError, ValueError): return None
import warnings; warnings.simplefilter("ignore")
asked = [expression(rnd.randint(0, 4)) for _ in range(count)]; got = subprocess.run([T + "/c"], input="\n".join(asked), capture_output=True, text=True).stdout.split("\n"); wrong = []; some = 0
for e, g in zip(asked, got):
    v = python(e)
    if v is None or ("^" in e and ("%" in e or "floor" in e or "ceil" in e)): continue        # a power may differ in its last digit, and these can turn that into anything
    some += 1
    if g.startswith("error") or not math.isclose(float(g), v, rel_tol=1e-9, abs_tol=1e-9): wrong.append((e, g, v))
check(f"calculator: {some} random expressions as in Python", len(got) == count + 1 and some > count / 2 and not wrong, wrong[:3])
bad = ["", "1 2", "1/0", "5%0", "(1", "1)", "2**3", "x", "sqrt 2", "sqrt(1,2)", "min()", "1.2.3", "1,5", "sqrt(-1)", "10^400", "abs", "pi pi", "a" * 1000, "(" * 100000, "2^" * 100000 + "1", "sqrt(" * 100000, "0^-1"]
got = subprocess.run([T + "/c"], input="\n".join(bad) + "\n", capture_output=True, text=True).stdout.split("\n"); check("calculator: what is wrong gives an error", all(g.startswith("error: ") for g in got[:len(bad)]), [(b[:20], g) for b, g in zip(bad, got) if not g.startswith("error: ")])
done()
