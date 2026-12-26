// The day for the explore bar: when the sun rises and sets over Budapest, which hours are worth a button, what day and hour it is there now.
import { sunPosition } from '../render/atmosphere.js';
import { DEG, clamp, lerp } from '../core/math.js';

const EDGE = -0.27;                                                // height of the middle of the sun when its upper edge touches the horizon; sunPosition bends the light already
const elevation = (day, hour) => sunPosition(day, hour).elevation / DEG;

// Hour at which the sun passes `degrees` between two hours, or null when it does not.
function passing(day, degrees, from, to) {
  let a = from, b = to; const up = elevation(day, b) > elevation(day, a);
  if ((elevation(day, a) - degrees) * (elevation(day, b) - degrees) > 0) return null;
  for (let i = 0; i < 24; i++) { const m = (a + b) / 2; if (elevation(day, m) > degrees === up) b = m; else a = m; }
  return (a + b) / 2;
}

function noon(day) {                                               // the sun is highest: found by thirds
  let a = 10, b = 14.5; for (let i = 0; i < 40; i++) { const l = a + (b - a) / 3, r = b - (b - a) / 3; if (elevation(day, l) < elevation(day, r)) a = l; else b = r; }
  return (a + b) / 2;
}

// {rise, set, noon} in hours of the clock in Budapest (summer time from the end of March to the end of October)
export function sun(day) { const n = noon(day); return { rise: passing(day, EDGE, n - 11, n), set: passing(day, EDGE, n, n + 11), noon: n }; }

// The hours of the buttons.  Night is early enough that many windows are still lit.
export function moments(day) {
  const { noon: n, set } = sun(day);
  return { dawn: passing(day, 1.5, n - 11, n), noon: n, golden: passing(day, 6, n, n + 11), blue: passing(day, -4.5, n, n + 11), night: Math.min(23.5, Math.max(21.5, set + 2.4)) };
}

// Words along a ruler: each as near to its own point as its neighbours allow.  at: wanted middles, in order; wide: widths.  -> left edges
export function spread(at, wide, gap, length) {
  const left = at.map((x, i) => x - wide[i] / 2), n = left.length;
  for (let i = 0, least = 0; i < n; i++) { left[i] = Math.max(left[i], least); least = left[i] + wide[i] + gap; }
  for (let i = n - 1, most = length; i >= 0; i--) { left[i] = Math.min(left[i], most - wide[i]); most = left[i] - gap; }
  return left;
}

// Colour of the sky for a height of the sun, for the band behind the hour slider: night, blue hour, red at the horizon, gold, day.
const TONES = [[-18, [54, 66, 92]], [-9, [72, 92, 126]], [-4, [122, 142, 170]], [-0.8, [217, 138, 110]], [5, [240, 205, 140]], [16, [226, 232, 224]], [60, [205, 226, 232]]];
export function tone(degrees) {
  const d = clamp(degrees, TONES[0][0], TONES.at(-1)[0]); let i = 1; while (d > TONES[i][0]) i++;
  const [a, p] = TONES[i - 1], [b, q] = TONES[i], t = (d - a) / (b - a); return p.map((v, k) => Math.round(lerp(v, q[k], t)));
}
export const band = (day, steps = 48) => `linear-gradient(90deg, ${Array.from({ length: steps + 1 }, (_, i) => `rgb(${tone(elevation(day, i / steps * 24)).join(' ')})`).join(', ')})`;

// ---- calendar ----
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'], LENGTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
export const firstOf = (month) => 1 + LENGTH.slice(0, month).reduce((a, b) => a + b, 0);          // month 0..11 -> day 1..365
export function dateOf(day) { let m = 0, d = day; while (d > LENGTH[m]) d -= LENGTH[m++]; return `${d} ${MONTHS[m]}`; }
export const clockText = (hour) => { const t = Math.floor((((hour % 24) + 24) % 24) * 60 + 1e-6); return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`; };

// Day of the year (1..365) and hour in Budapest at a moment, wherever the computer stands.
export function inBudapest(date = new Date()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Budapest', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(date).map((x) => [x.type, +x.value]));
  return { day: Math.min(365, firstOf(p.month - 1) + Math.min(p.day, LENGTH[p.month - 1]) - 1), hour: p.hour + p.minute / 60 };
}

// ---- weather ----
const ORDER = ['clear', 'fair', 'broken', 'cloudy', 'overcast', 'rain', 'storm', 'snow', 'fog'], CALLED = { broken: 'cloudy' };
// [[key in WEATHER, what it is called], ...] in the order of the bar; what is not known here comes last under its own name
export const weathers = (table) => Object.keys(table).sort((a, b) => (ORDER.indexOf(a) + 99) % 99 - (ORDER.indexOf(b) + 99) % 99).map((k) => [k, CALLED[k] ?? k]);
