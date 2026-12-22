// Static server for the game.  node tools/serve.mjs [port]
// /data/ is always read from the main checkout (or DATA_DIR), so that a git worktree does not need its own copy.
import http from 'http';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const WEB = path.resolve(HERE, '../web');
const MAIN = '/home/user/claude-sandbox/explorations/budapest-skate/web/data';
const DATA = process.env.DATA_DIR ?? (fs.existsSync(path.join(WEB, 'data/city')) ? path.join(WEB, 'data') : MAIN);
const TYPE = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.json': 'application/json', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.bin': 'application/octet-stream', '.mp3': 'audio/mpeg', '.svg': 'image/svg+xml' };

export function serve(port = 0) {
  const server = http.createServer((req, res) => {
    const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    const [root, rel] = p.startsWith('/data/') ? [DATA, p.slice(6)] : [WEB, p === '/' ? 'index.html' : p.slice(1)];
    const file = path.join(root, rel);
    if (!file.startsWith(root)) { res.writeHead(403).end(); return; }
    fs.readFile(file, (err, data) => {
      if (err) { res.writeHead(404, { 'content-type': 'text/plain' }).end('not found: ' + p); return; }
      res.writeHead(200, { 'content-type': TYPE[path.extname(file)] ?? 'application/octet-stream', 'cache-control': 'no-store', 'content-length': data.length }).end(data);
    });
  });
  return new Promise((ok) => server.listen(port, '127.0.0.1', () => ok({ server, port: server.address().port })));
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { port } = await serve(+(process.argv[2] ?? 8080));
  console.log(`http://localhost:${port}/`);
}
