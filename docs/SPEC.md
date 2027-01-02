# Ore language specification

Written to be pasted into an AI's context: everything needed to write correct Ore is here.
Ore is strict on purpose. There is one way to write each thing, every type is written out, and
the compiler refuses what it cannot prove or check. Every example below is compiled by the tests.

## A complete program

```ore
use text, sort, map;                      // library files; always at the top
struct Star@r { name: [u8]@r, x: f64, y: f64 }
fn dist[r](s: Star@r) -> f64 { return sqrt((s.x * s.x) + (s.y * s.y)); }
fn nearer[a, b](s: Star@a, t: Star@b) -> bool { return dist(s) < dist(t); }
// Input lines: NAME X Y. Prints the stars from near to far, then how many share each distance in whole units.
fn main() -> i64 uses read, write {       // the entry; its result is the exit code
  region r {                              // memory made in r is freed at the closing brace
    let in_: Reader@r = input(r);
    let stars: list [Star@r]@r = new(r, list [Star@r]);
    while true {
      match next_word(in_) {
        None { break; }
        Some(name) {
          let x: f64 = f64_or(word_or(in_, ""), 0.0);
          push(stars, Star(name, x, f64_or(word_or(in_, ""), 0.0)));
        }
      }
    }
    sort(stars, nearer);
    let shells: Map[i64, i64]@r = new_map[i64, i64](r);
    let out: list [u8]@r = new(r, list [u8]);        // collect the output, print it once
    for i in 0..len(stars) {
      let d: f64 = dist(stars[i]);
      append(out, stars[i].name); push(out, ' '); add_f64(out, d, 3); push(out, '\n');
      put(shells, i64(d), get_or(shells, i64(d), 0) + 1);
    }
    for i in 0..size(shells) { add_int(out, key_at(shells, i)); append(out, ": "); add_int(out, value_at(shells, i)); push(out, '\n'); }
    print(out);
  }
  return 0;
}
```

Use `tools/ore run FILE...` to compile and run a program. Arguments go after `--`. The command returns
the program's exit status and removes its temporary executable. Give `run` an explicit `-o OUT` to keep
the executable, or use `tools/ore build -o OUT FILE...` to build it without running it.

## Declarations

```ore
const SIZE: i64 = 4 * 16;                 // computed when compiling: i64, f32, f64, bool or text
const NAME: [u8]@static = "ore";
global TABLE: [f32: 2, 3] = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0];
global DAYS: [[u8]@static: 3] = ["Mon", "Tue", "Wed"];
global COUNTS: [i64: SIZE];               // without a value everything starts as zero, false, 0.0
global TOTAL: i64 = 5;                    // functions can change globals: TOTAL = TOTAL + 1;
struct Point { x: f64, y: f64, name: i64 }
enum Shape { Circle(f64), Box(f64, f64), Empty }
fn area(s: Shape) -> f64 {
  match s {
    Circle(r) { return (3.14159 * r) * r; }
    Box(w, h) { return w * h; }
    Empty { return 0.0; }
  }
}
```

Constants, globals, structs and enums must appear before their use; functions may appear in any
order. Comments run from `//` to the end of the line. A list of values `[1, 2, 3]` can only start a
global; there are no array literals elsewhere. Text literals are `[u8]@static`, all on one line.

## Types

| Type | Meaning |
|---|---|
| `i64` | the only integer value type; arithmetic wraps around |
| `f64` `f32` | floats, IEEE 754 double and single precision |
| `bool` | `true`, `false`; never mixes with integers |
| `[T]@r` | slice: a view of elements that live in region `r`; text is `[u8]@r` |
| `[T: d0, d1]@r` | array of fixed shape (1 to 4 constant dimensions) in region `r` |
| `list [T]@r` | grows; lives in region `r` |
| `Point` `Shape` `Entry@r` | your structs and enums; with `@r` if they were declared with `@r` |
| `Option[T]` | `Option.Some(x)` or `Option.None`; built in. Write `Option[[u8]@r]@r` when `T` is a reference |
| `vf32` | a vector of `VL` f32 (16, 8, 4 or 1 depending on the target) |
| `own [T]` `rc [T]` | heap block with one owner, with counted owners |
| `region` | a region handle, only as a parameter |
| `own stream` `stream@r` | an open file or connection with one owner; a borrowed view of one |
| `fn(T, U) -> V` | a function, only as a parameter |

`i32 u32 i8 u8` exist only as elements and fields: reading gives an `i64`, storing keeps the low bits.
So `s[0]` of a text is an `i64`, and a parameter for one character has type `i64`.
Nothing converts by itself: `f64(i)`, `f32(x)`, `i64(x)` (cuts off the fraction; too large gives the
largest or smallest `i64`, "not a number" gives 0; also takes a `bool` and enums without values). A number with a point or exponent (`2.5`, `1e-3`) is a float of the type needed;
`5` is always an `i64`, so write `let x: f64 = 5.0;`. Numbers are exactly rounded; out of range, or with more than 32
digits that count, they are an error.

## Statements

```ore
fn statements(n: i64) -> i64 {
  let a: i64 = n * 2;            // cannot be changed; the type is always written
  var b: i64 = 0;                // can be changed; a starting value is always needed
  if a > 10 { b = 1; } else if a == 10 { b = 2; } else { b = 3; }
  while b < 100 { b = b * 3; if b == 27 { continue; } if b > 90 { break; } }
  for i in 0..n { b = b + i; }           // 0 .. n-1; nothing happens if the end is not above the start
  for i in 0..n step 4 { b = b + i; }    // the step is a constant from 1 to 65536; no counting down
  let _: i64 = double(b);                // a result must be used; _ throws it away, as often as needed
  match b % 5 {
    0, 1 { return 1; }
    2 { b = 7; }
    else { }                             // needed unless every case is listed
  }
  return b;
}
fn double(x: i64) -> i64 { return x * 2; }
```

- Blocks always need braces. There is no `+=`, no `++`, no `?:` and no `if` as a value.
- Parameters and loop variables cannot be changed: copy them into a `var`.
- A `for` loop stops when the next step would reach or pass the end, even if that step would overflow `i64`.
- A name cannot be declared again while the first one is in scope, not even in an inner block. A local
  may have the name of a function; `name(` still calls the function.
- Code that can never run is an error, and so is a path that ends without the promised `return`.
- `match` works on enums, integers and characters, not on text or floats. Each case is `Name(a, b) { }`,
  without the enum's name; every case must be covered. `break` and `continue` in it act on the loop around it.
- Unused locals and permissions are allowed. `return;` leaves a function without a result.

## Expressions

**There is no operator precedence.** One operator may repeat (`a + b + c`, left to right);
different operators need parentheses:

```ore
fn expressions(a: i64, b: i64, x: f64) -> bool {
  let c: i64 = (a * b) + 1;               // a * b + 1 is an error
  let d: i64 = ((a << 3) | (b & 7)) ^ -a;
  let y: f64 = (x * 0.5) + 1e-3;
  return ((c < d) && !(y > 0.0)) || (a == 0xff);
}
```

Integers: `+ - * / % & | ^ << >>`. `/` and `%` round toward zero (`-7 / 2` is `-3`, `-7 % 2` is `-1`);
dividing by zero stops the program. Shifts use the low 6 bits of the count; `>>` keeps the sign,
`lshr(a, n)` does not. Floats: `+ - * /`. Comparisons: `== != < <= > >=`. `&&` and `||` evaluate the right
side only when needed. `-` and `!` before a value bind to that value alone: `-a + b` is `(-a) + b`,
`!f(x) && y` is `(!f(x)) && y`. Characters `'a'` are integers. Escapes: `\n \r \t \0 \\ \' \"`.

`==` compares numbers, bools and enums without values. For text, structs and other enums use
`equal(a, b)`; it compares content. Order of texts: `compare(a, b)` in `use text`.

## Memory

Every slice, array and list type names the region its memory lives in, so a reference can never
outlive what it points to. Region names used in a function's parameters go in square brackets:

```ore
fn sum[r](a: [i64]@r) -> i64 {              // works for memory in any region
  var s: i64 = 0;
  for i in 0..len(a) { s = s + a[i]; }
  return s;
}
fn evens(r: region, n: i64) -> [i64]@r {    // makes its result in the caller's region
  let a: [i64]@r = new(r, [i64], n);        // new memory is always zero; any size from 0
  for i in 0..n { a[i] = i * 2; }
  return a;
}
fn longer[a, b](x: [u8]@a, y: [u8]@b) -> bool { return len(x) > len(y); }  // two regions: either text may be anywhere
global K: [i64: 16];
fn regions() -> i64 {
  region r {
    let v: [i64]@r = evens(r, 100);
    let part1: [i64]@r = sub(v, 10, 20);     // 20 elements from index 10: start and LENGTH; no copy
    let grid: [i64: 4, 8]@r = new(r, [i64: 4, 8]);        // the shape must be constant
    grid[1, 2] = 3;
    let line: [i64: 8]@r = row(grid, 1);     // one row, no copy
    let any: [[i64]@r]@r = new(r, [[i64]@r], 5);          // rows of any size: a slice of slices
    for i in 0..5 { any[i] = new(r, [i64], i + 1); }
    any[4][2] = 7;
    copy(sub(v, 0, 32), flat(grid));         // copy(to, from): lengths must match; flat drops the shape
    return (sum(v) + sum(part1)) + ((sum(line) + sum(K)) + any[4][2]);
  }
}
fn list_use() -> i64 {
  region r {
    let l: list [i64]@r = new(r, list [i64]);              // empty
    push(l, 5); push(l, 6);
    append(l, K);                            // all elements of a slice, array or list
    l[0] = l[1] + len(l);
    let last: i64 = pop(l);                  // stops the program if the list is empty
    resize(l, 100);                          // new elements are zero; resize(l, 0) empties
    let now: [i64]@r = flat(l);              // a view of what it holds now
    return sum(l) + (last + len(now));       // lists and one-dimensional arrays pass as slices
  }
}
```

- `new(r, ...)` needs the handle `r`: from `region r { }` or a parameter `r: region`.
- `len(a)` is the number of elements. Every index is checked; a wrong one stops the program.
- A slice, list or array passed to a function is shared, not copied: the function can change its elements.
  Structs and enums are values: they are copied.
- Globals and literals live in the region `static`; literals cannot be changed. A literal, or any `[u8]@static`, can be
  stored, returned or passed wherever a `[u8]@r` is wanted: it outlives every region.
- A list cannot be an element of a slice, list or array. Use slices there (`flat(l)`), or keep a list in a
  struct that is only held in variables.
- `region` blocks inside a loop free their memory on every turn. Returning out of one is allowed if the
  result does not live in it.
- `bytes(a)` views numbers as `[u8]`; `fix(slice, [T: 5, 4])` gives a slice a shape (the size is checked).

### Structs and enums

```ore
struct Node { value: i64, next: i64 }                      // links are indexes into a list; -1 for none
struct Text@r { name: [u8]@r, parts: list [i64]@r }        // holds references: declare @r, use it inside
enum Tree@r { Leaf(i64), Fork([Tree@r]@r) }                // recursive through a slice
fn build(r: region) -> i64 {
  var n: Node = Node(5, -1);                 // all fields, in order, without names
  n.value = 6;                               // needs var; elements can always be changed
  let nodes: list [Node]@r = new(r, list [Node]);
  push(nodes, n);
  nodes[0].next = 3;
  let kids: [Tree@r]@r = new(r, [Tree@r], 2);
  kids[0] = Tree.Leaf(1);                    // cases are made with the enum's name
  let t: Tree@r = Tree.Fork(kids);
  let x: Text@r = Text("abc", new(r, list [i64]));
  push(x.parts, 1);
  return total(t) + (nodes[0].next + len(x.parts));
}
fn total[r](t: Tree@r) -> i64 {
  match t {
    Leaf(v) { return v; }
    Fork(kids) { var s: i64 = 0; for i in 0..len(kids) { s = s + total(kids[i]); } return s; }
  }
}
```

A new array of enums starts with the first case. A struct cannot contain a fixed array: use a slice.

### Generic code and functions as arguments

```ore
struct Pair[A: type, B: type] { first: A, second: B }      // at most two types
fn largest[T: type, r](a: [T]@r, before: fn(T, T) -> bool) -> Option[T]@r {
  if len(a) == 0 { return Option.None; }     // the type comes from let, var, assignment or return
  var best: T = a[0];
  for i in 1..len(a) { if before(best, a[i]) { best = a[i]; } }
  return Option.Some(best);
}
fn less(a: i64, b: i64) -> bool { return a < b; }
fn use_generic[r](a: [i64]@r) -> i64 {
  let p: Pair[i64, bool] = Pair(1, true);
  match largest(a, less) { Some(v) { return v + p.first; } None { return -1; } }
}
```

Types come from the arguments; if they cannot, name them: `new_map[i64, f64](r)`. A function argument is the
name of a declared function; there are no function values in variables and no closures: pass what it
needs as another argument.

### Owners

`own` and `rc` blocks are not tied to a region. They must be given up exactly once on every path:

```ore
fn make(n: i64) -> own [i64] {
  let a: own [i64] = new(own, [i64], n);
  borrow v: [i64]@b = a { v[0] = 7; }        // look inside; a cannot be dropped meanwhile
  return a;                                  // hands ownership to the caller
}
fn owners() -> i64 {
  let a: own [i64] = make(10);
  let s: rc [i64] = share(a);                // a is gone, s owns the block
  let t: rc [i64] = clone(s);                // a second owner
  drop(s);
  var x: i64 = 0;
  borrow v: [i64]@b = t { x = v[0]; }
  drop(t);                                   // the last owner frees the memory
  return x;
}
```

Use regions unless memory must live for a time that no block describes.

## Permissions and contracts

```ore
fn save[r](a: [u8]@r) uses write { print(a); }      // may write output; several: uses read, write
fn percent(x: i64, all: i64) -> i64
  requires ((all > 0) && (x >= 0))                  // checked at every call
  ensures (result >= 0)                             // checked at every return
{
  return (x * 100) / all;
}
```

Permissions: `read` (standard input, arguments, environment variables), `write` (standard output), `file` (open, change or delete
files), `net` (connections), `clock`, `sys` (any system call). A function must list every permission that it or
anything it calls needs, so its first line shows all it can do. Using a stream that someone else
opened needs no permission: the stream parameter shows it. `log(text)` (error output), `assert(condition)`
and `exit(code)` need none.

Before `main` starts, a program on Linux gives up every system call that the permissions of `main` do not
need; the kernel ends it if it ever tries one. `main` with `sys` is not limited. A WebAssembly program does not even
import what it may not use, so the host can see and refuse it. On Windows the list of imported functions shows the same,
but the system does not enforce it. `use lock` adds
`limit_files(readable, writable)` (directories separated by `:`;
files can be opened and folders listed only in these), `limit_ports(listening, calling)`
(such as `"80:443"`), both 0 or an error, and `locked()`.

## Built-in functions

| Call | Result |
|---|---|
| `min(a, b)` `max` `abs(x)` `sqrt(x)` | numbers of one type; `sqrt` floats only |
| `equal(a, b)` `hash(a)` | content of numbers, text, structs and enums; `hash` differs from run to run |
| `len copy sub row fix flat bytes new push pop append resize` | see Memory |
| `read(0, buf)` `write(1, buf)` | raw input and output: bytes moved, 0 at the end, negative on error; a call that was only interrupted is repeated |
| `clock()` | nanoseconds since some start; needs `clock`. For the time of day there is `now()` of `use date` |
| `bits(x)` `from_bits(i)` `from_bits64(i)` | the raw bits of a float; back to `f32`, to `f64`. Which bits a calculated "not a number" has depends on the processor; everything else is the same everywhere |
| `lshr(a, n)` `mulhi(a, b)` | shift right, zeros come in; the high 64 bits of the 128-bit product of two numbers without a sign |
| `trailing_zeros(x)` `leading_zeros(x)` `count_ones(x)` | bits of an i64: zeros below the lowest 1 and above the highest 1 (64 if there is none), number of ones |
| `same(f, g)` | whether two names or function parameters are the same function; known when compiling |
| `fma(a, b, c)` | `(a * b) + c`, rounded once on every target; slow on `x86_sse2` and WebAssembly, which have no instruction for it. `(a * b) + c` itself is always rounded twice |
| `vload(a, i)` `vstore(v, a, i)` `splat(x)` `vsum(v)` | vectors of `VL` f32; `vload` from i32 converts the numbers |
| `vdot(w, i, x, j, n)` | adds products of bytes, `w` [i8] and `x` [u8]: lane k is the sum over g < n, m < 4 of `w[i + (4 * VL * g) + (4 * k) + m] * x[j + (4 * g) + m]`, as f32; n is a constant |
| `vaddi(a, b)` `vxor(a, b)` `vand(a, b)` `vrotl(a, n)` | the lanes as 32-bit integers; n is a constant from 1 to 31 |

Always present: `print(text)`, `print_int(i)`, `print_bool(b)`, `print_f64(x, places)`, `print_f32(x, places)`
(exactly rounded for f64, a tie to the even digit), `add_f64(l, x, places)`, `log_int(i)`, `Option`.
Your own function may have the name of a built-in or library one; it then replaces it in your files only.

**When standard input or output fails**, a program that cannot look at the error stops:
- `print` and the others that write with it (`print_int`, `print_f64`, ...) end with
  `trap: cannot write to standard output: error -28` (here: the disk is full) and exit code 134, so that a part of the
  output never passes for all of it. It is said once, also when several cores meet it.
- A reader that has left, as in `program | head -1`, ends the program without a message: by the system's signal `SIGPIPE`,
  or, where that is ignored or does not exist, with exit code 141.
- `read_all` and `input` end with `trap: cannot read standard input: error -21` (here: it is a folder). Only the end of
  the input is its end.

`read` and `write` give the error to the program, which has to look at it.
## Library

Functions that make something take the region first. `l` is a `list [u8]` that text is added to.

| `use text` | |
|---|---|
| `starts(t, with)` `ends(t, with)` `compare(a, b)` | bool, bool, -1/0/1; `text_before` for `sort` |
| `find(t, what, from)` `find_byte(t, c, from)` | position or -1 |
| `part(t, from, to)` | from `from` up to, not including, `to`; both are moved into the text |
| `trim(t)` `chomp(t)` | without spaces around it; without a `\r` at the end |
| `split(r, t, c)` `words(r, t)` `lines(r, t)` | `list [[u8]@a]@r` of views into `t`; `split` keeps empty pieces; lines come without `\r\n`, and a line end at the end starts no new line |
| `copied(r, slice)` | a copy in region `r` |
| `is_space is_digit is_letter lower upper` | of one character (`i64`); ASCII only; tabs and line ends are space |
| `to_int(t)` `to_f64(t)` | `Option[i64]`, `Option[f64]`; the whole text must be the number; a sign in front is fine, and `5` is an f64 too |
| `int_or(t, other)` `f64_or(t, other)` | the number, or `other` |
| `add_int(l, i)` `add_int_wide(l, i, width, fill)` `add_hex(l, i, digits)` | `add_int_wide(l, 7, 3, '0')` adds `007`; hex in lower case |
| `add_text_wide(l, t, width)` `add_number(l, x)` | spaces behind; the shortest digits that read back as the same f64 |
| `read_all(r)` | all standard input, a `[u8]@r`; the program stops if reading fails |
| `input(r)` `reader(r, text)` | a `Reader@r` that moves through the text |
| `next_line(in_)` `next_word(in_)` `next_int(in_)` `at_end(in_)` | `Option`; `None` at the end; words skip spaces and line ends; `next_int` gives `None` for a word that is no number |
| `line_or(in_, "")` `word_or(in_, "")` `next_int_or(in_, 0)` | the same without `Option` |

| `use sort` | |
|---|---|
| `sort(a, before)` | stable; `before(x, y)` says whether x comes first. `up down` (i64) `up64 down64` (f64) `text_before` |
| `reverse(a)` `position(a, v, before)` | first index in sorted `a` where `v` could go |
| `heap_push(l, v, before)` `heap_pop(l, before)` | a list as priority queue; pop gives the first `T`; on an empty list it stops the program |

| `use map` | keys: numbers, bools, text or structs of these; entries keep the order they were added in |
|---|---|
| `new_map[K, V](r)` | `Map[K, V]@r` |
| `put(m, k, v)` `get(m, k)` `get_or(m, k, other)` | `put` replaces what was there; `get` gives an `Option` |
| `add_to(m, k, n)` | for `Map[K, i64]`: adds n to the value of k, which starts at 0. The way to count things |
| `has(m, k)` `remove(m, k)` | bool: whether it was there; the last entry takes the place of the removed one |
| `size(m)` `key_at(m, i)` `value_at(m, i)` | entries 0 .. size-1 |

Text keys must live in the region of the map: `put(m, copied(r, k), v)` for others. A set is a `Map[K, bool]`.

| `use math` | |
|---|---|
| `exp64 ln64 sin64 cos64 tan64 atan64 atan2 pow64 floor ceil round` `PI` | f64 |
| `exp ln softmax` | f32 |
| `rng_next(s)` | next random state from a state that is not 0; `rng_f32(s)`: that state as 0.0 .. 1.0 |

| `use date` | UTC only; see below |
|---|---|
| `now()` | seconds since 1970-01-01T00:00:00Z by the system's clock; needs `clock`; -38 on bare machines |
| `date_of(s)` | `Date { year month day hour minute second weekday }` of any `i64` of seconds; weekday 1 is Monday, 7 Sunday |
| `seconds_of(year, month, day, hour, minute, second)` | `Option[i64]`; `None` if there is no such moment, or the year is beyond ±1000000000 |
| `month_days(year, month)` | 28 to 31 |
| `add_date(l, s)` `add_http_date(l, s)` | add `2027-01-31T09:30:00Z` (RFC 3339) or `Sun, 31 Jan 2027 09:30:00 GMT` (HTTP); `s` in the years 0000 to 9999, which `DATE_FIRST` and `DATE_LAST` bound |
| `parse_date(t)` `parse_http_date(t)` | `Option[i64]`: the seconds, from exactly these two forms |
```ore
use date;
fn year_of[t](sent: [u8]@t) -> i64 {                 // "2027-01-31T09:30:00Z" gives 2027
  match parse_date(sent) {
    Some(s) { return date_of(s).year; }
    None { return -1; }
  }
}
fn age(sent: i64) -> i64 uses clock { return now() - sent; }    // in seconds
```
- There are no time zones: everything is UTC. There are no leap seconds: every day has 86400 seconds, and second 60 is
  refused. The calendar is the Gregorian one, also for years before it was used.
- Reading refuses what is not a real date, such as 30 February, and an HTTP date with the wrong day of the week. It takes
  the two forms exactly as written: other spellings that RFC 3339 allows (fractions of a second, offsets such as `+00:00`,
  small letters) and the two older forms of HTTP give `None`.

`use json`: `parse_json(r, text)` gives `Option[Json@r]@r` with
`enum Json@r { Null, Bool(bool), Number(f64), Text([u8]@r), Array([Json@r]@r), Object([[u8]@r]@r, [Json@r]@r) }`;
`field(j, name)` `item(j, i)` `count_of(j)` `text_of(j)` `number_of(j, other)` `is_true(j)` `is_null(j)` never fail: what
is missing is `Json.Null`, `""`, 0; `add_json(l, j)` `add_quoted(l, text)` write.

`use unicode` (UTF-8): `char_at(t, i)` `char_size(t, i)` the character that starts at `t[i]` (-1 if none does) and its bytes;
`char_kind(c)` 1 letter, 2 number, 3 space, 0 other; `char_cut(t)` bytes at the end that are an incomplete character.

`use linalg`: `gemm(c, a, b, m, k, n)` adds a times b to c, on all cores; `gemm_ta gemm_tb gemv transpose`.
`use amx`: `amx_on gemm_i8`.

## Files and network

Opening never stops the program: a stream that failed to open is still a stream, must still be dropped,
and everything done with it returns the error. Errors are negative system numbers: -2 not found, -11 time
limit, -13 not permitted, -17 exists, -38 not on this target.

```ore
use net;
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

| `use io` | |
|---|---|
| `open_read(path)` `open_write(path)` `open_append(path)` `open_new(path)` | `own stream`; `open_write` empties the file, `open_new` fails if it exists |
| `stream_error(s)` | 0, or why it did not open |
| `recv(s, buf)` `send(s, data)` | some bytes; returns how many |
| `recv_all(s, buf)` `send_all(s, data)` | until full or the end, returns how many; everything, returns 0 or the error |
| `file_size(s)` `seek(s, at)` `sync(s)` | `sync` waits for the disk |
| `save_file(path, data)` | replaces the file in one step using a new temporary file in the same directory, and keeps who may use it, see below. Returns 0 or the error |
| `remove_file(path)` `rename_file(from, to)` `make_dir(path)` | 0 or the error |
| `list_dir(r, path)` | `Dir@r`: the names in a folder, see below |
| `arg_count()` `arg(r, i)` | command line; argument 0 is the program |
| `env(r, name)` | `Option[[u8]@r]@r`: an environment variable, see below |
`save_file` keeps the permissions (`rwx` for user, group and others), the user and the group of a file that it replaces; a
link is replaced by a file with the permissions of the one it led to. A new file gets `rw-r--r--`, less what the umask takes
away. Nobody gains by the new file: until it has the permissions of the old one, only its user can read it, and where the
system does not allow to keep the group, only what both the group and everybody could do stays. Other rules, such as access
lists, are not kept. On Windows a file has the rules of its folder, also after `save_file`; WebAssembly has no permissions.

`list_dir(r, path)` needs `file` and gives a `Dir@r` with `error` and `entries`. Each entry has a `name` and a `kind`, which is
`FileKind.File`, `FileKind.Folder` or `FileKind.Other` (a link, a pipe, a device). `.` and `..` are left out. The entries are
sorted by the bytes of their names, so every system gives the same order.
```ore
use io;
fn count_folders[p](path: [u8]@p) -> i64 uses file {
  var n: i64 = 0;
  region r {
    let d: Dir@r = list_dir(r, path);
    for i in 0..len(d.entries) { if d.entries[i].kind == FileKind.Folder { n = n + 1; } }
    if d.error < 0 { n = d.error; }
  }
  return n;
}
```
- `error` is 0, or why there is no list, and then there are no entries: -2 not found, -20 not a folder, -13 not permitted,
  -38 on bare machines, which have no folders.
- A link in the folder is `Other`. A path that is a link to a folder lists that folder.
- When others change a folder while it is listed, what stays in it is there once; what they add, rename or remove may or may not be.
- Names are bytes, and on Linux need not be text. On Windows they are given in UTF-8; a name that is not valid UTF-16 comes
  with U+FFFD in it and cannot be opened by that name.
- WebAssembly: a folder whose names take more than about 8 MB is -22.
- With `use lock`, `limit_files` also limits listing: only the folders named, and those in them, can be listed.

`env(r, name)` needs `read` and gives the value of an environment variable: `None` if it is not set, so a variable that is set
to nothing is `Some` of an empty text.
```ore
use io;
fn token(r: region) -> [u8]@r uses read {
  match env(r, "GITHUB_TOKEN") { Some(v) { return v; } None { return ""; } }
}
```
- A name that is empty or has `=` or a zero byte in it is never set.
- On Windows the ASCII letters of a name may be capital or small; everywhere else the name must be written as it is.
- Bare machines have no environment: always `None`. A WebAssembly program sees what its host gives it; `tools/wasm.mjs`
  gives the environment of Node, and in a browser the `env` that you pass.
| `use net` | TCP over IPv4 |
|---|---|
| `connect(address, port, ms)` | `own stream`; `ms` limits this and every later step, 0 means no limit |
| `listen(address, port)` `accept(s, ms)` | `ip(127, 0, 0, 1)`: this machine only, `ip(0, 0, 0, 0)`: every network |
| `resolve(name)` `parse_ip(text)` `ip(a, b, c, d)` | an address, or a negative number |
| `wait_data(s, grace, ms)` | bool: something to receive, or the end, has arrived. Waits `ms` at most, and only `grace` ms while other connections wait for a free core |
| `finish(s, ms)` | call before dropping a connection after the last answer: stops sending and waits for the other side |
| `set_timeout(s, ms)` `local_port(s)` `others_wait(s)` | the limit is for each `recv` and `send`; the last: bool, whether callers wait to be accepted; `s` is any connection |
| `set_deadline(s, at)` | call it before every `recv` and `send`: together they end when `clock()` reaches `at` (then -11), however slowly the other side sends or reads; also inside an encrypted record |

`use http`: `serve_requests(stream, limit, seconds, with, answer)` answers the requests of one connection with your
`fn answer[s, q](r: region, to: stream@s, q: Request@q, with: C) -> bool`; a request must arrive within `seconds`, also if it comes one byte at a time; after 20 ms it ends a connection that is busy if others wait; `Request` has `method path query head body keep`;
`add_reply(l, status, kind, body, keep)`, `header(q.head, "name")`. `q.path` and `q.query` are as they were sent:
`url_decoded(r, text)` and `query_value(r, q.query, "name")` give `Option[[u8]@r]@r` without the percent signs, `None` if they
are not well formed and `Some("")` if the query has no such name. See `examples/http.ore` and `examples/store`.
- To `HEAD`, send the same as to `GET`: the connection takes only the head of what `answer` sends, up to its first empty line.
- What two servers could read in different ways is refused with 400 before `answer` sees it: a line that does not end with
  `\r\n`, a control character in a value (a tab is allowed), a character that names cannot have, such as a space before the
  colon, two lengths, two `Host`, one that is no host, and in HTTP/1.1 none. `Transfer-Encoding` in a request is 501.

`use http_client` has the other direction, one request per call:
```ore
use io, net, http, http_client, webtls;
fn calls(r: region) uses file, net, clock {
  let trust: Trust@r = trust_system(r);
  let a: HttpResponse@r = https_get(r, "example.org", 443, "/data", trust, 10000, 1048576);
  let b: HttpResponse@r = https_request(r, "POST", "example.org", 443, "/items",
      "Content-Type: application/json\r\nAuthorization: Bearer TOKEN\r\n", "{\"name\":\"x\"}", trust, 10000, 1048576);
  let c: HttpResponse@r = http_request(r, "DELETE", "example.org", 80, "/items/1", "", "", 10000, 1048576);
  let d: HttpResponse@r = http_get(r, "example.org", 80, "/data", 10000, 1048576);
}
```
| Call | What it does |
|---|---|
| `https_request(r, method, host, port, path, headers, body, trust, ms, limit)` | any method over TLS, certificates checked against `trust` |
| `https_get(r, host, port, path, trust, ms, limit)` | `GET` of the same |
| `https_get_pinned(r, host, port, path, pin, ms, limit)` | `GET` from the one server whose public key has this SHA-256 pin, base64 as for `curl --pinnedpubkey sha256//PIN` |
| `http_request(r, method, host, port, path, headers, body, ms, limit)` `http_get(r, host, port, path, ms, limit)` | plain HTTP, for a network you trust |
- `method` is `GET`, `HEAD`, `POST`, `PUT`, `PATCH` or `DELETE`. `path` starts with `/` and includes the query. `ms` limits
  the whole request, from looking up the name to the last byte of the answer, however slow the other side is: then `error`
  is -11. 0 means no limit. `limit` is for the body of the answer after chunk decoding.
- `headers` is `""` or lines `Name: value`, each ended by `\r\n`. `Host`, `Content-Length`, `Transfer-Encoding`, `Connection`,
  `Expect` and `Upgrade` are refused. `User-Agent: ore` and `Accept: */*` are sent unless you give your own.
- Header names must be ASCII tokens. In request and response header values, Ore preserves bytes 128 to 255 without
  decoding them ([RFC 9110, section 5.5](https://www.rfc-editor.org/rfc/rfc9110.html#section-5.5)). It rejects DEL
  (127) and all bytes below 32 except horizontal tab. Keep line breaks out of values when assembling `headers`.
- `body` goes with `POST`, `PUT`, `PATCH` and `DELETE`; `GET` and `HEAD` must have none. The answer to `HEAD` has no body.
- `HttpResponse` has `error status head body`; `error == 0` means a complete answer, including an HTTP error status.
  `header(a.head, "content-type")` reads a header. Otherwise `error` is a system or TLS error, or one of `HTTP_INVALID`
  (bad arguments), `HTTP_BAD_RESPONSE`, `HTTP_TOO_LARGE`, `HTTP_UNSUPPORTED` (no safe framing, such as a close-delimited
  body), `HTTP_TRUNCATED`. A response with both `Content-Length` and `Transfer-Encoding`, repeated lengths, or a body larger
  than the limit is refused.
- There are no redirects, cookies, proxies or connection reuse. For authentication, give the header yourself.
## Encryption

`use tls` adds TLS 1.3 to a connection. After `secure` returns 0, everything that is sent and received through the
stream is encrypted; `recv`, `send`, `finish`, `serve_requests` and the rest are used as before. If it fails, the
stream only gives errors from then on: nothing can leave it in the clear by mistake.

```ore
use tls;
fn answer_one[s, k](to: stream@s, key: TlsKey@k) -> i64 uses net, clock {
  let e: i64 = secure(to, key, 5000);             // the handshake may take 5 seconds
  if e < 0 { return e; }
  return send_all(to, "hello, and nobody else could read this\n");
}
fn ask_one[s, p](to: stream@s, pin: [u8]@p) -> i64 uses net, clock {
  return secure_to(to, "example.org", pin, 5000);
}
fn start(r: region) -> bool uses file {
  let key: TlsKey@r = tls_key_file(r, "server.pem");    // or tls_key(r, text)
  if len(key.bad) > 0 { log(key.bad); }           // what is wrong with the file, or ""
  return len(key.bad) == 0;                       // key.pin: what callers must know about this server
}
```

**Calling any web server.** `use webtls` checks the server's certificates against trusted authorities instead of a pin:

```ore
use webtls;
fn ask_web[s](to: stream@s) -> i64 uses file, net, clock {
  region r {
    let trust: Trust@r = trust_system(r);          // or trust_file(r, path), trust_pem(r, text)
    return secure_web(to, "example.org", trust, 10000);
  }
}
```

The certificates must lead to one of the authorities, name the host and be within their time; see `use x509` below for
what is checked. **Revocation is not checked.** It needs Linux (for the date and the list of authorities; elsewhere
it returns -38 or finds none). `https_request` and `https_get` in `use http_client` make one request
with it, and `examples/get.ore` is a small program. A server can be reached only if it offers TLS 1.3 with X25519; one
of the two ciphers, AES-128-GCM, is there on every server that follows the standard.

- **Supported:** TLS 1.3 only; X25519; ChaCha20-Poly1305 and AES-128-GCM, both with SHA-256; an Ore server needs a P-256 key (ECDSA).
  ChaCha20 is taken whenever the other side has it: Ore's AES uses no tables and no special instructions, which keeps it safe
  from eavesdroppers on the same machine, but makes it about five times slower. The PEM file holds
  the key (`EC PRIVATE KEY` or `PRIVATE KEY`) and the certificates, the server's own first. Current browsers, curl,
  OpenSSL, Go, Node and Python can all connect.
- **With `secure_to` a caller must know the server.** `pin` is the base64 text of the SHA-256 of the server's public key, the same
  that `curl --pinnedpubkey sha256//PIN` takes. Names, dates and issuers of certificates are then not looked at.
  `https_get_pinned` in `use http_client` makes one such request.
- **Not supported:** client certificates, resumption and early data, other ciphers and curves (AES-256, P-256 key exchange); RSA keys for an Ore server.
- **Errors:** below -1000 the number is -1000 minus the TLS alert: -1042 wrong key or pin, -1070 the other side has no TLS 1.3,
  -1040 nothing in common; from `secure_web` also -1048 no trusted authority, -1045 a certificate out of its time, -1043 a
  certificate that cannot be used. Others are the numbers of the system, such as -11 for the time limit; -38 means that
  this machine has no source of random numbers, without which nothing is encrypted.
- A connection takes 32 KB of memory more. A core that serves one connection waits for it, as without encryption.

`use crypto` has the parts: `sha256(data, out)` `sha_new sha_add sha_sum` `hmac(key, data, out)` `hkdf_expand` `seal unseal
cipher_key` `x25519(out, secret, point)` `p256_public p256_sign p256_verify` `random_bytes(out)` `same_secret(a, b)` `wipe(a)`
`add_base64 from_base64`.

`use aes` has the other cipher: `aes_key(k, key, nonce)` fills `k`, 11 numbers, from 16 and 12 bytes. `aes_seal(k, seq, also, data, tag)`
encrypts `data` in place and writes the 16 bytes of `tag`; `aes_unseal` does the reverse and is false, with `data` untouched, if anything
was changed. Every message with one key needs another `seq`, and one key is good for 8 million messages at most. `cipher_key`, `seal`
and `unseal` in `use crypto` are the same for ChaCha20 (key of 32 bytes): take those unless the other side insists on AES.

`use rsa`: `rsa_pkcs1_sha256(modulus, e, signature, hash)`, `rsa_pkcs1_sha384` and `rsa_pss_sha256(modulus, e, signature, message, salt_len)`
verify RSA signatures with big-endian modulus and signature and an odd exponent from 3 to 2^31-1. The caller
chooses the accepted modulus sizes; use at least 2048 bits for new systems.

`use sha384`: `sha384(data, out)`, 48 bytes. `use p384`: `p384_verify(public, hash, signature)` checks an ECDSA signature
on the curve P-384 (key of 97 bytes, hash of 32 or 48, signature r and s of 48 each). It only verifies: its time depends
on the numbers, which are public in a verification.

`use x509` decides whether a server's certificates can be trusted: `x509_check(chain, roots, host, now)` is 0 or why not
(`X509_UNREADABLE X509_EXPIRED X509_NOT_YET X509_NAME X509_UNKNOWN_ISSUER X509_USAGE X509_WEAK`). `chain` and `roots` are
lists of certificates built with `x509_add(list, der)` or `x509_add_pem(list, pem_text)`, the server's own first in `chain`;
`now` is seconds since 1970. RSA from 2048 bits, P-256 and P-384, with SHA-256 or SHA-384. Certificates with name
constraints or unknown critical extensions are refused. **Revocation is not checked**, neither are certificate policies.

**This code has not been reviewed by anyone outside this project.** It passes the Wycheproof vectors, works with
the TLS of OpenSSL, Go, Node and Chromium, withstands the attacks in `tests/tls/`, and a test shows that the steps and addresses of the secret
operations do not depend on the secrets on x86. That does not replace a review by people who do this for a living, and copies of
secrets may stay in memory after use. Until there has been one, put a proven server in front of anything that matters.

## Several cores

```ore
fn squares[a, b](out: [f32]@a, in_: [f32]@b)
  requires (len(out) == len(in_))
{
  let items: i64 = (len(out) + 999) / 1000;
  parallel i in 0..items split piece: [f32]@p = out step 1000 {
    for j in 0..len(piece) { let x: f32 = in_[(i * 1000) + j]; piece[j] = x * x; }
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
- If items fail, the failure of the lowest item is reported, or the lowest known one 10 seconds after the first if lower
  items do not end. A block inside another runs on one core.
- To add up results, let each item write its own element and add them after the block.

Make items big enough to matter: starting a block costs about a microsecond. A body may use the
permissions of its function; the order of what it reads, prints or logs is then not fixed.
Kernels cannot contain one.

## Packages

A package is a directory of `.ore` files. `tools/ore add NAME DIR` shows the permissions it wants, and after approval
writes its content hash and those permissions to `ore.lock` next to your program. `use NAME;` then gives its functions as
`NAME.function(...)`. If the files change, or the package uses a permission or `raw` it was not granted, nothing is built.

## Kernels

A `kernel fn` runs once per work item. The first parameter is the item number; results go through
slices. On a CPU it is called like any function; with target `spirv` it becomes a GPU entry point.
Items run in any order and must not depend on each other's writes. Kernels may call functions, but
cannot use globals, text, regions, `new` or recursion.

```ore
kernel fn scale[a, b](i: i64, out: [f32]@a, in_: [f32]@b, k: f32) { out[i] = in_[i] * k; }
fn on_cpu[a, b](out: [f32]@a, in_: [f32]@b) { for i in 0..len(out) { scale(i, out, in_, 2.0); } }
```

## Targets, vectors and program data

`-t "PROCESSOR SYSTEM"`; without it, the best one for this machine. All give the same results.

| | `linux` | `windows` | `bare` | `wasi` | `macos` | `VL` |
|---|---|---|---|---|---|---:|
| `x86_sse2` every 64-bit Intel and AMD processor | yes | yes | yes | | | 4 |
| `x86_avx2` from about 2013 on (also needs FMA and BMI) | yes | yes | yes | | | 8 |
| `x86_avx512` | yes | yes | yes | | | 16 |
| `arm64` | yes | | yes | | yes | 4 |
| `riscv64` | yes | | | | 1 |
| `wasm` WebAssembly with vectors | | | | yes | 4 |
| `spirv` kernels for graphics cards, no system | | | | | |

`bare` boots without an operating system. Constants set by the target: `VL`; `ARCH` 0 x86, 1 arm64, 2 GPU, 3 riscv64,
4 WebAssembly; `OS` 0 Linux, 1 bare, 2 WASI, 3 Windows, 4 macOS; `AMX` 0 or 1. `if ARCH == 1 { }` costs nothing on other targets: the
code is checked but not emitted.

- **`wasm wasi`**: for hosts of WebAssembly with WASI preview 1; `node tools/wasm.mjs FILE.wasm ARGUMENT...` is one. A program reaches only
  the directories that the host opened for it. No network, and one core: `parallel` blocks run item after item.
- **`windows`**: one `.exe` that needs only the DLLs of Windows. Paths may use `/` or `\` and be long; names of devices (`con`,
  `nul`, `com1`) are not files. Text on the console is UTF-8.
- **`arm64 macos`**: Apple Silicon. The compiler writes a position-independent Mach-O executable, signs it deterministically,
  and imports only the libSystem functions that the permissions of `main` need. Standard input and output, files, TCP, name
  lookup (with the name servers of `/etc/resolv.conf`), the clock and random numbers work as on Linux, with Linux's error
  numbers; `sync` and `save_file` also wait for the drive's own buffers. What differs:
  - `parallel` runs its items one after another, so a server answers one connection at a time.
  - There is no kernel permission sandbox: `locked()` is false. `limit_files` and `limit_ports` answer -38: macOS has nothing
    that does what they do.
  - A stream used for something that `main` has no permission for, such as the size of a connection in a program without
    `file`, answers -13; on Linux the kernel ends the program.
  - HTTPS to any web server (`use webtls`, `https_get`, `https_request`) does not work yet: it needs the date, which only
    Linux is asked for. Connections with a known key (`secure_to`, `https_get_pinned`) and TLS servers work.
  - The heap is at most `-H 2000000000`: above it are the libraries of the system. `tools/ore` refuses more.
  A payload is part of the signed file and may have at most 8 MB. Local checks used macOS 27; CI also runs on macOS 15.
- `limit_files` and `limit_ports` answer with an error on Windows and macOS.

**Vectors.** Plain loops over arrays of numbers become vector instructions by themselves where the result stays exactly the same. A sum of
floats therefore does not: adding in another order rounds differently. Say it yourself with `vf32`:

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

`global W: [f32: 1000] = payload;` maps data appended to the program file: `tools/ore build -p FILE`.
The file must have exactly the declared size.

## Machines without an operating system

A program built for a `bare` target is an image that a virtual machine starts directly: `x86` images as Firecracker and
QEMU load a Linux kernel (`-kernel`), `arm64` images with QEMU's `-kernel`. Nothing in the program changes. It has:

- all cores of the machine, and as heap all of its memory (`-H` does not matter);
- the kernel command line: `ip=ADDRESS::GATEWAY:MASK -- ARGUMENTS OF THE PROGRAM`;
- a network, if there is a virtio network device and `ip=`: TCP as on Linux, 64 connections at a time. No name lookup, no automatic address;
- up to four virtio disks as files `/dev/vda` to `/dev/vdd`, whole and read only, sizes in multiples of 512 bytes. No other files;
- `print` and `log` on the serial port. The machine is switched off when the program ends.

Devices are used through virtio-mmio, version 2; for QEMU's `microvm` and `virt` add `-global virtio-mmio.force-legacy=false`.
`tests/bare/serve_vm.py` shows complete command lines.

## Limits

All memory of a program comes from a heap of `-H BYTES` (default 256 MB, taken from the system only as it is used);
more stops the program. A block that is given back can be used again by its core, one of 64 KB or more by every core.

The compiler has fixed limits. A program that passes one is not built: error 22 says of what there is too much and how
much is allowed, and where it helps, what to do: `E22 compiler limit exceeded near 'a16': more than 16 parameters; pass
a struct`. `tests/limits.py` builds a program on each side of every row.

In one declaration or statement:

| More than | Of |
|---:|---|
| 16 | parameters |
| 16 | regions of one function |
| 16 | regions in the parameters of one function |
| 2 | type parameters of a struct or enum |
| 251 | cases in one enum |
| 250 | different values in one enum |
| 4 | dimensions |
| 1,099,511,627,776 | elements in one array |
| 16 | split clauses on one parallel block |
| 39,997 | values in one table |
| 3,900 | bytes of outside values in one parallel block |

In one function. Small functions that the compiler writes into it count too; splitting a large function helps:

| More than | Of |
|---:|---|
| 39,998 | values in one function |
| 59,998 | instructions in one function |
| 2,040 | names in scope at once |
| 4,091 | loops in one function |
| 251 | loops inside one another |
| 251 | regions inside one another |
| 4,091 | values in one match and the matches around it |
| 65,000 | variables to keep track of in open blocks |
| 4,001 | arguments of calls inside one another |
| 65,000 | bytes for the values of one function |
| 32,000 | bytes for the values of one function on ARM64 and RISC-V |
| 8,190 | values kept in memory at once in one function |
| 60,000 | places to jump to in one function |
| 199,000 | parts of struct values in one function |

In the whole program, with the libraries it uses:

| More than | Of |
|---:|---|
| 16,384 | different names |
| 599,996 | words and signs in the source |
| 3,999,984 | bytes of source |
| 7,900,000 | bytes of globals with a value at the start |
| 4,091 | functions, with those of the libraries |
| 4,081 | functions, with the libraries, parallel blocks |
| 4,091 | globals |
| 1,021 | structs and enums |
| 8,181 | fields in all structs |
| 16,381 | values in all structs and enums |
| 4,091 | cases in all enums |
| 8,181 | values in all enum cases |
| 16,384 | parts of values in all enum cases |
| 59,990 | different types |
| 16,000 | type arguments of generic types and functions |
| 60 | packages |
| 8,191 | declarations in packages |
| 32,701 | outside names and parts of their values used by parallel blocks |
| 59,990 | calls in a program with parallel blocks |
| 199,900 | regions handed over in calls |
| 59,991 | calls in the program |

Of one target:

| More than | Of |
|---:|---|
| 251 | values in the parameters of one function on WebAssembly |
| 251 | values in one result on WebAssembly |
| 4,294,901,760 | bytes of globals and payload on WebAssembly |
| 8,191 | constants in a GPU program |
| 32 | values in one result in a GPU program |
| 64 | values in the parameters of one function in a GPU program |
| 2,000,000,000 | bytes of code and globals on bare x86-64 |
| 2,130,706,432 | bytes of code, globals and payload on Windows |
| 7,995,392 | bytes of payload on macOS |
| 65,536 | addresses in global values on macOS |
| 1,048,576 | bytes of code between a parallel block and the code that starts it, on ARM64 |

## Unchecked code

`raw { }` allows `peek(T, address)`, `poke(T, address, v)`, `addr(a)`, `forge([T]@r, address, n)`,
`syscall(n, ...)`, `outb`, `inb`, `to_stream(number)`, `stream_id(s)`, `atomic_add(address, v)`,
`atomic_swap(address, v)`, `pause()`, `entry(function)`, `invoke(address, i64, i64)`, `stack_top()`, the tile instructions
of AMX (`tcfg tzero tload tdp tdpu tstore trel`), `rt_machine(n)` (registers of the processor), and the
runtime's own names `rt_...` and `RT_...`. Nothing in it is checked. The runtime needs it; programs should not.
Search for `raw` to find every place where safety depends on review. For the rules of parallel blocks
`addr(a)` counts as a write to `a`; use `addr_ro(a)` for memory that is only read. `poke` is not seen at all.

## Errors

`file:line: E<n> message near 'token'`, often followed by both types, the declaration and what to write
instead; the compiler stops at the first one. While running: `trap: <reason> in <function> line <n>`, exit code 134.

| | | | |
|---|---|---|---|
| 1 unexpected token | 12 permission missing | 23 bad character | 34 not in a parallel block |
| 2 unknown name | 13 only in `raw` | 24 number out of range | 35 case not covered |
| 3 already defined | 14 cannot be indexed | 25 result not used | 36 list stored in memory |
| 4 wrong type | 15 no such field or case | 26 break outside loop | 37 `u8 i8 i32 u32` as a value |
| 5 constant needed | 16 wrong number of arguments | 27 read-only | 38 type contains itself |
| 6 cannot assign | 17 code after return | 28 no `main` | 39 reserved word |
| 7 region out of scope | 18 missing return | 29 not on this target | 40 not viewable as bytes |
| 8 already moved | 19 index always out of bounds | 30 bad step | 41 cannot be compared |
| 9 borrowed | 20 condition is not `bool` | 31 constant divided by zero | 42 type not known |
| 10 must be given up | 21 parentheses needed | 32 owned values need `let` | 43 not a function |
| 11 branches disagree on ownership | 22 compiler limit | 33 returns nothing | 44 package not allowed |

## Reserved words

`const global fn struct enum let var if else match while for in return break continue region borrow raw parallel uses
static i64 bool f32 f64 vf32 u8 i8 i32 u32 true false`. Every other word, also `type`, `list`, `step`, `rc` or a built-in's name, can name your
locals and fields. Names use letters, digits and `_`, and cannot start with a digit; `in` is reserved, write `in_`.
