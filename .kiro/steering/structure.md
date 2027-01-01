---
inclusion: always
---

# Repository structure

- `boot/`: the hex seed, stage1 macro assembler, and stage2 Ore0 compiler.
- `compiler/`: the self-hosting compiler, concatenated in filename order into one program.
- `lib/`: runtime (`rt.ore`), OS shims (`bare`, `wasi`, `windows`), and the standard library.
- `tools/ore`: build driver. It concatenates target declarations, runtime, libraries, and source; the compiler has no linker step.
- `tests/`: valid programs, expected failures, fuzzers, target/TLS/GPU/bare-metal tests.
- `bench/`: cross-language measurements and `bench/unseen/`, the programs written after optimizer tuning.
- `lm/` and `llm/`: the small trained language model and the GGUF model server.
- `docs/SPEC.md`: the complete language specification.
- `examples/`: whole programs, each listed in `examples/README.md` and built by a test (`tests/apps/`, `tests/io.py`). One of several files has a folder
  with numbered files (`1_log.ore`, `2_api.ore`) and a `README.md`; `examples/NAME/*.ore` builds it.
- `.kiro/hooks/`: run `tests/repo.py` at the end of a turn, remind about documentation on save, and keep commits off `main`.

Compiler pipeline: lexer -> types/packages -> statement and expression checking to flat IR (`03_ir.ore`) -> optimization (`06_opt.ore` and `06_*.ore`) -> register allocation (`06_alloc.ore`) -> one backend -> executable layout (`11_main.ore`). `05_parallel.ore` and `04_effect.ore` enforce split ownership and shared-write restrictions.

The compiler and `lib/{rt,bare,wasi,windows,darwin}.ore` are built into one program. Global, constant, and function names must not clash across those files.