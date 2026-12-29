fn steps(cx: f64, cy: f64) -> i64 {
    let (mut x, mut y) = (0.0, 0.0);
    for k in 0..100 {
        let (a, b) = (x * x, y * y);
        if a + b > 4.0 { return k; }
        y = 2.0 * x * y + cy; x = a - b + cx;
    }
    100
}
fn main() {
    let n: i64 = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(200);
    let mut sum = 0;
    for i in 0..n { for j in 0..n { sum += steps(j as f64 * 3.0 / n as f64 - 2.0, i as f64 * 2.0 / n as f64 - 1.0); } }
    println!("{}", sum);
}
