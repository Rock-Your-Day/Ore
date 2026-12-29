const text = require('node:fs').readFileSync(0, 'latin1'), m = new Map();
for (const w of text.split(/[ \t-\r]+/)) if (w) m.set(w, (m.get(w) ?? 0) + 1);
const all = [...m].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
for (const [w, n] of all.slice(0, 20)) console.log(w, n);
