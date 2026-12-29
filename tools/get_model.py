#!/usr/bin/env python3
"""Downloads an open model in GGUF form from Docker Hub and checks its hash.
Usage: tools/get_model.py NAME FILE   for example: tools/get_model.py qwen3:1.7b-q8_0 qwen3.gguf"""
import hashlib, json, sys, urllib.request
if len(sys.argv) != 3: sys.exit(__doc__)
name, tag = sys.argv[1].split(":"); repo = "ai/" + name; base = f"https://registry-1.docker.io/v2/{repo}/"
def get(u, h={}): return urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60)
auth = {"Authorization": "Bearer " + json.load(get(f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull"))["token"]}
layers = json.load(get(base + "manifests/" + tag, {**auth, "Accept": "application/vnd.oci.image.manifest.v1+json"}))["layers"]
l = max(layers, key=lambda x: x["size"]); h = hashlib.sha256(); n = 0
with get(base + "blobs/" + l["digest"], auth) as r, open(sys.argv[2], "wb") as f:
    while b := r.read(1 << 20): f.write(b); h.update(b); n += len(b)
if "sha256:" + h.hexdigest() != l["digest"] or n != l["size"]: sys.exit("the file does not match its hash")
print(f"{sys.argv[2]}: {n} bytes, {l['digest']}")
