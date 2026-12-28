// Files of the game.  A request that fails is made again three times; the interface shows that, and then a clear error ends it.
//
//   const data = await getFile(url)                      ArrayBuffer
//   const index = await getFile(url, (r) => r.json())    anything a Response can be read as; reading is part of the try
//   listen((e) => ...)                                   {url, what: 'again' 'here' 'lost', wait, why, bytes}, also from workers
//
// Every part loads its files with this and never with fetch(), so that no part needs its own answer to a bad connection.
import { PACKS } from './form.js';

export const WAITS = [0.5, 1.5, 4];                                // seconds before the second, the third and the fourth try

// The page and its workers hear each other.  A second tab with the game has another name, or its files would count here too.  A worker that loads files is started with {name: FILES}.
export const FILES = typeof document === 'undefined' ? globalThis.name || 'pamacs files' : `pamacs files ${Math.random()}`;
const ears = [], channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel(FILES) : null;
const tell = (e) => { for (const fn of ears) fn(e); channel?.postMessage(e); };
if (channel) { channel.onmessage = ({ data }) => { for (const fn of ears) fn(data); }; channel.unref?.(); }

export const listen = (fn) => { ears.push(fn); };

const sleep = (s) => new Promise((done) => setTimeout(done, s * 1000));

// How much came over the line.  Some servers do not say it (claude.ai does not for JSON); then the content counts, and a pack as large as its files are (base64 is a third longer).
const size = (url, r, body) => +r.headers.get('content-length') || Math.round(body.byteLength * (String(url).includes('data/packs/') ? 3 / 4 : 1));

async function fetchFile(url, read, { get = fetch, wait = sleep } = {}) {
  for (let k = 0; ; k++) {
    try {
      const r = await get(url);
      if (!r.ok) throw new Error(`the server answers ${r.status}`);
      const body = await r.arrayBuffer(), bytes = size(url, r, body), data = read ? await read(new Response(body, { headers: r.headers })) : body;
      tell({ url: String(url), what: 'here', bytes });
      return data;
    } catch (e) {
      const last = k === WAITS.length;
      tell({ url: String(url), what: last ? 'lost' : 'again', wait: WAITS[k], why: e.message });
      if (last) throw new Error(`${url} did not arrive: ${e.message}`, { cause: e });
      await wait(WAITS[k]);
    }
  }
}

// ---- packs: a release joins most data files in packs (form.js, tools/packs.mjs).  A pack is JSON: {what, files: {path: base64}}.
const KEEP = 4, IDLE = 20;                                         // packs that stay in memory in each thread, and for how many seconds after their last use: six threads with four of them hold 80 MB; the browser keeps the others for itself
const TYPES = { webp: 'image/webp', json: 'application/json', bin: 'application/octet-stream' };
const table = (packs) => new Map(Object.entries(packs ?? {}).flatMap(([name, files]) => files.split(' ').map((f) => [f, name])));
const place = table(PACKS), open = new Map(), clocks = new Map();

function openPack(root, name, options) {
  const url = `${root}data/packs/${name}.json`, have = open.get(url) ?? fetchFile(url, async (r) => (await r.json()).files, options);
  have.catch(() => open.delete(url));                              // asked for again the next time; the caller gets the error
  open.delete(url); open.set(url, have);                           // the one used last stands at the end
  if (open.size > KEEP) open.delete(open.keys().next().value);
  clearTimeout(clocks.get(url)); const clock = setTimeout(() => { open.delete(url); clocks.delete(url); }, IDLE * 1000); clocks.set(url, clock); clock.unref?.();
  return have;
}

function bytesOf(text) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(text);
  const s = atob(text), b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); return b;
}

export async function getFile(url, read = null, options = {}) {
  const at = String(url).lastIndexOf('data/'), path = String(url).slice(at), name = (options.packs ? table(options.packs) : place).get(path);
  if (!name) return fetchFile(url, read, options);
  const text = (await openPack(String(url).slice(0, at), name, options))[path];
  if (text === undefined) throw new Error(`${path} is missing in the pack ${name}`);
  const body = bytesOf(text); return read ? read(new Response(body, { headers: { 'content-type': TYPES[path.split('.').at(-1)] } })) : body.buffer;
}
