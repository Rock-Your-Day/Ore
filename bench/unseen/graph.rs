fn main() {
    let n: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(1000);
    let mut s: i64 = 5;
    let to: Vec<i32> = (0..n * 8).map(|_| { s = (s * 1103515245 + 12345) & 0x7fffffff; ((s >> 4) % n as i64) as i32 }).collect();
    let mut far = vec![-1i32; n];
    let mut line = Vec::with_capacity(n);
    far[0] = 0;
    line.push(0i32);
    let mut first = 0;
    while first < line.len() {
        let at = line[first] as usize;
        first += 1;
        for &next in &to[at * 8..at * 8 + 8] {
            if far[next as usize] < 0 { far[next as usize] = far[at] + 1; line.push(next); }
        }
    }
    println!("{} {}", line.len(), far.iter().map(|&x| x as i64).sum::<i64>());
}
