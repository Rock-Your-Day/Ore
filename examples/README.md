# Examples

Each file is one whole program. The first lines of each say how to call it.

| Program | What it does | Tested by |
|---|---|---|
| [hello.ore](hello.ore) | prints one line | CI builds and runs the compiler on it (`bootstrap.sh`) |
| [http.ore](http.ore) | a web server for the files of one directory, on every core; HTTPS with a PEM file | `tests/io.py`, `tests/tls/interop.py` |
| [fetch.ore](fetch.ore) | fetches a page and prints the reply; HTTPS only from a server whose key you know | `tests/io.py`, `tests/tls/hostile.py` |
| [get.ore](get.ore) | fetches a page from any web server over HTTPS | by hand; the library calls it makes are tested by `tests/tls/web.py` |
| [sites.ore](sites.ore) | checks a list of web sites and says what is wrong with those that fail | `tests/apps/sites.py` |

## Building them

The compiler is built on x86-64 Linux (`./bootstrap.sh`, about a second). Then:

```
tools/ore build -o sites examples/sites.ore          # for this machine
tools/ore build -t "arm64 linux" -o sites examples/sites.ore      # for another one
```

Programs that use files or the network need Linux; `http.ore` and `fetch.ore` also run on the other systems that
`docs/SPEC.md` lists for `use net`. HTTPS to any web server (`get.ore`, `sites.ore`) needs Linux, for the date and the list
of trusted authorities. On a Mac, run them in a Linux container.

Each binary contains everything it needs: copy it to a Linux machine of the same processor and start it.

## What these programs do not do

- Certificate revocation is not checked.
- TLS 1.3 with ChaCha20-Poly1305 only, so some servers cannot be reached.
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
