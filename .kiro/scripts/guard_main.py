#!/usr/bin/env python3
"""Hook before a shell command: stops a commit on main, a merge into main and a push to main, which the branch and
pull request workflow of CLAUDE.md forbids. Exit code 2 stops the command and shows the reason.
It is a guard against slips, not a wall: commands hidden in scripts or other shells are not seen, and any trouble of
its own lets the command through."""
import json, os, re, shlex, subprocess, sys

def branch(directory):
    r = subprocess.run(["git", "-C", directory, "symbolic-ref", "--short", "-q", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip()

def segments(line):
    # the text of a here-document is data, not commands
    line = re.sub(r"<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n.*?^[ \t]*\2[ \t]*$", r"\3", line, flags=re.S | re.M)
    words = shlex.shlex(line.replace("\\\n", " "), posix=True, punctuation_chars=";&|()\n")
    words.whitespace = " \t\r"; words.whitespace_split = True
    part = []
    for w in words:
        if set(w) <= set(";&|()\n"):
            if part: yield part
            part = []
        else: part.append(w)
    if part: yield part

def reason(line, directory):
    on = {}                       # branches that earlier commands of the same line switch to
    for words in segments(line):
        while words and re.match(r"^\w+=", words[0]): words = words[1:]
        if len(words) > 1 and words[0] == "cd": directory = os.path.join(directory, os.path.expanduser(words[1])); continue
        if not words or words[0] != "git": continue
        where, args = directory, words[1:]
        while args and args[0].startswith("-"):
            if args[0] == "-C" and len(args) > 1: where = os.path.join(where, os.path.expanduser(args[1]))
            args = args[2:] if args[0] in ("-C", "-c") else args[1:]
        if not args: continue
        what, rest = args[0], args[1:]
        here = on.get(os.path.realpath(where)) or (branch(where) if os.path.isdir(where) else "")
        names = [a for a in rest if not a.startswith("-")]
        if what in ("checkout", "switch") and names:
            made = [rest[i + 1] for i, a in enumerate(rest[:-1]) if a in ("-b", "-B", "-c", "-C")]
            on[os.path.realpath(where)] = made[0] if made else names[0]
        elif what == "commit" and here == "main": return "commit on main"
        elif what == "merge" and here == "main" and "--ff-only" not in rest and not {"--abort", "--continue"} & set(rest): return "merge into main"
        elif what == "push":
            targets = [t.lstrip("+").split(":")[-1] for t in names[1:]]
            targets = [here if t == "HEAD" else t.removeprefix("refs/heads/") for t in targets]
            if "--all" in rest or "--mirror" in rest or "main" in targets or (not targets and here == "main"): return "push to main"
    return ""

def main():
    try:
        event = json.load(sys.stdin)
        given = event.get("tool_input") or {}
        why = reason(given["command"], given.get("cwd") or event.get("cwd") or os.getcwd())
    except Exception: return 0
    if not why: return 0
    print(f"Stopped: {why}. Everything reaches main through a branch and a pull request (CLAUDE.md, Workflow).", file=sys.stderr)
    return 2

if __name__ == "__main__": sys.exit(main())
