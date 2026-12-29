const argument = other => { const n = parseInt(process.argv[2]); return Number.isNaN(n) ? other : n; };
function product(c, a, b, n) {
  for (let i = 0; i < n; i++)
    for (let k = 0; k < n; k++) {
      const x = a[i * n + k], line = i * n, from = k * n;
      for (let j = 0; j < n; j++) c[line + j] += x * b[from + j];
    }
}
const n = argument(100), a = new Float32Array(n * n), b = new Float32Array(n * n), c = new Float32Array(n * n);
for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { a[i * n + j] = i * j % 7; b[i * n + j] = (i + j) % 5; }
product(c, a, b, n);
let t = 0;
for (const x of c) t += x;
console.log(t.toFixed(1), c[n * n - 1].toFixed(1));
