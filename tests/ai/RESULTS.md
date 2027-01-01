# How well do AIs write Ore?

The question behind this test: an AI has never seen Ore before, gets only `docs/SPEC.md`, and writes 100 small
programs in one go, without compiling or running anything. How many work, compared with Python and Rust,
which it knows from training?

Each solution is one file written once. Hidden tests (`tasks.py`) decide: it must compile and give the expected output.
Two AI models wrote all of them, a strong one and a small, cheap one.

| First attempts that work, of 100 | Ore, round 1 | Ore, round 2 | Python | Rust |
|---|---|---|---|---|
| strong model | 97 | **100** | 99 | 99 |
| small model | 92 | **96** | 98 | 98 |

| Size of the 100 programs, bytes | Ore, round 1 | Ore, round 2 | Python | Rust |
|---|---|---|---|---|
| strong model | 227,686 | 109,565 | 59,307 | 108,386 |
| small model | 218,565 | 123,579 | 50,067 | 100,302 |

What changed between the rounds: the failures of round 1 showed what the language made hard. Since then programs can
use `use text, sort, map`, constructors take their type from where they are stored, most words can be used as
names, errors say what to write instead, and the specification was rewritten.

Of the four programs that failed in round 2, two used `rc` as a variable name, which was reserved. That is
allowed now, and with it both programs pass unchanged (98). The other two misread the task.

Read these numbers with care:

- Both rounds use the same 100 tasks, and the language was changed after seeing the failures of round 1. The writers
  of round 2 did not see round 1, and no example in the specification solves a task, but the improvement may be
  partly specific to these tasks.
- Each number is one run. A difference of one or two programs is within chance, so the honest summary is: Ore, learned
  from one document, is written about as reliably as Python and Rust. It is not proof that it is written better.
- The tasks are small (up to about 100 lines). They say nothing yet about large programs.
- Python programs are about half the size. Ore spells out types, regions and permissions; that is a deliberate price.

## Running the scorer

Use `python3 tests/ai/tasks.py` to list the task names and descriptions. Put each solution in a file named
`NAME.ore`, `NAME.py` or `NAME.rs` in one directory. The scorer runs the submitted programs on your machine.

```sh
python3 tests/ai/run.py solutions ore                 # all 100 tasks
python3 tests/ai/run.py solutions py sum_numbers      # only solutions/sum_numbers.py
python3 tests/ai/run.py --json solutions rs sum_numbers min_max_avg
```

Each selected task counts once. The scorer ignores trailing spaces on lines and blank lines at the end.
It reports failures and the total even when only some solutions pass.

| Exit code | Meaning |
|---|---|
| `0` | Every selected solution passed every test. |
| `1` | At least one solution was missing, failed to compile, timed out, exited unsuccessfully or gave the wrong output. |
| `2` | Invalid arguments. A single unknown task name rejects the whole request before any solution runs. |

`--json` writes one object to standard output with `language`, `passed`, `total`, `compile_failures` and `results`.
Each result has a task `name`, a boolean `passed` and a `reason` that is empty on success.
Invalid requests write a diagnostic to standard error and produce no score.
