---
inclusion: always
---

# Product context

Ore is a programming language built from nothing for AI to write. A 226-byte x86-64 hex seed grows into a compiler written in Ore that compiles itself. Shipped programs must not depend on C, LLVM, an assembler, or an external library.

Priorities, in order:

1. Correctness: the same observable result on every target, bit for bit; only the bits of a calculated NaN may differ.
2. Safety: checked memory and ownership, data-race-free parallelism, and explicit permissions outside `raw { }`.
3. Auditability: a small toolchain, one way to write each thing, and errors that say what to write instead.
4. Performance: measured honestly, including where Ore loses.

`README.md` describes what Ore is and is not. `docs/SPEC.md` is the language source of truth. Do not weaken a safety or reproducibility guarantee to win a benchmark.