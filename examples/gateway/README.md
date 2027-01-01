# gateway: one HTTPS address in front of several servers

Takes requests over HTTPS and passes each to the server that its path belongs to. The other examples listen only on their own machine; this one makes them reachable, encrypted and with a token where you want one.

```
tools/ore build -H 2000000000 -o gateway examples/gateway/*.ore
./gateway -check gateway.json          # looks at the file and does nothing else
./gateway gateway.json
```

```json
{
  "port": 8443,
  "address": "0.0.0.0",
  "certificate": "server.pem",
  "routes": [
    {"path": "/store/", "to": ["127.0.0.1:8080"], "strip": true},
    {"path": "/v1/", "to": ["127.0.0.1:8081", "10.0.0.7:8081"], "token_file": "token", "seconds": 600},
    {"path": "/", "to": ["127.0.0.1:8082"]}
  ]
}
```

That is [store](../store/README.md), a [model server](../../llm/README.md) on two machines, which has no password of its own, and [search](../search/README.md).

| Field | |
|---|---|
| `port` | 0 takes any free one |
| `address` | the network to listen on; without it, this machine only |
| `certificate` | a PEM file with key and certificate, made as in the [model server's README](../../llm/README.md). Without it: plain HTTP |
| `limit` | most bytes in the body of a request, 8 MB if not given |
| `log` | `false`: no line per request |
| `path` of a route | starts and ends with `/`. The longest one that fits decides, and `/store` belongs to `/store/` |
| `to` | servers, `HOST:PORT`. They take turns |
| `strip` | `true`: the server gets `/store/kv/x` as `/kv/x` |
| `token_file` | a file with a token of 16 characters or more. A request then needs `Authorization: Bearer TOKEN`; the server does not get to see it |
| `seconds` | how long an answer may take, 30 if not given |

A misspelt field is an error, not ignored.

## What it does with a request

- **Servers that are gone** are noticed when they refuse a connection, and left alone for two seconds while the others do the work.
  If a server breaks off in the middle, a `GET` goes to the next one. Anything else may have been done already, so it is not sent twice: the answer is 502, or 504 if it took too long.
- **Paths that could be read in two ways** are refused: with `..` or `%2e%2e` in them, or `//admin/`, `/%61dmin/` and
  `/admin;x/` if there is a route for `/admin/`. So a token can protect a part of a server whose other parts are open. One thing to know: the server behind must tell capital and small letters apart.
- **Requests and answers are written anew** and not copied, so nothing that two servers could read differently gets through
  (HTTP request smuggling). Headers of a single connection end here.
- **`X-Forwarded-Host` and `X-Forwarded-Proto`** come from the gateway only; what a caller claims in such headers is dropped.
- **Few rights:** after the start it can open no file (but the list of name servers, if a route has a name instead of a number) and connect only to the ports in the file (where Linux can enforce that).

## Limits

- As many requests at once as the machine has cores: a slow server behind it keeps a core waiting.
- Requests and answers go on when they are complete. So no streams (`"stream": true` of a model server arrives in one piece at the end), and no WebSockets.
- No compression, no HTTP/2, and no address of the caller in the log.
- HTTPS is there towards callers; towards the servers behind it is plain HTTP, so keep these on the same machine or in a network you trust.

On a 4-core cloud machine a request with the answer of a small search takes 0.08 ms directly, and 0.17 ms through the gateway and HTTPS.

## How it works

| File | |
|---|---|
| [1_config.ore](1_config.ore) | reads and checks the configuration |
| [2_forward.ore](2_forward.ore) | one request on its way there and back |
| [3_main.ore](3_main.ore) | the start, and a loop on every core |

Tested by `tests/apps/gateway.py`: with servers that echo, cut, stall and talk nonsense, and in front of the real store and search.
