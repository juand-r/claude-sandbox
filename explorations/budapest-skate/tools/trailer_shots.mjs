// The shots of the trailer (tools/trailer.mjs films them).  begin, input and camera run in the page; T has mix, smooth, mix3, aim, ground, DEG; t: seconds, u: 0..1 of the shot.
// The evening passes 1000 times too fast for the game's slow eye, so the exposure is set anew in each frame (sky.cut).
// mode 'play' is the drawing that takes on colour, 'explore' the finished city.  place: x, z, heading in radians.  lead: seconds of play before the camera runs.
import { goodPlayer } from '../tests/skate_robot.mjs';

// The good player of the robot tests, as a function that can go into the page.
export const robot = (seed, lead = 0) => `(() => { ${RNG}; ${KEYS}; const hit = { n: [0, 0, 0], p: [0, 0, 0] }; const f = (${goodPlayer.toString()})(${seed}); return (i, t, G) => f(i, t + LEAD, G); })()`.replace('LEAD', lead);
const RNG = `const rng = (s) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }`;
const KEYS = `const keys = (i, k) => { i.fingers.move = k.move ?? [0, 0]; for (const n of ['jump', 'trick', 'grab', 'grind', 'sprint', 'brake']) i.hold(n, !!k[n]); }`;

// A straight flight: from a to b (metres above the sea), always looking at c .. d.
const flight = (a, b, c, d = c) => `(G, t, u, T) => { const e = u; G.cam.pos = T.mix3(${JSON.stringify(a)}, ${JSON.stringify(b)}, e); T.aim(G.cam.pos, T.mix3(${JSON.stringify(c)}, ${JSON.stringify(d)}, e)); }`;
// Beside or before the skater: metres ahead (+) or behind, to his right, above the wheels; follows softly.
const beside = (ahead, right, up, look = 0.5) => `(G, t, u, T) => { const p = G.player, F = T.F, h = F.h = F.h === undefined || t <= 0.001 && !F.ran ? p.heading : F.h + Math.atan2(Math.sin(p.heading - F.h), Math.cos(p.heading - F.h)) * 0.05; F.ran = true;
  const s = Math.sin(h), c = -Math.cos(h), y = F.y = F.y === undefined ? p.pos[1] : F.y + (p.pos[1] - F.y) * 0.2, q = [p.pos[0] + s * ${ahead} - c * ${right}, y + ${up}, p.pos[2] + c * ${ahead} + s * ${right}]; q[1] = Math.max(q[1], T.ground(q[0], q[2]) + 0.35); G.cam.pos = q; T.aim(q, [p.pos[0], y * 0.3 + p.pos[1] * 0.7 + ${look}, p.pos[2]]); }`;
// Rides on, with a jump and its trick at these times.
const riding = (...jumps) => `(i, t) => { i.fingers.move = [0, 1]; i.hold('sprint', true); const j = ${JSON.stringify(jumps)}.find((a) => t > a - 0.35 && t < a + 0.6); i.hold('jump', j !== undefined && t < j); i.hold('trick', j !== undefined && t > j + 0.15 && t < j + 0.3); }`;
const COLOUR = 'G.paint.wave(() => true, G.cam.pos[0], G.cam.pos[2], Infinity); G.paint.settle();';
const ride = (name, place, seed, lead, seconds, more = {}) => ({ name, seconds, mode: 'play', place, hour: 15, day: 150, input: robot(seed, lead), lead, ...more });

// ---- The first shot: up the great stairs of the Fisherman's Bastion, through the arch at their top, and out of a small window of the arcade towards the Parliament ----
// Smooth curve (natural cubic spline) through values at given times.
function spline(times, values) {
  const n = times.length, h = times.slice(1).map((t, i) => t - times[i]), m = Array(n).fill(0), c = [], d = [];
  for (let i = 1; i < n - 1; i++) { const r = 6 * ((values[i + 1] - values[i]) / h[i] - (values[i] - values[i - 1]) / h[i - 1]), k = 2 * (h[i - 1] + h[i]) - h[i - 1] * (c[i - 1] ?? 0); c[i] = h[i] / k; d[i] = (r - h[i - 1] * (d[i - 1] ?? 0)) / k; }
  for (let i = n - 2; i > 0; i--) m[i] = d[i] - c[i] * m[i + 1];
  return (t) => { let i = 0; while (i < n - 2 && t > times[i + 1]) i++; const a = (times[i + 1] - t) / h[i], b = 1 - a; return a * values[i] + b * values[i + 1] + ((a ** 3 - a) * m[i] + (b ** 3 - b) * m[i + 1]) * h[i] * h[i] / 6; };
}
// The way in the measure of pipeline/landmarks/fishermans_bastion.py (x along the front, y into the hill, z up from the square; metres).
// second, x, y, z, direction of view (0: into the hill, 90: left of that, 180: to the river), up or down, angle of the lens
const WAY = [
  [0.0, -47, -140, 24, -12, -7, 50], [0.9, -45.3, -136, 23.2, -12, -7, 50], [2.35, -30, -92, 9, -11, -3, 54], [3.6, -12.5, -46, -6.5, -2, 5, 60], [4.6, -8.9, -20, -9.6, 2, 13, 64],
  [5.4, -9.3, -3.5, -5.6, 26, 14, 66], [6.0, -13.6, 5.0, -3.2, 66, 12, 66], [6.6, -20.3, 7.2, -0.2, 84, 7, 66], [7.15, -26.6, 8.3, 2.3, 92, 2, 66], [7.6, -31.6, 8.9, 2.6, 112, 0, 66],
  [8.1, -37.6, 8.0, 2.6, 146, 0, 66], [8.55, -41.5, 4.2, 2.55, 176, 0.5, 66], [8.95, -42.5, -0.6, 2.5, 191, 1, 64], [9.3, -41.6, -4.7, 2.5, 193, 1, 60], [9.6, -40.8, -8.1, 2.55, 192, 1.2, 54], [10.2, -39.2, -17.5, 3.3, 193, 1, 48], [10.8, -39.4, -41, 8.5, 194.5, 0, 42], [11.4, -41.5, -81, 20, 196, -1.4, 38], [12.1, -45, -138, 34, 196.4, -2.6, 35], [13.2, -50, -212, 45, 198.2, -3.4, 34], [14.5, -56, -300, 53, 200.6, -4.2, 33],
];
const BASTION = { x: -403.22, y: 166.7, z: -491.09, yaw: 111 };
const way = WAY[0].map((_, k) => spline(WAY.map((w) => w[0]), WAY.map((w) => w[k])));
function onTheWay(t) {
  const [, x, y, z, turn, up, fov] = way.map((f) => f(t)), a = BASTION.yaw * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
  return [BASTION.x + x * c - y * s, BASTION.y + z, BASTION.z - x * s - y * c, (BASTION.yaw + 138 - turn) * Math.PI / 180, up * Math.PI / 180, fov * Math.PI / 180].map((v) => +v.toFixed(5));
}
// The sun goes back twenty minutes while the camera is under the vaults: it lights the walls first, and stands on the horizon beside the dome in the end.
const bastion = (seconds) => `(G, t, u, T) => { G.clock.hour = T.mix(5.4, 5.05, T.smooth(Math.min(1, Math.max(0, (t - 7) / 2.2)))); const W = ${JSON.stringify(Array.from({ length: Math.round(seconds * 60) + 2 }, (_, i) => onTheWay(i / 60)))}, w = W[Math.max(0, Math.min(W.length - 1, Math.round(t * 60)))]; G.cam.pos = w.slice(0, 3); [G.cam.yaw, G.cam.pitch, G.cam.fov] = w.slice(3); }`;

export const SHOTS = [
  { name: 'opening', seconds: 14.4, at: [-300, -540], hour: 5.4, day: 170, weather: 'fair', camera: bastion(14.4) },
  { name: 'paper', seconds: 4.5, mode: 'play', place: [120, -1035, 1.5], hour: 10, day: 150, fov: 50, camera: flight([60, 108, -1080], [150, 110, -1060], [431, 140, -1020]) },
  { name: 'dog', seconds: 3.2, mode: 'play', place: [2790, -1845, 0.78], hour: 16.5, day: 150, fov: 48, input: riding(1.5), lead: 0.3, camera: beside(2.6, 1.0, 0.45, 0.45) },
  { name: 'basilica', seconds: 4.2, mode: 'play', place: [905, -312, 1.62], hour: 17, day: 150, fov: 66, input: riding(1.3, 3.2), lead: 0.8, camera: beside(-4.0, 1.4, 0.7, 1.9) },
  ride('wall', [790, 140, 0], 2, 6.4, 2.8),
  { name: 'enemy', seconds: 5, mode: 'play', place: [1630, 360, 0], hour: 16, day: 150, fov: 55, begin: `async (G) => { ${COLOUR} await G.enemy.demo('mop', 0, { play: true, view: 'front34', at: [1600, 360] }); for (let i = 0; i < 900 && !G.enemy.pos; i++) { G.frame(1e-4); await new Promise((ok) => setTimeout(ok, 5)); } }`, lead: 2.5, camera: '(G) => { if (G.enemy.pos) G.enemy.demonstration.look(); }' },
  ride('ledge', [-330, -560, 0.5], 2, 9.6, 2.5),
  ride('kerb', [1650, -700, 0.78], 2, 20.2, 2.4),
  { name: 'wave', seconds: 5.5, mode: 'play', place: [600, -640, 0], hour: 17, day: 150, fov: 58, begin: '(G) => { G.paint.wave(() => true, 480, -950, 150); }', camera: flight([60, 240, -560], [170, 215, -640], [520, 105, -980], [620, 105, -900]) },
  { name: 'glide', seconds: 5, mode: 'play', place: [880, 1130, -0.325], hour: 18.6, day: 150, fov: 64, begin: `(G) => { ${COLOUR} const k = G.skate; k.goTo(880, 300, 1130); k.v[0] = -5; k.v[2] = -14; }`, input: "(i) => { i.fingers.move = [0, 1]; i.hold('jump', true); }", lead: 2.2, camera: beside(-5.5, 1.3, 1.9, 0.6) },
  { name: 'bastion', seconds: 3.2, at: [-380, -480], hour: 5.4, day: 170, fov: 55, camera: flight([-235, 196, -430], [-268, 188, -530], [-425, 185, -470]) },
  { name: 'bridge', seconds: 3.6, at: [300, 0], hour: 19.3, day: 170, weather: 'fair', fov: 55, camera: flight([470, 110, 270], [390, 106, 110], [255, 116, -130]) },
  { name: 'snow', seconds: 3.2, at: [3100, -1900], hour: 13.5, day: 20, weather: 'snow', fov: 52, camera: flight([3049, 109.6, -1966], [3085, 111, -1950], [3190, 121, -1925]) },
  { name: 'rain', seconds: 3.2, at: [1777, -801], hour: 19.6, day: 285, weather: 'rain', fov: 60, camera: flight([1740, 108.7, -773], [1760, 110.6, -788], [1850, 111, -850]) },
  { name: 'parliament', seconds: 3.6, at: [300, -1000], hour: 21.6, day: 170, fov: 58, camera: flight([90, 104, -760], [170, 116, -900], [431, 135, -1020]) },
  { name: 'evening', seconds: 5.5, at: [500, 300], hour: 18.6, day: 170, weather: 'fair', fov: 58, camera: `(G, t, u, T) => { G.clock.hour = T.mix(18.6, 21.8, T.smooth(u)); G.sky.cut = true; G.cam.pos = T.mix3([600, 175, 700], [520, 150, 420], u); T.aim(G.cam.pos, T.mix3([300, 105, -260], [262, 108, -200], u)); }` },
];
