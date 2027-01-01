# store: a database for keys and values

A program of three files that keeps values of up to 4 MB under names, behind a web API with a token.

```
tools/ore build -H 4000000000 -o store examples/store/*.ore
openssl rand -hex 24 > token && mkdir -m 700 data && ./store 8080 data token

A="Authorization: Bearer $(cat token)"
curl -H "$A" -T photo.jpg http://127.0.0.1:8080/kv/photo          # {"version":1}
curl -H "$A" http://127.0.0.1:8080/kv/photo > again.jpg
curl -H "$A" "http://127.0.0.1:8080/keys?prefix=ph"               # {"keys":[{"key":"photo","size":81234,"version":1}],"more":false}
curl -H "$A" -d '[{"put":"a","value":"1"},{"delete":"photo"}]' http://127.0.0.1:8080/batch       # both or neither
```

The whole API is described at the head of [2_api.ore](2_api.ore).

## What it promises

- **What was confirmed is there after a crash or a power cut.** A change is answered only when the disk has it. One that was
  interrupted is gone as a whole, a batch too. The test kills the program while four clients write, and cuts the file at every byte of its last change.
- **Two clients cannot overwrite each other unnoticed:** `If-Match: "7"` changes a key only if version 7 is still there, and a batch can check any number of keys first.
- **A damaged file is never made worse.** Every change carries a checksum, and all are checked at the start. If one is wrong
  anywhere but at the end, the program says at which byte and changes nothing.
- **Old values are cleared away** as soon as they take more room than what is needed: a new file is written and takes the place of the old one in one step.
- **Few rights:** after the start it can open files only in its directory and can make no connection (where Linux can enforce that).

## How it works

| File | |
|---|---|
| [1_log.ore](1_log.ore) | the file: every change is added at its end. Opening it, writing, and making a new one without old values |
| [2_api.ore](2_api.ore) | the web API |
| [3_main.ore](3_main.ore) | start, and one connection after another |

Only the keys are in memory; a value is read from the file when somebody asks for it. `3_main.ore` opens the store in a
`region`: when the file has been written anew, or the disk refused a change, all memory of that opening goes at once and the next one starts from the file.

It answers one connection at a time, and each change waits for the disk, so put changes that belong together into a batch. It
listens on this machine only, in plain HTTP; [gateway](../gateway/README.md) puts HTTPS in front of it.

Tested by `tests/apps/store.py`: random requests against a Python dictionary, crashes, damaged files, a full disk, two programs on one directory.
