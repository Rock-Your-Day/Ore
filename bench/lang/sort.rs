fn main() {
    let n: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(1000);
    let mut x = 2463534242u32;
    let mut a: Vec<i64> = (0..n).map(|_| { x ^= x << 13; x ^= x >> 17; x ^= x << 5; x as i64 }).collect();
    a.sort();
    let sum = a.iter().fold(0, |s, v| (s * 31 + v) & 0xffffff);
    println!("{} {} {} {}", a[0], a[n / 2], a[n - 1], sum);
}
