// Files of the game.  A request that fails is made again three times; the interface shows that, and then a clear error ends it.
//
//   const data = await getFile(url)                      ArrayBuffer
//   const index = await getFile(url, (r) => r.json())    anything a Response can be read as; reading is part of the try
//   listen((e) => ...)                                   {url, what: 'again' 'here' 'lost', wait, why, bytes}, also from workers
//
// Every part loads its files with this and never with fetch(), so that no part needs its own answer to a bad connection.
export const WAITS = [0.5, 1.5, 4];                                // seconds before the second, the third and the fourth try

const ears = [], channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('pamacs files') : null;
const tell = (e) => { for (const fn of ears) fn(e); channel?.postMessage(e); };
if (channel) { channel.onmessage = ({ data }) => { for (const fn of ears) fn(data); }; channel.unref?.(); }

export const listen = (fn) => { ears.push(fn); };

const sleep = (s) => new Promise((done) => setTimeout(done, s * 1000));

// How much came over the line.  Some servers do not say it (claude.ai does not for JSON); then the content counts, and a wrapped file as large as it was before (tools/release.mjs).
const size = (url, r, body) => +r.headers.get('content-length') || Math.round(body.byteLength * (String(url).endsWith('.bin.json') ? 3 / 4 : 1));

export async function getFile(url, read = null, { get = fetch, wait = sleep } = {}) {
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
