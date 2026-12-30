#[derive(Clone, Copy)]
enum Op { Set(usize, i64), Add(usize, usize), Sub(usize, usize), Mul(usize, usize), And(usize, usize), Copy(usize, usize), JumpIf(usize, usize), Halt }
fn run(code: &[Op], n: i64) -> i64 {
    let mut reg = [0i64; 8];
    reg[0] = n;
    let mut at = 0;
    loop {
        let op = code[at];
        at += 1;
        match op {
            Op::Set(a, v) => reg[a] = v,
            Op::Add(a, b) => reg[a] += reg[b],
            Op::Sub(a, b) => reg[a] -= reg[b],
            Op::Mul(a, b) => reg[a] *= reg[b],
            Op::And(a, b) => reg[a] &= reg[b],
            Op::Copy(a, b) => reg[a] = reg[b],
            Op::JumpIf(a, to) => if reg[a] != 0 { at = to; },
            Op::Halt => return reg[1],
        }
    }
}
fn main() {
    let mut l = Vec::new();
    l.extend([Op::Set(1, 1), Op::Set(2, 1), Op::Set(5, 1103515245), Op::Set(6, 0x7fffffff), Op::Set(3, 10)]);
    l.extend([Op::Mul(1, 5), Op::Add(1, 3), Op::And(1, 6), Op::Copy(4, 1), Op::Sub(3, 2), Op::JumpIf(3, 5)]);
    l.extend([Op::Sub(0, 2), Op::JumpIf(0, 4), Op::Halt]);
    println!("{}", run(&l, std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(1000)));
}
