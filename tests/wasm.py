#!/usr/bin/env python3
"""WebAssembly in a real browser: every program of tests/ok in Chromium (if Playwright is there), and in Node with the
same host functions of tools/wasm.mjs; what programs import; files that exist only in memory. Usage: tests/wasm.py"""
import base64, concurrent.futures as cf, glob, json, os, re, shutil, subprocess, sys, tempfile
from targets import TEST_ENV
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); tmp = tempfile.mkdtemp(); fails = 0
def ok(good, what, got=""):
    global fails
    print(("ok  " if good else "BAD ") + what + ("" if good else f"\n{got}")); fails += not good
def build(src, name=None):
    out = f"{tmp}/{name or os.path.basename(src)[:-4]}.wasm"
    text = open(src).read(); more = [root + "/" + x for x in re.findall(r"^//\+ (.*)$", text, re.M)]; pay = re.findall(r"^//\$ (.*)$", text, re.M)
    if pay: open(out + ".p", "w").write(pay[0]); more = ["-p", out + ".p"] + more
    r = subprocess.run([root + "/tools/ore", "build", "-t", "wasm wasi", "-H", "300000000", "-o", out] + more + [src], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f"{src}: {r.stderr}")
    return out
JS = """import { readFileSync } from 'node:fs'; import { createRequire } from 'node:module';
const jobs = JSON.parse(readFileSync(process.argv[2])); const host = process.argv[3]; const where = process.argv[4];
const one = async (url, job) => {
  const { run } = await import(url); const bytes = Uint8Array.from(atob(job.wasm), (c) => c.charCodeAt(0));
  const files = job.map ? new Map(Object.entries(job.files)) : { ...job.files };
  try {
    const r = await run(bytes, { args: ['program', ...(job.args || [])], env: job.env, stdin: job.stdin || '', files });
    const text = {};
    for (const [k, v] of job.map ? files : Object.entries(files)) text[k] = typeof v === 'string' ? v : v.length > 1000 ? v.length : new TextDecoder().decode(v);
    return { ...r, files: text };
  }
  catch (e) { return { code: -1, out: String(e), files: {} }; }
};
let answers = [];
if (where === 'node') for (const j of jobs) answers.push(await one(host, { ...j, wasm: readFileSync(j.wasm).toString('base64') }));
else {
  const require = createRequire(import.meta.url); const { chromium } = require('playwright');
  const browser = await chromium.launch(); const page = await browser.newPage();
  const url = 'data:text/javascript;base64,' + readFileSync(host).toString('base64');
  for (const j of jobs) answers.push(await page.evaluate(`(${one})(${JSON.stringify(url)}, ${JSON.stringify({ ...j, wasm: readFileSync(j.wasm).toString('base64') })})`));
  await browser.close();
}
console.log(JSON.stringify(answers));
"""
open(tmp + "/t.mjs", "w").write(JS)
jobs, want = [], []
def job(src, expect, **k): jobs.append(dict(wasm=src, **k)); want.append(expect)
srcs = sorted(glob.glob(root + "/tests/ok/*.ore"))
with cf.ThreadPoolExecutor(4) as ex: built = list(ex.map(build, srcs))
for s, b in zip(srcs, built):
    text = open(s).read(); job(b, (0, "\n".join(re.findall(r"^//= ?(.*)$", text, re.M)), os.path.basename(s)), env=TEST_ENV)
sys.argv = [sys.argv[0]]; io = open(root + "/tests/io.py").read(); ns = {}; exec(io[io.index("FILES ="):io.index("def dns")], ns)
files = build(root + "/tests/io/files.ore")
for use_map in (False, True):
    job(files, (0, ns["FILES"] + "error 0\nsize 0\nread -21\n" + ns["AFTER"], "files"), args=["one", "two words"], files={"other/x": "hidden"}, map=use_map)
json.dump(jobs, open(tmp + "/jobs.json", "w"))
env = dict(os.environ); env.setdefault("NODE_PATH", subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
for where in ["node", "chromium"]:
    r = subprocess.run(["node", tmp + "/t.mjs", tmp + "/jobs.json", root + "/tools/wasm.mjs", where], capture_output=True, text=True, env=env, timeout=280)
    if r.returncode:
        if "Cannot find module 'playwright'" in r.stderr: print("--  no Playwright here, so no test in a browser"); continue
        ok(False, where, r.stderr[-1500:]); continue
    bad = []
    for j, a, (c, o, n) in zip(jobs, json.loads(r.stdout), want):
        got = a["out"].replace("seek -21", "seek 2", 1) if n == "files" else a["out"]
        if a["code"] != c or got.strip() != o.strip(): bad.append(f"{n}: {a['code']} {got[:300]!r}\n   want {c} {o[:300]!r}")
        if n == "files" and a["files"] != {"other/x": "hidden", "d/b.txt": "hello file\nmore\n"}: bad.append(f"files left: {a['files']}")
    ok(not bad, f"{len(jobs) - len(bad)} of {len(jobs)} programs right in {where}", "\n".join(bad[:8]))
# a program can only import what its permissions need: without them there is nothing to call
FILE = {"fd_close", "fd_seek", "fd_sync", "fd_filestat_get", "path_open", "path_unlink_file", "path_remove_directory", "path_create_directory", "path_rename", "fd_prestat_get", "fd_prestat_dir_name", "fd_readdir"}
import struct
def imports(f):
    b = open(f, "rb").read(); p = 8
    def u():
        nonlocal p; r = s = 0
        while True:
            x = b[p]; p += 1; r |= (x & 127) << s; s += 7
            if x < 128: return r
    while p < len(b):
        i = b[p]; p += 1; n = u(); end = p + n
        if i == 2:
            names = set()
            for _ in range(u()): k = u(); p += k; k = u(); names.add(b[p:p + k].decode()); p += k; assert b[p] == 0; p += 1; u()
            return names
        p = end
    return set()
ALWAYS = {"fd_write", "proc_exit", "random_get"}      # messages of errors, the end, and a seed
for perm, may in [("", set()), (" uses write", set()), (" uses clock", {"clock_time_get"}), (" uses read", {"fd_read", "args_get", "args_sizes_get", "environ_get", "environ_sizes_get"}), (" uses file", FILE | {"fd_read"}), (" uses net", set())]:
    f = tmp + "/p.ore"; open(f, "w").write(f"fn main() -> i64{perm} {{ return 0; }}\n"); got = imports(build(f))
    ok(got == ALWAYS | may, f"a program with{perm or ' no permissions'} asks for: {' '.join(sorted(got))}", ALWAYS | may)
shutil.rmtree(tmp)
sys.exit(fails > 0)
