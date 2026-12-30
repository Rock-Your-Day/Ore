fn solve(m: &mut [f64], x: &mut [f64], n: usize) {
    for k in 0..n {
        let mut best = k;
        for i in k + 1..n { if m[i * n + k].abs() > m[best * n + k].abs() { best = i; } }
        if best != k {
            for j in k..n { m.swap(k * n + j, best * n + j); }
            x.swap(k, best);
        }
        let (above, below) = m.split_at_mut((k + 1) * n);
        let top = &above[k * n..];
        for (i, line) in below.chunks_exact_mut(n).enumerate() {
            let f = line[k] / top[k];
            for (a, b) in line[k..].iter_mut().zip(&top[k..]) { *a -= f * b; }
            x[k + 1 + i] -= f * x[k];
        }
    }
    for i in (0..n).rev() {
        let mut s = x[i];
        for j in i + 1..n { s -= m[i * n + j] * x[j]; }
        x[i] = s / m[i * n + i];
    }
}
fn main() {
    let n: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(50);
    let mut s: i64 = 99;
    let mut m: Vec<f64> = (0..n * n).map(|_| { s = (s * 1103515245 + 12345) & 0x7fffffff; (s >> 16 & 1023) as f64 }).collect();
    let mut x: Vec<f64> = (0..n).map(|i| i as f64).collect();
    solve(&mut m, &mut x, n);
    println!("{:.6} {:.9}", x.iter().map(|v| v.abs()).sum::<f64>(), x[0]);
}
