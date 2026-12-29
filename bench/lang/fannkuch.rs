fn main() {
    let n: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(7);
    let mut p: Vec<usize> = (0..n).collect();
    let (mut q, mut count) = (vec![0; n], vec![0; n]);
    let (mut most, mut check, mut turn, mut r) = (0i64, 0i64, 0i64, n);
    loop {
        while r != 1 { count[r - 1] = r; r -= 1; }
        q.copy_from_slice(&p);
        let (mut flips, mut k) = (0, q[0]);
        while k != 0 {
            let (mut i, mut j) = (0, k);
            while i < j { q.swap(i, j); i += 1; j -= 1; }
            flips += 1; k = q[0];
        }
        most = most.max(flips);
        check += if turn & 1 == 0 { flips } else { -flips };
        loop {
            if r == n { println!("{} {}", check, most); return; }
            let first = p[0];
            for i in 0..r { p[i] = p[i + 1]; }
            p[r] = first; count[r] -= 1;
            if count[r] > 0 { break; }
            r += 1;
        }
        turn += 1;
    }
}
