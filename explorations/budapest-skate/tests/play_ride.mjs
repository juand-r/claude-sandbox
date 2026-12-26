// A long ride through Pest in the real page, for faults that only show when all parts run together, and for the growth of memory:
//
//   node tests/play_page.mjs tests/play_ride.mjs dir --size 480x270 --tier low --fps 30
//
// A robot goes from place to place for four minutes, looks where the way is free, pushes, jumps and does a trick every five seconds.
// The first runs found three errors that ended the game and that no test of a single part had seen.
//
// Not longer: the main process of the headless browser grows by some 7 MB a second meanwhile (6.6 GB after seven minutes of the game, 26 December), while the page and the graphics
// process stay at 0.8 and 0.7 GB.  It grows more slowly with the interface or the canvas hidden, and still a little with an empty page.  The cause is not known; look at a real browser.
const PLACES = [[1700, -775], [2735, -1790], [3090, -262], [2246, -46], [1638, 988], [1312, 1212], [905, -318], [1172, -1322], [400, -345]], START = [1090, -420], MINUTES = 4;

// Runs in the page, once for each step of the input.
function pilot(places, start) {
  const G = window.game, ride = window.ride = { way: 0, reached: 0 }; let n = 0, want = 0, stuck = 0, spot = [0, 0], last = null;
  G.missions.cancel(); G.skate.place(...start, 1);
  G.input.script((i) => {
    const p = G.player; if (!p) return; const t = n++, goal = places[ride.reached % places.length], [x, y, z] = p.pos;
    if (last) ride.way += Math.hypot(x - last[0], z - last[1]); last = [x, z]; if (Math.hypot(goal[0] - x, goal[1] - z) < 25) ride.reached++;
    if (t % 6 === 0) {                                             // the direction with the longest free way that does not lead away from the goal
      const hit = { n: [0, 0, 0], p: [0, 0, 0] }, to = Math.atan2(goal[0] - x, z - goal[1]); let best = -1e9;
      for (let a = -12; a <= 12; a++) { const d = p.heading + a * 0.26, free = G.solid.world.ray([x, y + 0.8, z], [Math.sin(d), 0, -Math.cos(d)], 25, hit) && Math.abs(hit.n[1]) < 0.6 ? hit.t : 25, good = free * 1.2 - Math.abs(a) * 0.4 + (stuck > 0 ? 0 : Math.cos(d - to) * 9); if (good > best) { best = good; want = d; } }
      if (t % 240 === 0) { stuck = Math.hypot(x - spot[0], z - spot[1]) < 12 ? 3 : stuck - 1; spot = [x, z]; }                   // hardly moved: the goal is forgotten for a while
    }
    const off = want - p.heading, a = Math.max(-1.7, Math.min(1.7, Math.atan2(Math.sin(off), Math.cos(off)))); i.fingers.move = [Math.sin(a), Math.cos(a)];
    i.hold('sprint', t % 600 < 300); i.hold('jump', t % 150 < 12); i.hold('trick', t % 150 >= 20 && t % 150 < 26); i.hold('reset', t % 1800 === 1799);
  });
}
const numbers = () => { const G = window.game, s = G.gpu.stats, mb = (v) => Math.round(v / 1e6); return { ...window.ride, way: Math.round(window.ride.way), heap: mb(performance.memory.usedJSHeapSize), textures: mb(s.textures), buffers: mb(s.buffers), regions: G.city.regions.size, solid: G.solid.world.list.length }; };

const minute = (_, i) => ({ name: 'minute' + (i + 1), seconds: 60, log: 20, settle: i === 0, js: i ? undefined : `(${pilot})(${JSON.stringify(PLACES)}, ${JSON.stringify(START)})`, after: `(${numbers})()`, shots: i === MINUTES - 1 ? [60] : [] });
export default { ticket: 'skate', scenes: Array.from({ length: MINUTES }, minute) };
