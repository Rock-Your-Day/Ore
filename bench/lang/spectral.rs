fn cell(i: i64, j: i64) -> f64 { 1.0 / ((i + j) * (i + j + 1) / 2 + i + 1) as f64 }
fn times(out: &mut [f64], v: &[f64]) {
    for (i, o) in out.iter_mut().enumerate() { let mut s = 0.0; for (j, x) in v.iter().enumerate() { s += cell(i as i64, j as i64) * x; } *o = s; }
}
fn turned(out: &mut [f64], v: &[f64]) {
    for (i, o) in out.iter_mut().enumerate() { let mut s = 0.0; for (j, x) in v.iter().enumerate() { s += cell(j as i64, i as i64) * x; } *o = s; }
}
fn main() {
    let n: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(100);
    let (mut u, mut v, mut t) = (vec![1.0; n], vec![0.0; n], vec![0.0; n]);
    for _ in 0..10 { times(&mut t, &u); turned(&mut v, &t); times(&mut t, &v); turned(&mut u, &t); }
    let (mut a, mut b) = (0.0, 0.0);
    for i in 0..n { a += u[i] * v[i]; b += v[i] * v[i]; }
    println!("{:.9}", (a / b as f64).sqrt());
}
