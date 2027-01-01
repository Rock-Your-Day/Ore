# search: full-text search with a web page

Finds the sections of text and Markdown files that fit a question, the best first. A command, a JSON service and a web page in one program of four files.

```
tools/ore build -H 8000000000 -o search examples/search/*.ore     # -H: the most memory it may use; on a Mac at most 2000000000
./search -q 'memory "split view" -windows' docs/*.md README.md       # the ten best
./search -json 'memory region' docs/*.md                             # the same for programs
./search 8080 docs/*.md README.md                                    # http://127.0.0.1:8080/ and /search?q=WORDS&limit=10
```

| In a question | |
|---|---|
| `memory region` | sections with both words; if there is none, those with any of them |
| `"split memory"` | the words next to each other |
| `allocat*` | words that start like this |
| `-windows` | no section with this word |

Capital letters, accents and an English plural make no difference. Chinese, Japanese and Korean text is indexed by character.

## How it works

| File | |
|---|---|
| [1_index.ore](1_index.ore) | cuts files into sections at their headings and sections into words; for every word the list of places where it stands |
| [2_find.ore](2_find.ore) | reads the question, gives every section its score (BM25), and picks the piece of text to show |
| [3_page.ore](3_page.ore) | the answer as text, JSON and HTML |
| [4_main.ore](4_main.ore) | command line and web server |

The index is built at the start and never changes, so every core answers questions from the same memory without waiting for another.

- **Safe with any document:** the one function that writes text into the page makes every character harmless, and the page tells the
  browser to run nothing (`Content-Security-Policy`). The test feeds it scripts as titles, texts, file names and questions.
- **Few rights:** after reading the files the program can open no file and no connection (where Linux can enforce that).
- It listens on this machine only, in plain HTTP; [gateway](../gateway/README.md) puts HTTPS in front of it.

## Speed

40,000 sections with 16.8 million words (105 MB) on a 4-core cloud machine: 2.2 seconds to read and index them on one core, 0.46 GB of memory, then
1.5 ms for a question with two words, including the web request (99 of 100 take less than 9.4 ms).

Tested by `tests/apps/search.py`: random documents and questions against the same search written in Python, and attacks on the web page.
