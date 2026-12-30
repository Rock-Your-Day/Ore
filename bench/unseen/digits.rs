use std::fmt::Write;
fn main() {
    let n: i64 = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(1000);
    let mut l = String::new();
    let mut s: i64 = 11;
    for _ in 0..n { s = (s * 1103515245 + 12345) & 0x7fffffff; write!(l, "{} ", (s >> 4) - 60000000).unwrap(); }
    let (mut sum, mut count) = (0i64, 0);
    for w in l.split_ascii_whitespace() { let v: i64 = w.parse().unwrap(); sum = (sum * 31 + v) % 1000000007; count += 1; }
    println!("{} {} {}", l.len(), count, sum);
}
