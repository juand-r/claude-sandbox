import { compute } from './bank.js';
onmessage = (e) => {
  const t = performance.now();
  for (const name of e.data) { const s = compute(name); postMessage({ name, rate: s.rate, loop: s.loop, channels: s.channels }, s.channels.map((c) => c.buffer)); }
  postMessage({ done: true, ms: performance.now() - t });
};
