# Benchmarks: Ore next to other languages

The same programs, the same mistakes and the same small web server, written in Ore, C, Rust, Go, Java, JavaScript and
Python, and measured on one machine. `report.py` fills in the tables on running time, memory,
small programs, mistakes, web servers and portability from the measured files. The other tables were filled in by hand; all are from the same day, except the one on AI.

<!-- versions -->
Measured 2026-12-30 on 4 cores of a shared Intel(R) Xeon(R) Processor @ 2.10GHz. gcc 13.3.0, clang 18.1.3, Rust 1.100.1, Go 1.27.5, OpenJDK 21.0.13.1, Node 22.24.0, CPython 3.13.18.
<!-- end -->

**The short version**

- **Speed:** in each of the ten programs Ore is the fastest or level with the fastest. Together they take a little more than half the time
  of C and Rust, about a third of Go's and 1/68 of Python's. The lead comes from five of them; in the other five it is a tie.
- **These ten were the goal of the work on Ore's optimizer.** In [eight others](#programs-that-ore-was-not-tuned-for), written afterwards, Ore is level with
  C and a little behind Rust, and two show clear gaps.
- **Portability:** the same source gives the same output, bit for bit, on Linux, Windows, WebAssembly and (if it reads no input) with no system at all, on Intel/AMD, ARM and
  RISC-V processors, and any machine builds for all of them with nothing to install. There is no target for macOS, phones or BSD yet.
- **Mistakes:** of 17 classic ones Ore refuses 12 before the program runs, more than any other language here. Three go
  unnoticed, as many as in Rust, but not the same three.
- **Where others are ahead:** nginx answers more requests, OpenBLAS multiplies small matrices faster, OpenSSL encrypts four to seven times as fast, llama.cpp writes
  text faster.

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
| `nbody` planets, 64-bit floats | **0.22** | **0.22** | 0.26 | 0.26 | 0.46 | 0.39 | 0.43 | 14 |
| `spectral` floats and whole-number division | **0.17** | 0.33 | **0.17** | 0.33 | 0.33 | 0.49 | 0.59 | 36 |
| `fannkuch` small arrays, many branches | **0.21** | 0.24 | 0.23 | 0.26 | 0.23 | 0.36 | 0.32 | 3.90 |
| `mandel` floats in registers | **0.08** | 0.38 | 0.36 | 0.35 | 0.39 | 0.43 | 0.47 | 10 |
| `trees` making and freeing small objects | **0.19** | 0.36 | 0.26 | 0.34 | 0.66 | 0.27 | 0.39 | 2.82 |
| `words` text, hash map, sorting | **0.48** | 0.60 | 0.51 | **0.49** | 0.64 | 2.05 | 4.29 | 2.27 |
| `sort` 5 million numbers, library | **0.15** | 0.22 | 0.90 | 0.89 | 0.58 | 0.79 | 0.65 | 5.35 |
| `sha` SHA-256 written out | **0.13** | **0.13** | 0.14 | 0.13 | 0.18 | 0.30 | 0.24 | 51 |
| `matmul` matrix product, plain loops | **0.07** | 0.16 | 0.15 | 0.16 | 0.74 | 0.55 | 2.00 | 40 |
| `mandel_par` as `mandel`, four cores | **0.09** | 0.37 | 0.35 | 0.35 | 0.38 | 0.52 | 0.50 | 10 |
| **Overall, C (gcc) = 1** | **0.55** | **0.98** | **1.00** | **1.12** | **1.49** | **1.81** | **2.25** | **37** |
<!-- end -->

Bold is the fastest, or within 3% of it. *Overall* is the geometric mean of the times divided by those of C (gcc).

**Why Ore wins or ties**

Ore checks every array index and gives the same result on every machine; the compiler proves most checks unnecessary, or does them
once before a loop.

| | |
|---|---|
| `mandel`, `mandel_par` | Every point of the picture is calculated on its own. Ore's compiler sees that and takes 8 at a time in one vector, with a mask for those that are finished. The others go point by point; in C or Rust one would write the vectors by hand. |
| `matmul` | Ore works on several rows and columns together, so that most numbers stay in registers. gcc, clang and Rust turn only the inner loop into vectors. OpenBLAS and Ore's own library (`use linalg`: **0.02 seconds**) do more still, see [matrices](#matrices). |
| `sort` | Ore's library sorts numbers by their digits instead of comparing them. Rust's library is the best one that compares; C's `qsort` calls a function for every comparison. |
| `trees` | Ore frees a whole region at once instead of every object. C and Rust can do that too, with a memory pool written by hand or a library; these programs use what the language offers by itself. |
| `nbody`, `spectral`, `fannkuch`, `words`, `sha` | Level with the best, which is Rust, gcc, Go, clang and Rust. Differences of a few percent change from run to run. |

An earlier version of this page showed Ore at 1.6 times the time of C, and far behind in `spectral`, `sort` and `sha`. Since then the compiler has got an
optimizer, the library a new sort and a new map, and two programs use what is new: `sha` keeps its numbers in arrays of `u32`, `words` counts with
`add_to`. The programs in the other languages are the same as before.

### Programs that Ore was not tuned for

An optimizer that is built while looking at ten programs will be good at those ten. So after it was finished we wrote eight others of different kinds,
in Ore, C and Rust. This is their first complete measurement; nothing in Ore was changed after it.

<!-- unseen -->
| Seconds, less is better | Ore | Rust | C (gcc) | C (clang) |
|---|---:|---:|---:|---:|
| `sieve` crossing out in a large array | 0.31 | 0.30 | 0.33 | **0.27** |
| `queens` recursion and bits | 1.26 | 1.28 | **1.15** | 1.28 |
| `life` arithmetic with bytes | 0.36 | **0.08** | 0.25 | 1.30 |
| `edit` distance of two texts | **0.19** | 0.65 | 0.23 | 0.66 |
| `machine` an interpreter, one `match` over an `enum` | 2.02 | 1.15 | 1.21 | **0.94** |
| `equations` elimination, 64-bit floats | **0.25** | **0.25** | **0.25** | **0.25** |
| `graph` jumping around in memory | 0.16 | 0.19 | 0.17 | **0.15** |
| `digits` numbers to text and back | 0.35 | **0.24** | 0.39 | 0.38 |
| **Overall, C (gcc) = 1** | **1.07** | **0.94** | **1.00** | **1.32** |
<!-- end -->

So the lead above does not hold for every program: here Ore is level with gcc, and Rust is a little faster than both. Two gaps are plain. In `life`,
Ore adds bytes as 64-bit numbers one by one, where Rust and gcc use vectors of bytes. In `machine`, Ore compares the kinds of an `enum` one after another,
where the others jump to the right one directly. Both can be closed in the compiler.

`machine` has since been used to guide the `match` dispatch work, so it is no longer an unseen program for the compiler. `life` is the target of the byte-vector work: branchless byte loops now use 16-bit lanes, while its short-circuit branches still need the masked path. `first.json` remains the untouched first result; the next round of tuning needs new programs.

## Memory

<!-- memory -->
| Most memory held, MB | Ore | Rust | C (gcc) | Go | Java | JavaScript | Python |
|---|---:|---:|---:|---:|---:|---:|---:|
| `nbody` | **0.6** | 2.1 | 1.7 | 2.0 | 41 | 44 | 12 |
| `spectral` | **0.6** | 2.2 | 2.1 | 2.0 | 41 | 45 | 12 |
| `fannkuch` | **0.6** | 2.1 | 1.7 | 2.0 | 41 | 42 | 12 |
| `mandel` | **0.6** | 2.1 | 1.6 | 2.0 | 38 | 43 | 12 |
| `trees` | 20 | 12 | **12** | 18 | 112 | 85 | 32 |
| `words` | 94 | **80** | 86 | 180 | 263 | 712 | 620 |
| `sort` | 80 | 59 | 78 | **40** | 81 | 82 | 231 |
| `sha` | **30** | **30** | **30** | 31 | 127 | 71 | 269 |
| `matmul` | **12** | 13 | 13 | 14 | 53 | 54 | 129 |
| `mandel_par` | **0.6** | 2.2 | 2.0 | 2.0 | 41 | 97 | 17 |
<!-- end -->

`trees` shows the price of regions: Ore keeps what other languages give back in between, until the region ends. The numbers of Java and
JavaScript depend on how much memory they think they may use; both can be told to use less.

## Small programs, starting and compiling

<!-- small -->
|  | Ore | Rust | C (gcc) | C (clang) | Go | Java | JavaScript | Python |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Smallest program starts and ends in | 0.3 ms | 1.0 ms | 0.7 ms | 0.9 ms | 0.8 ms | 37.1 ms | 22.4 ms | 12.5 ms |
| ... holding | 0.6 MB | 2.2 MB | 1.3 MB | 2.1 MB | 1.8 MB | 37.5 MB | 37.6 MB | 11.5 MB |
| ... program file | 24 KB | 329 KB | 14 KB | 14 KB | 1,480 KB | - | - | - |
| `words`, program file | 40 KB | 359 KB | 14 KB | 14 KB | 1,505 KB | - | - | - |
| `words`, time to compile | 53 ms | 326 ms | 106 ms | 127 ms | 223 ms | 576 ms | - | - |
| The machine also needs | nothing | C library, 2 MB | C library, 2 MB | C library, 2 MB | nothing | Java, 287 MB here | Node, 124 MB | Python, over 100 MB |
| Length of the ten programs, characters | 8,530 | 7,724 | 9,443 | 9,443 | 7,901 | 8,190 | 7,261 | 5,612 |
<!-- end -->

Program files are stripped of names. Rust, C and Go were built with the flags [below](#how-it-was-measured); all can be made smaller. A C program
that needs no C library on the machine is 690 KB. "Characters" leaves out spaces and comments.

A larger program: Ore's compiler (14,500 lines, and 2,600 of the runtime) compiles itself in **0.35 seconds**. The same compiler, translated to C by
`tools/ore0_to_c.py`, takes gcc 1.1 seconds without optimization and 7.5 with `-O2`; clang takes 0.6 and 9.0.

## Portability

How far does a program travel, without changing a character? We took the ten programs above and one more, which prints all 64 bits of the result of a
long calculation, built them on one Linux machine for seven kinds of machines, and compared the output.

<!-- port -->
| Programs with the right answer, of 11 | Ore | Rust | C | Go |
|---|---:|---:|---:|---:|
| Linux, x86-64 | **11** | **11** | **11** | **11** |
| Linux, ARM64 | **11** | **11** | 10 | 10 |
| Linux, RISC-V | **11** | **11** | 10 | 10 |
| Windows, x86-64 | **11** | **11** | 10 | **11** |
| WebAssembly | **11** | 10 | 8 | **11** |
| No system, x86-64 | 10 | - | - | - |
| No system, ARM64 | 10 | - | - | - |
<!-- end -->

What went wrong elsewhere:

- **C and Go on ARM and RISC-V** turn `a * b + c` into one instruction that rounds once instead of twice, so the last bits differ from Intel and AMD.
  C needs `-ffp-contract=off` to prevent that, Go a conversion around every product. Ore and Rust never do it by themselves.
- **C on Windows and WebAssembly** has a `long` of 32 bits, and three of our programs print 64-bit numbers with `%ld`. That is a mistake in the programs, a very common one,
  which nothing but a warning points out.
- **Rust as WebAssembly** has no threads, and `mandel_par` ends with an error. Ore and Go do the work on one core instead.
- **Without a system** a program of Ore is a bootable image. `words` does not end there: it reads its input to the end, and a serial line has none. C, Rust and Go
  have no such target; one can write for bare machines in C and Rust, but not run these programs.

To build for all of them, Ore and Go need nothing more than themselves. Rust needs about 100 to 160 MB per target, and a linker of
C for some. C needs another compiler for each, 150 MB to download here.

**What this does not show.** Rust, Go and C also run on macOS, iPhones, Android and the BSDs. Ore has no target for them, because we could not test one;
a WebAssembly program runs there in the browser or in Node. For these numbers, ARM and RISC-V ran in QEMU and Windows programs in Wine, not on real machines.

**Speed as WebAssembly**, in Node, next to Rust with vectors switched on:

<!-- wasm -->
| Seconds in Node, less is better | Ore | Rust |
|---|---:|---:|
| `nbody` | **0.26** | **0.26** |
| `spectral` | **0.37** | 0.39 |
| `fannkuch` | **0.27** | 0.33 |
| `mandel` | **0.40** | **0.41** |
| `trees` | **0.28** | 0.55 |
| `words` | **0.54** | 0.78 |
| `sort` | **0.18** | 0.27 |
| `sha` | **0.19** | **0.20** |
| `matmul` | **0.18** | 0.23 |
| `mandel_par` | 1.56 | does not run: no threads |
<!-- end -->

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
| Ore | 58,398/s | 130,161/s | 0.6 MB |
| nginx (C) | 96,224/s | 185,385/s | 7.6 MB |
| Go | 45,807/s | 128,382/s | 13.2 MB |
| Java | 21,475/s | 65,968/s | 477.3 MB |
| JavaScript | 20,164/s | 48,760/s | 165.6 MB |
| Python | 2,224/s | 3,855/s | 12.5 MB |
<!-- end -->

No request failed. With open connections, single runs of Ore ranged from 77,000 to 185,000. Ore works on one connection per core at a time and gives way to others after 20 ms; servers in Go,
Java and JavaScript can hold thousands of slow connections at once, which this test does not show and Ore cannot do.

## Matrices

The best that each side can do, `bench/run.sh`. "Expert C" is the same algorithm as Ore's library, hand-written with vector extensions or AMX
intrinsics; "plain C" is the usual three loops. OpenBLAS is the hand-tuned library that NumPy uses.

Matrix multiply, billion operations per second, by matrix size:

| 32-bit float, one core | 64 | 100 | 256 | 512 | 1000 | 2000 |
|---|---:|---:|---:|---:|---:|---:|
| **Ore** | **63** | **75** | **157** | **168** | **153** | **128** |
| OpenBLAS | 134 | 152 | 169 | 173 | 176 | 167 |
| expert C, gcc | 80 | 72 | 149 | 147 | 153 | 125 |
| expert C, clang | 113 | 107 | 169 | 163 | 146 | 131 |
| plain C, gcc | 44 | 42 | 42 | 42 | 16 | 15 |
| plain C, clang | 37 | 30 | 42 | 41 | 17 | 16 |

| 32-bit float, four cores | 64 | 100 | 256 | 512 | 1000 | 2000 |
|---|---:|---:|---:|---:|---:|---:|
| **Ore** | **70** | **76** | **258** | **442** | **499** | **559** |
| OpenBLAS | 147 | 168 | 455 | 592 | 640 | 715 |
| expert C, gcc, OpenMP | 83 | 85 | 348 | 494 | 519 | 535 |

| 8-bit integer (AMX) | 64 | 100 | 256 | 512 | 1000 | 2000 |
|---|---:|---:|---:|---:|---:|---:|
| **Ore, one core** | **84** | **128** | **553** | **978** | **1417** | **1300** |
| expert C, gcc, one core | 62 | 109 | 335 | 601 | 761 | 524 |
| expert C, clang, one core | 82 | 154 | 574 | 971 | 1243 | 1104 |
| plain C, gcc, one core | 22 | 23 | 23 | 24 | 24 | 23 |
| plain C, clang, one core | 29 | 25 | 27 | 26 | 24 | 22 |
| **Ore, four cores** | **80** | **128** | **566** | **1745** | **3515** | **4891** |

So, with bounds checks on: about level with expert C, except at the smallest sizes and in the middle on four cores, and far ahead of plain C.
OpenBLAS is still the one to beat for floats: twice as fast on small matrices, level to 1.3 times on one core from size 256, and 1.3 to 1.8 times on four.
With 8-bit numbers Ore is the fastest from size 1000 on.

## Language models

Real models, 8-bit weights, four cores, tokens per second, next to llama.cpp of the same day, measured in turn:

| | reading the prompt: Ore | llama.cpp | writing: Ore | llama.cpp |
|---|---:|---:|---:|---:|
| Qwen3 1.7B | **462-471** | 290-304 | 24 | **30** |
| SmolLM2 135M | 2,650-2,680 | **2,770-2,840** | 235-239 | **430-438** |

Ore reads long prompts of the larger model 1.6 times as fast and writes at 0.8 times the speed. On the very small model llama.cpp writes
1.8 times as fast: there the work per token is so short that handing it to the cores costs Ore too much.

[Details](../llm/README.md#speed).

## Encryption

Encryption, one core (`bench/crypto.ore`). OpenSSL is hand-written assembly with the AES and SHA instructions of the processor; Ore's is ordinary
Ore code without large tables:

| | Ore | OpenSSL |
|---|---:|---:|
| ChaCha20-Poly1305 | 870 MB/s | 3,808 MB/s |
| AES-128-GCM | 180 MB/s | 14,878 MB/s; 260 MB/s without the AES instructions of the processor |
| SHA-256 | 221 MB/s | 1,574 MB/s |
| X25519 | 13,200/s | 30,400/s |
| P-256 signatures | 2,800/s | 44,900/s |
| download over HTTPS, one connection | 500 MB/s | 1,050 MB/s |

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
- In `lang/` and `unseen/` nothing was left out: every program that was written is in the tables.
- Every task ran five times in turn with the others, and the middle time counts; Python ran once, because it takes minutes.
  Programs for one core were held on one core, including garbage collectors and just-in-time compilers.
- The machine is shared. Most runs of a program lie within 10% of each other, a few are far off; differences below
  about 15% mean nothing. All single runs are in `lang/results.json`.

```
bench/lang/run.py            # about 7 minutes; --quick checks the programs in 20 seconds
bench/bugs/run.py            # 1 minute
bench/unseen/run.py          # 1 minute; the programs that Ore was not tuned for
bench/http/run.py            # 3 minutes; compares with nginx if it is installed
bench/port/run.py            # 2 minutes; needs QEMU, Wine and the compilers for the other machines
bench/port/wasm.py           # 1 minute; speed as WebAssembly
bench/run.sh                 # matrices and the small language model, 1 minute
bench/report.py              # writes the tables on this page and the charts
```

Nothing else should run on the machine meanwhile. They need gcc, clang, Rust, Go, Java, Node and Python. If you know how to make one of the programs
faster in its language without leaving the usual style, please change it.
