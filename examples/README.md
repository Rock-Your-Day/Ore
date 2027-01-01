# Examples

Each file is one whole program. The first lines of each say how to call it.

| Program | What it does | Tested by |
|---|---|---|
| [hello.ore](hello.ore) | prints one line | CI builds and runs the compiler on it (`bootstrap.sh`) |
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
date: on a Mac, run those two in a Linux container. On a Mac `notes.ore` cannot limit itself to its directory, and says so.

Each binary contains everything it needs: copy it to a Linux machine of the same processor and start it.

## What these programs do not do

- Certificate revocation is not checked.
- TLS 1.3 with X25519 only, so servers that are older or insist on another key exchange cannot be reached.
- The cryptography has had no review from outside the project. Do not rely on it for anything that matters yet.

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
  put a TLS server in front of it.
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
GITHUB_TOKEN=... ./issues list me/private env:GITHUB_TOKEN   # "env:NAME": from an environment variable
```

- The token is read from a file, standard input or an environment variable, not from the command line, where other users of the machine could see
  it. It is never printed, and goes only to `api.github.com`, over TLS with the certificate checked.
- `--api HOST PORT` and `--roots CERTIFICATES.pem` point it at another server, such as GitHub Enterprise. The token then
  goes there: give it only a server you trust with it.
- Control characters in titles and names are shown as `?`, so that an issue cannot rewrite your terminal.
- At most 1000 entries are read, pull requests among them. It does not follow redirects of renamed repositories.
