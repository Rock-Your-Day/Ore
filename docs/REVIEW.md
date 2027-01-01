# For reviewers from outside

Nobody outside this project has reviewed Ore's encryption, its certificate checks or its safety guarantees. This page is for
people who do that for a living: what there is, what it promises, where we looked ourselves, and where we think a mistake is
most likely. If you are not one of them, read [SECURITY.md](../SECURITY.md) instead.

Ore is written by AI, and so are its tests. A misunderstanding can therefore be in the code **and** in the test that should find
it. What others made (Wycheproof, tlsfuzzer, OpenSSL, Valgrind) is marked below, because it weighs more.

## What to review, in this order

Each part can be ordered alone. The first is the one that matters most.

| | Part | Where | Lines |
|---|---|---|---:|
| 1 | TLS 1.3, both sides | `lib/tls.ore` | 904 |
| 1 | Symmetric: SHA-256, HMAC, HKDF, ChaCha20-Poly1305 | `lib/crypto.ore`, first half | 280 |
| 1 | AES-128-GCM | `lib/aes.ore` | 277 |
| 1 | X25519; P-256 signing and verifying | `lib/crypto.ore`, second half | 300 |
| 2 | Certificates, and TLS to any web server | `lib/x509.ore`, `lib/webtls.ore` | 606 |
| 2 | Verifying only: RSA, P-384, SHA-384 | `lib/rsa.ore`, `lib/p384.ore`, `lib/sha384.ore` | 522 |
| 3 | Permissions enforced by the kernel | `lib/rt.ore` from "lock-down", `lib/lock.ore` | 200 |
| 4 | The language's promises: memory, data races, permissions | `compiler/`, the rest of `lib/rt.ore` | 16,500 |
| 5 | The build from a seed of 226 bytes | `boot/`, `bootstrap.sh`, `tools/ore0_to_c.py` | 2,200 |

The language is small, and [SPEC.md](SPEC.md) is all of it. Two things help: every
function names its permissions in its first line, and everything that is not checked is inside `raw { }`. In the 2,900 lines of
parts 1 and 2 there are 15 such places: two in `crypto.ore`, nine in `tls.ore`, four in `webtls.ore`, none in the others.

## What it promises

The attacker controls the network completely, and on the server also the callers, or as a caller the server. They can measure
time over the network, and run programs on the same processor (shared caches).

1. **Secret and unchanged:** nobody reads or changes what is sent; a connection that was cut off is an error, not an end.
2. **The right server:** `secure_to` only accepts the holder of the pinned key. `secure_web` only accepts a chain to a trusted
   authority, for this name, at this time.
3. **No way back:** a stream whose handshake failed never carries anything unencrypted.
4. **Secrets do not show in time or addresses:** no branch, index or division depends on one.
5. **Broken input does no harm:** every length is checked; there is no memory to overwrite outside `raw`.
6. **A program does only what `main` declares**, on Linux even if an attacker runs code of their own in it.

**Not promised:** safety from an attacker who measures power or causes faults; safety from Spectre and its relatives; that every copy of a
secret is erased; hiding the length of messages; anything for programs that use `raw` or the permission `sys`.

## What it does, in short

- **TLS 1.3 only** (RFC 8446): X25519; ChaCha20-Poly1305 and AES-128-GCM, both with SHA-256; server keys on P-256. No TLS 1.2, no
  resumption, no early data, no client certificates, no compression. A server takes ChaCha20 whenever it is offered.
- **Numbers of records** count from 0 for each key and are never sent. An AES key is replaced after 2^23 records (`TLS_AES_MOST`); RFC 8446, 5.5, allows 2^24.5.
- **Random numbers** come from `getrandom` on Linux and the system's source elsewhere; in a bootable image from the processor
  (`RDRAND`, `RNDR`) directly. Without a source the handshake is refused.
- **P-256 signatures** take their one-time number from the key, the hash and fresh random bytes (RFC 6979 with extra input).
- **AES** has no tables: the S-box is computed as a circuit (Boyar and Peralta) on up to 512 blocks at once. GHASH uses whole-number products
  with gaps between the bits. Neither uses the AES instructions of the processor.
- **Certificates:** RSA from 2048 bits, P-256, P-384; SHA-256 and SHA-384. Chains up to 6 intermediates, at most 32
  signature checks. Name constraints and unknown critical extensions are refused.
- **Permissions:** before `main` starts, a seccomp filter allows only the system calls that its declared permissions need.

## What we tested

| Question | Test | Made by others |
|---|---|---|
| Right results? | `tests/tls/vectors.py`, `rsa.py`, `p384.py`: 3,895 + 40 + 624 cases on x86-64, and the first also on ARM64 and RISC-V | Project Wycheproof, OpenSSL |
| Does it speak TLS 1.3 like others? | `tests/tls/interop.py`: both directions, key changes, retries, 20 MB each way | OpenSSL, curl, Go, Node, Python, Chromium |
| Rude and broken handshakes | `tests/tls/tlsfuzzer.py`: 31 scripts with each cipher, over 5,000 cases. What may fail, and why, is listed in the file | tlsfuzzer |
| A side that knows the keys and lies | `tests/tls/hostile.py`: 26 kinds of lies with each cipher, random damage to messages and on the way | no |
| Certificates that must be refused | `tests/tls/x509.py`, `web.py`: each rule, and 3,000 damaged certificates | made with OpenSSL |
| Same steps for every secret | `tests/tls/constant.py`: every instruction and memory address, for four secrets and six operations | Valgrind |
| Slow or silent others | `tests/deadlines.py` | no |
| Permissions | `tests/lock.py`: each forbidden call is tried, and the filter is compared with a second list | no |
| The compiler | `tests/fuzz*.py`: random programs on all targets, compared with Python or with the compiler without its optimizer | no |
| The build | `tests/tamper.py`: planted changes must be noticed | no |

## Where we would look first

1. **The compiler may undo the care.** The sources have no branch on a secret, but what runs is what the optimizer made of them.
   `constant.py` looks at the machine code, but only for x86-64 with and without AVX2: Valgrind knows no AVX-512, and we have nothing like it for ARM64, RISC-V or
   WebAssembly. Four secrets for each operation are also few.
2. **Multiplication is assumed to take the same time for all numbers** (Poly1305, GHASH, X25519, P-256). That is not so on every small processor.
3. **The handshake as a whole:** `tls_server` and `tls_client`. Can any order of messages, retries, key changes and alerts skip
   a check, mix up the two directions, or use a key twice with the same number? Is the second hello compared enough with the first?
4. **X.509 was written from the standards.** Real certificates are stranger than ours. Look at names (wildcards, embedded
   zeros, addresses), dates, and DER that two readers understand differently.
5. **Copies of secrets.** Keys are wiped where we thought of it. The stack, saved registers and memory given back by a region are not.
6. **The time of a failure.** All failures to decrypt send the same alert, but padding is removed after decryption in a loop whose
   length is that of the padding.
7. **`raw` in `tls.ore`:** the state of a connection lives outside the checked memory (`tls_link`, `tls_call`, `tls_open`), shared by a reader and a writer behind two locks.

## Known gaps

- Revocation is not checked (no CRL, OCSP or Certificate Transparency).
- Names: no international names beyond their ASCII form (`xn--`).
- AES is slow, about 180 MB/s: somebody can choose it to cost a server five times the work of ChaCha20, and more than twenty times for tiny records.
- Windows, macOS and RISC-V: no kernel enforces the permissions on Windows and macOS. On RISC-V, encryption was only run in QEMU, on Windows only in Wine.
- One connection per core at a time, so a few slow callers can occupy a server until its time limits end them.
- A bootable image trusts `RDRAND` and `RNDR` alone.
- Programs carry no names or section table, so a disassembler cannot show which function it is in. If that holds you up, tell us: a list of
  addresses from the compiler is a small change.

## Trying things

```
./bootstrap.sh --cross                                  # the compiler from its seed, along two routes
tools/ore run tests/ok/aes.ore                          # one small program
python3 tests/tls/constant.py "x86_sse2 linux"          # needs valgrind
python3 tests/nightly.py crypto tls                     # fetches Wycheproof and tlsfuzzer, and runs them
tools/ore build -o echo tests/tls/echo.ore && ./echo 8443 server.pem      # a TLS server to attack
tools/ore build -o secret tests/tls/secret.ore          # every operation on secrets, and its machine code:
objdump -D -b binary -m i386:x86-64 secret
```

`server.pem` holds a P-256 key and its certificate: `openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes
-subj /CN=localhost -keyout key.pem -out crt.pem && cat key.pem crt.pem > server.pem`.

## What we would like to get

- For each finding: where, what an attacker gains, and an input or program that shows it. We add it to the tests.
- An opinion on the design, not only on lines: what you would leave out or do differently.
- A list of what you did **not** look at.
- The commit you reviewed, and your permission to publish the report. It will be linked here in full, also if it is unpleasant.

Please report findings as [SECURITY.md](../SECURITY.md) says, not as public issues.
