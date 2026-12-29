# Ore

A programming language built from nothing, for AI to write.

There is no C, no LLVM, no assembler and no library underneath. The chain starts with 226 bytes of
machine code, written out by hand in hex with every byte explained, and ends with a compiler
written in Ore that compiles itself. The same source runs on Intel/AMD and ARM processors, on Linux
or as a bootable image with no operating system, and its kernels run on GPUs.

As proof that it does real work, this repository contains a small language model whose training and
inference are both written in Ore.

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
tools/ore build -o http lib/io.ore lib/net.ore examples/http.ore && ./http 8080 DIRECTORY
```

The language is described in [docs/SPEC.md](docs/SPEC.md), short enough to give to an AI as context.

## What makes it different

**Written by AI, so strict.** One way to write each thing, no operator precedence, every type and
every permission spelled out. Mistakes become compile errors with a number and a line instead of
surprises later.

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
so in its first line, and so does everything that calls it.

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
| **Ore** | **64** | **55** | **148** | **140** | **135** | **96** |
| OpenBLAS | 123 | 145 | 131 | 125 | 151 | 160 |
| expert C, gcc | 68 | 62 | 119 | 118 | 118 | 110 |
| expert C, clang | 103 | 105 | 164 | 142 | 135 | 111 |
| plain C, gcc | 38 | 34 | 36 | 33 | 14 | 14 |
| plain C, clang | 36 | 31 | 42 | 33 | 15 | 14 |

| 32-bit float, four cores | 64 | 100 | 256 | 512 | 1000 | 2000 |
|---|---:|---:|---:|---:|---:|---:|
| **Ore** | **52** | **53** | **183** | **283** | **324** | **383** |
| OpenBLAS | 109 | 126 | 341 | 430 | 471 | 523 |
| expert C, gcc, OpenMP | 70 | 67 | 255 | 348 | 400 | 391 |

| 8-bit integer (AMX) | 64 | 100 | 256 | 512 | 1000 | 2000 |
|---|---:|---:|---:|---:|---:|---:|
| **Ore, one core** | **56** | **84** | **271** | **490** | **732** | **802** |
| expert C, gcc, one core | 62 | 116 | 280 | 448 | 550 | 387 |
| expert C, clang, one core | 78 | 150 | 535 | 888 | 967 | 825 |
| plain C, gcc, one core | 24 | 25 | 25 | 24 | 25 | 20 |
| plain C, clang, one core | 31 | 27 | 27 | 28 | 23 | 21 |
| **Ore, four cores** | **54** | **82** | **387** | **1015** | **1795** | **2470** |

So, with bounds checks on: about level with expert C on large float matrices on one core, 2-28% behind it
on four, and far ahead of plain C from size 256. OpenBLAS is still the one to beat: on one core Ore is slightly
ahead at 256 and 512, but OpenBLAS is up to 2.6 times as fast on small matrices, 1.7 times at 2000, and
1.4 to 2.4 times on four cores. Clang's best 8-bit code is up to twice as fast at medium sizes.

Language model, 1.8 million parameters:

- Training takes 155 to 170 ms per step on four cores and 469 on one: the full 4,000 steps take about 12
  minutes instead of 35. Both gave the same 7.4 MB of weights, bit for bit.
- It started from random numbers and learned from 1 MB of Shakespeare. Loss on text it never saw fell
  from 1.98 at step 500 to 1.50. Its gradients match a separate 64-bit implementation to about 7
  digits, and its output probabilities to 0.000003.
- Writing text, one token at a time on one core, median of three runs: Ore 3,200 tokens per second, C with gcc
  3,500, C with clang 3,100. The runs vary by more than these differences: call it a tie.

The web server in `examples/http.ore` answers about 60,000 small requests per second, a new connection for each,
with the test client running on the same four cores. It was not compared with other servers.

| | |
|---|---|
| Compiler | 5,271 lines of Ore; 192 KB; compiles itself in 8 ms |
| Web server | 125 lines of Ore; 28 KB; needs nothing but the Linux kernel |
| Bootable "hello" image | 16 KB |
| Bootable language model | 7.4 MB, nearly all of it weights; 256 MB virtual machine |

## How it is tested

| Command | What it does |
|---|---|
| `./bootstrap.sh --cross` | builds the compiler from the seed and along the second route; bytes must match |
| `tests/run.py` | every test program on five targets, using QEMU for ARM and for the bootable images |
| `tests/fuzz.py 1000` | random programs, compared with Python's answer; add `spirv` for the GPU backend |
| `tests/fuzz_parallel.py 1000` | random `parallel` blocks on 1, 2 and 4 cores, many of them wrong on purpose, compared with a one-core model in Python |
| `tests/io.py` | files, connections, name lookup and the web server against Python on the other end, including forged and broken replies, slow clients and attempts to leave the directory |
| `tests/tamper.py` | corrupts the toolchain and checks that the build notices |
| `tests/bare/boot64.py` | bootable x86 images through the 64-bit entry that Firecracker uses |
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
- **ARM and bootable images were run in QEMU, not on hardware.** The entry point that Firecracker
  uses was tested in QEMU, in the state Firecracker documents, but not in Firecracker itself.
- **Bootable images are bare.** They have a serial port and memory, and use one core; no network, disk or
  clock. `parallel` blocks still run there, one item after another.
  Memory protection between code and data is only set up on Linux.
- **Safety covers normal code.** Code inside `raw { }` is unchecked. The runtime, the file
  and network libraries and the switch that turns on AMX use it; programs rarely should.
- **The bootstrap proves the compiler matches its source.** It cannot tell whether the source is
  good; that still takes review.
- **Networking is basic.** TCP over IPv4 only, and nothing is encrypted: no HTTPS. A server answers one
  connection per core at a time, so a few slow clients can hold it up until their time limit.
  Keep it behind something hardened if strangers can reach it.
- **Small library:** math, matrix routines, printing, files and TCP. No string handling to speak of.
- **Small jobs stay on one core.** Starting a `parallel` block costs about a microsecond, so matrix
  products up to 100 x 100 do not use one.
- **The model is tiny** (1.8 million parameters). It shows that the language works, not that the
  model is useful.

## Layout

`boot/` seed, assembler and small compiler · `compiler/` the compiler, in Ore · `lib/` runtime and
libraries, in Ore · `lm/` the language model · `bench/` benchmarks and C baselines · `tests/` ·
`tools/ore` build script
