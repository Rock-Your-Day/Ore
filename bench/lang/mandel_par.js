const { Worker, isMainThread, workerData, parentPort } = require('node:worker_threads');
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
if (isMainThread) {
  const n = argument(200), next = new Int32Array(new SharedArrayBuffer(4)), cores = require('node:os').availableParallelism();
  let sum = 0, left = cores;
  for (let w = 0; w < cores; w++) new Worker(__filename, { workerData: { n, next } }).on('message', m => { sum += m; if (--left === 0) console.log(sum); });
} else {
  const { n, next } = workerData;
  let mine = 0;
  for (let i = Atomics.add(next, 0, 1); i < n; i = Atomics.add(next, 0, 1)) for (let j = 0; j < n; j++) mine += steps(j * 3 / n - 2, i * 2 / n - 1);
  parentPort.postMessage(mine);
}
