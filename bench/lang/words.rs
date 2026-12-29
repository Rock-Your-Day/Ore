use std::{collections::HashMap, io::Read};
fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut m: HashMap<&str, i64> = HashMap::new();
    for w in text.split_ascii_whitespace() { *m.entry(w).or_insert(0) += 1; }
    let mut all: Vec<(&str, i64)> = m.into_iter().collect();
    all.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    for (w, n) in all.iter().take(20) { println!("{} {}", w, n); }
}
