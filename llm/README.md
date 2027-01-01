# A server for open models, in Ore

Reads a model file, answers the web API that OpenAI made common, and has a page to chat. One program, no other
software: the arithmetic, the tokenizer, HTTP, JSON and TLS are all in this repository.

```
B="llm/gguf.ore llm/token.ore llm/model.ore llm/chat.ore llm/page.ore llm/serve_main.ore"
tools/ore build -H 8000000000 -o serve $B            # -H: the most memory it may use, in bytes; on a Mac at most 2000000000
./serve MODEL.gguf 8080                              # then open http://127.0.0.1:8080/
./serve MODEL.gguf 8443 4096 0.0.0.0 server.pem      # 4096 tokens of memory, every network, HTTPS
```

```
curl http://127.0.0.1:8080/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "What is the capital of Italy?"}]}'
```

**Models:** GGUF files with 8-bit weights (`Q8_0`) of the kinds `qwen3` and `llama` that use the ChatML form of conversations.
Tried with Qwen3 1.7B and 0.6B and with SmolLM2 1.7B and 135M.

**API:** `POST /v1/chat/completions` with `messages`, `stream`, `max_tokens`, `temperature`, `top_p`, `top_k`, `seed`, `think`;
`GET /v1/models`, `GET /health`. What it does not support, such as tools or pictures, it refuses with an error instead of ignoring it.
The same request with the same `seed` gives the same answer.

**HTTPS:** a PEM file with a P-256 key and its certificate. To make one for yourself:

```
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -subj /CN=localhost \
  -addext subjectAltName=DNS:localhost -days 365 -keyout key.pem -out cert.pem && cat key.pem cert.pem > server.pem
```

The encryption has had no outside review: see [Encryption](../docs/SPEC.md#encryption).

## With no operating system

```
tools/ore build -t "x86_avx2 bare" -o serve.img $B     # or "arm64 bare"
IMAGE=serve.img MEMORY=4096 python3 tests/bare/serve_vm.py MODEL.gguf 8080     # ARCH=arm for the other
```

`serve_vm.py` starts QEMU with the model as a disk; its text shows the whole command line. The image is 416 KB. QEMU without
hardware support emulates every instruction, so use a small model there.

## Limits

- One answer at a time, made on all cores; other requests wait in line.
- No password or API key. Put a server that checks who is asking in front of it if others can reach it, such as [gateway](../examples/gateway/README.md).
- Only on processors: no GPU.

## Speed

Four cores of a shared Intel Xeon (2.1 GHz, AVX-512 and AMX), 8-bit weights, tokens per second. Ore and llama.cpp
(version 756c589, its own benchmark, default options, four threads) ran in turn, twice, on 2026-12-30; prompts have 512 tokens.

| | reading: Ore | llama.cpp | writing: Ore | llama.cpp |
|---|---:|---:|---:|---:|
| Qwen3 1.7B | **462, 471** | 290, 304 | 24.3, 24.6 | **29.5, 29.9** |
| SmolLM2 135M | 2681, 2650 | **2842, 2767** | 235, 239 | **438, 430** |

Loading Qwen3 1.7B takes 1 second. Runs on the day before gave 321-330 against 178-231 for reading and 19 against
21-23 for writing: other tenants of the machine matter that much, and Ore's compiler has improved since.

## Checks

| | |
|---|---|
| `check_serve.py PROGRAM MODEL [KEY.pem]` | 45 checks of the API from outside: wrong requests, streams, several clients, HTTPS. Also with `tests/bare/serve_vm.py` as PROGRAM, then with a tiny model: QEMU without hardware support is too slow for the time limits with a real one |
| `check_logits.py PROGRAM MODEL` | the numbers for every next word against `reference.py`, a separate slow version in NumPy; PROGRAM is `logits_main.ore` |
| `check_tokens.py PROGRAM OTHER MODEL` | the tokenizer against another one on 40,000 made-up texts; PROGRAM is `tokens_main.ore` |

AVX-512, AVX2, SSE2 and ARM64 give the same bits, and so does any way of cutting a prompt into pieces. Ore rounds
what goes into each layer to 8 bits, as llama.cpp does; in `check_logits.py`, which compares with exact arithmetic, the best next word was the same in 98% of 88 places.
