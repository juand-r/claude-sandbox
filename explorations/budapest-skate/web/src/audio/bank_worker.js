import { compute } from './bank.js';
onmessage = (e) => {
  const t = performance.now(), s = compute(e.data);
  postMessage({ name: e.data, rate: s.rate, loop: s.loop, channels: s.channels, ms: performance.now() - t }, s.channels.map((c) => c.buffer));
};
