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
the number of cores.

**Files and connections that cannot leak.** An open file or connection has one owner and must be closed
exactly once; anything else is a compile error. A failed open is a value to look at, not a crash.

**No hidden abilities.** A function that can read input, print, open files or connect to the network says
so in its first line, and so does everything that calls it.

**Same answer everywhere.** The model produces the same bits on AVX-512, AVX2 and ARM64, and writes the
same text with no operating system.

## Results

Measured on one core of a shared Intel Xeon (2.1 GHz, AVX-512 and AMX); best of three runs for every
entry. "Expert C" is the same algorithm hand-written with vector extensions or AMX intrinsics;
"plain C" is the usual three loops. All C is built with `-O3 -march=native`. `bench/run.sh` repeats this.

Matrix multiply, billion operations per second, by matrix size:

| | 64 | 100 | 256 | 512 | 1000 | 2000 |
|---|---:|---:|---:|---:|---:|---:|
| **Ore, 32-bit float** | **53** | **67** | **147** | **134** | **126** | **103** |
| expert C, gcc | 54 | 62 | 116 | 114 | 118 | 97 |
| expert C, clang | 102 | 96 | 150 | 133 | 126 | 102 |
| plain C, gcc | 46 | 37 | 44 | 41 | 15 | 14 |
| plain C, clang | 31 | 28 | 35 | 33 | 15 | 13 |
| **Ore, 8-bit integer (AMX)** | **43** | **56** | **204** | **385** | **503** | **512** |
| expert C, gcc | 57 | 101 | 290 | 428 | 522 | 327 |
| expert C, clang | 72 | 133 | 427 | 630 | 816 | 642 |
| plain C, gcc | 22 | 23 | 24 | 24 | 22 | 20 |
| plain C, clang | 25 | 23 | 25 | 25 | 24 | 21 |

So: level with expert C on large float matrices, with bounds checks on; up to half the speed of
clang's best on small ones; and behind clang on 8-bit integers. Far ahead of plain C on large sizes.

Language model, 1.8 million parameters, one token at a time, median of nine runs: Ore 3,300 tokens per
second, C with gcc 3,200, C with clang 3,000. The runs vary by more than these differences: call it a tie.

The model was trained from random numbers in 4,000 steps (about 35 minutes on one core) on 1 MB of
Shakespeare. Loss on text it never saw fell from 1.98 at step 500 to 1.50. Its gradients match a
separate 64-bit implementation to about 7 digits, and its output probabilities to 0.000003.

| | |
|---|---|
| Compiler | 4,699 lines of Ore; 172 KB; compiles itself in 7 ms |
| Bootable "hello" image | 12 KB |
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

To train the model again (about 35 minutes; a 40-step run gave the same file, bit for bit, each time
and on both AVX-512 and AVX2; the full run was done once):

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
- **Safety covers normal code.** Code inside `raw { }` is unchecked. The runtime and the system-call
  that switches on AMX use it; programs rarely should.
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
