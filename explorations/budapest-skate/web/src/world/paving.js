// Paving of famous squares: patterns in metres, in the frame of the square (origin and front from pipeline/squares.py by way of city/index.json, where the photographs are named too).
// Each pattern mixes two materials: cut stone with a colour of its own (`stone`, `share` = 1) and setts (`share` = 0).  Every edge is as soft as the pixel is wide in the direction across it,
// and what is smaller than a pixel turns into its mean, so nothing flickers far away.
import { DEG } from '../core/math.js';

const f = (x) => (Number.isInteger(x) ? x.toFixed(1) : x.toFixed(5));

const PATTERN = { trinity: 'trinitySquare', bastion: 'bastionSquare', basilica: 'basilicaSquare', nyugati: 'stationSquare', kossuth: 'parliamentSquare' };      // look -> function below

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
// Slabs in rows along x.  -> share of the joint, tone of the slab -0.5..0.5
vec2 slabs(vec2 q, vec2 size, float joint, float shift, vec2 dx, vec2 dy) {
  float row = floor(q.y / size.y); q.x += shift * size.x * mod(row, 2.0); vec2 n = vec2(floor(q.x / size.x), row), e = 0.5 * size - abs(q - (n + 0.5) * size), w = vec2(across(vec2(1, 0), dx, dy), across(vec2(0, 1), dx, dy));
  vec2 wide = max(vec2(joint), w), line = saturate(0.5 + (0.5 * wide - e) / max(w, 1e-4)) * joint / wide, far = saturate(2.0 * w / size - 0.6); line = mix(line, joint / size, far);
  return vec2(max(line.x, line.y), (hash12(n + 0.5) - 0.5) * (1.0 - max(far.x, far.y)));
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

// St Stephen's Square.  The stairs begin 60.7 m before the middle of the Basilica.
Pave basilicaSquare(vec2 q, vec2 dx, vec2 dy) {
  Pave o = Pave(TRAVERTINE, 0.0, vec3(0.100, 0.086, 0.078), MAT_SETT_SMALL, 0.0); float x = abs(q.x), wx = across(vec2(1, 0), dx, dy), wy = across(vec2(0, 1), dx, dy); vec2 A = vec2(0.0, 68.95);
  if (q.y > 58.0) {
    float in_ = step(A.y + 2.0, q.y);                              // two pale bands from the street to the circles; before the large one a single line is left of each
    put(o, TRAVERTINE, span(x, 5.75, 6.05, wx) * in_); put(o, OCHRE * 0.92, span(x, 6.05, 6.85, wx) * step(A.y + 13.2, q.y)); put(o, TRAVERTINE, span(x, 6.85, 7.15, wx) * step(A.y + 13.2, q.y));
    put(o, TRAVERTINE, (span(q.y, A.y - 0.9, A.y - 0.6, wy) + span(q.y, A.y, A.y + 0.3, wy)) * step(7.8, x) * step(x, 30.0)); put(o, TRAVERTINE, span(q.y, A.y + 7.8, A.y + 8.1, wy) * step(x, 5.9));
    float t = q.y - (A.y + 20.6), n = floor(t / 10.5);             // west of the circles a line across each 10.5 m and a round slab between two of them
    if (n >= 0.0) { float v = t - n * 10.5; put(o, TRAVERTINE, (span(v, 0.0, 0.32, wy) + span(v, 10.5, 11.0, wy)) * step(x, 5.9)); vec2 s = vec2(q.x, v - 5.4); float d = length(s), w = across(s / max(d, 0.01), dx, dy); put(o, TRAVERTINE, into(d - 0.86, w)); put(o, GREYSTONE * 1.15, into(d - 0.68, w)); }
    circleOfEight(o, q - A - vec2(0.0, 13.24), -PI / 2.0, dx, dy); vec2 s = vec2(x - 12.75, q.y - A.y - 3.6); vec2 fold = vec2(q.x < 0.0 ? -1.0 : 1.0, 1.0); circleOfEight(o, s, atan(-3.6, -12.75), dx * fold, dy * fold);
    circleOfTwelve(o, q - A, dx, dy);
  }
  return o;
}

// The square north of Matthias Church: rings of dark and pale slabs, each slab in the ring in which its middle lies.  Origin: the bed in the middle.
Pave bastionSquare(vec2 q, vec2 dx, vec2 dy) {
  const vec2 SIZE = vec2(0.92, 0.46); float row = floor(q.y / SIZE.y), x = q.x + 0.5 * SIZE.x * mod(row, 2.0); vec2 c = vec2((floor(x / SIZE.x) + 0.5) * SIZE.x - 0.5 * SIZE.x * mod(row, 2.0), (row + 0.5) * SIZE.y);
  float R = length(q), w = across(q / max(R, 0.01), dx, dy), r = length(c * vec2(1.0, 0.88)); vec2 s = slabs(q, SIZE, 0.008, 0.5, dx, dy); vec3 dark = vec3(0.092, 0.097, 0.102), pale = vec3(0.285, 0.285, 0.270);
  float light = step(5.6, r) * step(r, 7.5) + step(8.6, r) * step(r, 10.0) + step(11.1, r) * step(r, 12.0) + step(12.7, r), ring = into(13.4 - R, w);        // edges of the rings on the photograph, in metres
  vec3 c0 = mix(dark, pale, min(light, 1.0)) * (1.0 + 0.22 * s.y); return Pave(mix(c0, pale * 1.08, ring), 1.0, vec3(0.0), MAT_SETT_SMALL, s.x * (1.0 - ring));
}

// Round Matthias Church: setts in straight courses along the church, two pale rings.  Places in its frame.
Pave trinitySquare(vec2 q, vec2 dx, vec2 dy) {
  Pave o = Pave(TRAVERTINE, 0.0, vec3(0.118, 0.121, 0.128), MAT_SETT_LARGE, 0.0); const vec2 STATUE = vec2(33.64, -38.09), COLUMN = vec2(-10.83, 66.48); vec2 s = q - STATUE, c = q - COLUMN; float r = length(s), t = length(c), w = across(s / max(r, 0.01), dx, dy), v = across(c / max(t, 0.01), dx, dy);
  if (r < 14.0) {                                                  // the statue of St Stephen
    if (r < 13.0) { o.layer = MAT_SETT_SMALL; o.sett = vec3(0.150, 0.148, 0.142); }
    put(o, TRAVERTINE, span(r, 12.6, 13.4, w)); put(o, TRAVERTINE, (span(s.x, -0.12, 0.12, across(vec2(1, 0), dx, dy)) + span(s.y, -0.12, 0.12, across(vec2(0, 1), dx, dy))) * step(r, 12.8)); put(o, TRAVERTINE, into(r - 5.0, w));
  }
  if (t < 12.0) {                                                  // the Trinity column
    if (t < 11.4) { o.layer = MAT_SETT_SMALL; o.sett = vec3(0.095, 0.097, 0.102); }
    put(o, TRAVERTINE * 0.85, span(t, 11.35, 11.6, v)); put(o, TRAVERTINE * 0.95, span(t, 10.0, 10.55, v)); put(o, TRAVERTINE * 0.95, into(t - 7.3, v));
  }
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
  float x = abs(q.x) - 38.0, k = into(x, across(vec2(1, 0), dx, dy)); vec2 s = x < 0.0 ? slabs(q, vec2(1.20, 0.60), 0.006, 0.5, dx, dy) : slabs(q, vec2(0.40, 0.16), 0.007, 0.5, dx, dy);
  return Pave(mix(vec3(0.262, 0.240, 0.206) * (1.0 + 0.24 * s.y), vec3(0.128, 0.129, 0.128) * (1.0 + 0.12 * s.y), k), 1.0, vec3(0.0), MAT_SETT_SMALL, s.x);
}

const vec4 FRAME[${own.length}] = vec4[${own.length}](${own.map((l) => `vec4(${f(l.at[0])}, ${f(-l.at[1])}, ${f(Math.sin(l.front * DEG))}, ${f(Math.cos(l.front * DEG))})`).join(', ')});       // origin in the world (x, z), sine and cosine of the front
bool ownPaving(int look) { return look >= ${first} && look <= ${last}; }
Skin paving(int look, vec2 w, vec2 dx, vec2 dy) {
  vec4 F = FRAME[look - ${first}]; mat2 R = mat2(-F.w, F.z, -F.z, -F.w);         // x to the right of somebody who looks at the building, y away from it; the world has z to the south
  vec2 q = R * (w - F.xy), qx = R * dx, qy = R * dy;
  Pave o; ${own.map((l) => `if (look == ${l.i}) o = ${PATTERN[l.name] ?? (() => { throw new Error('No pattern for the square ' + l.name); })()}(q, qx, qy);`).join(' else ')}
  Skin a = Skin(vec3(0.0), 1.0, vec2(0.0), 0.0), b = a; o.share = saturate(o.share);
  if (o.share < 0.99) { Material m = material(o.layer, q, qx, qy); a = Skin(o.sett * m.colour, m.rough, m.slope, m.height); }
  if (o.share > 0.01) { Material m = materialFlat(MAT_GRANITE, q, qx, qy); b = Skin(o.stone * mix(vec3(1.0), m.colour, 0.55) * (1.0 - 0.55 * saturate(o.gap)), 0.62, vec2(0.0), 0.0); }
  Skin s = Skin(mix(a.colour, b.colour, o.share), mix(a.rough, b.rough, o.share), mix(a.slope, b.slope, o.share), mix(a.height, b.height, o.share)); s.slope = s.slope * R; return s;       // a row vector times R: the transposed matrix
}`;
};
