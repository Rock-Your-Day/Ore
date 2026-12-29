const argument = other => { const n = parseInt(process.argv[2]); return Number.isNaN(n) ? other : n; };
const n = argument(1000), a = new Float64Array(n);     // every number fits a float exactly
let x = 2463534242 | 0, sum = 0;
for (let i = 0; i < n; i++) { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; a[i] = x >>> 0; }
a.sort();
for (let i = 0; i < n; i++) sum = (sum * 31 + a[i]) % 16777216;
console.log(a[0], a[n >> 1], a[n - 1], sum);
