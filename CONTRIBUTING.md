# Contributing to Ore

Changes are welcome. Everything reaches `main` through a branch and a pull request. What you contribute is under the
project's license, the [Apache License 2.0 with the LLVM exception](LICENSE), as section 5 of that license says.

## Build and test

On x86-64 Linux:

```
./bootstrap.sh --cross     # the compiler, from the seed and along a second route; the bytes must match
tests/all.py               # what GitHub runs for a pull request; it says what it could not test
tests/nightly.py           # what it runs every night; downloads collections of attacks, a small model and more
```

The tests use Python 3 with its `cryptography` package, a C compiler, QEMU, Node, Valgrind, OpenSSL and Git. They measure and
check Ore; none of them is part of it.

## Make a change

1. Branch from `main`.
2. Before writing Ore, read [docs/SPEC.md](docs/SPEC.md). [CLAUDE.md](CLAUDE.md) says which tests go with which change, and
   which part of the language the compiler's own source may use.
3. Add a test that fails without your change, and update the documentation.
4. Open a pull request that says what changed and why, what you ran and what came out, and what you could not test.

## What must stay true

The list is in [CLAUDE.md](CLAUDE.md#what-must-stay-true). In short: the same result on every target, a compiler that
reproduces itself, nothing unchecked outside `raw { }`, and measurements that are published as they came out.
