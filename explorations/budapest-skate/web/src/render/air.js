// The state of the air: the weathers one can choose, and how the air goes from one to another.  Plain numbers, no graphics (runs in Node).
// The result is g.air, the single place where all parts read the weather:
//   cover     share of the sky under clouds 0..1            heaps     0 layers of cloud .. 1 heaps
//   base, thick, ext, billow, fray, wave                    shape of the clouds, see clouds.js (metres, extinction per metre)
//   ice       thin fibres of ice high up 0..1               haze      optical depth of the haze straight up
//   sun       share of the direct sun that gets through on average (the shadow map of the clouds holds the pattern)
//   rain      rain falling now 0..1                         flakes    snow falling now 0..1
//   wet       wetness of the ground 0..1, dries slowly      snow      lying snow 0..1, melts slowly
//   fog       extinction per metre at the ground by fog     fogTop    height above the sea up to which the fog is thick
//   mist      morning mist over the river 0..1              wind      0 calm .. 1 storm;  windDir: where it blows to, like cam.yaw
import { clamp, lerp, smooth } from '../core/math.js';

const CLOUDLESS = { cover: 0.09, heaps: 1, base: 1500, thick: 480, ext: 0.055, billow: 300, fray: 130, wave: 40, ice: 0.42 };
// Haze of the dry weathers: with 0.09, 0.12, 0.14 and 0.18 the Parliament lay behind a veil at 440 m and Gellert Hill was grey-blue at 600 m; on photographs both have their full colours.
export const WEATHER = {
  clear:    { ...CLOUDLESS, haze: 0.07, sun: 1.00, rain: 0, flakes: 0, fog: 0, fogTop: 125, wind: 0.25 },
  fair:     { cover: 0.30, heaps: 1, base: 1300, thick: 850, ext: 0.065, billow: 360, fray: 150, wave: 60, ice: 0.30, haze: 0.09, sun: 0.75, rain: 0, flakes: 0, fog: 0, fogTop: 125, wind: 0.40 },
  broken:   { cover: 0.72, heaps: 0.20, base: 1350, thick: 560, ext: 0.055, billow: 260, fray: 110, wave: 120, ice: 0.30, haze: 0.11, sun: 0.35, rain: 0, flakes: 0, fog: 0, fogTop: 125, wind: 0.50 },
  overcast: { cover: 1.00, heaps: 0.05, base: 1000, thick: 800, ext: 0.045, billow: 280, fray: 100, wave: 200, ice: 0.30, haze: 0.12, sun: 0.02, rain: 0, flakes: 0, fog: 0, fogTop: 125, wind: 0.45 },
  rain:     { cover: 1.00, heaps: 0.05, base: 760, thick: 1800, ext: 0.060, billow: 520, fray: 180, wave: 260, ice: 0.30, haze: 0.22, sun: 0.01, rain: 1, flakes: 0, fog: 0.00028, fogTop: 500, wind: 0.65 },
  fog:      { ...CLOUDLESS, cover: 0.06, haze: 0.16, sun: 0.30, rain: 0, flakes: 0, fog: 0.0125, fogTop: 136, wind: 0.05 },
  snow:     { cover: 1.00, heaps: 0.05, base: 800, thick: 1100, ext: 0.045, billow: 420, fray: 140, wave: 200, ice: 0.30, haze: 0.16, sun: 0.02, rain: 0, flakes: 1, fog: 0.00070, fogTop: 600, wind: 0.30 },
};

// Seconds after which two thirds of a change are done.
const PACE = { cover: 4, heaps: 4, base: 6, thick: 4, ext: 4, billow: 6, fray: 6, wave: 6, ice: 6, haze: 4, sun: 4, fog: 5, fogTop: 5, wind: 3 };
const SOAK = 14, DRY = 170, WHITEN = 26, MELT = 150;               // seconds from dry to wet and back, from bare to white and back
const FROST = 8;                                                   // how much longer snow lies in the middle of winter
const DAMP = { fog: 0.35, snow: 0.25 };                            // wetness that a weather keeps up without rain

const toward = (a, b, tau, dt) => b + (a - b) * Math.exp(-dt / tau);

// Everything as it is after the weather has lasted for a while.
export function settled(name) {
  const w = WEATHER[name]; if (!w) throw new Error('Unknown weather: ' + name);
  return { ...w, wet: Math.max(w.rain, DAMP[name] ?? 0), snow: w.flakes, mist: 0, windDir: 2.1 };
}

// Winter by the calendar: 1 in the middle of January, 0 from April to October.
export const winter = (day) => Math.max(0, Math.cos((day - 17) / 365 * 2 * Math.PI)) ** 1.5;

// One step towards the weather `name`.  hurry: how much faster than in reality the clock runs (only drying and melting follow it); cold: 0..1
export function step(air, name, dt, hurry = 1, cold = 0) {
  const w = WEATHER[name]; if (!w) throw new Error('Unknown weather: ' + name);
  for (const k in PACE) air[k] = toward(air[k], w[k], PACE[k], dt);
  const closed = smooth(0.72, 0.95, air.cover);                    // nothing falls before the clouds are there
  air.rain = toward(air.rain, w.rain * closed, 2.5, dt); air.flakes = toward(air.flakes, w.flakes * closed, 3, dt);
  if (air.rain < 0.004 && !w.rain) air.rain = 0;
  if (air.flakes < 0.004 && !w.flakes) air.flakes = 0;
  const h = dt * Math.max(1, hurry), least = DAMP[name] ?? 0;
  const thaw = air.flakes > 0.05 ? 0 : 1 / (MELT * lerp(1, FROST, cold)) + air.rain / 40;
  const melted = h * thaw * 0.8 * Math.min(1, air.snow * 4);       // melting snow keeps the ground wet
  air.wet = clamp(air.rain > 0.03 ? air.wet + dt * air.rain / SOAK : air.wet < least ? Math.min(least, air.wet + dt * 0.01) : Math.max(least, air.wet - h / DRY + melted), 0, 1);
  air.snow = clamp(air.snow + dt * air.flakes / WHITEN - h * thaw * (air.snow > 0 ? 1 : 0), 0, 1);
  return air;
}

// Mist stands over the water on calm mornings, longest in autumn.  elevation in degrees
export function mistAt(air, day, hour, elevation) {
  if (hour > 12.5) return 0;
  const season = 0.55 + 0.45 * Math.cos((day - 285) / 365 * 2 * Math.PI), calm = 1 - smooth(0.3, 0.6, air.wind), open = 1 - smooth(0.5, 0.9, air.cover);
  return season * calm * open * smooth(-10, -1, elevation) * (1 - smooth(8, 24, elevation)) * (1 - air.rain);
}

// How much cloud the volume gets: a closed cover needs more than the last per cent.
export const closedCover = (cover) => cover + lerp(0, 0.55, smooth(0.86, 1, cover));
