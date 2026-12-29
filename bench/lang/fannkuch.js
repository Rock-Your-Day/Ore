const argument = other => { const n = parseInt(process.argv[2]); return Number.isNaN(n) ? other : n; };
function run(n) {
  const p = new Int32Array(n), q = new Int32Array(n), count = new Int32Array(n);
  for (let i = 0; i < n; i++) p[i] = i;
  let most = 0, check = 0, turn = 0, r = n;
  for (;;) {
    while (r !== 1) { count[r - 1] = r; r--; }
    for (let i = 0; i < n; i++) q[i] = p[i];
    let flips = 0, k = q[0];
    while (k !== 0) {
      for (let i = 0, j = k; i < j; i++, j--) { const t = q[i]; q[i] = q[j]; q[j] = t; }
      flips++; k = q[0];
    }
    if (flips > most) most = flips;
    check += turn & 1 ? -flips : flips;
    for (;;) {
      if (r === n) return check + " " + most;
      const first = p[0];
      for (let i = 0; i < r; i++) p[i] = p[i + 1];
      p[r] = first;
      if (--count[r] > 0) break;
      r++;
    }
    turn++;
  }
}
console.log(run(argument(7)));
