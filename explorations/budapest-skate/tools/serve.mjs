// Static server for the game.  node tools/serve.mjs [port]
// Files under /data/ are looked up in this order: DATA_DIR (if set), web/data of this checkout, web/data of the main checkout
// (so a git worktree needs no copy), and a small stand-in city that is used until the real one has been built.
import http from 'http';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const WEB = process.env.WEB_DIR ?? path.resolve(HERE, '../web');                    // WEB_DIR: a release made by release.mjs
const MAIN = '/home/user/claude-sandbox/explorations/budapest-skate/web/data';
const DATA = [process.env.DATA_DIR, path.join(WEB, 'data'), '/home/user/budapest-build/web2', MAIN, '/home/user/budapest-build/standin'].filter(Boolean);
const TYPE = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.json': 'application/json', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.bin': 'application/octet-stream', '.mp3': 'audio/mpeg', '.svg': 'image/svg+xml' };

// before: a function that runs in every page before its own code (for browsers whose driver cannot do that)
export function serve(port = 0, { before = null } = {}) {
  const server = http.createServer((req, res) => {
    const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    const [roots, rel] = p.startsWith('/data/') ? [DATA, p.slice(6)] : [[WEB], p === '/' ? 'index.html' : p.slice(1)];
    const root = roots.find((r) => fs.existsSync(path.join(r, rel))) ?? roots[0], file = path.join(root, rel);
    if (!file.startsWith(root)) { res.writeHead(403).end(); return; }
    fs.readFile(file, (err, data) => {
      if (err) { res.writeHead(404, { 'content-type': 'text/plain' }).end('not found: ' + p); return; }
      if (before && file.endsWith('.html')) data = Buffer.from(data.toString().replace('<head>', () => `<head><script>(${before})()</script>`));
      res.writeHead(200, { 'content-type': TYPE[path.extname(file)] ?? 'application/octet-stream', 'cache-control': 'no-store', 'content-length': data.length }).end(data);
    });
  });
  return new Promise((ok) => server.listen(port, '127.0.0.1', () => ok({ server, port: server.address().port })));
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { port } = await serve(+(process.argv[2] ?? 8080));
  console.log(`http://localhost:${port}/`);
}
