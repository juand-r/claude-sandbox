// Web worker: loads the brain, then reads a prompt and writes a continuation,
// posting each character and the state of every neuron after it.
"use strict";
importScripts("brain.js");

let brain = null, runner = null, job = 0;

async function load(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`could not load ${url}: ${res.status}`);
  const reader = res.body.getReader(), parts = [];
  const total = +res.headers.get("content-length") || 0;      // 0 when the server does not say
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    got += value.length;
    postMessage({ type: "progress", got, total });
  }
  // brain.json: base64 of the gzipped brain file, in parts (see export_web.py)
  const doc = JSON.parse(await new Blob(parts).text());
  const bin = atob(doc.parts.join("")), gz = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) gz[i] = bin.charCodeAt(i);
  const bytes = new Uint8Array(await new Response(new Blob([gz]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
  brain = parseBrain(bytes.buffer);
  runner = new Runner(brain);
  const { meta, pos, group, has_pos } = brain;
  postMessage({ type: "ready", meta: { ...meta, arrays: undefined }, pos: pos.slice(), group: group.slice(), has_pos: has_pos.slice(),
                inputs: brain.inputs.slice(), outputs: brain.outputs.slice() });
}

// kind is "read" (a prompt character) or "wrote"; p is the probability the brain gave it
// next: the logits after this character, from which the five likeliest next characters are sent
function frame(kind, ch, p, id, next) {
  const x = runner.x, a = new Uint8Array(x.length);
  for (let i = 0; i < x.length; i++) a[i] = Math.min(255, Math.round(x[i] * 255));
  const lp = logSoftmax(next), top = [...lp.keys()].sort((i, j) => lp[j] - lp[i]).slice(0, 5)
    .map((c) => [brain.meta.chars[c], Math.exp(lp[c])]);
  postMessage({ type: "char", id, kind, ch, p, top, act: a }, [a.buffer]);
}

const pause = () => new Promise((r) => setTimeout(r, 0));

async function write({ prompt, n, temperature, seed, stop, id }) {
  job = id;
  const { index, meta } = brain, rand = rng(seed);
  runner.reset();
  let z = runner.step(meta.bos);
  for (const ch of prompt) {
    const c = index.get(ch);
    if (c === undefined) continue;                            // the page strips these first
    const lp = logSoftmax(z);
    z = runner.step(c);
    frame("read", ch, Math.exp(lp[c]), id, z);
    await pause();
    if (job !== id) return;
  }
  for (let k = 0; k < n; k++) {
    const c = sample(z, temperature, rand), lp = logSoftmax(z), ch = meta.chars[c];
    if (c === meta.bos) { postMessage({ type: "end", id, why: "end of text" }); return; }
    z = runner.step(c);
    frame("wrote", ch, Math.exp(lp[c]), id, z);
    if (stop && stop.includes(ch)) { postMessage({ type: "end", id, why: "stop" }); return; }
    await pause();
    if (job !== id) return;
  }
  postMessage({ type: "end", id, why: "length" });
}

onmessage = async (e) => {
  const m = e.data;
  try {
    if (m.type === "load") await load(m.url);
    else if (m.type === "write") await write(m);
    else if (m.type === "stop") job = -1;
  } catch (err) {
    postMessage({ type: "error", message: String(err && err.message || err) });
  }
};
