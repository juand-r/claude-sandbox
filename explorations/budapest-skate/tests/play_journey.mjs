// The most that textures and buffers take together while the player goes from one place to another: the old regions have to go before the new ones come.
//
//   node tests/play_page.mjs tests/play_journey.mjs dir --size 480x270 --tier low --fps 30 --query compress=etc
//
// The places are those with the largest landmarks.  Each line tells the megabytes before the journey, the most on the way, and those at its end.
// The picture is small, so that it goes fast: a tablet has 30 MB more (`targets` tells what the picture takes here; 32 there).
const PLACES = { parliament: [500, -1010], castle: [-60, 160], heroes: [2830, -1880], market: [1400, 1200], basilica: [960, -330] };

// Runs in the page: every change of the two sums is seen, also those between two frames.
function watch() {
  const s = window.game.gpu.stats, now = { textures: s.textures, buffers: s.buffers }, P = window.peak = { most: 0, now: () => now.textures + now.buffers };
  for (const k of Object.keys(now)) Object.defineProperty(s, k, { enumerable: true, get: () => now[k], set: (v) => { now[k] = v; P.most = Math.max(P.most, P.now()); } });
}
const go = ([x, z]) => `const g = window.game, P = window.peak; g.missions.cancel(); P.before = P.most = P.now(); g.ui.travels.go({ x: ${x}, z: ${z} });`;
const told = () => { const mb = (v) => +(v / 1e6).toFixed(1), P = window.peak; return { before: mb(P.before), most: mb(P.most), end: mb(P.now()), targets: mb(window.game.renderer.held), regions: window.game.city.regions.size }; };

export default {
  ticket: 'skate', touch: true,
  scenes: Object.entries(PLACES).map(([name, at], i) => ({ name, settle: !i, seconds: 120, js: `${i ? '' : `(${watch})();`} ${go(at)}`, until: '!g.ui.travels.busy && g.whole && g.features.every((f) => f.done !== false)', after: `(${told})()` })),
};
