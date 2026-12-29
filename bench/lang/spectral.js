const argument = other => { const n = parseInt(process.argv[2]); return Number.isNaN(n) ? other : n; };
const cell = (i, j) => 1 / ((i + j) * (i + j + 1) / 2 + i + 1);
function times(out, v) { for (let i = 0; i < out.length; i++) { let s = 0; for (let j = 0; j < v.length; j++) s += cell(i, j) * v[j]; out[i] = s; } }
function turned(out, v) { for (let i = 0; i < out.length; i++) { let s = 0; for (let j = 0; j < v.length; j++) s += cell(j, i) * v[j]; out[i] = s; } }
const n = argument(100), u = new Float64Array(n).fill(1), v = new Float64Array(n), t = new Float64Array(n);
for (let k = 0; k < 10; k++) { times(t, u); turned(v, t); times(t, v); turned(u, t); }
let a = 0, b = 0;
for (let i = 0; i < n; i++) { a += u[i] * v[i]; b += v[i] * v[i]; }
console.log(Math.sqrt(a / b).toFixed(9));
