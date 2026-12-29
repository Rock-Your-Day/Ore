// Node has no file server in its library: this is the shortest safe one, on every core.
const cluster = require('node:cluster'), http = require('node:http'), fs = require('node:fs'), path = require('node:path');
const [port, dir] = process.argv.slice(2);
if (cluster.isPrimary) for (let i = require('node:os').availableParallelism(); i > 0; i--) cluster.fork();
else http.createServer((q, a) => {
  const p = path.normalize(decodeURI(q.url.split('?')[0]));
  fs.readFile(path.join(dir, p.endsWith('/') ? p + 'index.html' : p), (e, d) => {
    if (e) { a.writeHead(404); return a.end(); }
    a.writeHead(200, { 'Content-Type': 'text/html', 'Content-Length': d.length }); a.end(d);
  });
}).listen(port, '127.0.0.1');
