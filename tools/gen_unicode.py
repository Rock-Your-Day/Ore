#!/usr/bin/env python3
"""Regenerates lib/unicode.ore: which characters are letters and numbers. The generated file is committed."""
import unicodedata as u
r = []
for c in range(0x110000):
    k = {"L": 1, "N": 2}.get(u.category(chr(c))[0], 0)
    if k and r and r[-1][1] == c - 1 and r[-1][2] == k: r[-1][1] = c
    elif k: r.append([c, c, k])
with open("lib/unicode.ore", "w") as f:
    f.write(f"""//@lib/unicode.ore
// Characters beyond ASCII. The table comes from Unicode {u.unidata_version}, made by tools/gen_unicode.py.
// Runs of letters (kind 1) and numbers (kind 2): first character * 4 + kind, then the last character.
global UNICODE: [i32: {2 * len(r)}] = [{", ".join(f"{a * 4 + k}, {b}" for a, b, k in r)}];
// 1 letter, 2 number, 3 space, 0 anything else
fn char_kind(c: i64) -> i64 {{
  if c < 128 {{
    if ((c | 32) >= 'a') && ((c | 32) <= 'z') {{ return 1; }}
    if (c >= '0') && (c <= '9') {{ return 2; }}
    if (c == ' ') || ((c >= 9) && (c <= 13)) {{ return 3; }}
    return 0;
  }}
  if ((c == 133) || (c == 160)) || ((c == 5760) || ((c >= 8192) && (c <= 8202))) {{ return 3; }}
  if (((c == 8232) || (c == 8233)) || ((c == 8239) || (c == 8287))) || (c == 12288) {{ return 3; }}
  // the last run that starts at or before c
  var a: i64 = 0;
  var b: i64 = len(UNICODE) / 2;
  while (b - a) > 1 {{ let m: i64 = (a + b) / 2; if (UNICODE[2 * m] >> 2) <= c {{ a = m; }} else {{ b = m; }} }}
  if c <= UNICODE[(2 * a) + 1] {{ return UNICODE[2 * a] & 3; }}
  return 0;
}}
// Bytes of the character at t[i] (1 to 4), and the character itself. A byte that starts no valid UTF-8 character
// counts as one character of size 1 with value -1.
fn char_size[a](t: [u8]@a, i: i64) -> i64 {{
  let c: i64 = t[i];
  if c < 194 {{ return 1; }}
  let left: i64 = len(t) - i;
  if (left < 2) || (c > 244) {{ return 1; }}
  let d: i64 = t[i + 1];
  if (d & 192) != 128 {{ return 1; }}
  if c < 224 {{ return 2; }}
  if left < 3 {{ return 1; }}
  if (t[i + 2] & 192) != 128 {{ return 1; }}
  if c < 240 {{
    // no overlong forms and no surrogates
    if ((c == 224) && (d < 160)) || ((c == 237) && (d > 159)) {{ return 1; }}
    return 3;
  }}
  if left < 4 {{ return 1; }}
  if ((t[i + 3] & 192) != 128) || (((c == 240) && (d < 144)) || ((c == 244) && (d > 143))) {{ return 1; }}
  return 4;
}}
fn char_at[a](t: [u8]@a, i: i64) -> i64 {{
  let c: i64 = t[i];
  if c < 128 {{ return c; }}
  match char_size(t, i) {{
    2 {{ return ((c & 31) << 6) | (t[i + 1] & 63); }}
    3 {{ return (((c & 15) << 12) | ((t[i + 1] & 63) << 6)) | (t[i + 2] & 63); }}
    4 {{ return (((c & 7) << 18) | ((t[i + 1] & 63) << 12)) | (((t[i + 2] & 63) << 6) | (t[i + 3] & 63)); }}
    else {{ return -1; }}
  }}
}}
// How many bytes at the end of t are the start of a character that is not complete yet (0 to 3).
fn char_cut[a](t: [u8]@a) -> i64 {{
  for k in 1..(min(len(t), 3) + 1) {{
    let c: i64 = t[len(t) - k];
    if c >= 192 {{
      if ((c < 224) && (k < 2)) || (((c >= 224) && (c < 240)) && (k < 3)) {{ return k; }}
      if (c >= 240) && (k < 4) {{ return k; }}
      return 0;
    }}
    if c < 128 {{ return 0; }}
  }}
  return 0;
}}
""")
