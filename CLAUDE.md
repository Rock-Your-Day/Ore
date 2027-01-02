# Working on Ore

Ore is a programming language for AI to write, built from nothing: a 226-byte hex seed grows into a compiler written in Ore
that compiles itself. No C, LLVM, assembler or library underneath. Keep it that way: Python, gcc, QEMU, Node and Wine only measure and check.

- `docs/SPEC.md` is the whole language. **Read it before writing any Ore**; do not guess syntax from Rust or C.
- `README.md` says what Ore is and what it cannot do. `bench/README.md` has all measurements.

## Workflow

All updates go through a branch and a detailed pull request. Nothing goes directly to `main`.

1. Start from an up-to-date `main` and create a focused branch.
2. Commit on that branch, never directly on `main`; do not push unbranched work to `main` or merge a local branch into `main` to bypass a pull request.
3. Run `./bootstrap.sh --cross`, `tests/all.py` and the relevant checks below before opening the pull request.
4. Push the branch and open a pull request against `main`. Describe the problem, approach, tests and their results, measurements where relevant, documentation changes, risks, and follow-up work. Include enough detail to review without the chat transcript.
5. GitHub runs `.github/workflows/checks.yml` for every pull request, within minutes. **Wait for it: merge only when every job is green**, and never in the
   seconds after opening. A warning "No AVX-512" means that this part was not tested; after changes to the optimizer or `compiler/07_x86.ore` someone has to run it on such a machine.
   If the text of the pull request says that something could not be tested, it stays open until somebody has.
   Pull requests that change the compiler, the libraries or what it tests also get `.github/workflows/nightly.yml` (`tests/nightly.py`:
   bootable images, collected attacks, other TLS programs, GPU, Wine, models, tampering). It runs on `main` every night; look at a failure first.
   Address review comments on the branch; do not rewrite shared `main` history.
6. Sync local `main` from `origin/main` after the merge.

This applies to code, tests, benchmarks, documentation, and Kiro configuration. `.kiro/steering/` holds Kiro's version of these rules; keep it consistent with this file.

## Commands

```
./bootstrap.sh                          # build build/orec from the seed, about a second. After every change in compiler/
./bootstrap.sh --cross                  # also along a second route through Python and C; the bytes must match
./bootstrap.sh --hosts                  # the compiler for ARM64, RISC-V, Windows, macOS and WebAssembly as well
tools/ore run FILE.ore                  # compile and run here
tools/ore build -t "arm64 linux" -o OUT FILE.ore      # targets: head of tools/ore, or docs/SPEC.md
OREC=/path/to/other/orec tools/ore build ...          # with another compiler, to compare
python3 tests/run.py ["x86_avx2 linux" ...]           # all test programs; without a target: on every target, 1 minute
```

If `bootstrap.sh` fails, `build/orec` stays the **old** compiler. Look at its last line before you trust a test.

## How the compiler works

One pass over the source, `compiler/00` to `11` joined in the order of their names:
`01_lex` tokens → `02_types` → `04_expr`, `05_stmt`, `05_parallel` check and write instructions (`03_ir`) → for each function `06_opt` (its last function,
`optimize()`, lists the steps; the larger ones are in `06_run`, `06_tile`, `06_vec`, `06_pair`) → `06_alloc` gives out registers →
one backend: `07_x86` (+ `07_short`, `08_*`), `09_arm`, `09_riscv`, `09_wasm`, `10_spirv` → `11_main` lays out the file.
`lib/rt.ore` is the runtime. `lib/bare.ore`, `lib/wasi.ore`, `lib/windows.ore` and `lib/darwin.ore` answer the operating-system calls that the libraries make.

- `ARCHV` 0 x86-64, 1 arm64, 2 spirv, 3 riscv64, 4 wasm. `OSV` 0 Linux, 1 bare, 2 WASI, 3 Windows. `VLV` lanes of a vector. In Ore programs: `ARCH`, `OS`, `VL`.
- New keywords and built-in names go into `tools/gen_names.py`; run it, it writes `00_names.ore`. `08_bare.ore` comes from `tools/gen_boot.py`.
- A new instruction or built-in has to work in **every** backend, and needs a program in `tests/ok` and a line in the specification.
- Every table has a fixed size. Before one can overflow, call `toomany(LM_...)` (`01_lex.ore`); if a program can reach it,
  add a row under Limits in `docs/SPEC.md` and a program in `tests/limits.py`.

### The compiler's own source is written in a small part of Ore

`boot/stage2.s` and `tools/ore0_to_c.py` have to understand `compiler/*.ore`. So there, only:

- `i64` and `bool`, globals, constants, simple functions, `if` / `else if` / `while`. No `for`, `break`, `continue`, structs, floats, generics or local arrays.
- No `true` / `false` (write `1 == 1`), no negative numbers (`0 - 16`), no hex, no `i64(bool)`, everything in parentheses.
- Every name of a global, constant or function is used once in all of `compiler/` and `lib/{rt,bare,wasi,windows,darwin}.ore`. This prints clashes:
  `grep -hoE "^(global|const|fn) [A-Za-z0-9_]+" compiler/*.ore lib/{rt,bare,wasi,windows,darwin}.ore | awk '{print $2}' | sort | uniq -d`

`lib/` may use the full language. Its four files named above share their names with the compiler only because they are built into one program with it.

## What must stay true

- **The same result on every target**, bit for bit; only the bits of a calculated "not a number" may differ. So no hidden `fma`, no reordered float sums,
  and no optimization that changes a result, the order of output, or which error stops a program.
- **The compiler reproduces itself**, and `--cross` gives the same bytes.
- **Nothing is unchecked outside `raw { }`.** A check may go only if it is proven unnecessary.
- **Permissions are complete:** a program cannot do, or even import, what `main` does not declare.
- **Encryption takes the same steps for every secret** (`tests/tls/constant.py`), also after optimizer changes.
- Error messages say what to write instead.

## Releasing

A release is a tag on `main` named after the day: `git tag -a v2027.01.31 -m "Ore 2027.01.31" && git push origin v2027.01.31`
(a second one that day is `v2027.01.31.2`). `.github/workflows/release.yml`
runs every check, packs the compilers (`tools/package.py`), creates a draft, downloads it again, compares it with a build from
the tag (`tests/release.py`), installs it on three real machines (`tests/install.py`), and only then publishes. A tag with a
suffix (`v2027.01.31-rc1`) makes a pre-release from any branch, which `install.sh` does not pick unless asked. A published release
is never replaced: make a new one.

## Checks that run by themselves

`tests/repo.py` (Python only, any system, part of `tests/all.py`) fails when an example is not listed or not built by a test, a
library or HTTP client call is missing from `docs/SPEC.md`, a documented file does not exist, a test is reachable by nobody, the
`README.md` is wrong about when a test runs, or a hook is malformed. In Kiro, `.kiro/hooks/` runs it at the end of a turn, reminds about documentation when a library or example
is saved, and stops commits and pushes to `main` (`.kiro/scripts/guard_main.py`).

## Which tests for which change

| Changed | Run |
|---|---|
| `install.sh`, `tools/package.py`, releases | `tests/install.py` and `tests/release.py` (after `./bootstrap.sh --hosts` and `tools/package.py dev dist`), both run for every pull request |
| anything | `./bootstrap.sh --cross`, `tests/all.py` (the same as on GitHub: programs, messages and all `tests/fuzz_*.py`, 5 minutes) |
| what the nightly checks cover (`lib/`, `boot/`, a backend) | `tests/nightly.py`, all groups or some (5 minutes) |
| `examples/` | `tests/apps/*.py` (one for each program, all run by `tests/all.py`), `tests/io.py`; add a line to `examples/README.md`. A program of several files is a folder: files numbered in the order they are joined, and a `README.md` that explains each. After a change in `examples/agent/calc/` run `tools/ore add calc calc` in `examples/agent` |
| a target for ARM, RISC-V or Windows | `tests/elsewhere.py`: builds programs here, runs them on a real machine that has only Python |
| optimizer or a backend | `tests/fuzz.py 700 SEED`, `fuzz_types.py`, `fuzz_loops.py`, `fuzz_rounds.py`, `fuzz_nests.py`, `fuzz_pairs.py`, `fuzz_parallel.py`, `tests/math64.py`, `tests/floats.py`, `tests/tls/constant.py`, `tests/hosts.py`; GPU: `tests/fuzz.py 200 SEED spirv`, `tests/gpu/run.py` |
| byte vectorization | `tests/fuzz_bytes.py 200 SEED`, `tests/bytes.py` |
| `match` | `tests/fuzz_match.py 2000 SEED` |
| `lib/date.ore` | `tests/floats.py` |
| types, statements, messages | `tests/errors.py`, `tests/docs.py`, `tests/literals.py`, `tests/packages.py`, `tests/limits.py` |
| files, network, runtime | `tests/io.py`, `tests/deadlines.py`, `tests/lock.py`, `tests/wasm.py`, `tests/windows.py`, `tests/bare/machine.py`, `tests/net/lossy.py x86 all`, the same with `arm` |
| encryption | `tests/tls/*.py`; `tests/nightly.py crypto tls` fetches the collections and runs them |
| models | `lm/check_grad.py`, `lm/check_infer.py`, `llm/check_*.py` |
| `boot/` or `bootstrap.sh` | `tests/tamper.py` |
| macOS target | `tests/run.py "arm64 macos"`, `tests/macos.py` (files, network, imports, Apple's constants and the programs in `examples/`), `tests/hosts.py` on a Mac; the compiler also builds and runs on Apple Silicon and reproduces itself there |

Use a new seed each time. Independent suites can run side by side; measurements must run alone. The first lines of each file say how to call it.
A new optimization needs a fuzzer that really produces its pattern: check that it was applied, not only that nothing broke.

## Measuring

- `bench/lang/run.py` (7 minutes), `bench/unseen/run.py`, `bench/port/*.py`, `bench/http/run.py`, `bench/bugs/run.py`, `bench/run.sh`; then `bench/report.py` fills in the tables
  of `bench/README.md` between its marks and draws the charts. The tables on matrices, models and encryption are filled in by hand; so are the numbers in `README.md`.
- First look for leftover processes: `ps aux --sort=-%cpu | head`. Differences under 15% mean nothing on a shared machine.
- **Stay honest.** Publish what was measured, also where Ore loses. The ten programs of `bench/lang` were the goal of the optimizer; `bench/unseen` was
  written afterwards to see what carries over, and `first.json` there is the untouched first result. Once you tune for these too, say so and write new ones.

## Good to know

- On macOS, `lib/darwin.ore` translates Linux system calls to libSystem. A new call needs its import in `compiler/12_darwin.ore`
  (`MAC_NAMES`, `MAC_NIMP` in `02_types.ore`, and in `mac_used` the permission that needs it), and its constants and layouts
  checked against Apple's headers (`tests/macos.py`). Functions with a variable number of arguments take them from the stack.

- `lib/unicode.ore` has one enormous line: leave it out when searching.
- `tests/targets.py` lists what can run here. Ubuntu's Wine crashes if `/run/user/$(id -u)` does not exist.
- `tests/net/lossy.py` and `machine.py` need QEMU; `tests/tls/vectors.py DIR [TARGET]` takes a copy of Project Wycheproof (`""` without one).
- Bare-metal images can fail silently: a test must also show that the machine is alive.

## Known gaps, best first

1. Byte loops that branch on lane values, as in `bench/unseen/life`, do not use the new 16-bit path yet. The path covers branchless `u8`/`i8` arithmetic on x86-64 and ARM64; `i8` stores and values outside signed 16 bits stay on the old path.
2. A dense `match` is a tree of comparisons, not a jump table; SPIR-V still uses the linear form. `bench/unseen/machine` guided the tree work, so it is no longer an unseen program.
3. The Apple Silicon macOS target has files and TCP, but runs on one core (`parallel` items one after another), has no
   kernel permission sandbox, and its `web_time` answers -38, so HTTPS to any web server does not work. There is no
   target for iOS, Android or BSD. On real ARM and Windows machines only the programs of `tests/elsewhere.py` run
   (of the network only web requests; no files or measurements); RISC-V and the bootable images have only run in QEMU.
4. Networking is TCP over IPv4 with one connection per core at a time; the encryption had no outside review, and its AES
   uses no AES instructions of the processor (180 MB/s); no calls into C libraries.
