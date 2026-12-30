fn step(from: &[u8], to: &mut [u8], n: usize) {
    for y in 1..n - 1 {
        let (up, here, down) = (&from[(y - 1) * n..y * n], &from[y * n..(y + 1) * n], &from[(y + 1) * n..(y + 2) * n]);
        let o = &mut to[y * n..(y + 1) * n];
        for x in 1..n - 1 {
            let near = up[x - 1] + up[x] + up[x + 1] + here[x - 1] + here[x + 1] + down[x - 1] + down[x] + down[x + 1];
            o[x] = (near == 3 || (near == 2 && here[x] == 1)) as u8;
        }
    }
}
fn main() {
    let n: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(64);
    let (mut a, mut b) = (vec![0u8; n * n], vec![0u8; n * n]);
    let mut s: i64 = 42;
    for y in 1..n - 1 { for x in 1..n - 1 { s = (s * 1103515245 + 12345) & 0x7fffffff; a[y * n + x] = (s >> 16 & 1) as u8; } }
    for _ in 0..100 { step(&a, &mut b, n); step(&b, &mut a, n); }
    println!("{}", a.iter().map(|&x| x as i64).sum::<i64>());
}
