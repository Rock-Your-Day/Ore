const argument = other => { const n = parseInt(process.argv[2]); return Number.isNaN(n) ? other : n; };
const grow = depth => depth === 0 ? null : { left: grow(depth - 1), right: grow(depth - 1) };
const count = t => t === null ? 1 : 1 + count(t.left) + count(t.right);
const deep = argument(10), lasting = grow(deep);
for (let d = 4; d <= deep; d += 4) {
  const times = 1 << (deep - d + 4);
  let sum = 0;
  for (let i = 0; i < times; i++) sum += count(grow(d));
  console.log(times, d, sum);
}
console.log(count(lasting));
