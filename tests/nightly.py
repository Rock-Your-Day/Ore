#!/usr/bin/env python3
"""The checks that are too long for every pull request, or need things from outside; .github/workflows/nightly.yml runs
the same every night. First ./bootstrap.sh --cross.
Usage: tests/nightly.py [crypto] [tls] [machines] [network] [toolchain] [windows] [gpu] [models] [--seed N]       all without a name
What it needs from outside is downloaded into build/nightly in one fixed version each. 'network' needs root.
Whatever cannot run here counts as failed, so that nobody takes it for tested."""
import hashlib, importlib.util, json, os, shutil, struct, subprocess, sys, time, urllib.request
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here); D = root + "/build/nightly"; args = sys.argv[1:]; seed = int(time.time()) % 1000000
if "--seed" in args: i = args.index("--seed"); seed = int(args[i + 1]); del args[i:i + 2]
GROUPS = ["crypto", "tls", "machines", "network", "toolchain", "windows", "gpu", "models"]
if set(args) - set(GROUPS): sys.exit(__doc__)
bad = []; start = time.time()
def run(*cmd, needs="", **env):
    """one check: its last line if it passes, its last 40 if not"""
    line = " ".join(os.path.relpath(c, root) if c.startswith(root) else c for c in cmd if c != sys.executable)
    lack = [x for x in needs.split() if not (importlib.util.find_spec(x[3:]) if x.startswith("py:") else shutil.which(x) or os.path.exists(x))]
    if lack: print(f"NOT TESTED: {line}, which needs {', '.join(lack)}", flush=True); bad.append(line); return
    at = time.time(); r = subprocess.run(list(cmd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace", cwd=root, env={**os.environ, **env})
    out = r.stdout.rstrip().split("\n")
    if r.returncode: bad.append(line); print(f"FAIL {line}   exit {r.returncode}, {time.time() - at:.0f} s\n    " + "\n    ".join(x[:1500] for x in out[-40:]), flush=True)
    else: print(f"ok   {line}   {time.time() - at:.0f} s: {out[-1][:150]}", flush=True)
    for x in out:
        if x.startswith("skipped"): print(f"NOT TESTED: a part of {line}, {x}", flush=True); bad.append(x)
def test(name, *more, **k): run(sys.executable, f"{here}/{name}.py", *map(str, more), **k)
def sh(*cmd, cwd=root):
    r = subprocess.run(list(cmd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace", cwd=cwd)
    if r.returncode: raise ValueError(f"{' '.join(cmd)} ended with {r.returncode}\n{r.stdout[-3000:]}")
def copy_of(name, url, commit, *folders):
    """a git repository at one commit"""
    d = f"{D}/{name}"
    if not os.path.exists(d + "/.git/complete"):
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d); sh("git", "init", "-q", cwd=d)
        if folders: sh("git", "sparse-checkout", "set", *folders, cwd=d)
        sh("git", "fetch", "-q", "--depth", "1", "--filter=blob:none", url, commit, cwd=d); sh("git", "-c", "advice.detachedHead=false", "-c", f"remote.origin.url={url}", "-c", "remote.origin.promisor=true", "checkout", "-q", commit, cwd=d)
        open(d + "/.git/complete", "w").close()
    return d
def download(name, url, sha256, **head):
    """a file with this checksum"""
    f = f"{D}/{name}"
    if not os.path.exists(f) or hashlib.sha256(open(f, "rb").read()).hexdigest() != sha256:
        ask = urllib.request.Request(url)
        for k, v in head.items(): ask.add_unredirected_header(k, v)          # a token is for this server; the one it sends us to may answer 400
        with urllib.request.urlopen(ask, timeout=120) as r: data = r.read()
        if hashlib.sha256(data).hexdigest() != sha256: raise ValueError(f"{url} does not have the expected checksum")
        open(f, "wb").write(data)
    return f

def crypto():
    """attacks on cryptography that others collected, and numbers and texts"""
    w = copy_of("wycheproof", "https://github.com/C2SP/wycheproof", "cb2308fa39a7451e03405ef4796d62dc9924d82d", "testvectors_v1") + "/testvectors_v1"
    for target in ("", "x86_sse2 linux", "arm64 linux", "riscv64 linux"): test("tls/vectors", w, target, needs="py:cryptography")
    for name in ("tls/rsa", "tls/p384"): test(name, w, needs="openssl")
    test("json_text", seed)
def tls():
    """other implementations of TLS, as callers and as servers"""
    test("tls/interop", needs="openssl curl go node")          # and the npm package playwright with its Chromium
    fuzzer = copy_of("tlsfuzzer", "https://github.com/tlsfuzzer/tlsfuzzer", "51aad6e9ae42f5b045fa9b76129fe0746631784d"); lite = copy_of("tlslite-ng", "https://github.com/tlsfuzzer/tlslite-ng", "7e95ea1a86c0d42d8d931ff14134d31f01ce1d76")
    python = D + "/venv/bin/python"
    if not os.path.exists(D + "/venv/complete"):
        shutil.rmtree(D + "/venv", ignore_errors=True); sh(sys.executable, "-m", "venv", D + "/venv"); sh(python, "-m", "pip", "install", "-q", "ecdsa==0.19.2", "six==1.17.0", lite); open(D + "/venv/complete", "w").close()
    test("tls/tlsfuzzer", python, fuzzer)
def machines():
    """bootable images"""
    test("bare/machine", needs="qemu-system-x86_64 qemu-system-aarch64"); test("bare/boot64", needs="qemu-system-x86_64")
def network():
    """their TCP over a bad cable and against attacks"""
    for arch, qemu in (("x86", "x86_64"), ("arm", "aarch64")): test("net/lossy", arch, "all", seed, needs=f"qemu-system-{qemu} /dev/net/tun")
def toolchain():
    """changes planted in the seed, the tools and the sources"""
    test("tamper", needs="cc")
def windows():
    """what only Windows programs have; tests/elsewhere.py runs others on the real system"""
    test("windows", needs="wine")
def gpu():
    """kernels on a Vulkan device in software"""
    test("gpu/run", needs="cc spirv-val py:numpy"); test("fuzz", 200, seed, "spirv")
def models():
    """the model trained here, and the server for open models with a small one"""
    text = download("text.txt", "https://raw.githubusercontent.com/karpathy/char-rnn/6f9487a6fe5b420b7ca9afb0d7c078e37c1d1b4e/data/tinyshakespeare/input.txt", "86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed")
    ore = root + "/tools/ore"; lm = [f"lib/{x}.ore" for x in ("math", "linalg")] + ["lm/model.ore"]
    sh(ore, "build", "-p", text, "-o", D + "/dump", *lm, "lm/train.ore", "lm/dump_grad.ore")
    with open(D + "/dump.bin", "wb") as f: subprocess.run([D + "/dump"], stdout=f, check=True)
    run(sys.executable, "lm/check_grad.py", text, D + "/dump.bin", needs="py:numpy"); run(sys.executable, "lm/check_infer.py", "lm/model.bin", text, needs="py:numpy")
    # SmolLM2 135M, as its makers publish it on Docker Hub
    sha = "c4a3dd037301b6ecea31d6da37f5cd793ead920dd5ddfe6d589294628d6ce66a"; token = json.load(urllib.request.urlopen("https://auth.docker.io/token?service=registry.docker.io&scope=repository:ai/smollm2:pull", timeout=60))["token"]
    model = download("model.gguf", f"https://registry-1.docker.io/v2/ai/smollm2/blobs/sha256:{sha}", sha, Authorization="Bearer " + token)
    parts = [f"llm/{x}.ore" for x in ("gguf", "token", "model")]; serve = parts + [f"llm/{x}.ore" for x in ("chat", "page", "serve_main")]
    sh(ore, "build", "-H", "3000000000", "-o", D + "/logits", *parts, "llm/logits_main.ore"); sh(ore, "build", "-H", "3000000000", "-o", D + "/serve", *serve)
    run(sys.executable, "llm/check_logits.py", D + "/logits", model, needs="py:numpy")
    # two of its layers are enough for the web API
    data = bytearray(open(model, "rb").read()); key = b"llama.block_count"; at = data.index(struct.pack("<Q", len(key)) + key) + 8 + len(key); struct.pack_into("<I", data, at + 4, 2); tiny = D + "/tiny.gguf"; open(tiny, "wb").write(data)
    sh("openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-subj", "/CN=localhost", "-days", "30", "-keyout", D + "/key.pem", "-out", D + "/cert.pem")
    open(D + "/both.pem", "w").write(open(D + "/key.pem").read() + open(D + "/cert.pem").read())
    for key in ([], [D + "/both.pem"]): run(sys.executable, "llm/check_serve.py", D + "/serve", tiny, *key)
    for arch, target, qemu in (("x86", "x86_avx2 bare", "x86_64"), ("arm", "arm64 bare", "aarch64")):
        sh(ore, "build", "-t", target, "-o", f"{D}/serve.{arch}", *serve)
        run(sys.executable, "llm/check_serve.py", "tests/bare/serve_vm.py", tiny, needs="qemu-system-" + qemu, ARCH=arch, IMAGE=f"{D}/serve.{arch}")

os.makedirs(D, exist_ok=True)
for g in args or GROUPS:
    try: globals()[g]()
    except (OSError, ValueError, subprocess.CalledProcessError) as e: bad.append(g); print(f"FAIL {g}: {e}", flush=True)       # a download or a build
print(f"{'FAILED: ' + ', '.join(bad) if bad else 'all checks passed'}   ({time.time() - start:.0f} s)"); sys.exit(bool(bad))
