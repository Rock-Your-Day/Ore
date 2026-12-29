# Ore language specification

Written to be pasted into an AI's context: everything needed to write correct Ore is here.
Ore is strict on purpose. There is one way to write each thing, every type is written out, and
the compiler refuses what it cannot prove or check. Every example below is compiled by the tests.

## Program

A program is a list of files, compiled as one. Files hold only these declarations:

```ore
const SIZE: i64 = 4 * 16;                 // i64, f32 or bool; computed at compile time
global TABLE: [f32: 2, 3] = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0];
global COUNTS: [i64: SIZE];               // starts as zeros
global TOTAL: i64;                        // plain variables also start as zero
struct Point { x: f32, y: f32, tag: u8 }

fn add(a: i64, b: i64) -> i64 { return a + b; }

fn main() -> i64 uses write {             // the program's entry; the result is the exit code
  print_int(add(2, 3)); print("\n");
  return 0;
}
```

Constants, globals and structs must appear before their use; functions may appear in any order.
Comments run from `//` to the end of the line; `//@name` on a file's first line names it in errors.
Build: `tools/ore build -o out FILE...`, run: `tools/ore run FILE...`.

## Types

| Type | Meaning |
|---|---|
| `i64` | the only integer value type; arithmetic wraps |
| `f32` | the only float value type, IEEE 754 single precision |
| `bool` | `true`, `false`; never mixes with integers |
| `vf32` | a vector of `VL` floats (16, 8 or 4 depending on the target) |
| `[T]@r` | slice: address and length of memory that lives in region `r` |
| `[T: d0, d1]@r` | array of fixed shape (1 to 4 constant dimensions) in region `r` |
| `own [T]` | heap block with one owner |
| `rc [T]` | heap block with counted owners |
| `region` | a region handle, only as a parameter |

`T` is `i64 i32 i8 u8 f32` or a struct. `i32 i8 u8` exist only in memory: loading widens to `i64`,
storing keeps the low bits. `bool` and `vf32` cannot be elements. No value converts by itself:
use `f32(i)` and `i64(x)` (truncates; also accepts `bool`).

## Statements

```ore
fn statements(n: i64) -> i64 {
  let a: i64 = n * 2;            // cannot be changed
  var b: i64 = 0;                // can be changed
  if a > 10 { b = 1; } else if a == 10 { b = 2; } else { b = 3; }
  while b < 100 { b = b * 3; if b == 27 { continue; } if b > 90 { break; } }
  for i in 0..n { b = b + i; }           // i = 0 .. n-1, cannot be changed
  for i in 0..n step 4 { b = b + i; }    // the step is a constant from 1 to 65536
  let _: i64 = statements2(b);           // results must be used; _ discards one
  return b;
}
fn statements2(x: i64) -> i64 { return x; }
```

Blocks always need braces. The type after `let`/`var` is required, and so is a starting value.
A local name cannot be reused inside its scope. Code that can never run is an error, and so is a
path that ends without the promised `return`. There is no `+=`, no `++`, no `else` value and no `?:`.

## Expressions

**There is no operator precedence.** One operator may repeat (`a + b + c`, left to right);
different operators need parentheses:

```ore
fn expressions(a: i64, b: i64, x: f32) -> bool {
  let c: i64 = (a * b) + 1;               // a * b + 1 is an error
  let d: i64 = ((a << 3) | (b & 7)) ^ -1; // a minus sign only goes before a number: write 0 - a
  let y: f32 = (x * 0.5) + 1.0e-3;        // floats need a digit on both sides of the point
  return ((c < d) && (y > 0.0)) || (a == 0xff);
}
```

Integers: `+ - * / % & | ^ << >>`. `/` and `%` round toward zero; dividing by zero stops the program;
`x / -1` wraps. Shifts use the low 6 bits of the count; `>>` keeps the sign, `lshr(a, n)` does not.
Floats and vectors: `+ - * /`. Comparisons: `== != < <= > >=`. `&&` and `||` evaluate the right side
only when needed; there is no `!`, compare with `== false`. Characters `'a'` are integers. Escapes in
characters and strings: `\n \r \t \0 \\ \' \"`.

Parentheses go around a whole operand: `if (a < b) && (c < d) { }`.

## Memory

Every slice and array type names the region its memory lives in, so a reference can never outlive
what it points to. A function takes region names in square brackets:

```ore
fn sum[r](a: [f32]@r) -> f32 {
  var s: f32 = 0.0;
  for i in 0..len(a) { s = s + a[i]; }      // no bounds check needed: i < len(a) is known
  return s;
}
fn evens(r: region, n: i64) -> [i64]@r {    // allocates in the caller's region
  let a: [i64]@r = new(r, [i64], n);        // new memory is always zero
  for i in 0..n { a[i] = i * 2; }
  return a;
}
fn regions() -> f32 {
  region r {                                 // everything in r is freed at the closing brace
    let v: [f32]@r = new(r, [f32], 100);
    let m: [f32: 4, 8]@r = new(r, [f32: 4, 8]);
    m[1, 2] = 3.0;
    let line: [f32: 8]@r = row(m, 1);        // one row
    let flatm: [f32]@r = flat(m);            // the same memory as a slice
    let part: [f32]@r = sub(v, 10, 20);      // elements 10 .. 29
    let shaped: [f32: 5, 4]@r = fix(part, [f32: 5, 4]);   // checked: 20 elements
    copy(sub(v, 0, 32), flatm);              // copy(to, from): lengths must match
    return sum(v) + (line[2] + shaped[0, 0]);
  }
}
global K: [f32: 16];
fn globals() -> f32 { return sum(flat(K)); }  // globals live in the region 'static'
```

`len(a)` is the element count of a slice or array. `bytes(a)` views any slice or array as `[u8]`.
Every index is checked, at compile time when possible, otherwise when it runs.
A slice parameter does not accept an array: write `flat(array)`.

`own` and `rc` blocks live until they are given up, and must be given up exactly once on every path:

```ore
fn make(n: i64) -> own [i64] {
  let a: own [i64] = new(own, [i64], n);
  borrow v: [i64]@b = a { v[0] = 7; }         // look inside; a cannot be dropped meanwhile
  return a;                                    // hands ownership to the caller
}
fn owners() -> i64 {
  let a: own [i64] = make(10);
  let s: rc [i64] = share(a);                  // a is gone, s owns the block
  let t: rc [i64] = clone(s);                  // a second owner
  drop(s);
  var x: i64 = 0;
  borrow v: [i64]@b = t { x = v[0]; }
  drop(t);                                     // the last owner frees the memory
  return x;
}
```

Choose: `region` for working memory, `own` for a result with one user, `rc` when several parts keep it.

Structs live in arrays only: `a[i].x`, `a[i].x = 1.0;`.

## Permissions and contracts

```ore
fn save[r](a: [u8]@r) uses write { print(a); }     // may write output
fn percent(x: i64, all: i64) -> i64
  requires ((all > 0) && (x >= 0))                  // checked at every call
  ensures (result >= 0)                             // checked at every return
{
  return (x * 100) / all;
}
```

Permissions: `read` (input), `write` (output), `clock`, `sys` (system calls). A function must list
every permission that it or anything it calls needs, so its first line shows all it can do.
`log(bytes)` (error output), `assert(condition)` and `exit(code)` need none.

## Built-in functions

| Call | Result |
|---|---|
| `read(0, buf)` / `write(1, buf)` | bytes transferred, 0 at the end, negative on error |
| `clock()` | nanoseconds; 0 on bare machines |
| `min max abs sqrt` | `min(a,b)` is exactly `a < b ? a : b`, also for floats and vectors |
| `bits(x)` `from_bits(i)` | the raw bits of an `f32` |
| `vload(a, i)` `vstore(v, a, i)` | `VL` elements from index `i` (last index of an array) |
| `splat(x)` `vsum(v)` | vector from one float; sum of a vector |
| `fma(a, b, c)` | `(a * b) + c`, rounded once |

Library: `print(slice)`, `print_int(i)`, `print_f32(x, places)` are always present.
`lib/math.ore`: `exp ln vexp softmax rng_next rng_f32`. `lib/linalg.ore`: `gemm gemm_ta gemm_tb gemv
transpose`. `lib/amx.ore`: `amx_on gemm_i8`.

Constants set by the target: `VL`; `ARCH` 0 x86, 1 arm64, 2 GPU; `OS` 0 Linux, 1 bare; `AMX` 0 or 1.
`if ARCH == 1 { }` costs nothing on other targets: the code is checked but not emitted.

```ore
fn dot[a, b](x: [f32]@a, y: [f32]@b) -> f32 requires (len(x) == len(y)) {
  var s: vf32 = splat(0.0);
  var i: i64 = 0;
  while (i + VL) <= len(x) { s = fma(vload(x, i), vload(y, i), s); i = i + VL; }
  var t: f32 = vsum(s);
  while i < len(x) { t = t + (x[i] * y[i]); i = i + 1; }
  return t;
}
```

## Kernels

A `kernel fn` runs once per work item. The first parameter is the item number; results go through
slices. On a CPU it is called like any function; with target `spirv` it becomes a GPU entry point.
Items run in any order and must not depend on each other's writes. Kernels may call functions, but
cannot use globals, strings, regions, `new` or recursion.

```ore
kernel fn scale[a, b](i: i64, out: [f32]@a, in_: [f32]@b, k: f32) { out[i] = in_[i] * k; }
fn on_cpu[a, b](out: [f32]@a, in_: [f32]@b) { for i in 0..len(out) { scale(i, out, in_, 2.0); } }
```

## Program data

`global W: [f32: 1000] = payload;` maps data appended to the program file: `tools/ore build -p FILE`.
The file must have exactly the declared size.

## Unchecked code

`raw { }` allows `peek(T, address)`, `poke(T, address, v)`, `addr(a)`, `forge([T]@r, address, n)`,
`syscall(n, ...)`, `outb`, `inb`. Nothing in it is checked. The runtime needs it; programs should not.
Search for `raw` to find every place where safety depends on review.

## Errors

`file:line: E<n> message near 'token'`; the compiler stops at the first one.

| | | | |
|---|---|---|---|
| 1 unexpected token | 9 borrowed | 17 code after return | 25 result not used |
| 2 unknown name | 10 must be given up | 18 missing return | 26 break outside loop |
| 3 already defined | 11 branches disagree on ownership | 19 index always out of bounds | 27 read-only |
| 4 wrong type | 12 permission missing | 20 condition is not `bool` | 28 no `main` |
| 5 constant needed | 13 only in `raw` | 21 parentheses needed | 29 not on this target |
| 6 cannot assign | 14 cannot be indexed | 22 compiler limit | 30 bad step |
| 7 region out of scope | 15 no such field | 23 bad character | 31 constant divided by zero |
| 8 already moved | 16 wrong number of arguments | 24 bad number | 32 owned values need `let` |

33: the function returns nothing. While running: `trap: <reason> in <function> line <n>`, exit code 134.

## Reserved words

All type, statement and built-in names above, plus `step in static true false result main payload`.
They cannot be used as names for anything else.
