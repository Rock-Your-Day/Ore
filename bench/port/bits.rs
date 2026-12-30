// The Lorenz system for a million steps: a rounding that differs once changes all digits. Prints the bits.
fn main() {
    let (mut x, mut y, mut z) = (1.0f64, 1.0f64, 1.0f64);
    for _ in 0..1000000 {
        let dx = 10.0 * (y - x);
        let dy = x * (28.0 - z) - y;
        let dz = x * y - 2.6666666666666665 * z;
        x += dx * 0.001;
        y += dy * 0.001;
        z += dz * 0.001;
    }
    println!("{}", x.to_bits() as i64);
}
