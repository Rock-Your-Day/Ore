# Ore

A programming language built from nothing, for AI to write.

There is no C, no LLVM, no assembler and no library underneath. The chain starts with 226 bytes of
machine code, written out by hand in hex with every byte explained, and ends with a compiler
written in Ore that compiles itself. The same source runs on Intel/AMD and ARM processors, on Linux
or as a bootable image with no operating system, and its kernels run on GPUs.

As proof that it does real work, this repository contains a small language model that was trained and runs in Ore, and
a [server for open models](llm/README.md) such as Qwen3 1.7B: a web API and a chat page over HTTPS in one file of 340 KB,
which also starts as a virtual machine of its own, with no operating system in it.

```
./bootstrap.sh                                    # build the compiler from the hex seed (under a second)
tools/ore run examples/hello.ore                  # compile and run
tools/ore build -t "arm64 linux" -o out FILE...   # or "x86_avx512 linux", "x86_avx2 bare", "arm64 bare", "spirv"
```

Talk to the language model (it writes in the style of Shakespeare):

```
LM="lib/math.ore lib/linalg.ore lm/model.ore lm/infer.ore lm/chat.ore"
tools/ore build -D TOKENS=600 -p lm/model.bin -o chat $LM && ./chat
```

Serve a directory of files as a web site on http://127.0.0.1:8080/, using every core:

```
tools/ore build -o http examples/http.ore && ./http 8080 DIRECTORY        # add a PEM file for HTTPS
```

Talk to a real model, in the browser or through the API that most AI programs can use:

```
tools/ore build -H 8000000000 -o serve llm/gguf.ore llm/token.ore llm/model.ore llm/chat.ore llm/page.ore llm/serve_main.ore
./serve MODEL.gguf 8080
```

The language is described in [docs/SPEC.md](docs/SPEC.md), short enough to give to an AI as context.

## What makes it different

**Written by AI, so strict.** One way to write each thing, no operator precedence, every type and
every permission spelled out. Mistakes become compile errors with a line and the way to write it instead.
An AI that had never seen Ore and got only the specification wrote 100 small programs; all 100 worked the first
time (Python 99, Rust 99), and 96 from a small, cheap model (98, 98). That was the second round; the first gave 97 and
92 and showed what to improve. [Details and caveats](tests/ai/RESULTS.md).

**A toolchain you can check.** Each stage is built only by the one before it. `./bootstrap.sh --cross`
also builds the compiler along an unrelated route, through Python and a C compiler, and requires
identical bytes. `tests/tamper.py` plants corruptions in the chain and checks none gets through.

**Safe memory without a garbage collector.** Memory belongs to regions, single owners or counted
owners. The compiler rejects use after free, double free, leaks and dangling references. Indexes
are checked, and the check disappears where the compiler can prove it unnecessary.

**Every core, without data races.** `parallel` blocks spread work over all cores. The compiler rejects
a block that writes to memory another item could touch; what depends on run-time positions is
checked once when the block starts. Results, and even which error is reported, do not depend on
the number of cores; only the order of what the items read or print does.

**Files and connections that cannot leak.** An open file or connection has one owner and must be closed
exactly once; anything else is a compile error. A failed open is a value to look at, not a crash.

**No hidden abilities.** A function that can read input, print, open files or connect to the network says
so in its first line, and so does everything that calls it. Before a program starts, it gives up every system
call that its first line does not need; the Linux kernel enforces that. Packages are pinned by a hash of their
content and get only the permissions you approved.

**Encryption from the ground up.** TLS 1.3 in 1,450 lines of Ore, down to the arithmetic. Browsers, curl, Go and Node
can use it. **It has not been reviewed by outside experts**; see [Encryption](docs/SPEC.md#encryption) before you rely on it.

**No operating system needed.** The same program, built for a `bare` target, is an image that a virtual machine starts
directly, with its own memory protection, all cores, disks and TCP/IP.

**Same answer everywhere.** The model produces the same bits on AVX-512, AVX2 and ARM64, and writes the
same text with no operating system.

## Results

Measured on a shared 4-core Intel Xeon (2.1 GHz, AVX-512 and AMX); best of three runs for every entry.
"Expert C" is the same algorithm hand-written with vector extensions or AMX intrinsics; "plain C" is
the usual three loops. All C is built with `-O3 -march=native`. OpenBLAS is the hand-tuned library
that NumPy uses. `bench/run.sh` repeats this. Other tenants of the machine move single entries by 10-20%.

Matrix multiply, billion operations per second, by matrix size:

| 32-bit float, one core | 64 | 100 | 256 | 512 | 1000 | 2000 |
|---|---:|---:|---:|---:|---:|---:|
| **Ore** | **45** | **63** | **141** | **158** | **137** | **119** |
| OpenBLAS | 133 | 151 | 156 | 156 | 162 | 162 |
| expert C, gcc | 83 | 73 | 148 | 148 | 138 | 109 |
| expert C, clang | 97 | 93 | 167 | 147 | 139 | 108 |
| plain C, gcc | 40 | 38 | 38 | 38 | 15 | 15 |
| plain C, clang | 34 | 30 | 42 | 39 | 16 | 16 |

| 32-bit float, four cores | 64 | 100 | 256 | 512 | 1000 | 2000 |
|---|---:|---:|---:|---:|---:|---:|
| **Ore** | **57** | **63** | **238** | **344** | **345** | **427** |
| OpenBLAS | 131 | 167 | 452 | 527 | 579 | 617 |
| expert C, gcc, OpenMP | 73 | 77 | 310 | 447 | 439 | 456 |

| 8-bit integer (AMX) | 64 | 100 | 256 | 512 | 1000 | 2000 |
|---|---:|---:|---:|---:|---:|---:|
| **Ore, one core** | **59** | **86** | **284** | **485** | **724** | **835** |
| expert C, gcc, one core | 57 | 101 | 333 | 555 | 660 | 464 |
| expert C, clang, one core | 73 | 141 | 574 | 924 | 1099 | 869 |
| plain C, gcc, one core | 22 | 21 | 21 | 22 | 21 | 21 |
| plain C, clang, one core | 26 | 25 | 26 | 25 | 22 | 21 |
| **Ore, four cores** | **52** | **80** | **402** | **1058** | **2073** | **3094** |

So, with bounds checks on: about level with expert C on large float matrices on one core, 6-23% behind it
on four, and far ahead of plain C from size 256. OpenBLAS is still the one to beat: up to 3 times as fast on small
matrices, 1.4 times at 2000, and 1.4 to 2.7 times on four cores. Clang's best 8-bit code is up to twice as
fast at medium sizes.

Real models, 8-bit weights, four cores, tokens per second, next to llama.cpp of the same day, measured in turn:

| | reading the prompt: Ore | llama.cpp | writing: Ore | llama.cpp |
|---|---:|---:|---:|---:|
| Qwen3 1.7B | **321-330** | 178-231 | 19 | **21-23** |
| SmolLM2 135M | 1,830-1,950 | **1,960-2,360** | 143 | **346-366** |

Ore reads long prompts of the larger model faster and writes a little slower. On the very small model llama.cpp writes
2.5 times as fast: there the work per token is so short that handing it to the cores costs Ore too much.

Web server, small requests per second, client on the same four cores, `bench/http.c`:

| | new connection each, 8 clients | 64 clients | open connections, 8 clients | 64 clients |
|---|---:|---:|---:|---:|
| Ore, `examples/http.ore` | 47-50,000 | 45-51,000 | 153-166,000 | 156-170,000 |
| nginx | 54-63,000 | 76-86,000 | 93-363,000 | 280-364,000 |

Encryption, one core. OpenSSL is hand-written assembly with the SHA instructions of the processor; Ore's is ordinary
Ore code without large tables:

| | Ore | OpenSSL |
|---|---:|---:|
| ChaCha20-Poly1305 | 693 MB/s | 2,474 MB/s |
| SHA-256 | 99 MB/s | 1,394 MB/s |
| X25519 | 7,400/s | 23,000/s |
| P-256 signatures | 2,100/s | 41,300/s |
| download over HTTPS, one connection | 430 MB/s | 980 MB/s |

Language model, 1.8 million parameters:

- Training takes 155 to 170 ms per step on four cores and 469 on one: the full 4,000 steps take about 12
  minutes instead of 35. Both gave the same 7.4 MB of weights, bit for bit.
- It started from random numbers and learned from 1 MB of Shakespeare. Loss on text it never saw fell
  from 1.98 at step 500 to 1.50. Its gradients match a separate 64-bit implementation to about 7
  digits, and its output probabilities to 0.000003.
- Writing text, one token at a time on one core, median of three runs: Ore 3,200 tokens per second, C with gcc
  3,500, C with clang 3,100. The runs vary by more than these differences: call it a tie. A later run gave 3,720, 3,820 and 3,440.

| | |
|---|---|
| Compiler | 8,300 lines of Ore; 872 KB; compiles itself in 39 ms |
| Web server with HTTPS | 105 lines of Ore on top of the library; 160 KB; needs nothing but the Linux kernel |
| Model server with HTTPS, API and chat page | 340 KB; as a bootable x86 image 385 KB |
| Bootable "hello" image | 28 KB |
| Bootable language model | 7.4 MB, nearly all of it weights; 256 MB virtual machine |

## How it is tested

| Command | What it does |
|---|---|
| `./bootstrap.sh --cross` | builds the compiler from the seed and along the second route; bytes must match |
| `tests/run.py` | every test program on five targets, using QEMU for ARM and for the bootable images |
| `tests/ai/run.py` | scores programs written by an AI for 100 tasks |
| `tests/errors.py` | thousands of damaged programs: the compiler must answer with an error, not fail itself |
| `tests/fuzz.py 1000`, `tests/fuzz_types.py` | random programs, compared with Python's answer; add `spirv` for the GPU backend |
| `tests/floats.py`, `literals.py`, `math64.py`, `json_text.py` | numbers and texts against Python |
| `tests/lock.py`, `tests/packages.py` | what a program gave up stays closed, checked call by call; changed or greedy packages are refused |
| `tests/fuzz_parallel.py 1000` | random `parallel` blocks on 1, 2 and 4 cores, many of them wrong on purpose, compared with a one-core model in Python |
| `tests/io.py` | files, connections, name lookup and the web server against Python on the other end, including forged and broken replies, slow clients and attempts to leave the directory |
| `tests/tamper.py` | corrupts the toolchain and checks that the build notices |
| `tests/bare/boot64.py`, `machine.py` | bootable images: the 64-bit entry that Firecracker uses, faults, 1 to 32 cores, disks, calls, idle time, encryption |
| `tests/net/lossy.py` | the TCP of bootable images over a cable that loses, repeats, delays and damages packets, and against forged ones |
| `tests/tls/vectors.py` | the cryptography against OpenSSL and, given a copy, the attack collection of Project Wycheproof |
| `tests/tls/interop.py` | HTTPS with OpenSSL, curl, Python, Go, Node and Chromium, in both directions |
| `tests/tls/hostile.py`, `tlsfuzzer.py` | broken, forged and rude handshakes and records, also from the tlsfuzzer project |
| `tests/tls/constant.py` | the steps and addresses of secret operations do not depend on the secrets (Valgrind) |
| `llm/check_*.py` | tokenizer, numbers and web API of the model server, see [llm/README.md](llm/README.md) |
| `tests/gpu/run.py` | kernels on the CPU and through Vulkan, compared bit for bit |
| `tests/docs.py` | compiles every example in the specification |
| `lm/check_grad.py`, `lm/check_infer.py` | the model's loss, gradients and output against a separate implementation |

Plain `./bootstrap.sh` needs only a shell and basic file tools. The checks above use Python, QEMU,
Vulkan or a C compiler as measuring instruments; none of them is part of Ore.

To train the model again (about 12 minutes on four cores). The full run gave the same file, bit for bit,
on one core and on four; a 40-step run did so on AVX-512 and AVX2 as well:

```
curl -o text.txt https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt
tools/ore build -p text.txt -o train lib/math.ore lib/linalg.ore lm/model.ore lm/train.ore lm/train_main.ore
./train > model.bin
```

## What it does not do yet

- **No real GPU has run it.** Kernels were checked with the Khronos validator, a strict interpreter
  and a software Vulkan device. GPUs may round division and `fma` differently. Starting a kernel
  needs a host program; the one here is a C test tool.
- **The encryption has had no outside review.** The tests above are ours. Keep a proven server in front of
  anything that matters until specialists have looked at it. It has no certificate authorities: a program that calls a
  server has to know its key, so it cannot talk to arbitrary web sites.
- **ARM and bootable images were run in QEMU, not on hardware.** The entry point and devices that Firecracker
  uses were tested in QEMU, as Firecracker documents them, but not in Firecracker itself; the machine this was
  written on cannot start one. On ARM, Firecracker wants another image format. AVX-512 and AMX images could not be tried either.
- **Bootable images are simple.** One fixed IPv4 address, TCP only, 64 connections, disks read only, no name lookup.
  An idle one uses 5 to 8% of a core, because it looks at its network card up to 1,000 times a second.
- **Safety covers normal code.** Code inside `raw { }` is unchecked. The runtime, the layer under bootable images, the file,
  network and encryption libraries and the AMX code use it; programs rarely should.
- **The bootstrap proves the compiler matches its source.** It cannot tell whether the source is
  good; that still takes review.
- **Networking is basic.** TCP over IPv4 only. A server answers one connection per core at a time. Idle ones give way
  when others wait, but a few slow clients can hold it up until their time limit. Keep it behind something hardened if strangers can reach it.
- **The library is small on purpose:** text, sorting, maps, JSON, math, matrices, files, TCP, HTTP, TLS. No regular expressions, dates,
  databases or graphics.
- **Large programs are untested ground.** The biggest one is the compiler. The AI writing test used programs of up to 100 lines.
- **Small jobs stay on one core.** Starting a `parallel` block costs about a microsecond, so matrix
  products up to 100 x 100 do not use one.
- **The model trained here is tiny** (1.8 million parameters). It shows that training works, not that the model is useful.

## Layout

`boot/` seed, assembler and small compiler · `compiler/` the compiler, in Ore · `lib/` runtime and
libraries, in Ore · `lm/` the small language model and its training · `llm/` server for open models · `bench/` benchmarks and C baselines · `tests/` ·
`tools/ore` build script
