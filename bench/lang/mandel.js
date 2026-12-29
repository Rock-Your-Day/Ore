const argument = other => { const n = parseInt(process.argv[2]); return Number.isNaN(n) ? other : n; };
function steps(cx, cy) {
  let x = 0, y = 0;
  for (let k = 0; k < 100; k++) {
    const a = x * x, b = y * y;
    if (a + b > 4) return k;
    y = 2 * x * y + cy; x = a - b + cx;
  }
  return 100;
}
const n = argument(200);
let sum = 0;
for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) sum += steps(j * 3 / n - 2, i * 2 / n - 1);
console.log(sum);
