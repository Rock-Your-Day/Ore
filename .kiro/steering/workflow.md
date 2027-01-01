---
inclusion: always
---

# Branch and pull request workflow

All updates go through a branch and a detailed pull request. Nothing goes directly to `main`.

1. Start from an up-to-date `main` and create a focused branch (`feature/...`, `fix/...`, `docs/...`, or similar).
2. Make commits on that branch. Never commit directly to `main`, push unbranched work to `main`, or merge a local branch into `main` to bypass a pull request.
3. Run `./bootstrap.sh --cross`, `tests/all.py` and the relevant checks from the test matrix in `CLAUDE.md` before opening the pull request.
4. Push the branch and open a pull request against `main`. The description must be detailed enough to review without the chat transcript:
   - the problem or goal, and why the change matters;
   - the approach and the important files or design decisions;
   - the exact checks run and their results;
   - before/after measurements for performance work, including any benchmark the change was tuned on;
   - documentation updated, remaining risks, and follow-up work.
5. Address review comments on the branch. GitHub runs `.github/workflows/checks.yml` for every pull request, within minutes. Wait for it: merge into `main` only when every job is green, never in the seconds after opening. Pull requests that change the compiler, the libraries or what it tests also get `.github/workflows/nightly.yml` (`tests/nightly.py`), which runs on `main` every night. If the description says that something could not be tested, the pull request stays open until somebody has tested it. Use the repository's merge-commit option so the branch and its history stay attributable.
6. Sync local `main` from `origin/main` after the merge. Do not rewrite shared history.

This applies to code, tests, benchmarks, documentation, and Kiro configuration. Keep each pull request scoped to one change.