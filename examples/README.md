# Examples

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
  put a TLS server in front of it.
- `data/notes.json` is replaced in one step on every change, and a file that the program cannot read as its own is never
  written over.
- It answers one connection at a time, and reads and writes the whole file for each request. That suits up to the 1000
  notes it accepts, and one person; it is not a database.
- After it has started it can open files only in `data` and can make no connection (where Linux can enforce that).
