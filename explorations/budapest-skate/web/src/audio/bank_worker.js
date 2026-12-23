import { compute } from './bank.js';
onmessage = (e) => {
  for (const name of e.data) { const s = compute(name); postMessage({ name, rate: s.rate, channels: s.channels }, s.channels.map((c) => c.buffer)); }
  postMessage({ done: true });
};
