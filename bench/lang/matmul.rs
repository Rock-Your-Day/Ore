fn product(c: &mut [f32], a: &[f32], b: &[f32], n: usize) {
    for i in 0..n {
        let line = &mut c[i * n..(i + 1) * n];
        for k in 0..n {
            let x = a[i * n + k];
            for (o, y) in line.iter_mut().zip(&b[k * n..(k + 1) * n]) { *o += x * y; }
        }
    }
}
fn main() {
    let n: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(100);
    let (mut a, mut b, mut c) = (vec![0f32; n * n], vec![0f32; n * n], vec![0f32; n * n]);
    for i in 0..n { for j in 0..n { a[i * n + j] = (i * j % 7) as f32; b[i * n + j] = ((i + j) % 5) as f32; } }
    product(&mut c, &a, &b, n);
    println!("{:.1} {:.1}", c.iter().map(|&x| x as f64).sum::<f64>(), c[n * n - 1]);
}
