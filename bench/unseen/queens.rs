fn place(all: i64, columns: i64, left: i64, right: i64) -> i64 {
    if columns == all { return 1; }
    let mut free = all & !(columns | left | right);
    let mut ways = 0;
    while free != 0 {
        let q = free & -free;
        free ^= q;
        ways += place(all, columns | q, (left | q) << 1, (right | q) >> 1);
    }
    ways
}
fn main() {
    let n: i64 = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(8);
    println!("{}", place((1 << n) - 1, 0, 0, 0));
}
