---
inclusion: always
---

# Toolchain and commands

Follow the canonical working guide, including its test matrix and measurement rules:

#[[file:CLAUDE.md]]

The seed and first bootstrap stages are x86-64 Linux executables. They cannot run natively on macOS or ARM. Use an x86-64 Linux host to run `./bootstrap.sh --hosts`, which also builds `build/orec-macos`, or use a cross compiler with `OREC=/path/to/orec tools/ore ...`. If `bootstrap.sh` fails, `build/orec` is still the old compiler: check the last output line before trusting tests.