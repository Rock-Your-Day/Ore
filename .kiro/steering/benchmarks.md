---
inclusion: auto
name: ore-benchmarks
description: Use when changing, running, or reporting Ore performance benchmarks and benchmark programs.
---

# Benchmark integrity

- Look for leftover processes first. Measure performance runs alone; differences under 15% are noise on a shared machine.
- Publish what was measured, including losses. Do not remove or alter an unfavorable result.
- The ten `bench/lang` programs guided optimizer development. `bench/unseen` was written afterward; `first.json` is the untouched first result. `machine` has since guided the `match` dispatch work and `life` the byte-vector work, so neither is unseen anymore. If you tune for those programs, disclose it and add new unseen programs.
- `bench/report.py` regenerates the marked tables and charts. Matrix, model, and encryption tables are maintained by hand.
- A new optimization needs a fuzzer that produces its pattern and checks that the optimization was actually applied, not only that output stayed correct.