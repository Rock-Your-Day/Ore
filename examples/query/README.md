# query: SQL on CSV files

One program of five files, no database and nothing to import: it reads the files, answers, and ends.

```
tools/ore build -H 8000000000 -o query examples/query/*.ore     # -H: the most memory it may use; on a Mac at most 2000000000
./query "SELECT city, count(*) AS n, round(avg(price), 2) AS mean FROM 'sales.csv' WHERE price > 1 GROUP BY city ORDER BY n DESC LIMIT 3"
```
```
city    n  mean
------  -  ----
Berlin  3  3.85
Paris   1     4
Rome    1   2.2
```

`-csv` or `-json` before the query chooses another form of output, `-` instead of the query reads it from standard input.
`-H` is the most memory it may use; a file takes about three times its size.

## What it understands

- `SELECT [DISTINCT] ... FROM 'file.csv' [AS name] [JOIN 'other.csv' ON a.x = b.y]... [WHERE] [GROUP BY] [HAVING] [ORDER BY ... [DESC]] [LIMIT n [OFFSET m]]`
- `+ - * / %`, `= <> < <= > >=`, `AND OR NOT`, `LIKE`, `IN (...)`, `BETWEEN`, `IS NULL`, `CASE WHEN ... THEN ... ELSE ... END`
- `count sum avg min max`, `abs round length substr coalesce`
- Files with commas, with semicolons if the first line has no comma, or with tabs if the name ends in `.tsv`. The first line names the columns.

A column is whole numbers, numbers or texts, whatever fits all its cells; an empty cell is `NULL`, `""` is an empty text. Numbers that
would lose something, such as `007` or those with 19 digits or more, stay texts. Names and types are checked before the first row is read:

```
$ ./query "SELECT citty FROM 'sales.csv'"
query: there is no column citty; there are id city product price
```

## How it works

| File | |
|---|---|
| [1_csv.ore](1_csv.ore) | finds the rows, then every core turns its part of them into columns |
| [2_sql.ore](2_sql.ore) | the text of a query becomes a tree |
| [3_plan.ore](3_plan.ore) | names become columns, types are checked, aggregates are collected |
| [4_run.ore](4_run.ore) | filters, joins, groups and sorts, 1024 rows at a time on every core |
| [5_main.ore](5_main.ore) | the order of the steps, and output |

- **Every value is one 64-bit number**, a text being the place where it stands in the file. So a column is an array of numbers, and nothing is copied.
- **The answer does not depend on the number of cores**, not even in the last digit of a sum: cores get fixed parts of the
  rows, and results are put together in order. The compiler proves that no core writes where another one reads.
- **Fast:** 5 million rows (213 MB) filtered, grouped, sorted: 0.9 s on 4 cores; pandas 3 took 3.6 s for the same on that machine.
- **Few rights:** reads files, writes to standard output, and has no network. Once the files are read it cannot open another one (Linux).

Where it differs from SQLite, which the tests compare it with: types belong to columns, so comparing a text with a number is an
error; `a / b` of whole numbers is a whole number in both, but one that does not fit is `NULL`. Not supported: subqueries, outer joins,
`count(DISTINCT x)`, dates as more than texts (`substr(day, 1, 7)` is the month, and `2026-01-31` sorts as it should).

Tested by `tests/apps/query.py`: random queries on random tables must give what SQLite gives, large files, damaged files, and 30 wrong queries.
