#!/usr/bin/env python3
"""Whether documentation, tests and hooks still match the repository. Needs only Python and git: no compiler, any
system. tests/all.py runs it, and so does the Kiro hook .kiro/hooks/repo-check.json at the end of a turn."""
import glob, json, os, re, subprocess, sys, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = []
def read(path): return open(os.path.join(root, path), encoding="utf-8", errors="replace").read()
def files(pattern): return sorted(os.path.relpath(p, root) for p in glob.glob(os.path.join(root, pattern)))
def name(path): return os.path.splitext(os.path.basename(path))[0]

# every example: says what it does, is listed, and some test builds it
listing = read("examples/README.md")
tests = "".join(read(p) for p in files("tests/*.py") + files("tests/*/*.py") if p != "tests/repo.py") + read("bootstrap.sh")
for p in files("examples/*.ore"):
    n = name(p)
    if f"({n}.ore)" not in listing: bad.append(f"{p} is not listed in examples/README.md")
    if not re.search(r"^// \S", "\n".join(read(p).split("\n")[:4]), re.M): bad.append(f"{p} does not start with a comment that says what it does")
    if not re.search(rf'examples/{n}\.ore|build\(t, "{n}", "examples"\)|build\("{n}"', tests): bad.append(f"no test builds {p}: add tests/apps/{n}.py")
# a bigger one is a folder with numbered files, so that examples/NAME/*.ore gives them in order, and a README.md that explains each
folders = [d for d in files("examples/*/") if files(d + "/*.ore")]
for d in folders:
    n = os.path.basename(d); parts = files(d + "/*.ore"); own = os.path.join(d, "README.md"); about = read(own) if os.path.exists(os.path.join(root, own)) else ""
    if f"({n}/README.md)" not in listing: bad.append(f"{d}/README.md is not listed in examples/README.md")
    if not about: bad.append(f"{d} has no README.md")
    if f"examples/{n}/*.ore" not in about: bad.append(f"{d}/README.md does not say how to build it")
    if [name(p).split("_")[0] for p in parts] != [str(i + 1) for i in range(len(parts))] or len(parts) > 9: bad.append(f"the files of {d} are not numbered 1_NAME.ore, 2_NAME.ore and so on")
    for p in parts + files(d + "/*/*.ore"):
        if f"({os.path.relpath(p, d)})" not in about: bad.append(f"{p} is not explained in {d}/README.md")
        if not read(p).startswith("// "): bad.append(f"{p} does not start with a comment that says what it does")
    if not re.search(rf'build\("{n}"', tests): bad.append(f"no test builds {d}: add tests/apps/{n}.py")

# relative links and named test files exist
for doc in ["README.md", "CLAUDE.md", "docs/SPEC.md", "examples/README.md", "bench/README.md", "llm/README.md"] + files("examples/*/README.md"):
    text = read(doc)
    prose = re.sub(r"```.*?```|`[^`\n]*`", "", text, flags=re.S)          # "new_map[i64, f64](r)" in code is not a link
    for link in re.findall(r"\]\(([^)#:\s]+)(?:#[^)]*)?\)", prose):
        if not os.path.exists(os.path.join(root, os.path.dirname(doc), link)): bad.append(f"{doc}: link to {link}, which does not exist")
    for path in re.findall(r"`((?:tests|tools|examples)/[\w/]+(?:\.(?:py|ore|mjs))?)[`\s]", text):
        if not os.path.exists(os.path.join(root, path)): bad.append(f"{doc}: names {path}, which does not exist")

# every library that programs can use is in the specification, and every call of the HTTP client
spec = read("docs/SPEC.md")
INTERNAL = {"rt", "bare", "wasi", "windows", "darwin", "fmt"}           # parts of the runtime, never named by 'use'
for p in files("lib/*.ore"):
    n = name(p)
    if n not in INTERNAL and not re.search(rf"(`|^)use [\w, ]*\b{n}\b|lib/{n}\.ore", spec, re.M): bad.append(f"{p} is not mentioned in docs/SPEC.md")
for call in re.findall(r"^fn (https?_\w+)", read("lib/http_client.ore"), re.M):
    if not call.startswith(("http_client_", "http_open_")) and not re.search(rf"\b{call}\(", spec): bad.append(f"{call} of lib/http_client.ore is not described in docs/SPEC.md")

# every test is run by tests/all.py, used by one that is, or named where people look
runner = read("tests/all.py"); night = read("tests/nightly.py"); checks = read(".github/workflows/checks.yml")
named = "".join(read(p) for p in ["README.md", "CLAUDE.md", "docs/SPEC.md", "bench/README.md"]) + checks + night
for p in files("tests/*.py") + files("tests/*/*.py"):
    n = name(p)
    if n.startswith("_") or n in ("all", "targets"): continue
    run = p.startswith("tests/apps/") or (p.count("/") == 1 and n.startswith("fuzz")) or f'"{p[6:-3]}"' in runner
    used = re.search(rf"^\s*(from|import) [\w, ]*\b{n}\b", tests, re.M)
    if not run and not used and os.path.basename(p) not in named: bad.append(f"{p} is not run by tests/all.py, used by a test or named in the documentation")

# the README says for each test when it runs, and that is true
def pull(p): return f'"{p[6:-3]}"' in runner or p in checks or re.match(r"tests/(apps/|fuzz)", p)
def nightly(p): return f'test("{p[6:-3]}"' in night or f'"{p}"' in night or (p in ("tests/tls/rsa.py", "tests/tls/p384.py") and f'"{p[6:-3]}"' in night)
lists = re.split(r"\*\*(For every pull request|Every night|By hand)\*\*", read("README.md").split("All the tests, one by one")[1].split("</details>")[0])
lists = {lists[i]: set(re.findall(r"`((?:tests|lm|llm)/[\w/]+\.py)", lists[i + 1])) for i in range(1, len(lists), 2)}
for p in sorted(lists["For every pull request"]):
    if not pull(p): bad.append(f"README.md: says that {p} runs for every pull request, but neither tests/all.py nor checks.yml runs it")
for p in sorted(lists["Every night"]):
    if not nightly(p): bad.append(f"README.md: says that {p} runs every night, but tests/nightly.py does not run it")
for p in sorted(lists["By hand"]):
    if pull(p) or nightly(p): bad.append(f"README.md: says that {p} runs by hand, but it runs by itself")
for p in files("tests/*.py") + files("tests/*/*.py"):
    n = name(p)
    if n.startswith("_") or n in ("all", "targets", "nightly") or p.startswith("tests/apps/"): continue
    if (pull(p) or nightly(p)) and not any(p in l for l in lists.values()): bad.append(f"README.md: {p} runs by itself, but is in none of the lists of tests")
for g in re.findall(r"group: (\w+), name", read(".github/workflows/nightly.yml")) + re.findall(r'"(\w+)"', night.split("GROUPS = [")[1].split("]")[0]):
    if not (f"def {g}()" in night and f"group: {g}," in read(".github/workflows/nightly.yml")): bad.append(f"tests/nightly.py and nightly.yml do not have the same groups: {g}")

# the hooks are well formed and point at files that are there
TRIGGERS = {"PreToolUse", "PermissionRequest", "PostToolUse", "SessionStart", "Stop", "SubagentStop", "UserPromptSubmit", "PreTaskExec", "PostTaskExec", "PreCompact", "PostCompact", "PostFileCreate", "PostFileSave", "PostFileDelete"}
for p in files(".kiro/hooks/*.json"):
    try:
        d = json.loads(read(p)); assert d["version"] == "v1"
        for h in d["hooks"]:
            assert h["name"] and h["trigger"] in TRIGGERS; re.compile(h.get("matcher", "")); a = h["action"]
            assert a["type"] in ("command", "agent") and a["command" if a["type"] == "command" else "prompt"]
            for s in re.findall(r"[\w./]+\.py", a.get("command", "")):
                if not os.path.exists(os.path.join(root, s)): bad.append(f"{p}: runs {s}, which does not exist")
    except (AssertionError, KeyError, ValueError, TypeError, re.error) as e: bad.append(f"{p}: not a well formed hook ({e!r})")

# the guard of main stops what it should and nothing else
with tempfile.TemporaryDirectory() as t:
    def git(*a): subprocess.run(["git", "-C", t, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True)
    git("init", "-q", "-b", "main"); git("commit", "-q", "--allow-empty", "-m", "start")
    def guard(command):
        event = json.dumps({"tool_input": {"command": command, "cwd": t}})
        return subprocess.run([sys.executable, os.path.join(root, ".kiro/scripts/guard_main.py")], input=event, capture_output=True, text=True).returncode
    stopped = ["git commit -m x", "git add -A && git commit -q -F - <<'EOF'\nmessage\nEOF", "git push", "git push origin main", "git push -q -u origin HEAD:main",
               "git push origin +fix/x:refs/heads/main", "git push --all", "git merge feature/x", "cd . && git -C . commit -m x", "git checkout -q main; git commit -m x"]
    passed = ["git status", "git push origin fix/x", "git push -q -u origin feature/hooks 2>&1 | grep -v remote", "git merge -q --ff-only origin/main", "git checkout -b fix/x && git commit -m x",
              "git switch -c fix/y; git commit -m y; git push origin fix/y", "echo 'git push origin main'", "cat > notes.md <<'EOF'\ngit push origin main\nEOF", "git log main..fix/x", "gh pr merge 5 --merge"]
    for c in stopped:
        if guard(c) != 2: bad.append(f"guard_main.py lets through: {c!r}")
    for c in passed:
        if guard(c) != 0: bad.append(f"guard_main.py stops: {c!r}")

for b in bad: print(b, file=sys.stderr)
print(f"documentation, tests and hooks: {len(bad)} problems", file=sys.stderr if bad else sys.stdout)
sys.exit(1 if bad else 0)
