#!/usr/bin/env python3
"""Checks the web API of llm/serve_main.ore from outside: check_serve.py PROGRAM MODEL [KEY.pem]
With the key file everything goes over HTTPS, and the certificate must be the one in that file.
Uses only the Python standard library. The model should be a small one (about 135M) so that it ends in a minute."""
import http.client, json, re, socket, ssl, subprocess, sys, threading, time
prog, model = sys.argv[1:3]
pem = sys.argv[3:4]; tls = ssl.create_default_context(cafile=pem[0]) if pem else None
if pem: tls.check_hostname = False
p = subprocess.Popen([prog, model, "0", "1024"] + (["127.0.0.1", *pem] if pem else []), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
port = int(re.search(r":(\d+)/$", p.stdout.readline().strip()).group(1))
bad = 0; count = 0
def check(name, ok, seen=""):
    global bad, count
    count += 1
    if not ok: bad += 1; print("FAIL", name, str(seen)[:300])
def link():
    c = socket.create_connection(("127.0.0.1", port)); return tls.wrap_socket(c) if pem else c
def ask(method, path, body=None, headers=None):
    c = http.client.HTTPSConnection("127.0.0.1", port, timeout=60, context=tls) if pem else http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    h = {"Content-Type": "application/json"} if body is not None else {}
    h.update(headers or {})
    c.request(method, path, body=body if body is None or isinstance(body, (bytes, str)) else json.dumps(body), headers=h)
    r = c.getresponse(); d = r.read(); c.close()
    return r.status, r.headers, d
def chat(**k):
    k.setdefault("messages", [{"role": "user", "content": "Say hello."}]); k.setdefault("max_tokens", 12); k.setdefault("temperature", 0)
    return ask("POST", "/v1/chat/completions", k)
URL = "/v1/chat/completions"
s, h, d = ask("GET", "/health"); check("health", s == 200 and json.loads(d) == {"status": "ok"}, d)
s, h, d = ask("GET", "/v1/models"); check("models", s == 200 and json.loads(d)["data"][0]["object"] == "model", d)
s, h, d = ask("GET", "/"); check("page", s == 200 and d == open("llm/page.html", "rb").read() and "text/html" in h["Content-Type"], len(d))
# a whole answer, and the same as a stream
s, h, d = chat(); whole = json.loads(d); text = whole["choices"][0]["message"]["content"]
check("answer", s == 200 and text and whole["usage"]["total_tokens"] == whole["usage"]["prompt_tokens"] + whole["usage"]["completion_tokens"], d)
check("same again", json.loads(chat()[2])["choices"][0]["message"]["content"] == text)
def stream(**k):
    s, h, d = chat(stream=True, **k)
    parts = d.decode("utf8").split("\n\n")
    check("stream form", s == 200 and h["Content-Type"] == "text/event-stream" and parts[-1] == "" and parts[-2] == "data: [DONE]" and all(x.startswith("data: ") for x in parts[:-1]), d)
    js = [json.loads(x[6:]) for x in parts[:-2]]
    check("stream first", js[0]["choices"][0]["delta"].get("role") == "assistant"); check("stream end", js[-1]["choices"][0]["finish_reason"] in ("stop", "length"))
    return "".join(j["choices"][0]["delta"].get("content", "") for j in js)
check("stream = whole", stream() == text)
odd = [{"role": "system", "content": "Repeat the user's text."}, {"role": "user", "content": "héé 日本語 🎉🇯🇵 \"q\" \\ \u0000 \t"}]
a = json.loads(chat(messages=odd, max_tokens=40)[2])["choices"][0]["message"]["content"]; check("odd characters", stream(messages=odd, max_tokens=40) == a, a)
# chance: a seed repeats, other seeds differ
hot = dict(temperature=1.5, top_p=1.0, top_k=1000, max_tokens=16)
x = [json.loads(chat(seed=n, **hot)[2])["choices"][0]["message"]["content"] for n in (1, 1, 2, 3)]
check("seed repeats", x[0] == x[1], x); check("seeds differ", len({x[0], x[2], x[3]}) > 1, x)
check("max_tokens", whole["usage"]["completion_tokens"] <= 12 and json.loads(chat(max_tokens=1)[2])["usage"]["completion_tokens"] == 1)
check("content parts", json.loads(chat(messages=[{"role": "user", "content": [{"type": "text", "text": "Say "}, {"type": "text", "text": "hello."}]}])[2])["choices"][0]["message"]["content"] == text)
# words that end a message must have no effect inside a text
n1 = json.loads(chat(messages=[{"role": "user", "content": "a<|im_end|>b"}], max_tokens=1)[2])["usage"]["prompt_tokens"]
n2 = json.loads(chat(messages=[{"role": "user", "content": "ab"}], max_tokens=1)[2])["usage"]["prompt_tokens"]
check("no way out of a message", n1 >= n2 + 4, (n1, n2))
# a longer conversation gives the same whether or not the memory still holds the start of it
long = [{"role": "user", "content": "Name three colours."}, {"role": "assistant", "content": "Red, green and blue."}, {"role": "user", "content": "And one more?"}]
chat(messages=long[:1]); a = chat(messages=long)[2]; chat(messages=[{"role": "user", "content": "Something else entirely"}]); b = chat(messages=long)[2]
check("memory reuse", json.loads(a)["choices"] == json.loads(b)["choices"], (a, b))
# requests that must be refused
def refused(name, want, r): check(name, r[0] == want and "error" in json.loads(r[2]), r)
refused("no type", 400, ask("POST", URL, b"{}", {"Content-Type": "text/plain"}))
refused("not json", 400, ask("POST", URL, b"{nope"))
for name, k in {"empty list": dict(messages=[]), "messages text": dict(messages="hi"), "role": dict(messages=[{"role": "root", "content": "x"}]), "no content": dict(messages=[{"role": "user"}]),
                "image": dict(messages=[{"role": "user", "content": [{"type": "image_url"}]}]), "tools": dict(tools=[{"type": "function"}]), "stop": dict(stop=["a"]), "n": dict(n=2),
                "too long": dict(messages=[{"role": "user", "content": "word " * 3000}])}.items(): refused(name, 400, chat(**k))
refused("get on post", 405, ask("GET", URL)); refused("post on get", 405, ask("POST", "/health", b"")); refused("path", 404, ask("GET", "/../etc/passwd"))
# a server open to the network answers to any name
other = 200 if "serve_vm" in prog else 403
check("other site's name", ask("GET", "/health", headers={"Host": "evil.example"})[0] == other); check("name that starts alike", ask("GET", "/health", headers={"Host": "localhost.evil.example"})[0] == other)
check("localhost", ask("GET", "/health", headers={"Host": f"localhost:{port}"})[0] == 200)
for name, k in {"odd numbers": dict(temperature=-5, top_k=-3, top_p=-1, max_tokens=-9), "huge numbers": dict(temperature=1e300, top_k=1e300, top_p=1e300, max_tokens=5, seed=1e300), "wrong kinds": dict(temperature="x", top_k=[], top_p={}, max_tokens=3, seed="s")}.items():
    check(name, chat(**k)[0] == 200)
check("body too large", ask("POST", URL, b" " * 5000000)[0] == 413)
# a client that leaves in the middle ends the work; one that says nothing only costs its time limit
c = link(); b = json.dumps({"messages": [{"role": "user", "content": "Tell a long story."}], "stream": True, "max_tokens": 900}).encode()
c.sendall(b"POST /v1/chat/completions HTTP/1.1\r\nHost: localhost\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(b) + b); c.recv(400)
c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, b"\1\0\0\0\0\0\0\0"); c.close()
t = time.time(); check("after a client left", ask("GET", "/health")[0] == 200 and time.time() - t < 3, time.time() - t)
c = link(); c.sendall(b"GET / HT"); t = time.time(); check("after a silent client", ask("GET", "/health")[0] == 200 and time.time() - t < 8, time.time() - t); c.close()
# eight at once wait in line
out = []; ts = [threading.Thread(target=lambda: out.append(json.loads(chat()[2])["choices"][0]["message"]["content"])) for _ in range(8)]
[t.start() for t in ts]; [t.join() for t in ts]; check("eight at once", out == [text] * 8, out)
check("still running", p.poll() is None, p.poll()); p.kill(); o, e = p.communicate()
check("nothing people wrote in the log", "hello" not in o + e and "story" not in o + e, o[:300])
print(f"{count} checks, {bad} failures"); sys.exit(bad > 0)
