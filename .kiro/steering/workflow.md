---
inclusion: always
---

# Branch and merge workflow

All updates go through a branch. Nothing goes directly to `main`.

1. Start from an up-to-date `main` and create a focused branch (`feature/...`, `fix/...`, `docs/...`, or similar).
2. Make commits on that branch. Never commit directly to `main` or push unbranched work to `main`.
3. Run the relevant checks from the test matrix in `CLAUDE.md` before merging.
4. Merge the branch into `main`, preferably through a reviewed pull request. Keep the merge attributable to the branch; do not rewrite shared `main` history.

This applies to code, tests, benchmarks, documentation, and Kiro configuration. Keep each branch scoped to one change.