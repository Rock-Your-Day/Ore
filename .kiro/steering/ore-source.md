---
inclusion: fileMatch
fileMatchPattern: "**/*.ore"
---

# Writing Ore

Read `docs/SPEC.md` before writing Ore. Do not infer syntax from C or Rust: types and permissions are explicit, mixed operators require parentheses, and there is no operator precedence.

Use `tools/ore run FILE.ore` for a quick check. Test programs in `tests/ok` record expected stdout in `//=` lines. Tests in `tests/bad` record the expected error or trap in `//!` lines. Library code may use the full language; `compiler/**/*.ore` is further restricted to Ore0.