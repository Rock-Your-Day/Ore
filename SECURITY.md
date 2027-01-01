# Security

Ore is new. Its safety guarantees, encryption and certificate checks have had **no outside review**. Do not rely on them for
anything that matters yet.
If you review such things for a living, [docs/REVIEW.md](docs/REVIEW.md) says what there is, what was tested, and where to look first.

## Reporting a problem

Please do not open a public issue for a security problem. Use **Security → Report a vulnerability** on this repository, which
only the maintainers can see. Say what you did, what happened, and on which target.

These are security problems:

- a program that does something its `main` does not declare;
- memory that can be misused without `raw { }`, or a data race in a `parallel` block;
- a compiled program that does something other than its source says;
- TLS or certificate checks that accept what they must not, or hand out bytes that were never sent;
- secrets that can be learned from timing or memory access.

There is no bounty and no promised time of answer.
