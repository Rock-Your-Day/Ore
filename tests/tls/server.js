// server.js CERT.pem KEY.pem: HTTPS server on any port, prints the port
const https = require('https'), fs = require('fs'); const s = https.createServer({ cert: fs.readFileSync(process.argv[2]), key: fs.readFileSync(process.argv[3]) }, (q, r) => r.end('node'.repeat(50000))).listen(0, '127.0.0.1', () => console.log(s.address().port));
