# Examples

## Bigger programs

Each is a folder with a few numbered files and a README that explains them.

| Program | What it does | What it shows | Tested by |
|---|---|---|---|
| [board](board/README.md) | a kanban board: a web page and the web API behind it | a page and its API from one program, edits that cannot overwrite each other unseen, what keeps other web sites out | `tests/apps/board.py`, with random changes against Python and while it is being killed |
| [query](query/README.md) | SQL on CSV files: `where`, `join`, `group by`, `order by` and more | a parser and planner; work on large data on every core | `tests/apps/query.py`, against SQLite |
| [store](store/README.md) | a database for keys and values with a web API | files that survive a crash at any byte, checksums, changes that happen as a whole or not at all | `tests/apps/store.py`, with crashes and damaged files |
| [search](search/README.md) | full-text search over text and Markdown, as a command, a web page and JSON | an index that all cores read at once; text in many scripts; a web page that is safe with any content | `tests/apps/search.py`, against the same search in Python |
| [agent](agent/README.md) | an assistant that answers from your files, with any model server | an approved package, and limits that hold whatever a model says | `tests/apps/agent.py`, with a model that misbehaves |
| [gateway](gateway/README.md) | one HTTPS address in front of several servers | a configuration that is checked, failover, and what a proxy must not let through | `tests/apps/gateway.py`, with servers that misbehave |

```
tools/ore build -H 2000000000 -o store examples/store/*.ore       # all files of a folder; -H: the most memory it may use, in bytes
```

## Small programs

Each file is one whole program. The first lines of each say how to call it.

| Program | What it does | Tested by |
|---|---|---|
| [hello.ore](hello.ore) | prints one line | CI builds and runs the compiler on it (`bootstrap.sh`) |
| [counter.ore](counter.ore) | counts bottles from a stream of sensor events | `tests/apps/counter.py`, `tests/elsewhere.py` |
| [http.ore](http.ore) | a web server for the files of one directory, on every core; HTTPS with a PEM file | `tests/io.py`, `tests/tls/interop.py` |
| [fetch.ore](fetch.ore) | fetches a page and prints the reply; HTTPS only from a server whose key you know | `tests/io.py`, `tests/tls/hostile.py` |
| [get.ore](get.ore) | fetches a page from any web server over HTTPS | `tests/apps/get.py` (bad input); the HTTPS itself by `tests/tls/web.py` |
| [sites.ore](sites.ore) | checks a list of web sites and says what is wrong with those that fail | `tests/apps/sites.py` |
| [notes.ore](notes.ore) | a small web API that keeps notes in a file, behind a token | `tests/apps/notes.py` |
| [issues.ore](issues.ore) | lists the open issues of a GitHub repository and creates new ones | `tests/apps/issues.py` |

## Building them

The compiler is built on x86-64 Linux (`./bootstrap.sh`, about a second). Then:

```
tools/ore build -o sites examples/sites.ore          # for this machine
tools/ore build -t "arm64 linux" -o sites examples/sites.ore      # for another one
```

Programs that use files or the network run on Linux and on Apple Silicon Macs; `http.ore` and `fetch.ore` also run on the other
systems that `docs/SPEC.md` lists for `use net`. HTTPS to any web server (`get.ore`, `sites.ore`) needs Linux so far, for the
date, and so does `agent` with a model server on another machine: on a Mac, run those in a Linux container. On a Mac `notes.ore` and the bigger programs cannot limit
themselves to their files and ports, and say so, servers answer one connection at a time, and a program has at most 2 GB of
memory: `-H 2000000000` instead of the larger numbers in some commands here.

Each binary contains everything it needs: copy it to a Linux machine of the same processor and start it.

## What these programs do not do

- Certificate revocation is not checked.
- TLS 1.3 with X25519 only, so servers that are older or insist on another key exchange cannot be reached.
- The cryptography has had no review from outside the project. Do not rely on it for anything that matters yet.

## Bottle counter

Each `+` represents one bottle passing a sensor. `R` resets the count. The counter prints the new total after
each of these events. `Q` stops immediately, even if more events follow it. Other bytes, including line endings,
are ignored. Each run starts at zero and keeps its count in memory. The program exits successfully on
`Q` or end of input and returns 1 if a read fails or it cannot write a complete reply.

Run the same events on your machine and in WebAssembly with Node.

```sh
printf '++R+Q\n' | tools/ore run examples/counter.ore
printf '++R+Q\n' | tools/ore run -t "wasm wasi" examples/counter.ore
```

Both runs print four lines.

```text
1
2
0
1
```

To build a standalone executable, choose the system that will run it.

```sh
tools/ore build -t "arm64 macos" -o counter-mac examples/counter.ore
tools/ore build -t "arm64 linux" -o counter-linux examples/counter.ore
tools/ore build -t "x86_sse2 windows" -o counter.exe examples/counter.ore
```

The same source also boots directly in an ARM64 virtual machine. The serial port reads one line at a time,
so send a newline after the events. The VM shuts down on `Q`. This image targets QEMU's `virt` machine.
It cannot boot a physical Raspberry Pi.

```sh
tools/ore build -t "arm64 bare" -o counter.img examples/counter.ore
printf '++R+Q\n' | qemu-system-aarch64 -M virt -cpu max -m 256 -smp 4 -nodefaults \
  -no-user-config -display none -serial stdio -no-reboot -kernel counter.img
```

In a source checkout, run `python3 tests/apps/counter.py -v` to check the native executable, WebAssembly
and the VM when QEMU is installed. ARM Linux and Windows tests use the same `tests/apps/counter.in` and
`tests/apps/counter.out` files.

## Site checker

```
printf 'example.org\ndocs.python.org/3/\n' > sites.txt
./sites sites.txt
```
```
ok    200     124 ms  example.org
ok    200     184 ms  docs.python.org/3/
```

A line per site, in the order of the file; exit code 0 if all answered with a status below 400, 1 if not, 2 if nothing
could be checked. It suits a scheduled job: `./sites sites.txt || notify`.

## Notes service

```
openssl rand -hex 24 > token && mkdir -m 700 data && ./notes 8080 data token
curl -H "Authorization: Bearer $(cat token)" -H "Content-Type: application/json" -d '{"text":"buy milk"}' http://127.0.0.1:8080/notes
curl -H "Authorization: Bearer $(cat token)" http://127.0.0.1:8080/notes
curl -H "Authorization: Bearer $(cat token)" -X DELETE http://127.0.0.1:8080/notes/1
```

- Every request needs the token. The server listens on this machine only and speaks plain HTTP: to reach it from elsewhere,
  put [gateway](gateway/README.md) in front of it.
- `data/notes.json` is replaced in one step on every change, and a file that the program cannot read as its own is never
  written over.
- It answers one connection at a time, and reads and writes the whole file for each request. That suits up to the 1000
  notes it accepts, and one person; it is not a database.
- After it has started it can open files only in `data` and can make no connection (where Linux can enforce that).

## GitHub issues

```
./issues list octocat/Hello-World                    # a public repository needs no token
gh auth token | ./issues list me/private -           # "-": the token comes from standard input
./issues create me/repository token.txt "Title" "Text of the issue"
```

- The token is read from a file or standard input, not from the command line, where other users of the machine could see
  it. It is never printed, and goes only to `api.github.com`, over TLS with the certificate checked.
- `--api HOST PORT` and `--roots CERTIFICATES.pem` point it at another server, such as GitHub Enterprise. The token then
  goes there: give it only a server you trust with it.
- Control characters in titles and names are shown as `?`, so that an issue cannot rewrite your terminal.
- At most 1000 entries are read, pull requests among them. It does not follow redirects of renamed repositories.
