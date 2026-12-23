// Roller shutters in front of the joinery.  Chance decides for each window whether there is one and how far it is let down.
// The wall shader draws them into the hole, the near mesh has a sheet for each window whose lower edge the vertex shader lifts: both ask the same function.
import { colour } from './surfaces.js';

export const SHUTTER_AT = 0.03;                                    // metres behind the face of the wall; the joinery begins at 4 cm or deeper
export const SHUTTER_TALLEST = 8;                                  // unit of the height of a sheet in the near mesh (metres)
export const WINDOW = 16;                                           // added to the number of the special material of a piece (pieces.js) if shutters can hang in its openings
const LONGEST_ROOM = 0.5, LOWEST_WINDOW = 0.7;                     // openings deeper than this are loggias, lower ones belong to the cellar
const ROLES = new Set(['upper', 'attic', 'ground', 'balcony']);    // pieces with windows of flats

// The openings of a piece that can have a shutter
export const shutterHoles = (p) => (ROLES.has(p.role) ? p.openings.filter((o) => o[5] < LONGEST_ROOM && o[3] > LOWEST_WINDOW) : []);

export const SHUTTERS = `
#define SHUTTER_AT ${SHUTTER_AT.toFixed(3)}
#define SHUTTER_TALLEST ${SHUTTER_TALLEST.toFixed(1)}
#define SHUTTER_MEAN 0.74                                          // how much of a window its shutter covers on average, where there is one
const vec3 SHUTTER_WHITE = ${colour('#d6d3ca')}, SHUTTER_CREAM = ${colour('#cfc09c')}, SHUTTER_BROWN = ${colour('#5e4838')}, SHUTTER_GREY = ${colour('#8f8d86')};
struct Shutter { float down; vec3 tint; };                          // down: 0 none or rolled up, 1 closed
bool ownShutters(House h) { return h.style == STYLE_PANEL || h.style == STYLE_SLAB60 || h.style == STYLE_SOCREAL || h.style == STYLE_NEW_RES; }           // bought by each tenant, so the colours differ
// Share of the windows of a house with a shutter that is let down, all or part of the way
float shutterShare(House h) {
  float t = hashU(h.seed + 35u);
  if (h.style == STYLE_PANEL || h.style == STYLE_SLAB60) return 0.24 + 0.24 * t;
  if (h.style == STYLE_MODERN30 || h.style == STYLE_SOCREAL) return t < 0.85 ? 0.18 + 0.35 * t : 0.0;
  if (h.style == STYLE_ECLECTIC || h.style == STYLE_SECESSION || h.style == STYLE_NEW_RES || h.style == STYLE_VILLA || h.style == STYLE_HOUSE) return t < 0.4 ? 0.10 + 0.5 * t : 0.03;
  return 0.0;
}
vec3 shutterTint(House h, float t) { return ownShutters(h) ? (t < 0.62 ? SHUTTER_WHITE : t < 0.88 ? SHUTTER_CREAM : SHUTTER_BROWN) : t < 0.12 ? SHUTTER_WHITE : hashU(h.seed + 36u) < 0.45 ? SHUTTER_CREAM : hashU(h.seed + 36u) < 0.75 ? SHUTTER_BROWN : SHUTTER_GREY; }
vec3 shutterMean(House h) { return ownShutters(h) ? 0.62 * SHUTTER_WHITE + 0.26 * SHUTTER_CREAM + 0.12 * SHUTTER_BROWN : 0.12 * SHUTTER_WHITE + 0.88 * shutterTint(h, 0.5); }
Shutter shutter(House h, uint seed) {
  uint r = pcg(seed + 1709u); float many = shutterShare(h), a = hashU(r); if (a >= many) return Shutter(0.0, vec3(0.0));
  float t = hashU(r + 1u); return Shutter(a < 0.45 * many ? 1.0 : 0.1 + 0.85 * t, shutterTint(h, hashU(r + 2u)) * (0.9 + 0.16 * t));
}
`;

// Its surface: slats with dark gaps between two rails, a box above, a heavy lath below.  y: metres above its lower edge; edge: metres from the side and from the top of the window; frame: colour of the joinery
export const SHUTTER_SKIN = `
void shutterSkin(inout Surface s, House h, Shutter r, float y, vec2 edge, vec3 frame, float px, vec3 up) {
  const float SLAT = 0.048, RAIL = 0.045, BOX = 0.13; float f = fract(y / SLAT), fine = smoothstep(0.03, 0.012, px), in_ = min(edge.x - RAIL, edge.y - BOX), slats = smoothstep(-0.5 * px, 0.5 * px, in_);
  vec3 c = r.tint * (1.0 - 0.45 * line(min(f, 1.0 - f) * SLAT, 0.009, SLAT, px)) * (1.0 + 0.12 * fine * (hashU(uint(y / SLAT) * 77u + h.seed) - 0.5)) * (y < 0.05 ? 0.8 : 1.0) * (1.0 - 0.25 * h.dirt);
  c *= 1.0 - 0.4 * smoothstep(0.03 + px, 0.0, in_) * min(1.0, 0.03 / px);                                                     // the box and the rails stand in front of the slats
  s.albedo = mix(mix(frame, r.tint, 0.3), c, slats); s.normal = normalize(s.normal + up * (f - 0.5) * 0.7 * fine * slats); s.rough = 0.55; s.metal = 0.0; s.glow = vec3(0.0);
}
`;
