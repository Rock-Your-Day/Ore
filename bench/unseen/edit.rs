fn main() {
    let n: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(100);
    let (mut a, mut b) = (Vec::with_capacity(n), Vec::with_capacity(n));
    let mut s: i64 = 7;
    let mut letter = || { s = (s * 1103515245 + 12345) & 0x7fffffff; b'a' + (s >> 16 & 3) as u8 };
    for _ in 0..n { a.push(letter()); b.push(letter()); }
    let mut row: Vec<i32> = (0..=n as i32).collect();
    for (i, &c) in a.iter().enumerate() {
        let mut corner = row[0];
        let mut left = i as i32 + 1;
        row[0] = left;
        for (cell, &d) in row[1..].iter_mut().zip(&b) {
            let above = *cell;
            left = (above.min(left) + 1).min(corner + (c != d) as i32);
            *cell = left;
            corner = above;
        }
    }
    println!("{}", row[n]);
}
