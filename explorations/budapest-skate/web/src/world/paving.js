// Paving of famous squares: patterns in metres, in the frame of the square (origin and front from pipeline/squares.py by way of city/index.json, where the photographs are named too).
// Each pattern mixes two materials: cut stone with a colour of its own (`stone`, `share` = 1) and setts (`share` = 0).  Every edge is as soft as the pixel is wide in the direction across it,
// and what is smaller than a pixel turns into its mean, so nothing flickers far away.
import { DEG } from '../core/math.js';

const f = (x) => (Number.isInteger(x) ? x.toFixed(1) : x.toFixed(5));

// look -> function below, or for a square of plain slabs: size of a slab along and across the course (metres), two colours, share of the second one, turn of the courses in degrees
const PATTERN = {
  trinity: 'trinitySquare', bastion: 'bastionSquare', basilica: 'basilicaSquare', nyugati: 'stationSquare', kossuth: 'parliamentSquare',
  heroes: 'heroesSquare', vorosmarty: 'poetSquare', vaci: 'vaciStreet', deak: 'deakStreet', zrinyi: 'zrinyiStreet', herzl: 'synagogueSquare',
  szell: 'moscowSquare',
  kalvin: { size: [0.60, 0.30], colour: [0.170, 0.152, 0.130], other: [0.128, 0.122, 0.114], share: 0.45 },
  marc15: { size: [1.20, 0.60], colour: [0.258, 0.245, 0.218], other: [0.205, 0.195, 0.176], share: 0.30 },
  liszt: { size: [0.30, 0.30], colour: [0.108, 0.109, 0.110], other: [0.132, 0.131, 0.128], share: 0.30, turn: 45 },
  jnador: 'palatineSquare', ferenciek: 'franciscanSquare',
};
const v3 = (c) => `vec3(${c.map(f).join(', ')})`;
const plain = (p) => { const a = (p.turn ?? 0) * DEG, c = f(Math.cos(a)), s = f(Math.sin(a)), turn = (v) => `mat2(${c}, ${s}, -${s}, ${c}) * ${v}`; return `plainSlabs(${turn('q')}, vec2(${p.size.map(f).join(', ')}), ${v3(p.colour)}, ${v3(p.other)}, ${f(p.share)}, ${turn('qx')}, ${turn('qy')})`; };
const call = (name) => { const p = PATTERN[name]; if (!p) throw new Error('No pattern for the square ' + name); return typeof p === 'string' ? `${p}(q, qx, qy)` : plain(p); };

// looks: city/index.json.  Without frames (a city packed before the squares were known) there is no pattern and no code.
export const pavingGlsl = (looks) => {
  const own = looks.map((l, i) => ({ ...l, i })).filter((l) => l.at); if (!own.length) return 'bool ownPaving(int look) { return false; }\nSkin paving(int look, vec2 w, vec2 dx, vec2 dy) { return Skin(vec3(1.0, 0.0, 1.0), 1.0, vec2(0.0), 0.0); }';
  const first = own[0].i, last = own.at(-1).i; if (last - first + 1 !== own.length) throw new Error('The looks of the squares must stand side by side in ground_look.py');
  return `
struct Pave { vec3 stone; float share; vec3 sett; int layer; float gap; };                            // colours are linear; layer: texture of the setts; gap: share of open joints between the stones
const vec3 TRAVERTINE = vec3(0.400, 0.362, 0.295), REDSTONE = vec3(0.235, 0.105, 0.075), GREYSTONE = vec3(0.125, 0.130, 0.136), OCHRE = vec3(0.365, 0.290, 0.190);

float into(float d, float w) { return saturate(0.5 - d / max(w, 1e-4)); }                              // share of a pixel of width w that lies where d < 0
float span(float v, float a, float b, float w) { w = max(w, 1e-4); return saturate((min(v + 0.5 * w, b) - max(v - 0.5 * w, a)) / w); }      // ... where a < v < b
float across(vec2 e, vec2 dx, vec2 dy) { return abs(dot(e, dx)) + abs(dot(e, dy)); }                   // width of a pixel in the direction e
// e: metres to the next joint along x and along y, size: of the slab, w: width of the pixel both ways.  -> share of the joint in the pixel, how much of the single slab can still be told (1 near, 0 far)
vec2 joints(vec2 e, vec2 size, float joint, vec2 w) {
  vec2 wide = max(vec2(joint), w), line = saturate(0.5 + (0.5 * wide - e) / max(w, 1e-4)) * joint / wide, far = saturate(2.0 * w / size - 0.6); line = mix(line, joint / size, far);
  return vec2(max(line.x, line.y), 1.0 - max(far.x, far.y));
}
vec2 widths(vec2 dx, vec2 dy) { return vec2(across(vec2(1, 0), dx, dy), across(vec2(0, 1), dx, dy)); }
// Slabs in rows along x.  -> share of the joint, tone of the slab -0.5..0.5
vec2 slabs(vec2 q, vec2 size, float joint, float shift, vec2 dx, vec2 dy) {
  float row = floor(q.y / size.y); q.x += shift * size.x * mod(row, 2.0); vec2 n = vec2(floor(q.x / size.x), row), j = joints(0.5 * size - abs(q - (n + 0.5) * size), size, joint, widths(dx, dy));
  return vec2(j.x, (hash12(n + 0.5) - 0.5) * j.y);
}
// Colour of slabs of two kinds, share: that of the second one; h: number of the slab 0..1, near: can it be told from its neighbours
vec3 twoKinds(vec3 a, vec3 b, float share, float h, float near) { return mix(a, b, mix(share, step(h, share), near)) * (1.0 + 0.20 * (fract(h * 37.0) - 0.5) * near); }
// Slabs of several sizes: in each metre of a course of 0.5 m one long slab, two halves or two narrow ones.  -> share of the joint, number of the slab 0..1, how much of it can still be told
vec3 mixedSlabs(vec2 q, float joint, vec2 dx, vec2 dy) {
  const vec2 CELL = vec2(1.0, 0.5); float row = floor(q.y / CELL.y); q.x += hash12(vec2(row, 7.5)); vec2 n = vec2(floor(q.x / CELL.x), row), l = q - n * CELL; float h = hash12(n + 0.5);
  vec2 size = CELL / (h < 0.42 ? vec2(1.0) : h < 0.82 ? vec2(2.0, 1.0) : vec2(1.0, 2.0)), m = floor(l / size), j = joints(0.5 * size - abs(l - (m + 0.5) * size), size, joint, widths(dx, dy));
  return vec3(j.x, hash12(n * 2.0 + m + 0.25), j.y);
}
// Large slabs without right angles: every place belongs to the nearest of a scatter of points.  -> as above
vec3 brokenSlabs(vec2 q, float size, float joint, vec2 dx, vec2 dy) {
  vec2 p = q / size, c = floor(p), a = vec2(0.0), b = a, id = a; float da = 99.0, db = 99.0;
  for (int i = 0; i < 9; i++) { vec2 g = c + vec2(i % 3, i / 3) - 1.0, o = g + 0.15 + 0.7 * vec2(hash12(g + 0.5), hash12(g + 31.5)) - p; float d = dot(o, o); if (d < da) { db = da; b = a; da = d; a = o; id = g; } else if (d < db) { db = d; b = o; } }
  float l = max(length(b - a), 1e-3); vec2 j = joints(vec2(0.5 * (db - da) / l * size, 9.0), vec2(size, 99.0), joint, vec2(across((b - a) / l, dx, dy), 0.0)); return vec3(j.x, hash12(id + 0.25), j.y);
}
// Band of stars: black ground, pale stars, red half rounds between them.  u: metres along the band, v: -1..1 across it
vec3 stars(float u, float v, float px) {
  float near = saturate(1.6 - px * 14.0); vec3 mean = vec3(0.165, 0.110, 0.085); if (near <= 0.0) return mean;
  vec2 p = vec2(abs(fract(u / 0.26) - 0.5) * 2.0, abs(v)); float w = px * 8.0, star = min(p.x + p.y, 1.33 * max(p.x, p.y)) - 0.72, red = length((p - vec2(1.0, 1.05)) * vec2(1.0, 0.95)) - 0.62;
  return mix(mean, mix(mix(vec3(0.022), REDSTONE, into(red, w)), TRAVERTINE, into(star, w)), near);
}
void put(inout Pave o, vec3 c, float k) { o.stone = mix(o.stone, c, k); o.share = max(o.share, k); }     // cut stone over whatever lies there
void setts(inout Pave o, float k) { o.share *= 1.0 - k; }

// One of the round slabs with its rings; d: distance from its middle, a: metres along the ring of stars, r: outer radius of the last ring
void lobe(inout Pave o, float d, float a, float r, float w) {
  put(o, REDSTONE, into(d - r * 1.075, w)); put(o, TRAVERTINE, into(d - r, w)); if (d < r * 0.86) put(o, stars(a, (d - 0.735 * r) / (0.105 * r), w), span(d, 0.63 * r, 0.84 * r, w));
  put(o, OCHRE, into(d - 0.62 * r, w)); put(o, TRAVERTINE, into(d - 0.50 * r, w)); put(o, GREYSTONE, into(d - 0.455 * r, w));
}
// Circle of 8 (small) or 12 (large) of them.  p: from the middle; turn: direction of the first one
void circleOfEight(inout Pave o, vec2 p, float turn, vec2 dx, vec2 dy) {
  float r = length(p); if (r > 6.3) return; vec2 e = p / max(r, 0.01); float w = across(e, dx, dy), a = atan(p.y, p.x) - turn, k = floor(a / (PI / 4.0) + 0.5) * PI / 4.0 + turn;
  put(o, TRAVERTINE, into(r - 5.9, w)); put(o, REDSTONE, span(r, 5.12, 5.38, w));
  vec2 m = 3.92 * vec2(cos(k), sin(k)), s = p - m; float d = length(s), wd = across(s / max(d, 0.01), dx, dy);
  if (r > 2.5) { put(o, stars(a * 2.72, (r - 2.72) / 0.14, w), span(r, 2.58, 2.86, w)); lobe(o, d, atan(s.y, s.x) * 1.1, 1.5, wd); }
  put(o, TRAVERTINE, into(r - 2.56, w)); setts(o, into(r - 2.38, w)); put(o, TRAVERTINE, into(r - 1.2, w)); put(o, GREYSTONE, into(r - 0.68, w));
}
void circleOfTwelve(inout Pave o, vec2 p, vec2 dx, vec2 dy) {
  float r = length(p); if (r > 8.4) return; vec2 e = p / max(r, 0.01); float w = across(e, dx, dy), a = atan(p.y, p.x), k = (floor(a / (PI / 6.0)) + 0.5) * PI / 6.0; vec2 to = vec2(cos(k), sin(k)), side = vec2(-to.y, to.x);
  put(o, TRAVERTINE, into(r - 8.05, w)); setts(o, into(r - 7.75, w));
  vec2 q = vec2(dot(p, to), dot(p, side)); float along = q.x - 7.03, half_ = 0.72; put(o, TRAVERTINE, into(abs(along) + abs(q.y) - half_, across(to, dx, dy) + across(side, dx, dy)));
  put(o, TRAVERTINE, into(r - 6.3, w)); put(o, REDSTONE, into(r - 6.02, w));
  vec2 s = q - vec2(4.95, 0.0); float d = length(s); if (r > 3.7) lobe(o, d, atan(s.y, s.x), 1.27, across((s.x * to + s.y * side) / max(d, 0.01), dx, dy));
  put(o, TRAVERTINE, into(r - 3.95, w)); put(o, REDSTONE, span(r, 3.72, 3.84, w)); put(o, vec3(0.03), span(r, 3.46, 3.60, w)); put(o, REDSTONE, into(r - 3.40, w));
  float ray = abs(q.y) - 0.24 * sqrt(max(0.0, 1.0 - pow(abs(q.x - 2.1) / 1.05, 1.5))); put(o, TRAVERTINE, into(ray, across(side, dx, dy)) * step(1.05, q.x) * step(q.x, 3.15));
  put(o, TRAVERTINE, into(r - 1.08, w)); put(o, GREYSTONE, into(r - 0.52, w));
}

// St Stephen's Square.  The stairs begin 60.7 m before the middle of the Basilica.  All lines come in pairs 1.25 m apart; the axis of the paving lies 0.4 m to the left of that of the church.
float pair(float v, float a, float w) { return span(v, a - 0.16, a + 0.16, w) + span(v, a + 1.09, a + 1.41, w); }
Pave basilicaSquare(vec2 q, vec2 dx, vec2 dy) {
  Pave o = Pave(TRAVERTINE, 0.0, vec3(0.152, 0.140, 0.128), MAT_SETT_SMALL, 0.0); float wx = across(vec2(1, 0), dx, dy), wy = across(vec2(0, 1), dx, dy); vec2 A = vec2(-0.35, 68.95), p = q - A; float x = abs(p.x), r = length(p);
  if (q.y < 58.0) return o;
  if (q.y < A.y + 18.4) {                                          // beside the circles: a grid of double lines, and round them a double arc
    float w = across(p / max(r, 0.01), dx, dy), in_ = p.y > 0.0 ? r - 19.9 : x - 19.9;
    put(o, TRAVERTINE, (pair(x, 28.8, wx) + pair(q.y, 67.4, wy) * step(7.9, x) + pair(q.y, 78.0, wy)) * step(0.0, in_)); put(o, TRAVERTINE, pair(q.y, 67.4, wy) * step(7.9, x) + pair(q.y, 59.5, wy) * step(x, 19.9));
    put(o, TRAVERTINE, p.y > 0.0 ? pair(r, 18.25, w) : pair(x, 18.25, wx));
  } else {                                                         // to the street: two double bands beside the axis, a double line across each 11.25 m and a round slab between two of them
    float t = q.y - 88.6, v = mod(t, 11.25); put(o, TRAVERTINE, pair(x, 5.0, wx) + (pair(v, 0.0, wy) + span(v, 11.09, 11.25, wy)) * step(x, 5.2));
    vec2 s = vec2(p.x, v - 5.55); float d = length(s), w = across(s / max(d, 0.01), dx, dy); put(o, TRAVERTINE, into(d - 0.86, w)); put(o, GREYSTONE * 1.15, into(d - 0.68, w));
  }
  circleOfEight(o, p - vec2(-0.1, 13.25), -PI / 2.0, dx, dy); vec2 fold = vec2(p.x < 0.0 ? -1.0 : 1.0, 1.0); circleOfEight(o, vec2(x - 12.35, p.y - 4.8), atan(-4.8, -12.35), dx * fold, dy * fold); circleOfTwelve(o, p, dx, dy);
  return o;
}

// The square north of Matthias Church: rings of dark and pale slabs, each slab in the ring in which its middle lies.  Origin: the bed in the middle.
Pave bastionSquare(vec2 q, vec2 dx, vec2 dy) {
  const vec2 SIZE = vec2(0.92, 0.46); float row = floor(q.y / SIZE.y), x = q.x + 0.5 * SIZE.x * mod(row, 2.0); vec2 c = vec2((floor(x / SIZE.x) + 0.5) * SIZE.x - 0.5 * SIZE.x * mod(row, 2.0), (row + 0.5) * SIZE.y);
  float R = length(q), w = across(q / max(R, 0.01), dx, dy), r = length(c * vec2(1.0, 0.88)); vec2 s = slabs(q, SIZE, 0.008, 0.5, dx, dy); vec3 dark = vec3(0.092, 0.097, 0.102), pale = vec3(0.285, 0.285, 0.270);
  float light = step(5.6, r) * step(r, 7.5) + step(8.6, r) * step(r, 10.0) + step(11.1, r) * step(r, 12.0) + step(12.7, r), ring = into(13.4 - R, w);        // edges of the rings on the photograph, in metres
  vec3 c0 = mix(dark, pale, min(light, 1.0)) * (1.0 + 0.22 * s.y); return Pave(mix(c0, pale * 1.08, ring), 1.0, vec3(0.0), MAT_SETT_SMALL, s.x * (1.0 - ring));
}

// Round Matthias Church: setts in straight courses along the church, pale rings, a pale line round the church.  Places in its frame.
Pave trinitySquare(vec2 q, vec2 dx, vec2 dy) {
  Pave o = Pave(TRAVERTINE, 0.0, vec3(0.118, 0.121, 0.128), MAT_SETT_LARGE, 0.0); const vec2 STATUE = vec2(34.30, -37.90), COLUMN = vec2(10.70, 66.30), DOOR = vec2(0.40, 37.40);
  vec2 s = q - STATUE, c = q - COLUMN, d = q - DOOR; float r = length(s), t = length(c), u = length(d), w = across(s / max(r, 0.01), dx, dy), v = across(c / max(t, 0.01), dx, dy), wx = across(vec2(1, 0), dx, dy), wy = across(vec2(0, 1), dx, dy);
  if (r < 17.0) {                                                  // the statue of St Stephen: a pale ring and four pale lines to it, small setts inside
    if (r < 15.0) { o.layer = MAT_SETT_SMALL; o.sett = vec3(0.150, 0.148, 0.142); }
    vec2 e = mat2(0.866, 0.5, -0.5, 0.866) * s; put(o, TRAVERTINE, (span(e.x, -0.2, 0.2, across(vec2(0.866, -0.5), dx, dy)) + span(e.y, -0.2, 0.2, across(vec2(0.5, 0.866), dx, dy))) * step(r, 15.0)); put(o, TRAVERTINE, span(r, 14.95, 16.0, w)); put(o, TRAVERTINE, into(r - 5.4, w));
  }
  if (t < 12.5) {                                                  // the Trinity column
    if (t < 11.4) { o.layer = MAT_SETT_SMALL; o.sett = vec3(0.095, 0.097, 0.102); }
    put(o, TRAVERTINE * 0.85, span(t, 11.35, 11.9, v)); put(o, TRAVERTINE * 0.95, into(t - 7.9, v));
  }
  float out_ = into(u - 4.95, across(d / max(u, 0.01), dx, dy)); put(o, TRAVERTINE, span(q.y, 37.2, 37.7, wy) * step(abs(q.x), 20.3) * (1.0 - out_)); put(o, TRAVERTINE, span(u, 4.45, 4.95, across(d / max(u, 0.01), dx, dy)) * step(37.4, q.y));      // the forecourt with the half round before the door
  return o;
}

// Before the Western Station.  Origin and front are those of the station, x = 0 is its middle.
Pave stationSquare(vec2 q, vec2 dx, vec2 dy) {
  vec2 s = slabs(q.yx, vec2(0.80, 0.40), 0.007, 0.5, dx.yx, dy.yx); float w = across(vec2(1, 0), dx, dy), x = mod(q.x + 2.6, 7.4);
  float grey = span(x, 0.0, 2.3, w) + span(x, 7.4, 9.7, w), dark = span(x, 5.7, 6.4, w); vec3 c = mix(vec3(0.345, 0.285, 0.215), vec3(0.150, 0.146, 0.140), min(grey, 1.0)); c = mix(c, vec3(0.105, 0.103, 0.100), dark);
  return Pave(c * (1.0 + 0.30 * s.y), 1.0, vec3(0.0), MAT_SETT_SMALL, s.x);
}

// Kossuth Square.  Origin and front are those of the Parliament.
Pave parliamentSquare(vec2 q, vec2 dx, vec2 dy) {
  float x = abs(q.x), wx = across(vec2(1, 0), dx, dy), wy = across(vec2(0, 1), dx, dy), k = into(x - 31.0, wx) * into(72.5 - q.y, wy), stage = span(x, 37.0, 46.0, wx) * span(q.y, 74.0, 105.0, wy);      // the dark field before the stairs, a pale panel on each side of it
  vec2 s = x < 34.0 ? slabs(q, vec2(1.20, 0.60), 0.006, 0.5, dx, dy) : slabs(q, vec2(0.40, 0.16), 0.007, 0.5, dx, dy), f = q - vec2(0.4, 111.5); float r = length(f), w = across(f / max(r, 0.01), dx, dy);      // and the round of the flagpole
  vec3 c = mix(vec3(0.250, 0.238, 0.212) * (1.0 + 0.24 * s.y), vec3(0.178, 0.182, 0.184) * (1.0 + 0.12 * s.y), k); c = mix(c, vec3(0.320, 0.312, 0.288) * (1.0 + 0.16 * s.y), stage);
  return Pave(mix(c, vec3(0.105, 0.106, 0.106), span(r, 6.3, 6.7, w)), 1.0, vec3(0.0), MAT_SETT_SMALL, s.x);
}

// Squares and streets of plain slabs
Pave plainSlabs(vec2 q, vec2 size, vec3 a, vec3 b, float share, vec2 dx, vec2 dy) {
  float row = floor(q.y / size.y); q.x += 0.5 * size.x * mod(row, 2.0); vec2 n = vec2(floor(q.x / size.x), row), j = joints(0.5 * size - abs(q - (n + 0.5) * size), size, 0.007, widths(dx, dy));
  return Pave(twoKinds(a, b, share, hash12(n + 0.5), j.y), 1.0, vec3(0.0), MAT_SETT_SMALL, j.x);
}

// Vorosmarty ter, paved anew about 2019: slabs of several sizes in courses, dark ones in clusters; an oval pale band round the garden with the monument, and inside it dark slabs without right angles.  Origin: the monument.
Pave poetSquare(vec2 q, vec2 dx, vec2 dy) {
  const vec2 AXES = vec2(21.6, 34.9); vec2 c = q - vec2(-4.12, 0.60), e = mat2(0.9122, -0.4097, 0.4097, 0.9122) * c / AXES; float r = max(length(e), 0.01), d = (r - 1.0) * length(c) / r;      // about the metres from the oval
  float w = across(normalize(c + 1e-3), dx, dy), dark = smoothstep(0.50, 0.85, vnoise(q * 0.36)) * 0.60 + 0.07; vec3 s = mixedSlabs(q, 0.007, dx, dy);
  vec3 o = twoKinds(twoKinds(vec3(0.262, 0.238, 0.203), vec3(0.198, 0.189, 0.173), 0.45, fract(s.y * 7.0), s.z), vec3(0.092, 0.094, 0.098), dark, s.y, s.z); float gap = s.x;
  if (d < 0.5) { vec3 b = brokenSlabs(q, 0.95, 0.009, dx, dy); float in_ = into(d, w); o = mix(o, twoKinds(vec3(0.142, 0.139, 0.134), vec3(0.108, 0.108, 0.108), 0.45, b.y, b.z), in_); gap = mix(gap, b.x, in_); }
  float band = span(d, -0.32, 0.32, w); return Pave(mix(o, TRAVERTINE, band), 1.0, vec3(0.0), MAT_SETT_SMALL, gap * (1.0 - band));
}

// Vaci utca between Vorosmarty ter and Kristof ter: a strip of pale washed slabs laid askew, an iron drain on each side of it, red-brown pavers along the houses.  Origin on the axis, y along the street.
Pave vaciStreet(vec2 q, vec2 dx, vec2 dy) {
  const float H = 0.70711; mat2 T = mat2(H, H, -H, H); float x = abs(q.x), w = across(vec2(1, 0), dx, dy), side = span(x, 2.95, 6.6, w); vec2 p = T * q, px = T * dx, py = T * dy;
  vec2 a = slabs(p, vec2(0.40), 0.007, 0.0, px, py), b = slabs(p, vec2(0.20), 0.006, 0.0, px, py);
  vec3 c = mix(vec3(0.232, 0.227, 0.212) * (1.0 + 0.16 * a.y), vec3(0.178, 0.104, 0.078) * (1.0 + 0.30 * b.y), side); return Pave(mix(c, vec3(0.045), span(x, 2.80, 2.98, w)), 1.0, vec3(0.0), MAT_SETT_SMALL, mix(a.x, b.x, side));
}

// Deak Ferenc utca: pale granite, two drains, between them dark frames of 3.2 x 4.6 m; between two frames a dark bar that reaches from the middle to one side, then to the other.  Origin on the axis, y along the street.
Pave deakStreet(vec2 q, vec2 dx, vec2 dy) {
  const float STEP = 6.85; float x = abs(q.x), wx = across(vec2(1, 0), dx, dy), wy = across(vec2(0, 1), dx, dy), n = floor(q.y / STEP), v = q.y - n * STEP, to = q.x * (mod(n, 2.0) * 2.0 - 1.0);
  bool in_ = x < 1.6 && v < 4.6; vec2 s = in_ ? slabs(q.yx, vec2(0.90, 0.235), 0.006, 0.5, dx.yx, dy.yx) : slabs(q, vec2(0.60, 0.30), 0.006, 0.5, dx, dy); vec3 c = vec3(0.262, 0.262, 0.254) * (1.0 + 0.14 * s.y);
  float frame = span(x, -9.0, 1.6, wx) * span(v, 0.0, 4.6, wy) - span(x, -9.0, 1.38, wx) * span(v, 0.22, 4.38, wy), bar = span(v, 5.47, 5.97, wy) * span(to, 0.0, 5.1, wx); c = mix(c, vec3(0.092, 0.095, 0.099) * (1.0 + 0.2 * s.y), saturate(frame + bar));
  return Pave(mix(c, vec3(0.03), span(x, 3.17, 3.24, wx)), 1.0, vec3(0.0), MAT_SETT_SMALL, s.x);
}

// Zrinyi utca: carpets of small dark setts in frames of travertine and granite.  Origin on the axis, y along the street, away from the Basilica.
Pave zrinyiStreet(vec2 q, vec2 dx, vec2 dy) {
  const float STEP = 5.85; float x = abs(q.x), wx = across(vec2(1, 0), dx, dy), wy = across(vec2(0, 1), dx, dy), n = floor(q.y / STEP), v = q.y - n * STEP; vec2 s = slabs(q, vec2(0.60, 0.30), 0.006, 0.5, dx, dy);
  Pave o = Pave(TRAVERTINE, 0.0, vec3(0.098, 0.093, 0.090), MAT_SETT_SMALL, 0.0); vec3 pale = TRAVERTINE * (1.0 + 0.10 * s.y), grey = vec3(0.172, 0.175, 0.176) * (1.0 + 0.16 * s.y), slab = vec3(0.105, 0.109, 0.114) * (1.0 + 0.22 * s.y);
  if (x < 2.9) {
    float cross_ = into(x - 2.45, wx); put(o, grey, span(v, 0.0, 1.02, wy) * cross_); put(o, pale, (span(v, 0.0, 0.37, wy) + span(v, 0.69, 1.02, wy)) * cross_);
    vec2 e = vec2(2.45 - x, min(v - 1.02, STEP - v)); float d = max(e.x, e.y), w = max(wx, wy); put(o, pale, (span(d, 0.68, 0.80, w) + span(d, 0.38, 0.46, w)) * step(0.0, e.y) * mod(n, 2.0));      // corners of every second carpet
  } else {
    put(o, grey, span(x, 2.82, 3.45, wx)); put(o, vec3(0.03), span(x, 3.12, 3.19, wx)); put(o, slab, span(x, 3.85, 6.25, wx)); put(o, grey, into(6.6 - x, wx));
    put(o, pale, (span(v, 0.34, 0.68, wy) + span(v, 3.26, 3.60, wy)) * span(x, 3.85, 6.25, wx));
  }
  put(o, pale, span(x, 2.45, 2.82, wx) + span(x, 3.45, 3.85, wx) + span(x, 6.25, 6.60, wx)); o.gap = s.x; return o;
}

// Before the synagogue in Dohany utca: red clinker, pale lines in arcs round the corner of the museum and along the kerb.  Origin: that corner; y grows towards the street.
Pave synagogueSquare(vec2 q, vec2 dx, vec2 dy) {
  Pave o = Pave(TRAVERTINE, 0.0, vec3(0.262, 0.124, 0.080), MAT_BRICK_PAVING, 0.0); float r = length(q), w = across(q / max(r, 0.01), dx, dy), wx = across(vec2(1, 0), dx, dy), wy = across(vec2(0, 1), dx, dy); vec3 pale = vec3(0.400, 0.318, 0.222);
  put(o, pale, span(r, 4.6, 4.95, w) + span(r, 8.2, 8.55, w)); put(o, pale, (span(mod(q.x, 4.2), 0.0, 0.32, wx) * step(q.y, 3.2) + span(q.y, 3.2, 3.52, wy)) * step(8.55, r)); return o;
}

// Szell Kalman ter: pale slabs, broad white lines from one end to the other, a dark round with the fountain.  Origin: the fountain.
Pave moscowSquare(vec2 q, vec2 dx, vec2 dy) {
  Pave o = plainSlabs(q, vec2(0.80, 0.40), vec3(0.282, 0.272, 0.250), vec3(0.232, 0.224, 0.207), 0.35, dx, dy); float w = across(vec2(0, 1), dx, dy), r = length(q);
  float white = span(q.y - 0.072 * q.x, -19.4, -18.5, w) + span(q.y - 0.054 * q.x, -10.6, -9.8, w) + span(q.y - 0.021 * q.x, 35.9, 36.7, w) * step(q.x, -5.7) + span(q.y - 0.066 * q.x, 50.5, 51.4, w);
  o.stone = mix(o.stone, vec3(0.440, 0.430, 0.400), min(white, 1.0)); o.stone = mix(o.stone, vec3(0.095, 0.100, 0.105), into(r - 4.6, across(q / max(r, 0.01), dx, dy))); return o;
}

// Jozsef nador ter: pale slabs in fields between lighter bands
Pave palatineSquare(vec2 q, vec2 dx, vec2 dy) {
  vec2 s = slabs(q, vec2(0.80, 0.40), 0.006, 0.5, dx, dy), w = widths(dx, dy), v = mod(q, 6.4); float band = max(span(v.x, 0.0, 0.5, w.x), span(v.y, 0.0, 0.5, w.y));
  return Pave(mix(vec3(0.232, 0.222, 0.202), vec3(0.340, 0.322, 0.284), band) * (1.0 + 0.18 * s.y), 1.0, vec3(0.0), MAT_SETT_SMALL, s.x);
}

// Ferenciek tere: large slabs without right angles, beige and grey
Pave franciscanSquare(vec2 q, vec2 dx, vec2 dy) { vec3 s = brokenSlabs(q, 0.90, 0.009, dx, dy); return Pave(twoKinds(vec3(0.248, 0.232, 0.202), vec3(0.192, 0.188, 0.176), 0.45, s.y, s.z), 1.0, vec3(0.0), MAT_SETT_SMALL, s.x); }

// Heroes' Square, read from the aerial photograph of 2016 (40 cm a pixel), so places are good to 0.2 m.  Dark granite, pale lines of 0.6 m.  Origin on the axis; q.x to the right of somebody who looks at the monument, v towards it.
// Lines are given by their middle.
float stroke(float d, float w) { return span(d, -0.3, 0.3, w); }
float bar(vec2 p, vec2 a, vec2 b, vec2 w) { vec2 lo = min(a, b) - 0.3, hi = max(a, b) + 0.3; return span(p.x, lo.x, hi.x, w.x) * span(p.y, lo.y, hi.y, w.y); }      // a straight piece from a to b
float spiral(vec2 p, vec2 w) {                                     // one arm of the double spirals of the axis; the other is the same turned by half a turn
  const float S = 1.41, END = 11.18; float k = bar(p, vec2(-6.9, END), vec2(-6.9, -2.0 * S), w); k = max(k, bar(p, vec2(-6.9, -2.0 * S), vec2(-0.9, -2.0 * S), w)); k = max(k, bar(p, vec2(-0.9, -2.0 * S), vec2(-0.9, 2.0 * S), w)); k = max(k, bar(p, vec2(-0.9, 2.0 * S), vec2(-4.5, 2.0 * S), w));
  k = max(k, bar(p, vec2(-4.5, 2.0 * S), vec2(-4.5, 0.0), w)); k = max(k, bar(p, vec2(-4.5, 0.0), vec2(-3.3, 0.0), w)); k = max(k, bar(p, vec2(-3.3, 0.0), vec2(-3.3, S), w)); k = max(k, bar(p, vec2(-3.3, S), vec2(-2.1, S), w)); k = max(k, bar(p, vec2(-2.1, S), vec2(-2.1, -S), w));
  k = max(k, bar(p, vec2(-2.1, -S), vec2(-5.7, -S), w)); k = max(k, bar(p, vec2(-5.7, -S), vec2(-5.7, 3.0 * S), w)); k = max(k, bar(p, vec2(-5.7, 3.0 * S), vec2(6.9, 3.0 * S), w)); return max(k, bar(p, vec2(6.9, 3.0 * S), vec2(6.9, END), w));
}
float key(float u, float v, vec2 w) {                              // Greek key between two pale borders, 4.8 m wide; u across, v along
  float t = mod(v, 2.88); vec2 p = vec2(u, t); float k = max(span(u, 0.0, 0.75, w.x), span(u, 4.05, 4.8, w.x)); const vec2 L = vec2(0.21);
  k = max(k, span(u, 1.30, 1.72, w.x)); k = max(k, span(u, 1.30, 3.45, w.x) * (span(t, 0.0, 0.42, w.y) + span(t, 2.86, 2.88, w.y))); k = max(k, span(u, 3.03, 3.45, w.x) * (span(t, 0.96, 2.88, w.y) + span(t, 0.0, 0.42, w.y)));
  return max(k, max(span(u, 2.14, 3.45, w.x) * span(t, 0.96, 1.38, w.y), span(u, 2.14, 2.56, w.x) * span(t, 0.96, 2.10, w.y)));
}
Pave heroesSquare(vec2 q, vec2 dx, vec2 dy) {
  const float ROW = 8.944, TURN = 22.35; const vec3 DARK = vec3(0.090, 0.095, 0.093), PALE = vec3(0.360, 0.350, 0.324);
  float x = abs(q.x), v = -q.y, k = 0.0, c = mod(v - 0.25, ROW) - 0.5 * ROW, h = abs(c); vec2 w = widths(dx, dy), p = vec2(x, v);
  if (v > -68.0 && v < 40.4) {
    bool field = v > -61.9 && v < 36.2; float full = stroke(0.5 * ROW - h, w.y), gaps = stroke(x - 22.85, w.x) + stroke(x - 32.5, w.x);
    if (field) {
      if (x > 14.2) {                                              // rows of rectangles, a wide and a small one, tied to the lines across
        k = max(full, stroke(x - 22.85, w.x)); k = max(k, max(stroke(max(abs(x - 32.55) - 7.75, h - 2.44), max(w.x, w.y)), stroke(max(abs(x - 18.35) - 2.45, h - 2.44), max(w.x, w.y))));
        k = max(k, (stroke(x - 32.5, w.x) + stroke(x - 18.35, w.x)) * step(2.44, h)); k = max(k, stroke(c, w.y) * (step(x, 15.9) + step(20.8, x) * step(x, 24.8) + step(40.3, x)));
        if (x > 42.0) k = max(max(k, span(x, 42.2, 46.3, w.x) - span(x, 43.6, 44.8, w.x)), full * step(x, 46.3));
      } else if (x > 9.4) k = key(x - 9.4, v, w);
      else {                                                       // the axis: double spirals, and rectangles in rectangles between them
        float n = clamp(floor((v + 0.225) / TURN) + 1.0, -2.0, 0.0), y = v + 10.95 - n * TURN, z = 11.175 - abs(y);
        if (v < 0.23) { vec2 s = vec2(q.x, y); k = max(spiral(s, w), spiral(-s, w)); if (v < -17.0 && v > -50.0) k = max(k, max(stroke(max(x - 4.55, z - 5.25), max(w.x, w.y)), stroke(max(x - 1.75, z - 2.42), max(w.x, w.y)))); if (v < -60.0) k = stroke(v + 61.5, w.y) * step(x, 7.2); }
        else k = max(stroke(x - 6.9, w.x) * step(v, 16.4), stroke(v - 16.1, w.y) * step(x, 7.2));
      }
    } else if (x < 14.2) k = v < 0.0 ? key(v + 67.4, q.x, w.yx) : key(v - 35.9, q.x, w.yx);
    else if (v < 0.0) k = max(span(v, -68.0, -61.9, w.y) - span(v, -65.7, -63.4, w.y), min(gaps, 1.0));      // double edge with dark dashes between
    else k = max(span(v, 36.2, 40.4, w.y) - span(v, 37.05, 39.3, w.y), min(gaps, 1.0));
    k *= step(x, 46.3);
  } else if (v >= 40.4) {                                          // between the colonnades, whose arcs have their middle at C; a: outwards and to the back from there
    vec2 C = q.x > 0.0 ? vec2(21.05, 42.63) : vec2(18.74, 43.77), a = p - C; float r = a.x > 0.0 ? length(vec2(a.x, max(a.y, 0.0))) : 0.0, t = min(abs(v - 49.35), abs(v - 58.8)), m = min(abs(v - 44.85), abs(v - 53.85)), wr = max(w.x, w.y);
    if (r > 16.6 && r < 19.5 && a.y > 0.0) { vec2 s = slabs(q, vec2(0.12), 0.012, 0.0, dx, dy); return Pave(mix(vec3(0.225, 0.218, 0.200) * (1.0 + 0.25 * s.y), TRAVERTINE, into(r - 16.8, wr)), 1.0, vec3(0.0), MAT_SETT_SMALL, s.x); }      // the walk before the statues, small setts
    if (r < 15.7 && v < 61.4) {
      k = stroke(t, w.y); k = max(k, max(stroke(max(x - 6.9, m - 2.45), wr), max(stroke(max(abs(x - 18.3) - 2.4, m - 2.45), wr), stroke(max(24.6 - x, m - 2.45), wr)))); k = max(k, max(stroke(x - 22.85, w.x), (stroke(x, w.x) + stroke(x - 18.35, w.x)) * step(2.45, m)));
      if (x > 8.9 && x < 13.9) k = 1.0 - span(x, 10.4, 12.4, w.x) * (1.0 - min(1.0, stroke(m, w.y) + stroke(t, w.y)));
      k = max(k * into(r - 15.1, wr), span(r, 15.1, 15.7, wr));
    }
  }
  float grave = into(max(x - 5.6, abs(v - 4.65) - 10.05), max(w.x, w.y)), plate = into(max(x - 3.85, abs(v - 9.7) - 3.4), max(w.x, w.y));      // the memorial stone lies on pale stone with a grey field before it
  vec2 s = slabs(q, vec2(0.60), 0.010, 0.0, dx, dy); return Pave(mix(mix(DARK, PALE, saturate(k)), mix(TRAVERTINE * 1.1, GREYSTONE * 1.3, plate), grave) * (1.0 + 0.16 * s.y), 1.0, vec3(0.0), MAT_SETT_SMALL, s.x);
}

const vec4 FRAME[${own.length}] = vec4[${own.length}](${own.map((l) => `vec4(${f(l.at[0])}, ${f(-l.at[1])}, ${f(Math.sin(l.front * DEG))}, ${f(Math.cos(l.front * DEG))})`).join(', ')});       // origin in the world (x, z), sine and cosine of the front
bool ownPaving(int look) { return look >= ${first} && look <= ${last}; }
Skin paving(int look, vec2 w, vec2 dx, vec2 dy) {
  vec4 F = FRAME[look - ${first}]; mat2 R = mat2(-F.w, F.z, -F.z, -F.w);         // x to the right of somebody who looks at the building, y away from it; the world has z to the south
  vec2 q = R * (w - F.xy), qx = R * dx, qy = R * dy;
  Pave o; ${own.map((l) => `if (look == ${l.i}) o = ${call(l.name)};`).join(' else ')}
  Skin a = Skin(vec3(0.0), 1.0, vec2(0.0), 0.0), b = a; o.share = saturate(o.share);
  if (o.share < 0.99) { Material m = material(o.layer, q, qx, qy); a = Skin(o.sett * m.colour, m.rough, m.slope, m.height); }
  if (o.share > 0.01) { Material m = materialFlat(MAT_GRANITE, q, qx, qy); b = Skin(o.stone * mix(vec3(1.0), m.colour, 0.55) * (1.0 - 0.55 * saturate(o.gap)), 0.62, vec2(0.0), 0.0); }
  Skin s = Skin(mix(a.colour, b.colour, o.share), mix(a.rough, b.rough, o.share), mix(a.slope, b.slope, o.share), mix(a.height, b.height, o.share)); s.slope = s.slope * R; return s;       // a row vector times R: the transposed matrix
}`;
};
