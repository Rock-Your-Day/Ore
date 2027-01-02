<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
  <img src="docs/assets/logo-light.svg" alt="Ore" width="340">
</picture>

### A programming language built from nothing, for AI to write.

226 bytes of hand-written machine code grow into a compiler that compiles itself.

[![checks](https://github.com/Rock-Your-Day/Ore/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Rock-Your-Day/Ore/actions/workflows/checks.yml)
[![license: Apache 2.0 with LLVM exception](https://img.shields.io/badge/license-Apache_2.0_with_LLVM_exception-6e7781)](LICENSE)
![seed: 226 bytes](https://img.shields.io/badge/seed-226_bytes-b45309)
![compiler: self-hosting](https://img.shields.io/badge/compiler-self--hosting-d97706)
![C or LLVM: none](https://img.shields.io/badge/C_or_LLVM-none-2ea44f)
![targets: x86-64, ARM64, RISC-V, WebAssembly](https://img.shields.io/badge/targets-x86--64_%7C_ARM64_%7C_RISC--V_%7C_Wasm-0969da)

[![latest release](https://img.shields.io/github/v/release/Rock-Your-Day/Ore?label=latest%20release&color=b45309)](https://github.com/Rock-Your-Day/Ore/releases/latest)
[![release](https://github.com/Rock-Your-Day/Ore/actions/workflows/release.yml/badge.svg)](https://github.com/Rock-Your-Day/Ore/actions/workflows/release.yml)
[![download: Linux x86-64](https://img.shields.io/badge/download-Linux_x86--64-2ea44f)](https://github.com/Rock-Your-Day/Ore/releases/latest/download/ore-linux-x86_64.tar.gz)
[![download: Linux ARM64](https://img.shields.io/badge/download-Linux_ARM64-2ea44f)](https://github.com/Rock-Your-Day/Ore/releases/latest/download/ore-linux-arm64.tar.gz)
[![download: macOS Apple Silicon](https://img.shields.io/badge/download-macOS_Apple_Silicon-2ea44f)](https://github.com/Rock-Your-Day/Ore/releases/latest/download/ore-macos-arm64.tar.gz)

[**Download and install**](#install) · [**Quick start**](#quick-start) · [**The language**](docs/SPEC.md) · [**Examples**](examples/README.md) · [**Benchmarks**](bench/README.md) · [**Limits**](#what-it-does-not-do-yet)

</div>

> [!IMPORTANT]
> Ore is new and unproven, and its encryption has had no outside review. Read [what it does not do yet](#what-it-does-not-do-yet)
> before you rely on it.

## What is Ore

There is no C, no LLVM, no assembler and no library underneath. The chain starts with 226 bytes of
machine code, written out by hand in hex with every byte explained, and ends with a compiler
written in Ore that compiles itself. The same source runs on Intel/AMD, ARM and RISC-V processors, on Linux and Windows, as
WebAssembly, or as a bootable image with no operating system, and on Apple Silicon Macs, there on one core. Its kernels
also compile for GPUs, though no real GPU has run one yet.

As proof that it does real work, this repository contains a small language model that was trained and runs in Ore, and
a [server for open models](llm/README.md) such as Qwen3 1.7B: a web API and a chat page over HTTPS in one file of 360 KB,
which also starts as a virtual machine of its own, with no operating system in it.

## Mistakes become compile errors

An AI writes the code; you have to be able to trust it. Ore refuses what other languages let through, and says what to
write instead.

| Written | The compiler answers |
|---|---|
| `let x: i64 = 2 + 3 * 4;` | `E21 mixed operators need parentheses near '*'; write (a op b) op c` |
| opening a file in `score`, which does not say `uses file` | `E12 permission missing from 'uses' list near ')'; add file to 'uses' of score` |
| `count[0] = count[0] + 1;` inside a `parallel` block | `E34 shared with other cores: not allowed in a parallel block` |

## From 226 bytes to a compiler

```mermaid
flowchart LR
    seed["<b>hex0.seed</b><br/>226 bytes of<br/>machine code"] --> s1["<b>stage1</b><br/>an assembler,<br/>written in hex"]
    s1 --> s2["<b>stage2</b><br/>a small compiler,<br/>in assembly"]
    s2 --> orec["<b>orec</b><br/>the compiler,<br/>written in Ore"]
    orec -- "compiles itself:<br/>the same bytes" --> orec
    check["Python and a C compiler,<br/>only to check"] -. "the same bytes" .-> orec
```

The [seed](boot/hex0.hex) is small enough to check by hand against the processor's manual, and the whole chain takes about
a second.

## Install

You can run Ore without building it from source. The [latest release](https://github.com/Rock-Your-Day/Ore/releases/latest)
includes the compiler, the `ore` command, standard libraries, examples and the language specification.
For changes since the last release, [try a development build](#try-a-development-build).

### Install or update

On Linux (x86-64 or ARM64) or an Apple Silicon Mac, run these commands in a terminal.

```sh
curl -fsSL https://raw.githubusercontent.com/Rock-Your-Day/Ore/main/install.sh | sh
export PATH="$HOME/.ore/tools:$PATH"
ore version
ore run "$HOME/.ore/examples/hello.ore"
```

The last command prints `hello from ore`. Add the `export` line to your shell profile to use `ore` in new terminals.
The installer selects the package for your machine, checks its SHA-256 and runs the hello example before
installing into `~/.ore`.
To update, run `ore update`. It says whether there is a newer release and asks before it installs it, with the same checks.
`ore update v2027.01.31` installs the release you name, newer or older, and `-y` answers the question for scripts. A copy
built from source has no updates. Releases up to `v2027.01.01` do not have this command: run the first line again instead.

[Releases](https://github.com/Rock-Your-Day/Ore/releases) use date tags. To install a specific version, replace
`| sh` with `| ORE_VERSION=v2027.01.01 sh`, using the tag you want.

### Download and unpack manually

Under **Assets** on a release, choose the `ore-*.tar.gz` file for the machine **where you run the compiler**.
Each package can build for [all targets](docs/SPEC.md#targets-vectors-and-program-data).
For example, the Mac package can produce a Windows executable or an ARM64 Linux program.

| Your machine | Latest release download |
|---|---|
| Linux on Intel or AMD (x86-64) | [ore-linux-x86_64.tar.gz](https://github.com/Rock-Your-Day/Ore/releases/latest/download/ore-linux-x86_64.tar.gz) |
| Linux on ARM64 (aarch64) | [ore-linux-arm64.tar.gz](https://github.com/Rock-Your-Day/Ore/releases/latest/download/ore-linux-arm64.tar.gz) |
| macOS on Apple Silicon | [ore-macos-arm64.tar.gz](https://github.com/Rock-Your-Day/Ore/releases/latest/download/ore-macos-arm64.tar.gz) |

<details>
<summary>Verify the download before unpacking</summary>

Compare the archive's SHA-256 with its entry in [SHA256SUMS](https://github.com/Rock-Your-Day/Ore/releases/latest/download/SHA256SUMS)
from the same release. Use `sha256sum` on Linux or `shasum -a 256` on macOS. To verify which workflow built the
archive, run this GitHub CLI command with your filename.

```sh
gh attestation verify ore-linux-x86_64.tar.gz --repo Rock-Your-Day/Ore
```

The [release workflow](https://github.com/Rock-Your-Day/Ore/actions/workflows/release.yml) downloads the packages from the draft release,
compares them with a fresh build of the tagged source and tests installation on all three systems before publishing.
The release also includes `compilers.sha256` for comparing the compiler binaries with a local `./bootstrap.sh --hosts` build.

</details>

From the directory containing the download, unpack it into a new folder. Replace the filename below with yours.

```sh
mkdir ore
tar -xzf ore-linux-x86_64.tar.gz -C ore
./ore/tools/ore version
./ore/tools/ore run ore/examples/hello.ore
```

Check the bundled `docs/SPEC.md` for the features in your version. For example, macOS file and network support
landed after `v2027.01.01`. On `main`, Mac programs run on one core with at most 2 GB of memory (`-H 2000000000`)
and have no kernel permission sandbox.
For HTTPS requests to arbitrary web servers, build for Linux with `ore build -t "arm64 linux" ...`.

### Try a development build

GitHub Actions builds packages for each push to `main` and each pull request. These downloads expire after
**one day**. The installer uses the latest release by default.

1. Sign in to GitHub and open a successful [checks run on main](https://github.com/Rock-Your-Day/Ore/actions/workflows/checks.yml?query=branch%3Amain).
2. Under **Artifacts**, download the [workflow artifact](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts) named **packages** and unzip it.
3. Unpack the archive for your machine in a separate directory using the commands above. `ore version` prints `dev`.

## Quick start

The commands below use a source checkout. Building the compiler from its 226-byte seed requires **x86-64 Linux**
and a shell with basic file tools. If you [installed a package](#install), you can skip this build.

```
git clone https://github.com/Rock-Your-Day/Ore.git && cd Ore
./bootstrap.sh                                    # build the compiler from the hex seed (about a second)
tools/ore run examples/hello.ore                  # compile and run
tools/ore build -t "arm64 linux" -o out FILE...   # or "riscv64 linux", "x86_sse2 windows", "wasm wasi", "arm64 bare", ...
```

Every machine can build for every other one, with nothing to install; [all targets](docs/SPEC.md#targets-vectors-and-program-data).
`./bootstrap.sh --hosts` also builds the compiler itself for ARM, RISC-V, Windows, Apple Silicon Macs and as WebAssembly, which runs wherever Node does.
Only `tools/ore`, the script that puts the files together, needs a Unix shell.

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

## Programs you can run

Whole programs in [examples/](examples/README.md). The bigger ones are folders of a few files, each with a README:

| Program | What it does |
|---|---|
| [board](examples/board/README.md) | a kanban board in the browser: a web page and the JSON API behind it, from one program |
| [query](examples/query/README.md) | SQL on CSV files, on every core: joins, groups and sorting over 5 million rows (213 MB) in 0.9 seconds |
| [store](examples/store/README.md) | a database for keys and values with a web API. What it confirmed is there after a crash |
| [search](examples/search/README.md) | full-text search over text and Markdown, as a command, a web page and JSON |
| [agent](examples/agent/README.md) | an AI assistant that reads, searches, calculates and writes, within limits that do not depend on the model |
| [gateway](examples/gateway/README.md) | one HTTPS address in front of several servers, with tokens, and without those that are down |

They fit together: the gateway makes the others reachable over HTTPS, and the agent talks to the [server for open models](llm/README.md).
The smaller ones are one file each:

| Program | What it does |
|---|---|
| [counter.ore](examples/counter.ore) | [counts bottles](examples/README.md#bottle-counter) from sensor events as a native program, in WebAssembly or in a bootable ARM64 VM |
| [http.ore](examples/http.ore) | a web server for a directory, on every core, with or without HTTPS: 105 lines |
| [sites.ore](examples/sites.ore) | checks a list of web sites and says why any of them fail |
| [notes.ore](examples/notes.ore) | a small web API that keeps notes in a file, behind a token |
| [get.ore](examples/get.ore) | fetches a page from any web server over HTTPS: 17 lines |
| [fetch.ore](examples/fetch.ore) | fetches a page, over HTTPS from a server whose key you know |

On a Mac all work but `get.ore` and `sites.ore`, which call any web server over HTTPS; so does the agent if its model is not on
the same machine. That needs Linux so far.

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

**Encryption from the ground up.** TLS 1.3 in Ore, down to the arithmetic: 1,500 lines to serve it, 2,600 with the certificate
checks that call any web server. Browsers, curl, Go and Node
can use it. **It has not been reviewed by outside experts**; see [Encryption](docs/SPEC.md#encryption) before you rely on it.

**Fast plain loops.** The compiler turns loops into vector instructions, keeps matrix products in registers and removes checks that
it can prove unnecessary. In [ten programs next to seven compilers and languages](bench/README.md#running-time) Ore is the fastest or level with the fastest in every one;
in [eight that it was not tuned for](bench/README.md#programs-that-ore-was-not-tuned-for) it is level with C.

**No operating system needed.** The same program, built for a `bare` target, is an image that a virtual machine starts
directly, with its own memory protection, all cores, disks and TCP/IP.

**Same answer everywhere.** A program prints the same on every target, to the last bit of every float; C and Go do not promise
that. The language model gives identical bits on nine targets, among them RISC-V, WebAssembly and Windows, and writes the same text
with no operating system.

## How Ore differs from other languages

Most languages are made for people: short to type, open to many styles, forgiving. Ore is made for programs that an AI
writes and a person has to trust. Typing costs an AI nothing, so Ore asks for everything to be said, and checks it.

```ore
use io;
fn squares(r: region, n: i64) -> [i64]@r {          // the result lives in memory region r, and the type says so
  let a: [i64]@r = new(r, [i64], n);
  parallel i in 0..n split out: [i64]@p = a step 1 {     // on every core; item i can write only its own piece
    out[0] = i * i;
  }
  return a;
}
fn main() -> i64 uses write {                       // all this program can do to the outside: write output
  region r {                                        // everything made in r is freed at the closing brace
    let a: [i64]@r = squares(r, 1000);
    print_int(a[999]); print("\n");
  }
  return 0;
}
```

If `squares` also wrote a log file, the program would not compile: `E12 permission missing from 'uses' list; add file to 'uses' of
squares`. If the loop body changed another element, it would not compile either.

| | Ore | C | Rust | Go | Python |
|---|---|---|---|---|---|
| Who frees memory | the end of a region, or its one owner; checked when compiling | you; not checked | its owner, by itself; checked when compiling | a garbage collector | reference counts and a garbage collector |
| A wrong index | stops the program | anything can happen | stops the program | stops the program | an exception |
| Two threads changing one variable | does not compile | anything can happen | does not compile | compiles; a separate detector finds many | runs |
| Can a function secretly use files or the network? | no: its first line must say so, and on Linux the kernel holds the whole program to it | yes | yes | yes | yes |
| Types | always written out | written out | mostly worked out by the compiler | partly | checked while running, if at all |
| `a * b + c` | refused: write `(a * b) + c` | rules to know by heart | rules | rules | rules |
| Whole numbers | one type, 64 bits; smaller ones only in memory | many, converted silently | many, converted only when you say so | many, converted only when you say so | any size |
| Several cores | `parallel` blocks over data | threads and locks | threads, locks, channels, async | goroutines and channels | processes, threads |
| Building blocks | functions, structs, enums, generics | functions, structs, macros | also traits, closures, macros | also interfaces, closures | also classes and nearly anything else |
| Code for graphics cards | the same language | extensions such as CUDA | separate projects | separate projects | separate projects |
| Building for another system | `-t TARGET`; nothing to install | another compiler for each | a download for each, and often a C linker | set two variables | the program travels as it is, if Python is there |
| Without an operating system | the same program, another target | with start code and drivers of your own | with start code and drivers of your own | separate projects | separate projects |
| Where the compiler comes from | 226 bytes in this repository, in about a second | an older C compiler | an older Rust compiler and LLVM | an older Go compiler | a C compiler |
| Libraries | a small one: text, maps, JSON, HTTP, TLS and little more | fifty years' worth | very many | very many | the most |
| Can call C libraries | no | yes | yes | yes | yes |

<details>
<summary><b>Next to C</b></summary>

C lets you do anything, including what you did not mean. Reading behind an array, using freed memory or two threads writing at once give
no error, only strange behaviour, often much later. Ore has no such undefined behaviour outside `raw { }` blocks: the compiler
refuses the mistake, or the program stops and names the line. In the [test of 17 mistakes](bench/README.md#mistakes), nine go
unnoticed in C and three in Ore.

Speed is no longer the price. Over [ten programs](bench/README.md#running-time) Ore needs 55% of gcc's time, because its compiler finds vector instructions
in more places and its library sorts faster; half of them are ties. On eight programs it was not tuned for it needs 107%: behind where bytes are added up in
bulk and where an interpreter jumps between many cases, close to gcc or ahead elsewhere. Ore also starts faster and does not need a C library. For
the hardest inner loops, C lets you choose every instruction, and hand-tuned libraries such as OpenBLAS are still ahead.

A C program can behave differently on another machine: `long` has another size, and `a * b + c` may be rounded once or twice. In our
[test](bench/README.md#portability) three of eleven programs went wrong as WebAssembly and one each on Windows, ARM and RISC-V. In Ore none did.

*Take C* for existing C code, for systems and small chips Ore does not support, or for control over every instruction.

</details>

<details>
<summary><b>Next to Rust</b></summary>

Rust is the closest relative: both find memory mistakes and data races when compiling, without a garbage collector. They differ in how, and in what else they check.

- **Regions instead of a lifetime for every value.** In Rust each value has its own owner and end, and while something is being changed nobody else
  may look at it. In Ore many values share a region that ends at once, and two views may see the same memory
  within one thread. That is easier to write, and freeing is faster. But memory in a region stays in use until the region ends, and a
  view of a list can show old content after the list has grown, which Rust refuses.
- **Permissions.** Rust's types say nothing about what a function does to the outside. A library you add may read your files. In Ore
  it cannot unless you approve it, and `main` lists everything the program can do.
- **One way to write things.** Ore has no traits, macros, closures, operator overloading or async, and works out no types. Programs are
  about 10% longer and each line can be understood by itself, by a person or by an AI with the 40 KB specification.
- **Parallel work is simpler and more limited.** `parallel` blocks give the same result on any number of cores, with no locks to get wrong.
  But there are no background threads and no channels, so a server for thousands of slow connections is a job for Rust.
- **Trust in the compiler.** Rust's compiler is built with an older Rust compiler and LLVM. Ore's grows from 226 bytes that you can read.
- **Building for other machines** needs nothing in Ore. In Rust it needs a download per target, and for some a linker from elsewhere. Rust in turn supports far more
  systems and platform features, among them phones, small chips and macOS on more than one core.

In the ten programs Ore takes 55% of Rust's time, in the eight it was not tuned for 114%: call it level, with exceptions both ways. *Take Rust* for large programs with
many authors, for anything that needs libraries, for full macOS support and phones, and for encryption that has been reviewed.

</details>

<details>
<summary><b>Next to Go</b></summary>

Go is simple, quick to compile and easy to build for other systems, as Ore is. In the ten programs it takes 2.7 times as long. Go frees memory with a garbage
collector, which makes writing easier and costs memory and a little time. Go lets data races, ignored errors, unclosed files and forgotten cases pass; Ore refuses
all four. A web server in Go takes 13 MB where Ore's takes 0.6.

*Take Go* for network services: thousands of connections at once, HTTP/2, databases, and a library that is proven in daily use.

</details>

<details>
<summary><b>Next to Java and JavaScript</b></summary>

Both compile while the program runs, so they need time to start (22 to 37 ms against 0.3) and a runtime of over 100 MB. In long runs
that matters less. JavaScript lets most mistakes pass: eleven of 17.

*Take them* for web pages, phones, and wherever their frameworks do the work.

</details>

<details>
<summary><b>Next to Python</b></summary>

Python is the shortest to write: the ten programs have a third fewer characters. It is also about 70 times slower than Ore in plain
code, and finds mistakes only when the line runs. With NumPy or PyTorch the heavy work happens in C, and it is as
fast as C.

*Take Python* for trying things out, for data analysis, and whenever a library already does what you need.

</details>

### What nobody should overlook

Those languages have been used by very many people for years. Ore is new and unproven, and its largest program is its own compiler. Take it for what it does differently, not because it is mature.

## Results

**[All benchmarks, how they were made, and why Ore wins or loses](bench/README.md)**

The same ten programs in seven languages, on one machine. Ore's optimizer was built with these ten in view, so also look at
[the eight it had not seen](bench/README.md#programs-that-ore-was-not-tuned-for):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="bench/charts/speed-dark.svg">
  <img alt="Running time of ten programs next to C: Ore 0.55, Rust 0.98, clang 1.12, Go 1.49, Java 1.81, JavaScript 2.25, Python 37" src="bench/charts/speed-light.svg">
</picture>

The same 17 mistakes in every language:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="bench/charts/safety-dark.svg">
  <img alt="Of 17 mistakes Ore refuses 12 and misses 3, Rust 9 and 3, Java 5 and 5, Python 0 and 5, Go 2 and 8, C 1 and 9, JavaScript 0 and 11" src="bench/charts/safety-light.svg">
</picture>

| | Ore | next to it |
|---|---:|---|
| Ten programs, C (gcc) = 1 | 0.55 | Rust 0.98, clang 1.12, Go 1.49 |
| Eight programs the optimizer had not seen, C (gcc) = 1 | 1.07 | Rust 0.94, clang 1.32 |
| Eleven programs on seven kinds of machines: right answers, of 77 | 75 | Rust 54, Go 53, C 49 |
| Smallest program: start to end | 0.3 ms | C 0.7, Go 0.8, Rust 1.0, Python 12, JavaScript 22, Java 37 |
| ... size, with nothing else needed | 24 KB | Go 1,480 KB; C 690 KB with its library inside |
| Product of two 2000 x 2000 matrices, four cores | 559 billion operations/s | OpenBLAS 715, expert C 535 |
| Qwen3 1.7B, reading a prompt | 462-471 tokens/s | llama.cpp 290-304 |
| Qwen3 1.7B, writing | 24 tokens/s | llama.cpp 30 |
| Web server, a new connection for each request | 58,000/s | nginx 96,000, Go 46,000, JavaScript 20,000 |
| Encryption, one core: ChaCha20-Poly1305 | 870 MB/s | OpenSSL 3,808 |
| ... AES-128-GCM, for servers without ChaCha20 | 180 MB/s | OpenSSL 14,878 |

Language model, 1.8 million parameters:

- Training takes about 126 ms per step on four cores and 364 on one: the full 4,000 steps take about 9
  minutes instead of 24. The 7.4 MB of weights are the same, bit for bit, on one core and on four, and also with the compiler
  from before it had an optimizer.
- It started from random numbers and learned from 1 MB of Shakespeare. Loss on text it never saw fell
  from 1.98 at step 500 to 1.50. Its gradients match a separate 64-bit implementation to about 7
  digits, and its output probabilities to 0.000003.
- Writing text, one token at a time on one core, median of three runs: Ore 3,900 tokens per second, C with gcc
  4,000, C with clang 3,600: a tie.

| | |
|---|---|
| Compiler | 15,700 lines of Ore; 1.8 MB; compiles itself in under a second |
| Web server with HTTPS | 105 lines of Ore on top of the library; 164 KB; needs nothing but the Linux kernel |
| Model server with HTTPS, API and chat page | 356 KB; as a bootable x86 image 416 KB |
| Bootable "hello" image | 28 KB |
| Bootable language model | 7.4 MB, nearly all of it weights; 256 MB virtual machine |

## How it is tested

Every pull request runs the first list; `tests/all.py` runs most of it on your machine. The second list needs attack
collections, models and programs from outside: `tests/nightly.py` runs every night, and for pull requests that change what it tests.

<details>
<summary><b>All the tests, one by one</b></summary>

**For every pull request**

| Command | What it does |
|---|---|
| `./bootstrap.sh --cross` | builds the compiler from the seed and along the second route; bytes must match |
| `tests/run.py` | output and exit status of every test program on 11 targets, using QEMU, Node and Wine for machines that are not there |
| `tests/driver.py` | native and WebAssembly runs, temporary file cleanup, detection of unexpected exit codes, and the limit of memory on macOS |
| `tests/bytes.py` | arithmetic on bytes in vectors, on every target |
| `tests/hosts.py` | the compiler as a program for nine targets: each builds all others with the same bytes |
| `tests/wasm.py` | files, arguments and permissions of WebAssembly programs; what a program may not do it does not import |
| `tests/elsewhere.py`, `tests/macos.py` | programs on a real ARM machine, a real Windows machine and a real Mac |
| `tests/release.py`, `tests/install.py` | the packages to download, and `install.sh` with them on Linux x86-64, Linux ARM64 and a Mac: installing, updating, and releases that are damaged or do not run |
| `tests/errors.py` | thousands of damaged programs: the compiler must answer with an error, not fail itself |
| `tests/limits.py` | a program within and one past every limit that the specification lists: the first builds, the second is told what there is too much of |
| `tests/fuzz.py 1000`, `tests/fuzz_types.py` | random programs, compared with Python's answer; add `spirv` for the GPU backend |
| `tests/fuzz_loops.py`, `tests/fuzz_rounds.py`, `tests/fuzz_nests.py`, `tests/fuzz_pairs.py`, `tests/fuzz_bytes.py`, `tests/fuzz_match.py` | random programs of the shapes the optimizer changes (vector loops, hashes and parsers, matrix products, simulations, bytes, `match`), compared with a compiler without it |
| `tests/floats.py`, `tests/literals.py`, `tests/math64.py` | numbers and texts against Python |
| `tests/lock.py`, `tests/packages.py` | what a program gave up stays closed, checked call by call; changed or greedy packages are refused |
| `tests/fuzz_parallel.py 1000` | random `parallel` blocks on 1, 2 and 4 cores, many of them wrong on purpose, compared with a one-core model in Python |
| `tests/io.py` | files, connections, name lookup and the web server against Python on the other end, including forged and broken replies, slow clients, clients that never pause and attempts to leave the directory |
| `tests/deadlines.py` | time limits: a web request ends in time however slowly the server answers or reads, and a web server lets go of callers who send a byte at a time, also within an encrypted record |
| `tests/tls/hostile.py` | broken, forged and rude handshakes and records |
| `tests/tls/rsa.py`, `tests/tls/p384.py`, `tests/tls/x509.py` | signatures and certificates against OpenSSL |
| `tests/apps/*.py` | the programs in [examples/](examples/README.md), using simulated sensor events, servers and clients |
| `tests/tls/web.py` | TLS to web servers and the HTTPS client, `GET` and `POST`, against OpenSSL with certificates made for the test |
| `tests/tls/constant.py` | the steps and addresses of secret operations do not depend on the secrets (Valgrind) |
| `tests/docs.py` | compiles every example in the specification |
| `tests/ai/check.py` | checks the AI scorer's task selection, exit codes and reports using small sample solutions |
| `tests/repo.py` | documentation, tests and Kiro hooks still match the repository |

**Every night**

| Command | What it does |
|---|---|
| `tests/tamper.py` | corrupts the toolchain and checks that the build notices |
| `tests/bare/boot64.py`, `tests/bare/machine.py` | bootable images: the 64-bit entry that Firecracker uses, faults, 1 to 32 cores, disks, calls, idle time, encryption, and a clock that pauses at the start do not upset |
| `tests/net/lossy.py` | the TCP of bootable images over a cable that loses, repeats, delays and damages packets, and against forged ones |
| `tests/tls/vectors.py`, and `tests/tls/rsa.py`, `tests/tls/p384.py` again | the cryptography against OpenSSL and the attack collection of Project Wycheproof |
| `tests/tls/interop.py` | HTTPS with OpenSSL, curl, Python, Go, Node and Chromium, in both directions |
| `tests/tls/tlsfuzzer.py` | broken and rude handshakes of the tlsfuzzer project |
| `llm/check_logits.py`, `llm/check_serve.py` | numbers and web API of the model server, also as a bootable image (started by `tests/bare/serve_vm.py`), see [llm/README.md](llm/README.md) |
| `tests/gpu/run.py` | kernels on the CPU and through Vulkan, compared bit for bit |
| `lm/check_grad.py`, `lm/check_infer.py` | the model's loss, gradients and output against a separate implementation |
| `tests/windows.py` | command lines, names, devices and imports of Windows programs, in Wine |
| `tests/json_text.py` | JSON against Python |

**By hand**

| Command | What it does |
|---|---|
| `tests/ai/run.py` | scores AI-written programs on [all 100 tasks or a named subset](tests/ai/RESULTS.md#running-the-scorer) |
| `bench/lang/run.py`, `bench/bugs/run.py`, `bench/http/run.py`, `bench/port/run.py`, `bench/port/wasm.py` | speed, mistakes, web servers and portability next to other languages; `bench/report.py` turns the results into tables and charts |
| `llm/check_tokens.py` | the tokenizer of the model server against another one |

</details>

Plain `./bootstrap.sh` needs only a shell and basic file tools. The checks above use Python, QEMU,
Vulkan or a C compiler as measuring instruments; none of them is part of Ore.

To train the model again (about 9 minutes on four cores). The full run gave the same file, bit for bit,
on one core and on four; a 40-step run did so on AVX-512 and AVX2 as well:

```
curl -o text.txt https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt
tools/ore build -p text.txt -o train lib/math.ore lib/linalg.ore lm/model.ore lm/train.ore lm/train_main.ore
./train > model.bin
```

## What it does not do yet

- **The Apple Silicon macOS target runs on one core.** Files and TCP work, but `parallel` blocks run their items one after
  another, there is no kernel permission sandbox, and HTTPS to any web server does not work yet. There is no target for
  iPhones, Android or the BSDs. WebAssembly programs run on those systems in a browser or in Node, on one core and without a network.
- **The optimizer is young.** It is at its best with loops over numbers. Byte loops become vectors only if they have no branches, and only on x86-64 and
  ARM64; a `match` with many cases is a tree of comparisons, not a jump table; and there is much that gcc and LLVM know and it does not.
- **It cannot call arbitrary C libraries**; Windows DLLs and macOS libSystem are the operating-system interfaces, as the
  Linux system calls are. Whole numbers that grow too large wrap around without an error.
- **No real GPU has run it.** Kernels were checked with the Khronos validator, a strict interpreter
  and a software Vulkan device. GPUs may round division and `fma` differently. Starting a kernel
  needs a host program; the one here is a C test tool.
- **The encryption has had no outside review.** The tests above are ours. Keep a proven server in front of
  anything that matters until specialists have looked at it; [docs/REVIEW.md](docs/REVIEW.md) is written for them. A program can call ordinary
  web sites (`use webtls`), but revocation is not checked, the only key exchange is X25519, AES is slow (it uses no AES instructions of the processor), and AES and the certificate checks are new.
- **RISC-V and bootable images were only run in QEMU.** Every pull request runs about 190 test programs on a real ARM and a real Windows machine, and on an Apple Silicon Mac;
  on ARM and Windows that includes web requests with time limits; files, servers, encryption and speed there were only tested in QEMU and Wine. The entry point and devices that Firecracker
  uses were tested in QEMU, as Firecracker documents them, but not in Firecracker itself; the machine this was
  written on cannot start one. On ARM, Firecracker wants another image format. AVX-512 and AMX images could not be tried either.
- **Bootable images are simple.** One fixed IPv4 address, TCP only, 64 connections, disks read only, no name lookup.
  An idle one uses 5 to 8% of a core, because it looks at its network card up to 1,000 times a second.
- **Safety covers normal code.** Code inside `raw { }` is unchecked. The runtime, the layer under bootable images, the file,
  network and encryption libraries and the AMX code use it; programs rarely should.
- **The bootstrap proves the compiler matches its source.** It cannot tell whether the source is
  good; that still takes review.
- **Networking is basic.** TCP over IPv4 only. A server answers one connection per core at a time. Idle and very busy ones give way
  when others wait, but a few slow clients can hold it up until their time limit. Keep it behind something hardened if strangers can reach it.
- **The library is small on purpose:** text, sorting, maps, JSON, math, matrices, dates, files, TCP, HTTP, TLS. No regular expressions, time zones,
  databases or graphics.
- **Large programs are untested ground.** The biggest one is the compiler. The AI writing test used programs of up to 100 lines.
- **Small jobs stay on one core.** Starting a `parallel` block costs about a microsecond, so matrix
  products up to 100 x 100 do not use one.
- **The model trained here is tiny** (1.8 million parameters). It shows that training works, not that the model is useful.

## Layout

`boot/` seed, assembler and small compiler · `compiler/` the compiler, in Ore · `lib/` runtime and
libraries, in Ore · `lm/` the small language model and its training · `llm/` server for open models · `bench/` [benchmarks](bench/README.md) against other languages · `tests/` ·
`examples/` [whole programs](examples/README.md) · `docs/` the specification ·
`tools/ore` build script, `tools/wasm.mjs` runs WebAssembly programs in Node or a browser ·
[`CLAUDE.md`](CLAUDE.md) guide for an AI that works on this repository

## Contributing and security

[CONTRIBUTING.md](CONTRIBUTING.md) says how to make a change. Please report security problems privately, as
[SECURITY.md](SECURITY.md) describes.

## License

Ore is licensed under the [Apache License 2.0 with the LLVM exception](LICENSE). Parts of Ore's runtime and libraries are
compiled into every program; the exception lets you ship your programs without carrying Ore's license and notices with them.
The table in `lib/unicode.ore`, which only programs with `use unicode` contain, comes from Unicode and has
[its own notice](NOTICE).
