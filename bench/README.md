# Benchmarks: Ore next to other languages

The same programs, the same mistakes and the same small web server, written in Ore, C, Rust, Go, Java, JavaScript and
Python, and measured on one machine. `report.py` fills in the tables on running time, memory,
small programs, mistakes and web servers from the measured files. Those on matrices, models, encryption and AI are from earlier runs on the same kind of machine.

<!-- versions -->
Measured 2026-12-29 on 4 cores of a shared Intel(R) Xeon(R) Processor @ 2.10GHz. gcc 13.3.0, clang 18.1.3, Rust 1.100.1, Go 1.27.5, OpenJDK 21.0.13.1, Node 22.24.0, CPython 3.13.18.
<!-- end -->

**The short version**

- **Speed:** over ten programs Ore takes about 1.6 times as long as C, a little longer than Go, less than Java and
  JavaScript, and about 1/24 of the time of Python. C and Rust are the fastest.
- **Ore beats C and Rust** at making and freeing many small objects, at starting, at compiling, and at memory for small programs.
  Its programs are a tenth of the size of Rust's and need nothing installed on the machine.
- **Ore loses clearly** where C and Rust turn plain loops into vector instructions, in dividing by fixed numbers, and in
  whole-number work with 32 bits.
- **Mistakes:** of 17 classic ones Ore refuses 12 before the program runs, more than any other language here. Three go
  unnoticed, as many as in Rust, but not the same three.

These are small programs, and whoever made Ore also wrote all of them. They say what the compilers do with plain code, not
which language suits your project; [that is discussed here](../README.md#how-ore-differs-from-other-languages).

## Running time

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/speed-dark.svg">
  <img alt="Running time of ten programs next to C, for eight compilers and languages" src="charts/speed-light.svg">
</picture>

<!-- time -->
| Seconds, less is better | Ore | Rust | C (gcc) | C (clang) | Go | Java | JavaScript | Python |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `nbody` planets, 64-bit floats | 0.30 | **0.22** | 0.26 | 0.26 | 0.45 | 0.38 | 0.43 | 16 |
| `spectral` floats and whole-number division | 0.83 | 0.33 | **0.17** | 0.33 | 0.33 | 0.48 | 0.61 | 36 |
| `fannkuch` small arrays, many branches | 0.23 | 0.24 | **0.23** | 0.26 | **0.22** | 0.35 | 0.31 | 3.86 |
| `mandel` floats in registers | 0.43 | 0.36 | **0.34** | **0.34** | 0.38 | 0.42 | 0.46 | 8.80 |
| `trees` making and freeing small objects | **0.22** | 0.36 | 0.26 | 0.34 | 0.62 | 0.26 | 0.37 | 2.80 |
| `words` text, hash map, sorting | 0.95 | 0.56 | **0.46** | **0.44** | 0.57 | 1.95 | 3.68 | 2.06 |
| `sort` 5 million numbers, library | 0.75 | **0.21** | 0.90 | 0.86 | 0.57 | 0.96 | 0.67 | 4.68 |
| `sha` SHA-256 written out | 0.33 | **0.13** | 0.14 | 0.14 | 0.18 | 0.30 | 0.24 | 53 |
| `matmul` matrix product, plain loops | 0.46 | 0.16 | **0.16** | **0.15** | 0.73 | 0.54 | 2.16 | 52 |
| `mandel_par` as `mandel`, four cores | 0.43 | 0.36 | **0.35** | **0.35** | 0.37 | 0.52 | 0.50 | 9.33 |
| **Overall, C (gcc) = 1** | **1.57** | **0.97** | **1.00** | **1.10** | **1.47** | **1.82** | **2.25** | **37** |
<!-- end -->

Bold is the fastest, or within 3% of it. *Overall* is the geometric mean of the times divided by those of C (gcc).

**Why Ore wins or loses**

| | |
|---|---|
| `trees` | Ore frees a whole region at once instead of every object. C and Rust can do that too, with a memory pool written by hand or a library; these programs use what the language offers by itself. |
| `nbody`, `mandel`, `fannkuch` | Ordinary loops. Ore is 3 to 26% behind gcc, with every array index checked. Its compiler reads the program once and does not search for better code the way gcc and LLVM do. |
| `sort` | Ore's library beats C's `qsort`. Rust's library has a newer algorithm that is 3.6 times as fast as Ore's. |
| `words` | Ore's map cannot change a value in place, so every word is looked up twice; with one lookup it would take 0.71 seconds instead of 0.91. A third of the time goes into reading the text and cutting it into words. |
| `sha` | Ore calculates with 64 bits only. A rotation of 32 bits is one instruction elsewhere and four in Ore. |
| `matmul` | gcc, clang and Rust turn the inner loop into vector instructions. Ore never does that by itself: you write vectors, or call the library. With Ore's own library (`use linalg`) the same product takes **0.03 seconds**, five times faster than the plain loops in C. C has such libraries as well: see [matrices](#matrices). |
| `spectral` | The worst case, mostly for one reason: Ore divides by 2 with the slow division instruction, where the others use a shift. Written with a shift, the Ore program takes 0.34 seconds, as long as clang, Rust and Go. This is a gap in Ore's compiler that can be closed. gcc is twice as fast again because it also uses vector instructions. |
| `mandel_par` | Four times the work of `mandel` on four cores in nearly the same time, in every language. |

## Memory

<!-- memory -->
| Most memory held, MB | Ore | Rust | C (gcc) | Go | Java | JavaScript | Python |
|---|---:|---:|---:|---:|---:|---:|---:|
| `nbody` | **0.6** | 2.1 | 1.7 | 2.0 | 41 | 43 | 12 |
| `spectral` | **0.6** | 2.1 | 2.0 | 2.0 | 41 | 44 | 12 |
| `fannkuch` | **0.6** | 2.1 | 1.7 | 2.0 | 41 | 41 | 12 |
| `mandel` | **0.6** | 2.1 | 1.6 | 2.0 | 38 | 42 | 12 |
| `trees` | 20 | 12 | **12** | 18 | 112 | 84 | 32 |
| `words` | 219 | **80** | 86 | 180 | 263 | 711 | 620 |
| `sort` | 80 | 59 | 78 | **40** | 81 | 81 | 231 |
| `sha` | **30** | **30** | **30** | **31** | 127 | 70 | 269 |
| `matmul` | **12** | 13 | 13 | 14 | 53 | 54 | 129 |
| `mandel_par` | **0.6** | 2.3 | 2.0 | 2.1 | 41 | 95 | 17 |
<!-- end -->

`words` shows the price of regions: a list that grows leaves its old memory behind until the region ends, so reading a text of 76 MB
takes 204. The numbers of Java and
JavaScript depend on how much memory they think they may use; both can be told to use less.

## Small programs, starting and compiling

<!-- small -->
|  | Ore | Rust | C (gcc) | C (clang) | Go | Java | JavaScript | Python |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Smallest program starts and ends in | 0.3 ms | 0.9 ms | 0.8 ms | 0.9 ms | 0.8 ms | 34.8 ms | 22.2 ms | 12.9 ms |
| ... holding | 0.6 MB | 2.2 MB | 1.3 MB | 2.2 MB | 1.9 MB | 37.5 MB | 36.5 MB | 11.5 MB |
| ... program file | 24 KB | 329 KB | 14 KB | 14 KB | 1,480 KB | - | - | - |
| `words`, program file | 32 KB | 359 KB | 14 KB | 14 KB | 1,505 KB | - | - | - |
| `words`, time to compile | 42 ms | 299 ms | 88 ms | 114 ms | 181 ms | 539 ms | - | - |
| The machine also needs | nothing | C library, 2 MB | C library, 2 MB | C library, 2 MB | nothing | Java, 287 MB here | Node, 124 MB | Python, over 100 MB |
| Length of the ten programs, characters | 8,541 | 7,724 | 9,443 | 9,443 | 7,901 | 8,190 | 7,261 | 5,612 |
<!-- end -->

Program files are stripped of names. Rust, C and Go were built with the flags [below](#how-it-was-measured); all can be made smaller. A C program
that needs no C library on the machine is 690 KB. "Characters" leaves out spaces and comments.

A larger program: Ore's compiler (8,300 lines) compiles itself in **0.04 seconds**. The same compiler, translated to C by
`tools/ore0_to_c.py`, takes gcc 0.6 seconds without optimization and 3.9 with `-O2`; clang takes 0.25 and 4.9.

## Mistakes

What happens when a program contains a classic mistake?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/safety-dark.svg">
  <img alt="How many of 17 mistakes each language refuses, and how many go unnoticed" src="charts/safety-light.svg">
</picture>

- 🟢 **refused**: the compiler does not accept the program.
- 🟡 **warned**: it compiles with a warning, then gives a wrong result.
- 🔵 **stopped**: the program ends with an error while it runs.
- 🔴 **silent**: it runs to its end with a wrong result, or having done something it should not, and nobody is told.
- ⚪ **harmless** or **cannot happen**: the language takes care of it.

<!-- bugs -->
| The mistake | Ore | Rust | C | C, checked build | Go | Java | JavaScript | Python |
|---|---|---|---|---|---|---|---|---|
| Reading behind the end of an array | 🔵 stopped | 🔵 stopped | 🔴 **silent** | 🔵 stopped | 🔵 stopped | 🔵 stopped | 🔴 **silent** | 🔵 stopped |
| Using memory after giving it back | 🟢 refused | 🟢 refused | 🟡 warned | 🔵 stopped | ⚪ cannot happen | ⚪ cannot happen | ⚪ cannot happen | ⚪ cannot happen |
| Returning a reference to memory that ends with the function | 🟢 refused | 🟢 refused | 🟡 warned | 🔵 stopped | ⚪ cannot happen | ⚪ cannot happen | ⚪ cannot happen | ⚪ cannot happen |
| Forgetting to give memory back | 🟢 refused | ⚪ cannot happen | 🔴 **silent** | 🔵 stopped | ⚪ cannot happen | ⚪ cannot happen | ⚪ cannot happen | ⚪ cannot happen |
| Forgetting to close a file | 🟢 refused | ⚪ harmless | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | ⚪ harmless |
| Two threads changing the same number without a lock | 🟢 refused | 🟢 refused | 🔴 **silent** | 🔵 stopped | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** |
| Using the result of a search that found nothing | 🟢 refused | 🟢 refused | 🔵 stopped | 🔵 stopped | 🔵 stopped | 🔵 stopped | 🔵 stopped | 🔵 stopped |
| Not looking whether an operation failed | 🟢 refused | 🟡 warned | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | 🟢 refused | 🔵 stopped | 🔵 stopped |
| Forgetting one case of an enumeration | 🟢 refused | 🟢 refused | 🟡 warned | 🟡 warned | 🔴 **silent** | 🟢 refused | 🔴 **silent** | 🔴 **silent** |
| Using a variable that was not given a value on every way | 🟢 refused | 🟢 refused | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | 🟢 refused | 🔴 **silent** | 🔵 stopped |
| Misspelling a variable when changing it | 🟢 refused | 🟢 refused | 🟢 refused | 🟢 refused | 🟢 refused | 🟢 refused | 🔴 **silent** | 🔴 **silent** |
| Expecting 'x << 2 + 3' to shift first | 🟢 refused | 🔴 **silent** | 🟡 warned | 🟡 warned | ⚪ harmless | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** |
| Dividing a whole number by zero | 🔵 stopped | 🔵 stopped | 🔵 stopped | 🔵 stopped | 🔵 stopped | 🔵 stopped | 🔴 **silent** | 🔵 stopped |
| A function that should only add numbers also writes a file | 🟢 refused | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** |
| Keeping a view of a list while the list grows | 🔴 **silent** | 🟢 refused | 🟡 warned | 🔵 stopped | 🔴 **silent** | 🔵 stopped | ⚪ cannot happen | 🔵 stopped |
| Putting 300 into a byte | 🔴 **silent** | 🟢 refused | 🔴 **silent** | 🔴 **silent** | 🟢 refused | 🟢 refused | 🔴 **silent** | 🔵 stopped |
| Adding 1 to the largest number | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | 🔵 stopped | 🔴 **silent** | 🔴 **silent** | 🔴 **silent** | ⚪ harmless |
| **Refused before the program runs** | **12** | **9** | **1** | **1** | **2** | **5** | **0** | **0** |
| **Gone unnoticed**, of 17 | **3** | **3** | **9** | **5** | **8** | **5** | **11** | **5** |
<!-- end -->

"C, checked build" is the same C with `-fsanitize=address,undefined` (or `thread`): very good for testing, too slow for daily use.
C was compiled with `-Wall -Wextra`, Go also went through `go vet`, Java used `-Xlint:all`. Separate tools find more in every language.

**What Ore misses.** Whole numbers wrap around without a word, as in C, Go, Java and optimized Rust. Storing a number in a byte
keeps its low 8 bits; Rust, Go and Java refuse that. And a view of a list keeps showing the old content after the
list has grown: the memory stays valid, so nothing is corrupted, but the result is wrong. Rust refuses it.

**What only Ore refuses:** a file that is never closed; a function that does something its first line does not say, such as
writing a file; and operators mixed without parentheses.

The choice of mistakes is ours. We looked for those that programmers know best, and kept every one we tried, also where Ore does badly.

## Web servers

Every server answers with the same small file from a directory, on all cores, made with what its language brings along. C and Rust
have no web server in their libraries; nginx stands for a product tuned over many years. The client runs on the same four cores.

<!-- web -->
| Small file, 64 clients | new connection each | open connections | memory |
|---|---:|---:|---:|
| Ore | 52,453/s | 139,687/s | 0.6 MB |
| nginx (C) | 91,715/s | 175,746/s | 8.0 MB |
| Go | 42,625/s | 114,984/s | 13.2 MB |
| Java | 20,347/s | 60,954/s | 415.7 MB |
| JavaScript | 21,884/s | 50,525/s | 172.4 MB |
| Python | 2,085/s | 3,672/s | 12.6 MB |
<!-- end -->

No request failed or took longer than a second. With open connections, single runs of Ore ranged from 69,000 to 154,000. Ore works on one connection per core at a time and gives way to others after 20 ms; servers in Go,
Java and JavaScript can hold thousands of slow connections at once, which this test does not show and Ore cannot do.

## Matrices

The best that each side can do, `bench/run.sh`. "Expert C" is the same algorithm as Ore's library, hand-written with vector extensions or AMX
intrinsics; "plain C" is the usual three loops. OpenBLAS is the hand-tuned library that NumPy uses.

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

## Language models

Real models, 8-bit weights, four cores, tokens per second, next to llama.cpp of the same day, measured in turn:

| | reading the prompt: Ore | llama.cpp | writing: Ore | llama.cpp |
|---|---:|---:|---:|---:|
| Qwen3 1.7B | **321-330** | 178-231 | 19 | **21-23** |
| SmolLM2 135M | 1,830-1,950 | **1,960-2,360** | 143 | **346-366** |

Ore reads long prompts of the larger model faster and writes a little slower. On the very small model llama.cpp writes
2.5 times as fast: there the work per token is so short that handing it to the cores costs Ore too much.

[Details](../llm/README.md#speed).

## Encryption

Encryption, one core. OpenSSL is hand-written assembly with the SHA instructions of the processor; Ore's is ordinary
Ore code without large tables:

| | Ore | OpenSSL |
|---|---:|---:|
| ChaCha20-Poly1305 | 693 MB/s | 2,474 MB/s |
| SHA-256 | 99 MB/s | 1,394 MB/s |
| X25519 | 7,400/s | 23,000/s |
| P-256 signatures | 2,100/s | 41,300/s |
| download over HTTPS, one connection | 430 MB/s | 980 MB/s |

## Written by AI

An AI that knew Ore only from its specification, and Python and Rust from its training, wrote 100 small programs in each without
trying them. How many worked:

| | Ore | Python | Rust |
|---|---:|---:|---:|
| strong model | 100 (first round: 97) | 99 | 99 |
| small, cheap model | 96 (first round: 92) | 98 | 98 |

Ore was improved after the first round, so its second result may be flattered. [Details and caveats](../tests/ai/RESULTS.md).

## How it was measured

- The programs are in [`lang/`](lang), one file per language and task, with the same algorithm. Each was written the usual way for its language, without
  tricks such as `unsafe` code, vector instructions by hand or switched-off checks. All must print exactly the same.
- Flags: `gcc` and `clang -O3 -march=native`, `rustc -C opt-level=3 -C target-cpu=native`, `go build`, `tools/ore build`. Java, Node and
  Python run with default settings. Python uses no NumPy, with which `matmul` would be as fast as OpenBLAS.
- Times are for the whole program from start to end, so Java and JavaScript include starting and warming up. In
  a program that runs for minutes they do better than here.
- Every task ran five times in turn with the others, and the middle time counts; Python ran once, because it takes minutes.
  Programs for one core were held on one core, including garbage collectors and just-in-time compilers.
- The machine is shared. Most runs of a program lie within 10% of each other, a few are far off; differences below
  about 15% mean nothing. All single runs are in `lang/results.json`.

```
bench/lang/run.py            # about 7 minutes; --quick checks the programs in 20 seconds
bench/bugs/run.py            # 1 minute
bench/http/run.py            # 3 minutes; compares with nginx if it is installed
bench/run.sh                 # matrices and the small language model, 1 minute
bench/report.py              # writes the tables on this page and the charts
```

Nothing else should run on the machine meanwhile. They need gcc, clang, Rust, Go, Java, Node and Python. If you know how to make one of the programs
faster in its language without leaving the usual style, please change it.
