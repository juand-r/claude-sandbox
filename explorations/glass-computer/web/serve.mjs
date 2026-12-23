// Development server: node web/serve.mjs [port] [standin|build]
//
// Serves this folder; /data/<name> comes from files.mjs.
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { dirname, join, normalize, extname } from "node:path";
import { fileURLToPath } from "node:url";
import { collect } from "./files.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json", ".woff2": "font/woff2", ".wasm": "application/wasm" };

/** Resolves to the running server. With `folder`, serves that instead (to look at dist/). */
export function serve(port, which, folder = HERE) {
  const data = folder === HERE ? collect(which) : {};
  const server = createServer(async (request, reply) => {
    const path = normalize(decodeURIComponent(new URL(request.url, "http://x").pathname)).replace(/^\/$/, "/index.html");
    const send = (body) => reply.writeHead(200, { "content-type": TYPES[extname(path)] ?? "application/octet-stream", "cache-control": "no-store" }).end(body);
    if (path.startsWith("/data/") && data[path.slice(6)]) return send(data[path.slice(6)]);
    // Modules of the other parts are reached as ../../emu/... from src/, which the browser shortens to /emu/...
    const file = /^\/(emu|game|hw|lang|why)\//.test(path) ? join(HERE, "..", path) : join(folder, path);
    try {
      send(await readFile(file));
    } catch (error) {
      if (error.code !== "ENOENT" && error.code !== "EISDIR") throw error;
      reply.writeHead(404).end(`no file ${path}`);
    }
  });
  return new Promise((done) => server.listen(port, "127.0.0.1", () => done(server)));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.argv[2] ?? 8123), which = process.argv[3] ?? "standin";
  await serve(port, which);
  console.log(`http://127.0.0.1:${port}/ with the "${which}" data`);
}
