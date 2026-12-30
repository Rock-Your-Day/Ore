fn main() {
    let n: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(1000);
    let mut out = vec![false; n];
    let mut i = 2;
    while i * i < n {
        if !out[i] { for x in out[i * i..].iter_mut().step_by(i) { *x = true; } }
        i += 1;
    }
    let (mut count, mut last) = (0, 0);
    for (k, &x) in out.iter().enumerate().skip(2) { if !x { count += 1; last = k; } }
    println!("{} {}", count, last);
}
