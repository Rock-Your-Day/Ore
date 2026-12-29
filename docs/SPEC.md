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
| `own stream` | an open file or connection with one owner |
| `stream@r` | a borrowed view of one, enough to read and write |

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

## Several cores

```ore
fn squares[a, b](out: [f32]@a, in_: [f32]@b)
  requires (len(out) == len(in_))
{
  let items: i64 = (len(out) + 999) / 1000;
  parallel i in 0..items split part: [f32]@p = out step 1000 {
    for j in 0..len(part) { let x: f32 = in_[(i * 1000) + j]; part[j] = x * x; }
  }
}
```

The body runs once per item, on any core and in any order; the block ends when all items are done.
`split NAME: [T]@REGION = SLICE step W` gives item `i` the elements from `i * W`, `W` of them (the last
item may get fewer). Several `split` clauses may follow each other. The range starts at `0`.

Data races cannot happen, and results do not depend on the number of cores:

- A body can write only to its split parts and to memory it allocates itself. Writing to anything else
  outside, also through a function it calls, is error 34. Everything outside can be read.
- Outside variables are copies: they cannot be assigned. Owned values cannot be used, only views of
  them borrowed before the block. `return` is not allowed.
- The items must cover each split slice exactly, and split memory must not be reachable another way: through
  another split, a view the body names, or a global that it or its callees name. This is checked
  when the block starts and stops the program otherwise.
- If items fail, the failure of the lowest item is reported. A block inside another runs on one core.
- To add up results, let each item write its own element and add them after the block.

Make items big enough to matter: starting a block costs about a microsecond. A body may use the
permissions of its function; the order of what it reads, prints or logs is then not fixed.
On bare machines a block runs on one core. Kernels cannot contain one.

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

Permissions: `read` (input, arguments), `write` (output), `file` (open, change or delete files), `net` (open
connections), `clock`, `sys` (other system calls). A function must list every permission that it or
anything it calls needs, so its first line shows all it can do. Using a stream that someone else
opened needs no permission: the stream parameter shows it.
`log(bytes)` (error output), `assert(condition)` and `exit(code)` need none.

## Built-in functions

| Call | Result |
|---|---|
| `read(0, buf)` / `write(1, buf)` | standard input and output: bytes transferred, 0 at the end, negative on error |
| `clock()` | nanoseconds; 0 on bare machines |
| `min max abs sqrt` | `min(a,b)` is exactly `a < b ? a : b`, also for floats and vectors |
| `bits(x)` `from_bits(i)` | the raw bits of an `f32` |
| `vload(a, i)` `vstore(v, a, i)` | `VL` elements from index `i` (last index of an array) |
| `splat(x)` `vsum(v)` | vector from one float; sum of a vector |
| `fma(a, b, c)` | `(a * b) + c`, rounded once |

Library: `print(slice)`, `print_int(i)`, `print_f32(x, places)`, `log_int(i)` are always present.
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

## Files and network

Build with `lib/io.ore`, and `lib/net.ore` for the network. Opening never stops the program: a stream that
failed to open is still a stream, must still be dropped, and everything done with it returns the
error. Errors are negative system numbers: -2 not found, -11 time limit, -13 not permitted, -17 exists,
-38 not on this target (bare machines have no files or network).

```ore
//+ lib/io.ore
//+ lib/net.ore
fn count_lines[p](path: [u8]@p) -> i64 uses file {
  let f: own stream = open_read(path);
  var lines: i64 = 0;
  region r {
    let buf: [u8]@r = new(r, [u8], 4096);
    borrow s: stream@b = f {                      // look at the stream without giving it up
      while true {
        let n: i64 = recv(s, buf);                // bytes read, 0 at the end, negative on error
        if n < 0 { lines = n; }
        if n <= 0 { break; }
        for i in 0..n { if buf[i] == '\n' { lines = lines + 1; } }
      }
    }
  }
  drop(f);                                        // closes it; forgetting this is an error
  return lines;
}
fn greet[c](to: stream@c) -> i64 { return send_all(to, "hello\n"); }
fn server() uses net, clock {
  let l: own stream = listen(ip(127, 0, 0, 1), 8080);
  borrow s: stream@b = l {
    parallel w in 0..4 {                          // up to four connections at once
      let c: own stream = accept(s, 5000);        // nothing done with it may take over 5000 ms
      borrow p: stream@q = c {
        let sent: i64 = greet(p);
        let _: i64 = finish(p, 1000);             // so that the answer arrives whole
      }
      drop(c);
    }
  }
  drop(l);
}
```

| `lib/io.ore` | |
|---|---|
| `open_read(path)` `open_write(path)` `open_append(path)` `open_new(path)` | `own stream`; `open_write` empties the file, `open_new` fails if it exists |
| `stream_error(s)` | 0, or why it did not open |
| `recv(s, buf)` `send(s, data)` | some bytes; returns how many |
| `recv_all(s, buf)` `send_all(s, data)` | until full or the end, returns how many; everything, returns 0 or the error |
| `file_size(s)` `seek(s, at)` `sync(s)` | `sync` waits for the disk |
| `save_file(path, data)` | replaces a file in one step |
| `remove_file(path)` `rename_file(from, to)` `make_dir(path)` | 0 or the error |
| `arg_count()` `arg(r, i)` | command line; argument 0 is the program |

| `lib/net.ore` | TCP over IPv4 |
|---|---|
| `connect(address, port, ms)` | `own stream`; `ms` limits this and every later step, 0 means no limit |
| `listen(address, port)` `accept(s, ms)` | `ip(127, 0, 0, 1)`: this machine only, `ip(0, 0, 0, 0)`: every network |
| `resolve(name)` `parse_ip(text)` `ip(a, b, c, d)` | an address, or a negative number |
| `finish(s, ms)` | call before dropping a connection after the last answer: stops sending and waits for the other side |
| `set_timeout(s, ms)` `local_port(s)` | |

Connections are not encrypted.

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
`syscall(n, ...)`, `outb`, `inb`, `to_stream(number)`, `stream_id(s)`, `atomic_add(address, v)`,
`atomic_swap(address, v)`, `pause()`, `entry(function)`, `invoke(address, i64, i64)`, `stack_top()`, and the
runtime's own names `rt_...` and `RT_...`. Nothing in it is checked. The runtime needs it; programs should not.
Search for `raw` to find every place where safety depends on review. For the rules of parallel blocks
`addr(a)` counts as a write to `a`; use `addr_ro(a)` for memory that is only read. `poke` is not seen at all.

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

33: the function returns nothing. 34: not allowed in a parallel block. While running: `trap: <reason> in <function> line <n>`, exit code 134.

## Reserved words

All type, statement, permission and built-in names above, plus `step in static true false result main
payload split`.
They cannot be used as names for anything else.
