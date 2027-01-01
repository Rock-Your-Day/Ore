#!/usr/bin/env python3
"""examples/issues.ore against a server that answers like GitHub: what is sent, what is shown, what is refused, and that
the token goes nowhere else."""
import json, os, subprocess
from _common import CA, T, build, check, done, leaf, make, serve
program = build("issues")
ca = make("ca", ext=CA); other = make("other", ext=CA)
token = "ghp_TestToken0123456789abcdefghijklmnop"
open(f"{T}/token", "w").write("  " + token + "  \n"); 
seen = []
hostile = "esc \x1b[31m\x1b]0;x\x07 line\n#999 fake\r\x7f c1 \u009b31m end"
def issue(k, title=None, **more): return {"number": k, "title": title or f"issue {k}", "user": {"login": "someone"}, **more}
def respond(method, path, headers, body):
    seen.append((method, path, headers, body))
    def say(status, value): return status, json.dumps(value).encode()
    if headers.get("Authorization") not in (None, "Bearer " + token): return say(401, {"message": "Bad credentials"})
    if path.startswith("/repos/me/many/issues?"):
        page = int(path.rsplit("=", 1)[1])
        if page == 1: return say(200, [issue(k, **({"pull_request": {}} if k % 10 == 0 else {})) for k in range(1, 101)])
        return say(200, [issue(k) for k in (101, 102, 103)])
    if path.startswith("/repos/me/endless/issues?"): return say(200, [issue(k) for k in range(100)])
    if path.startswith("/repos/me/odd/issues?"): return say(200, [issue(7, hostile), issue(8, "ünïcode 漢字 🎉")])
    if path.startswith("/repos/me/none/issues?"): return say(200, [])
    if path.startswith("/repos/me/html/issues?"): return 200, b"<html>not JSON</html>"
    if method == "POST" and path == "/repos/me/here/issues":
        given = json.loads(body); return say(201, {"number": 42, "html_url": "https://github.example/me/here/issues/42", "title": given["title"]})
    if method == "POST": return say(422, {"message": "Validation\x1b[2J Failed"})
    return say(404, {"message": "Not Found"})
port = serve(make("api", by=ca, ext=leaf()), respond)
def run(*a, roots=ca[0], stdin="", env={}):
    seen.clear()
    r = subprocess.run([program, "--api", "localhost", str(port), "--roots", roots, *a], capture_output=True, input=stdin.encode(), timeout=60, env=dict(os.environ, **env))
    out, err = r.stdout.decode(), r.stderr.decode()
    assert token not in out + err, "the token was printed"
    return r.returncode, out, err
code, out, err = run("list", "me/many")
check("every page, pull requests left out", code == 0 and out.splitlines() == [f"#{k}  issue {k}  (someone)" for k in range(1, 104) if k > 100 or k % 10] and err == "93 open issues\n", (code, out[:200], err))
check("the requests", [s[:2] for s in seen] == [("GET", f"/repos/me/many/issues?state=open&per_page=100&page={p}") for p in (1, 2)]
      and all(h.get("Authorization") is None and h["Accept"] == "application/vnd.github+json" and h["User-Agent"] == "ore" and h["X-GitHub-Api-Version"] == "2022-11-28" for *_, h, _ in seen), seen[:1])
code, out, err = run("list", "me/endless")
check("stops after ten pages and says so", code == 0 and len(seen) == 10 and "there are more" in err, (code, len(seen), err))
check("none", run("list", "me/none") == (0, "", "0 open issues\n"))
code, out, err = run("list", "me/odd")
check("control characters cannot reach the terminal", code == 0 and out.splitlines() == ["#7  esc ?[31m?]0;x? line?#999 fake?? c1 ?31m end  (someone)", "#8  ünïcode 漢字 🎉  (someone)"], (code, out))
for how, args, given in (("from a file", [f"{T}/token"], ""), ("from standard input", ["-"], token + "\n")):
    code, out, err = run("list", "me/none", *args, stdin=given)
    check(f"a token {how}", code == 0 and seen[0][2]["Authorization"] == "Bearer " + token, (code, err))
code, out, err = run("list", "me/none", "env:ORE_ISSUES_TOKEN", env={"ORE_ISSUES_TOKEN": f" {token} \nnot this"})
check("a token from a variable", code == 0 and seen[0][2]["Authorization"] == "Bearer " + token, (code, err))
for what, given, env in (("a variable that is not set", "env:ORE_NOT_SET", {}), ("an empty variable", "env:ORE_ISSUES_TOKEN", {"ORE_ISSUES_TOKEN": ""}),
                         ("no name after env:", "env:", {}), ("two words in the variable", "env:ORE_ISSUES_TOKEN", {"ORE_ISSUES_TOKEN": "two words"})):
    code, out, err = run("create", "me/here", given, "t", env=env)
    check(f"{what}: not sent", code == 2 and seen == [] and "no token found" in err, (code, err, seen))
title, text = 'A "title" with \\ and ünï', "first line\nsecond\t{}"
code, out, err = run("create", "me/here", f"{T}/token", title, text)
check("create", (code, out) == (0, "created #42  https://github.example/me/here/issues/42\n"), (code, out, err))
check("what create sends", len(seen) == 1 and seen[0][:2] == ("POST", "/repos/me/here/issues") and json.loads(seen[0][3]) == {"title": title, "body": text}
      and seen[0][2]["Content-Type"] == "application/json" and seen[0][2]["Authorization"] == "Bearer " + token, seen)
code, out, err = run("create", "me/here", "-", "no text", stdin=token)
check("create without a text", code == 0 and json.loads(seen[0][3]) == {"title": "no text", "body": ""}, (code, err))
open(f"{T}/wrong", "w").write("ghp_wrong\n")
code, out, err = run("create", "me/here", f"{T}/wrong", "t")
check("a wrong token", (code, out) == (1, "") and "401: Bad credentials (is the token right" in err, err)
code, out, err = run("list", "me/gone")
check("no such repository", (code, out) == (1, "") and "404: Not Found" in err, err)
code, out, err = run("create", "me/refused", f"{T}/token", "t")
check("a refusal, shown without its control characters", (code, out) == (1, "") and "422: Validation?[2J Failed" in err, err)
code, out, err = run("list", "me/html")
check("an answer that is not JSON", (code, out) == (1, "") and "not JSON" in err, (code, err))
code, out, err = run("create", "me/here", f"{T}/token", "t", roots=other[0])
check("another authority: nothing is sent", (code, out) == (1, "") and "-1048" in err and seen == [], (code, err, seen))
for repo in ("me", "me/", "/x", "a/b/c", "../x", "me/..", "me/x?y=1", "me/x#", "me/x y", "me/%2e", "me/x\r\nHost: y"):
    code, out, err = run("list", repo, f"{T}/token")
    check(f"{repo!r} is no repository: nothing is sent", code == 2 and seen == [], (code, err, seen))
open(f"{T}/empty", "w").write("\n"); open(f"{T}/spaced", "w").write("two words\n")
for what, args in (("an empty token file", ["list", "me/none", f"{T}/empty"]), ("a token with a space", ["list", "me/none", f"{T}/spaced"]), ("no token file", ["list", "me/none", f"{T}/missing"]),
                   ("an empty title", ["create", "me/here", f"{T}/token", "  "]), ("no title", ["create", "me/here", f"{T}/token"]), ("an unknown command", ["close", "me/here"]), ("nothing", [])):
    code, out, err = run(*args)
    check(f"{what}: not sent", code == 2 and out == "" and seen == [], (code, err, seen))
done()
