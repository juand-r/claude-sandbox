// Serves one folder and nothing else, like a plain web server.  plain(folder) -> { server, port, missing: [paths that were asked for in vain] }
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const TYPE = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp3': 'audio/mpeg', '.svg': 'image/svg+xml' };
export function plain(folder) {
  const missing = [], server = http.createServer((req, res) => {
    const p = decodeURIComponent(new URL(req.url, 'http://x').pathname), f = path.join(folder, p === '/' ? 'index.html' : p);
    if (!f.startsWith(folder) || !fs.existsSync(f)) { missing.push(p); res.writeHead(404, { 'content-type': 'text/plain' }).end('not found'); return; }
    const data = fs.readFileSync(f); res.writeHead(200, { 'content-type': TYPE[path.extname(f)] ?? 'application/octet-stream', 'cache-control': 'no-store', 'content-length': data.length }).end(data);
  });
  return new Promise((ok) => server.listen(0, '127.0.0.1', () => ok({ server, port: server.address().port, missing })));
}
