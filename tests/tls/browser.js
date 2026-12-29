// browser.js URL PIN: Chromium, which is told only the hash of the server's key
const { chromium } = require('playwright'); const [, , url, pin] = process.argv;
(async () => { const b = await chromium.launch({ args: ['--ignore-certificate-errors-spki-list=' + pin, '--no-proxy-server'] }); const p = await b.newPage(); const r = await p.goto(url + '/x'); const d = await r.securityDetails();
  const n = await p.evaluate(async () => { const a = await Promise.all([...Array(12)].map(async (_, i) => (await (await fetch('/' + (i * 30000 + 1))).arrayBuffer()).byteLength)); const t = 'q'.repeat(300000); return a.every((x, i) => x == i * 30000 + 1) && (await (await fetch('/x', { method: 'POST', body: t })).text()) == t; });
  await b.close(); console.log(n && d.protocol == 'TLS 1.3' ? 'ok' : 'bad ' + n + ' ' + JSON.stringify(d)); process.exit(0); })().catch(e => { console.log(String(e).slice(0, 300)); process.exit(1); });
