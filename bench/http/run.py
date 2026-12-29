#!/usr/bin/env python3
"""Small web servers next to each other: every one answers with the same 15-byte file from a directory, on every core, made with
what its language brings along (C and Rust bring nothing for this; nginx stands for C). Usage: run.py [-r RUNS] [-o RESULTS.json]
The client, load.c, runs on the same cores. Nothing else should run meanwhile."""
import argparse, json, os, shutil, socket, statistics as st, subprocess, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here)); T = tempfile.mkdtemp() + "/"
A = argparse.ArgumentParser(); A.add_argument("-r", type=int, default=3); A.add_argument("-o", default=here + "/results.json"); A = A.parse_args()
env = {k: v for k, v in os.environ.items() if k not in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "GOFLAGS")}; env["GO111MODULE"] = "off"
os.makedirs(T + "www"); open(T + "www/index.html", "w").write("<h1>hello</h1>\n"); os.chmod(T, 0o755)
sh = lambda *c: subprocess.run(c, check=True, env=env)
sh("gcc", "-O2", "-D_GNU_SOURCE", "-pthread", "-o", T + "load", here + "/load.c"); sh(root + "/tools/ore", "build", "-o", T + "ore", root + "/examples/http.ore"); sh("go", "build", "-o", T + "go", here + "/server.go"); sh("javac", "-d", T, here + "/Server.java")
def port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p
def nginx(p):
    open(T + "n.conf", "w").write(f"worker_processes {os.cpu_count()}; pid {T}pid; error_log {T}err; daemon off; events {{ worker_connections 1024; }}\nhttp {{ access_log off; sendfile on; tcp_nopush on; open_file_cache max=100; keepalive_requests 10000000; server {{ listen 127.0.0.1:{p} reuseport; root {T}www; }} }}")
    return ["nginx", "-c", T + "n.conf"]
SERVERS = {"ore": lambda p: [T + "ore", str(p), T + "www"], "nginx": nginx, "go": lambda p: [T + "go", str(p), T + "www"], "java": lambda p: ["java", "-Dsun.net.httpserver.nodelay=true", "-cp", T, "Server", str(p), T + "www"],
           "node": lambda p: ["node", here + "/server.js", str(p), T + "www"], "python": lambda p: ["python3", here + "/server.py", str(p), T + "www"]}
SERVERS = {k: v for k, v in SERVERS.items() if k != "nginx" or shutil.which("nginx")}
def family(pid):
    out = [pid]
    for q in os.listdir("/proc"):
        if q.isdigit():
            try: parent = int(open(f"/proc/{q}/stat").read().rsplit(")", 1)[1].split()[1])
            except OSError: continue
            if parent == pid: out.append(int(q))
    return out
def memory(pid):          # what the processes hold at most, in KB; shared parts count only once
    s = 0
    for q in family(pid): s += int(next(l for l in open(f"/proc/{q}/smaps_rollup") if l.startswith("Pss:")).split()[1])
    return s
res = {n: {"close": [], "keep": [], "failed": 0, "kb": []} for n in SERVERS}
for k in range(A.r):
    for n, cmd in SERVERS.items():
        p = port(); s = subprocess.Popen(cmd(p), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            try: socket.create_connection(("127.0.0.1", p), 1).close(); break
            except OSError: time.sleep(0.05)
        time.sleep(0.5)
        for mode in ("close", "keep"):
            if k == 0 or n in ("java", "node"): subprocess.run([T + "load", str(p), "64", mode, "2"], capture_output=True)       # warm up
            w = subprocess.run([T + "load", str(p), "64", mode, "3"], capture_output=True, text=True).stdout.split()
            res[n][mode].append(int(w[3])); res[n]["failed"] += int(w[7])
        res[n]["kb"].append(memory(s.pid)); s.terminate(); s.wait()
for n, r in res.items(): print(f"{n:7} new connections {st.median(r['close']):8.0f}/s   open connections {st.median(r['keep']):8.0f}/s   failed {r['failed']}   memory {st.median(r['kb']) / 1024:.1f} MB", r["close"], r["keep"], flush=True)
json.dump(res, open(A.o, "w"), indent=1); shutil.rmtree(T)
