use std::sync::atomic::{AtomicI64, Ordering::Relaxed};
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
    let (next, sum) = (AtomicI64::new(0), AtomicI64::new(0));
    std::thread::scope(|s| {
        for _ in 0..std::thread::available_parallelism().map_or(1, |c| c.get()) {
            s.spawn(|| {
                let mut mine = 0;
                loop {
                    let i = next.fetch_add(1, Relaxed);
                    if i >= n { break; }
                    for j in 0..n { mine += steps(j as f64 * 3.0 / n as f64 - 2.0, i as f64 * 2.0 / n as f64 - 1.0); }
                }
                sum.fetch_add(mine, Relaxed);
            });
        }
    });
    println!("{}", sum.into_inner());
}
