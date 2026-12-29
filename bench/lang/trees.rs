struct Tree { left: Option<Box<Tree>>, right: Option<Box<Tree>> }
fn grow(depth: i64) -> Option<Box<Tree>> {
    if depth == 0 { return None; }
    Some(Box::new(Tree { left: grow(depth - 1), right: grow(depth - 1) }))
}
fn count(t: &Option<Box<Tree>>) -> i64 { match t { None => 1, Some(t) => 1 + count(&t.left) + count(&t.right) } }
fn main() {
    let deep: i64 = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(10);
    let lasting = grow(deep);
    for d in (4..=deep).step_by(4) {
        let times = 1i64 << (deep - d + 4);
        let mut sum = 0;
        for _ in 0..times { sum += count(&grow(d)); }
        println!("{} {} {}", times, d, sum);
    }
    println!("{}", count(&lasting));
}
