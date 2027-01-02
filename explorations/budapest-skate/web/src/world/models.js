// Draws the models of the kit (pipeline/kit): landmarks, vehicles, street furniture.
//
//   const m = await g.models.load('landmarks/basilica')      one file, three levels of detail
//   g.models.one(m, {pos, yaw})                              a single thing that stands still  -> handle with .remove()
//   const s = g.models.set(m, {origin, capacity, moving})    many copies: s.put(i, pos, quat, scale, tint, flags), s.count = n, s.commit()
//
// Corner, 16 bytes: x, y, z (i16, units of the model) | normal (octahedral, 2 x i8) | u, v (i16, cm) | material, sky visibility | floodlight, lamp (u8)
// A material above 63 is the mark of a thin part of a bridge (pipeline/landmark_thin.py): with the direction in which the corner moves in place of the normal, and the thickness of the part (mm)
// and the metres of the corner for each metre of a side (times 1000) in place of u and v.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { load } from '../core/container.js';
import { UNIT } from '../core/gl.js';
import { DATA } from './city.js';
import { hyp } from '../core/math.js';

const MATERIALS = 64, TEXELS = 4, ROWS = 512;                      // palette texture: one row for each model
const LOD_DISTANCE = [220, 900];                            // metres: end of level 0, end of level 1
const PIXELS = 700, PROBE_PIXELS = 120;                            // a model smaller than its distance / PIXELS is not drawn; the reflection probe is a small picture
const LEAST = (view) => (view.kind === 'probe' ? 300 : view.kind !== 'shadow' || view.cascade < 2 ? 0 : view.cascade === 2 ? 300 : 1000);        // metres: as if a model were at least so far away, so that coarse views never take a fine level

const ATTRIBS = { aPos: 0, aOct: 1, aUv: 2, aMat: 3, iPos: 4, iRot: 5, iTint: 6, iPosB: 7, iRotB: 8 };

export const QUAT = 'vec3 turn(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }\n';

// Metres that a pixel of the picture covers at a point with the depth w.  The second row of the matrix is as long as the scale of the projection.
const PIXEL = 'float pixelAt(float w) { return 2.0 * w / (length(vec3(vVP[0][1], vVP[1][1], vVP[2][1])) * uRes.y); }\n';
// How wide a thin part is drawn: at least THIN.pixels, since the points of most frames would miss it otherwise and the picture would forget it, but at most THIN.least + THIN.times its thickness (metres): a
// handrail far away does not become a beam.  Where that is less than THIN.gone pixels the part shrinks to nothing: of a row of hangers all are seen, or none.
const THIN = { pixels: 1.1, least: 0.6, times: 3.5, gone: 0.5 };

const VS = `${COMMON}${QUAT}${PIXEL}
uniform vec3 uOrigin; uniform float uUnit;
in vec3 aPos; in vec2 aOct; in vec2 aUv; in uvec4 aMat; in vec4 iPos, iRot, iTint;
#ifdef MOVING
in vec4 iPosB, iRotB; out vec4 vNow, vWas; uniform vec3 uOriginB;
#endif
#ifndef DEPTH_ONLY
out vec3 vN, vT; out vec2 vUv; flat out uint vMat; out vec3 vLight; flat out vec4 vTint; out vec3 vRel; flat out float vSeed;
#endif
void main() {
  vec3 p = turn(iRot, aPos * uUnit * iPos.w) + iPos.xyz + uOrigin;
  gl_Position = vVP * vec4(p, 1.0);
#ifndef DEPTH_ONLY
  vec3 n = vec3(aOct.x, 127.0 - abs(aOct.x) - abs(aOct.y), aOct.y); float t = max(-n.y, 0.0); n.x += n.x >= 0.0 ? -t : t; n.z += n.z >= 0.0 ? -t : t; n = normalize(n);
  float wider = 1.0;                                               // times
  if (aMat.x > 63u) {
    float thick = aUv.x * 0.001, px = pixelAt(gl_Position.w), most = ${THIN.least.toFixed(2)} + ${THIN.times.toFixed(2)} * thick, wide = clamp(px * ${THIN.pixels.toFixed(2)}, thick, most) * smoothstep(${(THIN.gone - 0.1).toFixed(2)}, ${THIN.gone.toFixed(2)}, most / px);
    p += turn(iRot, n) * (wide - thick) * 0.5 * aUv.y * 0.001; wider = max(wide / max(thick, 0.001), 1.0);
    gl_Position = vVP * vec4(p, 1.0);
  }
#endif
#ifdef MOVING
  vNow = uVPNow * vec4(p, 1.0); vWas = uVPPrev * vec4(turn(iRotB, aPos * uUnit * iPosB.w) + iPosB.xyz + uOriginB, 1.0);
#endif
#ifndef DEPTH_ONLY
  vec3 tan = abs(n.y) > 0.9987 ? vec3(1, 0, 0) : normalize(vec3(n.z, 0.0, -n.x));                                   // direction of u, as in kit.py
  vN = turn(iRot, n); vT = aMat.x > 63u ? vec3(wider) : turn(iRot, tan); vUv = aMat.x > 63u ? vec2(aPos.x + aPos.z, aPos.y) * uUnit : aUv * 0.01; vMat = aMat.x; vLight = vec3(aMat.yzw) / 255.0; vTint = iTint; vRel = p; vSeed = fract(dot(iPos.xyz, vec3(0.731, 0.377, 0.519)));
#endif
}`;

export const PATTERN = `
uniform highp sampler2D tPalette;
#ifndef ROW
uniform int uRow;
#define ROW uRow
#endif
struct Mat { vec3 c, c2, c3; float rough, metal, vary, line, strength, texScale, tint, lit, flood; vec2 size; int pattern, kind; };
Mat material(uint i) {
  int x = int(i) * 4; vec4 a = texelFetch(tPalette, ivec2(x, ROW), 0), b = texelFetch(tPalette, ivec2(x + 1, ROW), 0), c = texelFetch(tPalette, ivec2(x + 2, ROW), 0), d = texelFetch(tPalette, ivec2(x + 3, ROW), 0);
  // colours come as three bytes in one number
  Mat m; m.c = toLinear(vec3(mod(floor(a.x / vec3(1.0, 256.0, 65536.0)), 256.0)) / 255.0); m.c2 = toLinear(vec3(mod(floor(a.y / vec3(1.0, 256.0, 65536.0)), 256.0)) / 255.0); m.c3 = toLinear(vec3(mod(floor(a.z / vec3(1.0, 256.0, 65536.0)), 256.0)) / 255.0);
  m.rough = a.w; m.metal = b.x; m.vary = b.y; m.line = b.z; m.strength = b.w; m.size = c.xy; m.pattern = int(c.z); m.kind = int(c.w); m.texScale = d.x; m.tint = d.y; m.lit = d.z; m.flood = d.w; return m;
}
// Share of the sky for the light pass.  The kit bakes the light that a corner gets from all directions over its face, and there the ground counts as GROUND_SHINE of the sky (bakePoint() in
// pipeline/kit/meshtool.cpp): a wall in the open comes with 0.66, a ceiling in the open with 0.32.  The light pass knows by itself that a wall sees only half of the sky, and it adds the light of the
// ground; it wants to know what is left of that.  So the baked number is divided by what the same face would have in the open.
#define GROUND_SHINE 0.32
float openness(float baked, float up) { return min(baked / (0.5 * (1.0 + up) + 0.5 * GROUND_SHINE * (1.0 - up)), 1.0); }
// Light goes to and fro in a hollow: what is not sky there is mostly the same stone, and pale stone gives half of it back.
float hollow(float open, float albedo) { return open / (1.0 - albedo * (1.0 - open)); }
#define SECOND_STONE 0.275                                           // mean share of the third colour in stone of two colours
// Blocks in running bond. -> (tone of the block, joint 0..1, slope across the joint in u and v)
vec4 blocks(vec2 uv, vec2 size, float shift, float line, float px) {
  float row = floor(uv.y / size.y), u = uv.x / size.x + shift * row; vec2 id = vec2(floor(u), row), f = vec2(fract(u), fract(uv.y / size.y)) * size, d = min(f, size - f);
  float w = max(line * 0.5, px * 0.5), fade = saturate(line * 2.5 / max(px, 1e-4)); vec2 j = smoothstep(vec2(w + px * 0.5), vec2(w - px * 0.5), d) * min(1.0, line / max(px, line));
  vec2 bevel = smoothstep(vec2(line * 2.5), vec2(line * 0.5), d) * sign(f - size * 0.5) * fade;
  return vec4(hash12(id + 0.5), max(j.x, j.y), bevel);
}
// Stones of two colours: a quarter of the blocks go over to the third colour of the material.  id: number of the block 0..1, near: 1 where single blocks are seen
vec3 quarry(Mat m, vec3 c, float id, float near) { return m.texScale < 0.0 ? mix(c, m.c3, mix(SECOND_STONE, smoothstep(0.5, 0.95, fract(id * 17.31)), near)) : c; }
// Wrought iron: how much of a field of the railing is filled at uv (0 or 1): bars at its sides, a large ring in the middle with a smaller one in it, four scrolls in the corners, two level rails
float scrolls(vec2 uv, vec2 size, float line) {
  vec2 q = (fract(uv / size) - 0.5) * size, a = abs(q); float r = min(size.x * 0.5 - line, size.y * 0.24), c = r * 0.52; vec2 corner = a - vec2(size.x * 0.5 - c - line, size.y * 0.5 - c - line * 2.0);
  float ring = min(min(abs(length(q) - r), abs(length(q * vec2(1.0, 0.6)) - r * 0.45)), min(abs(length(corner) - c), abs(length(corner + vec2(c * 0.45, 0.0)) - c * 0.5)));
  return min(min(ring, abs(a.x - size.x * 0.5)), abs(a.y - size.y * 0.5 + line)) < line * 0.5 ? 1.0 : 0.0;
}
// Carved ornament: height of the relief, 0 ground to 1, at p = place in heights of the band, w = length of one piece.  motif: MOTIFS of pipeline/kit/kit.py.
float ridge(float d, float w) { d /= w; return sqrt(max(1.0 - d * d, 0.0)); }                                                     // a round bar, d beside its middle, w half as wide as the bar
const int KEY[7] = int[7](0xFF, 0x01, 0x7D, 0x45, 0x5D, 0x41, 0x7F);                                                              // one piece of the Greek key, rows from below, bit 0 at the left
float carving(vec2 p, float w, int motif) {
  float f = fract(p.x / w), x = (f - 0.5) * w, xe = (fract(p.x / w + 0.5) - 0.5) * w, y = p.y - 0.5, v = p.y;                     // x from the middle of a piece, xe from the joint between two
  if (motif == 8) {                                                // net of pointed ovals with a knob in each, the only motif that goes on upwards without an end
    float c = 0.25 * cos(6.2831853 * v), slant = 1.0 / sqrt(1.0 + sq(1.5707963 * w * sin(6.2831853 * v))), g = p.x / w, d = min(abs(fract(g - c + 0.5) - 0.5), abs(fract(g + c) - 0.5)) * w * slant;
    return max(ridge(d, 0.07), ridge(min(length(vec2((fract(g - 0.25) - 0.5) * w, fract(v + 0.5) - 0.5)), length(vec2((fract(g + 0.25) - 0.5) * w, fract(v) - 0.5))), 0.085));
  }
  if (v < 0.0 || v > 1.0) return 0.0;
  if (motif == 0) {                                                // scroll: a stem that swings up and down, in each bend a spiral with a flower, leaves beside it
    y *= 1.0 - 2.0 * mod(floor(p.x / w), 2.0); float r = length(vec2(x, y)), a = atan(y, x), t = fract(r / 0.17 - a / 6.2831853) - 0.5, q = abs(x) - 0.34 * w;
    float arm = ridge(t * 0.17, 0.062) * smoothstep(0.40, 0.36, r), heart = ridge(r - 0.06, 0.075) * (0.8 + 0.2 * cos(5.0 * a)) * smoothstep(0.15, 0.11, r), stem = ridge(y + 0.37 * cos(3.14159265 * x / w), 0.06);
    return max(max(arm, heart), max(stem, 0.9 * ridge(length(vec2(q, y - 0.31)), 0.14) * (0.72 + 0.28 * cos(9.0 * atan(y - 0.13, q + 0.09 * w)))));
  }
  if (motif == 1) {                                                // leaves: upright, side by side, with a rib and lobes that lean outwards, others behind them
    float lobe = cos(20.0 * v - 9.0 * abs(x) / w), wide = 0.48 * w * sqrt(max(sin(3.14159265 * (0.22 + 0.78 * v)), 0.0)) * (0.88 + 0.12 * lobe) + 1e-4, back = 0.30 * w * sqrt(max(sin(3.14159265 * (0.05 + 0.93 * v)), 0.0)) + 1e-4;
    return max(ridge(x, wide) * (1.0 - 0.4 * smoothstep(0.06 * w, 0.0, abs(x))) * (0.80 + 0.20 * lobe), 0.45 * ridge(xe, back));
  }
  if (motif == 2) return float(KEY[min(int(v * 7.0), 6)] >> min(int(f * 8.0), 7) & 1);                                             // key
  if (motif == 3) {                                                // rosettes and diamonds
    float r = length(vec2(x, y)), petal = abs(cos(3.0 * atan(y, x)));
    return max(max(ridge(r - 0.19, 0.19) * smoothstep(0.0, 0.05, 0.36 * (0.72 + 0.28 * petal) - r) * (0.6 + 0.4 * petal), ridge(r, 0.11)), 0.8 * smoothstep(0.30, 0.18, abs(xe) * 2.6 + abs(y)));
  }
  if (motif == 4) {                                                // braid of two bands with a knob in each eye
    float a = p.x / w * 6.2831853, slant = 1.0 / sqrt(1.0 + sq(0.27 * 6.2831853 / w * cos(a))), d1 = abs(y - 0.27 * sin(a)) * slant, d2 = abs(y + 0.27 * sin(a)) * slant;
    return max(max(ridge(d1, 0.13) * (1.0 - 0.45 * smoothstep(0.035, 0.0, d1)), 0.85 * ridge(d2, 0.13) * (1.0 - 0.45 * smoothstep(0.035, 0.0, d2))), ridge(length(vec2((fract(p.x / w * 2.0 - 0.5) - 0.5) * 0.5 * w, y)), 0.10));
  }
  if (motif == 5) {                                                // garland that hangs from knobs, with a drop under each
    float t = abs(x) / (0.5 * w), d = (v - 0.30 - 0.48 * t * t) / sqrt(1.0 + sq(0.96 * t / (0.5 * w))), r = length(vec2(xe, v - 0.80));
    float drop = ridge(xe, 0.075 * smoothstep(0.10, 0.30, v) + 1e-4) * smoothstep(0.72, 0.66, v) * smoothstep(0.12, 0.20, v) * (0.75 + 0.25 * sin(v * 40.0));
    return max(max(ridge(d, 0.19 - 0.11 * t) * (0.74 + 0.26 * sin(p.x * 34.0) * sin(v * 30.0 + p.x * 9.0)), max(ridge(r - 0.06, 0.09) * smoothstep(0.16, 0.13, r), ridge(r, 0.05))), drop);
  }
  if (motif == 7) return smoothstep(0.33 * w, 0.28 * w, abs(x));      // teeth: a row of small blocks under a cornice
  float r = length(vec2(x / 0.30, (v - 0.56) / 0.40));             // eggs in their shells, darts between them
  return max(max(ridge(r, 1.0), 0.7 * ridge(r - 1.28, 0.16) * smoothstep(0.95, 0.85, v)), 0.7 * smoothstep(0.05 + 0.08 * v, 0.0, abs(xe)));
}
const float CARVED[9] = float[9](0.37, 0.29, 0.27, 0.46, 0.35, 0.49, 0.32, 0.24, 0.43);                                                     // share of the second colour, which lies in the ground, on the average of each motif
void applyPattern(inout Surface s, Mat m, vec2 uv, vec3 T, vec3 B, float px) {
  vec3 c = m.c; float detail = saturate(1.0 - px * 6.0), j = 0.0; vec2 tilt = vec2(0.0);
  float grain = vnoise(uv * 9.0) * 0.5 + vnoise(uv * 31.0) * 0.5, wide = vnoise(uv * 0.35 + 3.1) * 0.6 + vnoise(uv * 1.3) * 0.4;
  int p = m.pattern;
  if (p == 1 || p == 2 || p == 7 || p == 9) {                      // ashlar, brick, panes of something that is no window (panels of a door, of a wall, of a roof), paving
    vec4 b = blocks(uv, m.size, p == 7 || p == 9 ? 0.0 : 0.5, m.line, px); float k = saturate(1.6 - px / (0.35 * min(m.size.x, m.size.y)));
    c = quarry(m, c, b.x, k); c *= 1.0 + (b.x - 0.5) * 2.0 * m.vary * k; c = mix(c, m.c2, b.y * m.strength * 0.8); j = b.y; tilt = b.zw * 0.35 * m.strength;
  } else if (p == 3 || p == 11) {                                  // roof tiles, fish scales
    float row = uv.y / m.size.y, r = floor(row), u = uv.x / m.size.x + 0.5 * mod(r, 2.0), f = fract(row), k = saturate(1.6 - px / (0.4 * m.size.y));
    float cu = abs(fract(u) - 0.5) * 2.0; if (p == 11) f = fract(row + cu * cu * 0.45);
    c *= 1.0 + k * ((hash12(vec2(floor(u), r)) - 0.5) * 2.0 * m.vary + 0.2 * (f - 0.5)); j = k * (smoothstep(0.14, 0.0, f) * 0.7 + smoothstep(0.86, 1.0, cu) * 0.35); c *= 1.0 - 0.55 * j; tilt.y = -0.18 * k * m.strength; tilt.x = (fract(u) - 0.5) * 0.35 * k * m.strength;
  } else if (p == 4) {                                             // glazed tiles in diamonds of three colours
    vec2 q = uv / m.size; vec2 r = vec2(q.x + q.y, q.x - q.y), f = abs(fract(r) - 0.5) * 2.0; float e = max(f.x, f.y), w = px / min(m.size.x, m.size.y), which = mod(floor(r.x) + floor(r.y), 2.0);
    c = mix(mix(m.c, m.c2, which), m.c3, smoothstep(0.80 - w, 0.80 + w, e)); vec4 b = blocks(uv, vec2(0.18, 0.2), 0.5, 0.012, px); float k = saturate(1.5 - px * 14.0); c *= 1.0 + k * ((b.x - 0.5) * 0.35 - 0.4 * b.y); tilt = b.zw * 0.25; j = b.y * 0.5 * k;
  } else if (p == 5) {                                             // sheet metal with standing seams
    float f = abs(fract(uv.x / m.size.x) - 0.5) * m.size.x, w = max(m.line, px); j = smoothstep(w, w * 0.4, m.size.x * 0.5 - f) * min(1.0, m.line * 2.0 / w); c = mix(c, m.c * 0.6, j * 0.6);
    c *= 1.0 + (hash12(vec2(floor(uv.x / m.size.x), floor(uv.y / max(m.size.y, 0.5)))) - 0.5) * 2.0 * m.vary; tilt.x = (fract(uv.x / m.size.x) - 0.5) * 0.05;
  } else if (p == 6) {                                             // planks
    vec4 b = blocks(uv.yx, m.size.yx, 0.37, m.line, px); c *= 1.0 + (b.x - 0.5) * 2.0 * m.vary + 0.16 * detail * (vnoise(uv * vec2(3.0, 60.0)) - 0.5); c = mix(c, m.c2, b.y * 0.8); j = b.y; tilt = b.wz * 0.3;
  } else if (p == 8) {                                             // horizontal grooves of a rusticated base, with vertical joints
    vec4 b = blocks(uv, m.size, 0.5, m.line * 2.5, px); c = quarry(m, c, b.x, saturate(1.6 - px / (0.35 * min(m.size.x, m.size.y)))); c *= 1.0 + (b.x - 0.5) * 2.0 * m.vary; c = mix(c, m.c2, b.y * 0.75); j = b.y; tilt = b.zw * 0.8 * m.strength;
  } else if (p == 10) {                                            // level bands of two colours
    float f = fract(uv.y / (m.size.x + m.size.y)) * (m.size.x + m.size.y); c = mix(m.c, m.c2, smoothstep(m.size.x - px, m.size.x + px, f) * smoothstep(m.size.x + m.size.y, m.size.x + m.size.y - px, f));
    vec4 b = blocks(uv, vec2(0.27, 0.075), 0.5, 0.01, px); c *= 1.0 + saturate(1.0 - px * 14.0) * ((b.x - 0.5) * 0.25 - 0.25 * b.y);
  } else if (p == 13) {                                            // corrugated sheet
    float a = uv.x / m.size.x * 6.2831853, k = saturate(1.5 - px / (0.3 * m.size.x)); tilt.x = cos(a) * 0.6 * k * m.strength; c *= 1.0 + 0.12 * sin(a) * k;
  } else if (p == 15) {                                            // carved ornament, a ninth of its height deep; where a pixel is larger than an eighth of that height only its mean tone
    int motif = clamp(int(m.texScale + 0.5), 0, 8); float w = m.size.x / m.size.y, one = px / m.size.y, k = saturate(1.7 - one * 14.0), h = 1.0 - CARVED[motif] / 0.62; vec2 q = uv / m.size.y;
    if (k > 0.0) {
      float e = max(0.01, 0.6 * one); h = mix(h, carving(q, w, motif), k);
      tilt = clamp(-0.11 * m.strength * vec2(carving(q + vec2(e, 0.0), w, motif) - carving(q - vec2(e, 0.0), w, motif), carving(q + vec2(0.0, e), w, motif) - carving(q - vec2(0.0, e), w, motif)) / (2.0 * e), -1.4, 1.4) * k;
    }
    c = mix(c, m.c2, 0.62 * (1.0 - h)); j = 0.6 * k * (1.0 - h);
  }
  c *= 1.0 + (grain - 0.5) * 0.22 * detail + (wide - 0.5) * 2.0 * m.vary;
  s.albedo = c; s.rough = saturate(m.rough + (wide - 0.5) * 0.12); s.metal = m.metal; s.ao = 1.0 - 0.45 * j;
  s.normal = normalize(s.normal + (T * tilt.x + B * tilt.y) * saturate(1.4 - px * 4.0));
}
// Stone and plaster in the open for a hundred years: darker where no rain reaches, long streaks down the walls, patches.  Not for roofs, sheet metal, planks and number plates (patterns 3 to 7, 11, 14).
// AGED: what pale stone keeps of its light, since the palettes have the colour of clean stone.  GRIME: the same under the dirt.  One value for all buildings, chosen so that the light of the stone over
// the light of the paving before it on a grey day comes to that of the photographs (table in docs/LANDMARK_KIT.md).
const vec3 AGED = vec3(0.85, 0.853, 0.867);
const vec3 GRIME = vec3(0.68, 0.672, 0.66);
vec3 weathered(Mat m, vec3 n, vec2 uv, float sky, float px) {
  bool stone = m.kind == 0 && m.rough > 0.7 && m.metal < 0.5 && (m.pattern <= 2 || m.pattern >= 8 && m.pattern != 11 && m.pattern != 14); float quick = vnoise(uv * 0.8), dirt = 1.0 - smoothstep(0.05, 0.55, sky + 0.25 * quick);
  if (!stone) return vec3(mix(1.0, 0.72, dirt));
  float wall = smoothstep(0.75, 0.35, abs(n.y)), fine = smoothstep(0.30, 0.10, px);
  float run = 0.6 * vnoise(vec2(uv.x * 0.9, uv.y * 0.11)) + 0.4 * mix(0.5, vnoise(vec2(uv.x * 4.3, uv.y * 0.30)), fine), spread = vnoise(uv * 0.23 + 7.7);
  return mix(vec3(1.0), AGED, smoothstep(0.30, 0.60, lum(m.c))) * mix(vec3(1.0), GRIME, saturate(0.75 * dirt + 0.75 * smoothstep(0.38, 0.72, mix(quick, run, wall) * 0.7 + spread * 0.3)));
}
// Window: panes with bars, dark room or curtain behind, light at night. id: number of the window 0..1
void applyWindow(inout Surface s, Mat m, vec2 uv, float id, float px, vec3 view) {
  vec2 f = abs(fract(uv / m.size + 0.5) - 0.5) * m.size; float w = max(m.line * 0.5, px * 0.5), bar = m.pattern == 7 ? smoothstep(w + px * 0.5, w - px * 0.5, min(f.x, f.y)) * min(1.0, m.line / max(px, m.line)) : 0.0;
  float r = fract(id * 7.31 + 0.13), curtain = step(0.55, r) * smoothstep(0.35, 0.5, abs(fract(uv.x / (m.size.x * 2.0)) - 0.5) + 0.25 * r); vec2 room = uv + view.xy * 0.0;
  vec3 inside = mix(m.c * (0.5 + 0.7 * vnoise(room * 0.9 + id * 40.0)), vec3(0.42, 0.40, 0.35), curtain * 0.55);
  s.albedo = mix(inside, m.c2, bar); s.rough = mix(0.06, 0.55, bar); s.model = bar < 0.5 ? MODEL_GLASS : MODEL_STANDARD; s.ao = 1.0;
  float on = step(fract(id * 13.7 + 0.5), m.lit * uNight.y * 1.6);
  s.glow += (1.0 - bar) * on * uNight.z * 0.8 * mix(vec3(1.0, 0.62, 0.30), vec3(1.0, 0.82, 0.58), r) * (0.5 + 0.7 * curtain) * (0.7 + 0.5 * vnoise(uv * 1.3 + id * 9.0));
}
// Light of the lamps that shine on landmarks at night (baked into the corners, 1 = 150 lux), and of lamps that are always on.
// The colour of the floodlight belongs to the building (FLOODLIGHT in pipeline/pack_landmarks.py) or to a material of it (kit.py): 0 warm white, 1 cold white, 2 the gold of sodium lamps.  All have the same luminance.
vec3 floodColour(float kind) { return kind < 0.5 ? vec3(1.0, 0.74, 0.44) : kind < 1.5 ? vec3(0.80, 0.76, 0.86) : vec3(1.30, 0.68, 0.16); }
vec3 bakedLight(Mat m, float flood, float lamp) { return (floodColour(m.flood) * flood * flood * uNight.x + vec3(1.0, 0.78, 0.52) * lamp * lamp * 0.55) * 4.0 * uNight.z * 0.45; }
`;

// Windows of buildings whose size is known: pipeline/kit/windows.py writes it into the corners (u, v, floodlight and lamp there have another meaning) and the word "sized" into the palette.
// A frame all round, equal parts or two casements under a transom, and behind the glass, seen at an angle, what hangs there: thin curtains, curtains drawn aside, a blind let down to some height, else a room.
const PANE = { sized: 1, transom: 2, inside: 4, blind: 16 }, INSIDE = { home: 0, hall: 1, plain: 2 };                    // number of a window material: sized + transom + INSIDE * inside + blind (it has a colour for the blinds)
export function paneCode(p) {
  if (!p.sized) return 0;
  const inside = INSIDE[p.inside]; if (inside === undefined) throw new Error('Nothing known about what is inside: ' + p.inside);
  return PANE.sized + (p.sash === 'transom' ? PANE.transom : 0) + PANE.inside * inside + (p.blind ? PANE.blind : 0);
}
const WINDOWS = `
#define THROUGH_GLASS 0.60                                         // of the light that a curtain throws back: twice through two panes that are not clean
struct Opening { vec2 at, size; int head; float id; };             // place from its lower left corner, width and height (metres); head: 0 level, 1 flat curve, 2 round, 3 round window; id: 0..63
Opening opening(vec2 uv, vec3 light) {
  vec2 c = uv * 100.0 + 32768.0, five = floor(c / 2048.0); float low = floor(light.y * 255.0 + 0.5), k = floor(light.z * 255.0 + 0.5);
  return Opening((c - five * 2048.0 - 4.0) * 0.01, vec2(low + 256.0 * mod(five.x, 2.0), floor(five.x * 0.5) + 16.0 * five.y) * 0.04, int(k / 64.0), mod(k, 64.0));
}
float toEdge(Opening o) {                                          // metres to the nearest edge of the hole in the wall
  float x = abs(o.at.x - 0.5 * o.size.x), r = 0.5 * o.size.x, top = o.size.y - o.at.y;
  if (o.head == 3) return (1.0 - length(o.at / o.size * 2.0 - 1.0)) * 0.5 * min(o.size.x, o.size.y);
  if (o.head == 2) { float up = o.at.y - (o.size.y - r); top = up > 0.0 ? r - length(vec2(x, up)) : r; } else if (o.head == 1) top -= 0.18 * o.size.x * sq(x / r);
  return min(min(r - x, top), o.at.y);
}
float covers(float d, float w, float px) { float h = max(w, 0.5 * px); return smoothstep(h + 0.5 * px, h - 0.5 * px, d) * min(1.0, 2.0 * w / max(px, 1e-4)); }     // of a bar that is w wide to each side, d metres from its middle
void landmarkWindow(inout Surface s, Mat m, Opening o, float px, vec3 rel, vec3 N, vec3 T, vec3 B) {
  int code = int(m.texScale + 0.5), inside = code >> 2 & 3; vec2 at = o.at, size = o.size;
  float r1 = hash11(o.id + 0.37), r2 = hash11(o.id + 71.9), r3 = hash11(o.id + 143.1), r4 = hash11(o.id + 207.7), r5 = hash11(o.id + 311.3), fine = saturate(1.0 - px * 25.0);
  // ---- wood ----
  float rim = 1.3 * m.line + 0.02, edge = toEdge(o); vec2 n = max(floor(size / m.size + 0.5), 1.0), cell = size / n, bar = abs(fract(at / cell + 0.5) - 0.5) * cell, leaf = floor(at / cell);
  if ((code & ${PANE.transom}) > 0 && size.y > 1.2 * size.x) { float beam = at.y - 0.7 * size.y; bar.y = max(abs(beam) - 0.35 * m.line, 0.0); leaf.y = step(0.0, beam); }
  float wood = max(covers(edge, rim, px), covers(min(bar.x, bar.y), 0.5 * m.line, px));
  // ---- behind the glass ----
  vec3 v = vec3(dot(rel, T), dot(rel, B), -dot(rel, N)); vec2 slope = clamp(v.xy / max(v.z, 0.08 * length(v)), -5.0, 5.0);                     // metres to the side for each metre into the room
  vec2 p = at + slope * 0.10; vec3 cloth = vec3(0.74, 0.72, 0.67), room; float cover = 0.0, fold = 1.0, high = (size.y + 0.4 - at.y) / max(slope.y, 0.03), low = (at.y + 0.7) / max(-slope.y, 0.03);
  float ceiling = exp(-0.55 * high) * step(0.0, slope.y), ground = exp(-0.55 * low) * step(slope.y, 0.0);                                         // light from the window on them, less the deeper in the room one sees them
  if (inside == ${INSIDE.plain}) room = m.c * (0.45 + 0.9 * hash12(leaf + o.id)) * (0.8 + 0.4 * vnoise(at * 2.3 + o.id));
  else {
    vec2 back = at + slope * 3.5; room = m.c * (0.30 + 0.45 * vnoise(back * vec2(1.1, 0.8) + o.id * 7.0)) + vec3(0.17, 0.16, 0.14) * ceiling + vec3(0.06, 0.04, 0.025) * ground;
    if (inside == ${INSIDE.home}) {
      fold = 1.0 - 0.26 * fine * (0.5 + 0.5 * sin(p.x * 46.0 + 9.0 * r3 + 1.5 * sin(p.x * 13.0)));
      if (r1 < 0.45) cover = 0.75;                                 // a thin white curtain
      else if (r1 < 0.72) { float side = (0.13 + 0.17 * r2) * size.x; cover = 0.92 * smoothstep(side + 0.5 * px, side - 0.5 * px, 0.5 * size.x - abs(p.x - 0.5 * size.x) + 0.10 * (1.0 - p.y / size.y)); cloth = r3 < 0.7 ? vec3(0.70, 0.67, 0.60) : vec3(0.46, 0.37, 0.28); }
      cloth *= fold;
      if (r4 < 0.36) {                                             // a blind, all the way down in one of five
        float down = (r5 < 0.2 ? 1.05 : 0.10 + 0.62 * r5) * size.y, in_ = smoothstep(-0.5 * px, 0.5 * px, down - (size.y - at.y - slope.y * 0.04));
        vec3 b = (code & ${PANE.blind}) > 0 ? m.c3 : mix(vec3(0.60, 0.56, 0.47), vec3(0.72, 0.70, 0.66), r3); b *= 1.0 - 0.40 * saturate(1.0 - px * 30.0) * smoothstep(0.70, 1.0, fract(at.y / 0.052));
        cloth = mix(cloth, b, in_); cover = mix(cover, 1.0, in_);
      }
    }
  }
  float shade = (1.0 - 0.45 * smoothstep(0.07, 0.0, edge - rim)) * (1.0 - 0.25 * smoothstep(0.5, 0.0, size.y - at.y));                                // the frame stands before the cloth and takes light from it, most at the top
  vec3 behind = mix(room, cloth * THROUGH_GLASS * shade, cover);
  s.albedo = mix(behind, m.c2 * (0.90 + 0.14 * vnoise(at * 3.0 + o.id)), wood); s.rough = mix(0.06, 0.5, wood); s.model = wood < 0.5 ? MODEL_GLASS : MODEL_STANDARD; s.ao = 1.0;
  // ---- no two panes hang alike: each shows another piece of the sky ----
  if (wood < 0.5) { float h = o.id + leaf.x * 17.0 + leaf.y * 5.0; vec2 tilt = (vec2(hash11(h + 3.3), hash11(h + 47.1)) - 0.5) * 0.034 + 0.006 * fine * vec2(sin(at.x * 9.0 + 6.0 * r1 + 2.0 * sin(at.y * 4.0)), sin(at.y * 7.0 + 6.0 * r2)); s.normal = normalize(N + T * tilt.x + B * tilt.y); }
  float on = step(hash11(o.id + 401.3), m.lit * uNight.y * 1.6);
  s.glow += (1.0 - wood) * on * uNight.z * (0.45 + 0.7 * r3) * mix(vec3(1.0, 0.62, 0.30), vec3(1.0, 0.82, 0.58), r2) * mix((0.30 + 1.1 * ceiling + 0.5 * vnoise(p * 1.3 + o.id)) * (inside == ${INSIDE.hall} ? 1.4 : 1.0), 0.95 * lum(cloth) / 0.67, cover);
}
`;

// Light of a lamp that is switched one by one: traffic lights and the lamps of cars, seen by day too.  nits: how bright its glass is; at night it only fills the eye.
export const LAMP_GLSL = `
vec3 lampGlow(vec3 c, float nits) { return c / max(c.r, max(c.g, c.b)) * min(nits / 133000.0 * uMisc.z, 1.6 + nits * 2e-4); }
`;
// LAMP_GLOW(m): what a material of kind "light" sends out; a program with switched lamps defines its own before this text.
// WINDOW_ID: number 0..1 of a window, which decides about its curtain and its light; props.js gives every copy of a model other windows.
export const MODEL_MAIN = `
#ifndef LAMP_GLOW
#define LAMP_GLOW(m) (m.c * mix(vec3(1.0), vTint.rgb * 2.0, m.tint) * m.lit * uNight.z * 4.0 * max(uNight.x, vTint.a > 0.5 ? 1.0 : 0.0))
#endif
#ifndef WINDOW_ID
#define WINDOW_ID vLight.z
#endif
in vec3 vN, vT; in vec2 vUv; flat in uint vMat; in vec3 vLight; flat in vec4 vTint; in vec3 vRel; flat in float vSeed;
#ifdef MOVING
in vec4 vNow, vWas; layout(location = 4) out vec2 g4;
#endif
void main() {
  Mat m = material(vMat & 63u); Surface s = surface();
  vec3 N = normalize(vN), tan = vT; float lamp = 1.0;
  if (vMat > 63u) { lamp = 1.0 / (vT.x * vT.x);                    // a lamp that is drawn larger sends out no more light
    N = normalize(cross(dFdx(vRel), dFdy(vRel))); tan = abs(N.y) > 0.9987 ? vec3(1, 0, 0) : vec3(N.z, 0.0, -N.x); }       // a thin part: the normal of the face
  vec3 T = normalize(tan - N * dot(tan, N)), B = cross(N, T); vec2 dx = dFdx(vUv), dy = dFdy(vUv); float px = max(length(dx), length(dy));
  float open = openness(vLight.x, N.y); s.normal = N; s.sky = open;
  if (m.pattern == 12) {                                           // lattice: holes between bars, seen from far away as a veil
    vec2 f = abs(fract(vUv / m.size) - 0.5) * m.size; float w = m.line * 0.5, solid = min(f.x, f.y) < w ? 1.0 : 0.0, share = saturate(m.line / m.size.x + m.line / m.size.y);
    if (m.texScale < 0.0) { solid = scrolls(vUv, m.size, m.line); share = saturate(m.line * (8.0 * m.size.x + 3.0 * m.size.y) / (m.size.x * m.size.y)); }
    if (m.kind == 2) share = mix(share, 1.0, pow(1.0 - abs(dot(N, normalize(vRel))), 5.0));             // a clear pane: the flatter one looks at it, the more it mirrors
    if (mix(solid, step(ign(gl_FragCoord.xy + 5.588238 * mod(uMisc.x, 64.0)), share), saturate(px / m.size.x * 2.0)) < 0.5) discard;
  }
#ifdef OLD_STONE
  if (m.kind == 1 && m.texScale > 0.5) landmarkWindow(s, m, opening(vUv, vLight), px, vRel, N, T, B); else
#endif
  if (m.kind == 1) applyWindow(s, m, vUv, WINDOW_ID, px, vRel);
  else {
    applyPattern(s, m, vUv, T, B, px);
#ifdef PLATE_NUMBER
    if (m.pattern == 14) s.albedo = mix(s.albedo, m.c2, plateInk(vUv, PLATE_NUMBER, px));                // plates.js
#endif
    s.albedo = mix(s.albedo, s.albedo * vTint.rgb * 2.0, m.tint);
#ifdef OLD_STONE
    s.albedo *= weathered(m, N, vUv, open, px);
#else
    s.albedo *= mix(0.72, 1.0, smoothstep(0.05, 0.55, open + 0.25 * vnoise(vUv * 0.8)));           // soot where rain does not reach
#endif
    s.sky = hollow(open, lum(s.albedo));
    if (m.kind == 3) s.glow += LAMP_GLOW(m) * lamp; else s.glow += s.albedo * bakedLight(m, vLight.y, vLight.z);
    if (m.kind == 2) { s.model = MODEL_GLASS; s.rough = m.rough; }
  }
#ifdef MOVING
  s.moving = 1.0; g4 = (vNow.xy / vNow.w - vWas.xy / vWas.w) * 0.5;
#endif
  writeSurface(s);
}`;
const FS = `${COMMON}${GBUFFER_OUT}${PATTERN}${WINDOWS}
#define OLD_STONE
${MODEL_MAIN}`;                  // buildings only: flags, posters and parasols among the props stay clean

const FLOOD = { warm: 0, cold: 1, gold: 2 };
export function floodKind(p) {                                     // of a material: the word of the material itself (kit.py: cold) goes before that of the building
  const kind = FLOOD[p.cold ? 'cold' : p.flood ?? 'warm']; if (kind === undefined) throw new Error('No floodlight of the colour ' + p.flood); return kind;
}
const byteRgb = (c) => Math.round(c[0] * 255) + 256 * Math.round(c[1] * 255) + 65536 * Math.round(c[2] * 255);
export const yawQuat = (deg) => { const a = deg * Math.PI / 360; return [0, Math.sin(a), 0, Math.cos(a)]; };

export class Models {
  name = 'models';

  constructor(g) { this.g = g; this.files = new Map(); this.sets = new Set(); this.ones = new Set(); this.rows = 0; this.pending = 0; this.done = true; }

  async init() {
    const { gpu } = this.g, gl = gpu.gl, p = (defines) => gpu.program('model' + Object.keys(defines).join(''), VS, 'DEPTH_ONLY' in defines ? 'void main() {}' : FS, { attribs: ATTRIBS, defines });
    this.palette = gpu.texture({ format: gl.RGBA32F, w: MATERIALS * TEXELS, h: ROWS, filter: gl.NEAREST });
    this.prog = { still: p({ STILL: 1 }), moving: p({ MOVING: 1 }), depth: p({ DEPTH_ONLY: 1 }) };
  }

  load(path) {                                                     // one promise per file, however many ask for it
    if (!this.files.has(path)) { this.pending++; this.files.set(path, load(DATA + path + '.bin').then((f) => this.build(path, f)).finally(() => { this.pending--; })); }
    return this.files.get(path);
  }

  build(path, { meta, arrays }) {
    const m = { path, meta, unit: meta.unit, levels: [], row: this.addPalette(meta.palette), min: meta.min, max: meta.max };
    m.size = hyp(meta.max[0] - meta.min[0], meta.max[1] - meta.min[1], meta.max[2] - meta.min[2]);
    for (let i = 0; i < 3; i++) if (arrays['v' + i]) m.levels[i] = this.mesh(arrays['v' + i], arrays['i' + i]);
    if (arrays.cv) m.solid = { v: arrays.cv, i: arrays.ci };
    return m;
  }

  addPalette(palette) {
    const gl = this.g.gpu.gl, a = new Float32Array(MATERIALS * TEXELS * 4), row = this.rows++;
    if (row >= ROWS) throw new Error('Too many models for the palette texture');
    palette.forEach((p, i) => a.set([byteRgb(p.color), byteRgb(p.color2), byteRgb(p.color3), p.rough, p.metal, p.vary, p.line, p.strength, p.size[0], p.size[1], p.pattern, p.kind, p.kind === 1 ? paneCode(p) : p.second ? -1 : p.texScale, p.tint ? 1 : 0, p.lit, floodKind(p)], i * TEXELS * 4));
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.palette.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, row, MATERIALS * TEXELS, 1, gl.RGBA, gl.FLOAT, a);
    return row;
  }

  mesh(v, i) {
    const { gpu } = this.g, vb = gpu.buffer(v), ib = gpu.corners(i);
    return { vb, ib, count: i.length, type: ib.type, vao: this.vao(vb, ib) };
  }

  vao(vb, ib, inst = null, moving = false) {
    const { gpu } = this.g, gl = gpu.gl, s = 16, a = [{ loc: 0, size: 3, type: gl.SHORT, stride: s, buffer: vb }, { loc: 1, size: 2, type: gl.BYTE, stride: s, offset: 6, buffer: vb }, { loc: 2, size: 2, type: gl.SHORT, stride: s, offset: 8, buffer: vb },
      { loc: 3, size: 4, type: gl.UNSIGNED_BYTE, stride: s, offset: 12, integer: true, buffer: vb }];
    if (inst) {
      const st = moving ? 72 : 36, f = (loc, offset) => ({ loc, size: 4, type: gl.FLOAT, stride: st, offset, divisor: 1, buffer: inst });
      a.push(f(4, 0), f(5, 16), { loc: 6, size: 4, type: gl.UNSIGNED_BYTE, normalized: true, stride: st, offset: 32, divisor: 1, buffer: inst });
      if (moving) a.push(f(7, 36), f(8, 52));
    }
    return gpu.vao(a, ib);
  }

  one(model, { pos, quat, yaw = 0, scale = 1, tint = [128, 128, 128, 0], far = 1e9 }) {
    const h = { model, pos, quat: quat ?? yawQuat(yaw), scale, tint: tint.map((v) => v / 255), far, visible: true, remove: () => this.ones.delete(h) };
    const c = [(model.min[0] + model.max[0]) / 2, (model.min[1] + model.max[1]) / 2, (model.min[2] + model.max[2]) / 2], q = h.quat;
    const t = [q[1] * c[2] - q[2] * c[1] + q[3] * c[0], q[2] * c[0] - q[0] * c[2] + q[3] * c[1], q[0] * c[1] - q[1] * c[0] + q[3] * c[2]];
    h.center = [0, 1, 2].map((i) => pos[i] + scale * (c[i] + 2 * [q[1] * t[2] - q[2] * t[1], q[2] * t[0] - q[0] * t[2], q[0] * t[1] - q[1] * t[0]][i])); h.radius = model.size / 2 * scale;
    this.ones.add(h); return h;
  }

  set(model, options) { const s = new InstanceSet(this, model, options); this.sets.add(s); return s; }

  end(level) { return LOD_DISTANCE[level] * this.g.renderer.q.near / 170; }        // metres to which a level of detail is drawn
  level(dist, model, levels = model.levels) {                      // coarser with distance; falls back to what is loaded
    let l = dist < this.end(0) ? 0 : dist < this.end(1) ? 1 : 2;
    while (l < 2 && !levels[l]) l++; while (l > 0 && !levels[l]) l--;
    return levels[l];
  }

  begin(prog, view, moving) {
    const { gpu } = this.g, gl = gpu.gl, u = gpu.use(prog);
    if (u.tPalette) { gpu.bind(1, this.palette); gl.uniform1i(u.tPalette, 1); }
    return u;
  }

  update() { this.done = this.pending === 0; }

  draw(g, view) {
    const { gpu } = g, gl = gpu.gl, shadow = view.kind === 'shadow', probe = view.kind === 'probe', u = this.begin(shadow ? this.prog.depth : this.prog.still, view);
    for (const h of this.ones) {
      const m = h.model, d = hyp(h.center[0] - view.eye[0], h.center[1] - view.eye[1], h.center[2] - view.eye[2]) - h.radius;
      if (!h.visible || d > h.far || h.radius * 2 * (probe ? PROBE_PIXELS : PIXELS) < d || shadow && view.cascade > 1 && h.radius < 2 || !this.inside(view, h.center, h.radius)) continue;
      const l = this.level(Math.max(LEAST(view), probe ? d * 4 : d), m); if (!l) continue;
      gl.uniform3f(u.uOrigin, h.pos[0] - view.origin[0], h.pos[1] - view.origin[1], h.pos[2] - view.origin[2]); gl.uniform1f(u.uUnit, m.unit);
      if (u.uRow) gl.uniform1i(u.uRow, m.row);
      gl.bindVertexArray(l.vao); gl.vertexAttrib4f(4, 0, 0, 0, h.scale); gl.vertexAttrib4f(5, ...h.quat); gl.vertexAttrib4f(6, ...h.tint);
      gpu.elements(l.count, l.type);
    }
    for (const s of this.sets) if (!s.moving) s.draw(u, view);
    gl.bindVertexArray(null);
  }

  drawMoving(g, view) {
    const { gpu } = g, shadow = view.kind === 'shadow', list = [...this.sets].filter((s) => s.moving && s.count); if (!list.length) return;
    const u = this.begin(shadow ? this.prog.depth : this.prog.moving, view);
    for (const s of list) s.draw(u, view);
    gpu.gl.bindVertexArray(null);
  }

  inside(view, c, r) {
    for (const p of view.planes) if (p[0] * (c[0] - view.origin[0]) + p[1] * (c[1] - view.origin[1]) + p[2] * (c[2] - view.origin[2]) + p[3] < -r) return false;
    return !view.hidden?.(c[0] - r, c[1] - r, c[2] - r, c[0] + r, c[1] + r, c[2] + r);
  }
}

// Many copies of one model.  Positions are kept relative to `origin`, so that they stay exact far from the centre of the city.
class InstanceSet {
  constructor(lib, model, { origin = [0, 0, 0], capacity = 16, moving = false, far = 1e9 } = {}) {
    Object.assign(this, { lib, model, origin, capacity, moving, far, count: 0, words: moving ? 18 : 9 });
    const { gpu } = lib.g, gl = gpu.gl;
    this.data = new Float32Array(capacity * this.words); this.bytes = new Uint8Array(this.data.buffer);
    this.buffer = gpu.buffer(this.data.byteLength, gl.ARRAY_BUFFER, moving ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW);
    this.levels = model.levels.map((l) => ({ ...l, vao: lib.vao(l.vb, l.ib, this.buffer, moving) }));
    this.center = [...origin]; this.radius = 0;
  }

  put(i, pos, quat, scale = 1, tint = null, flags = 0) {           // tint: [r, g, b] 0..255, 128 leaves the colour as it is; flags: 255 = lamps on
    const d = this.data, o = i * this.words, b = o * 4 + 32, D = this.origin;
    if (this.moving) for (let k = 0; k < 8; k++) d[o + 9 + k] = d[o + k];
    d[o] = pos[0] - D[0]; d[o + 1] = pos[1] - D[1]; d[o + 2] = pos[2] - D[2]; d[o + 3] = scale; d[o + 4] = quat[0]; d[o + 5] = quat[1]; d[o + 6] = quat[2]; d[o + 7] = quat[3];
    this.bytes[b] = tint ? tint[0] : 128; this.bytes[b + 1] = tint ? tint[1] : 128; this.bytes[b + 2] = tint ? tint[2] : 128; this.bytes[b + 3] = flags;
  }
  still(i) { const d = this.data, o = i * this.words; for (let k = 0; k < 8; k++) d[o + 9 + k] = d[o + k]; }        // after a jump: no motion blur of history

  commit() {                                                       // after the last put
    const { gpu } = this.lib.g, gl = gpu.gl, w = this.words, d = this.data; let r = 0, x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d, 0, this.count * w);
    for (let i = 0; i < this.count; i++) { const o = i * w; x0 = Math.min(x0, d[o]); x1 = Math.max(x1, d[o]); y0 = Math.min(y0, d[o + 1]); y1 = Math.max(y1, d[o + 1]); z0 = Math.min(z0, d[o + 2]); z1 = Math.max(z1, d[o + 2]); r = Math.max(r, d[o + 3]); }
    if (this.count) { this.center = [(x0 + x1) / 2 + this.origin[0], (y0 + y1) / 2 + this.origin[1], (z0 + z1) / 2 + this.origin[2]]; this.radius = hyp(x1 - x0, y1 - y0, z1 - z0) / 2 + this.model.size * r; }
  }

  draw(u, view) {
    if (!this.count || this.hidden) return;
    const { lib, model: m } = this, { gpu } = lib.g, gl = gpu.gl, c = this.center, e = view.eye, o = view.origin, d = Math.max(0, hyp(c[0] - e[0], c[1] - e[1], c[2] - e[2]) - this.radius), shadow = view.kind === 'shadow', probe = view.kind === 'probe';
    if (d > this.far || m.size * (probe ? PROBE_PIXELS : PIXELS) < d || shadow && view.cascade > 1 && m.size < 3 || !lib.inside(view, c, this.radius)) return;
    const l = lib.level(Math.max(LEAST(view), d * Math.max(1, 12 / m.size) * (probe ? 4 : 1)), m, this.levels); if (!l) return;          // small things lose detail sooner
    gl.uniform3f(u.uOrigin, this.origin[0] - o[0], this.origin[1] - o[1], this.origin[2] - o[2]); gl.uniform1f(u.uUnit, m.unit);
    if (u.uOriginB) gl.uniform3f(u.uOriginB, this.origin[0] - o[0], this.origin[1] - o[1], this.origin[2] - o[2]);
    if (u.uRow) gl.uniform1i(u.uRow, m.row);
    gl.bindVertexArray(l.vao); gpu.elements(l.count, l.type, 0, this.count);
  }

  free() { const { gpu } = this.lib.g; for (const l of this.levels) if (l) gpu.gl.deleteVertexArray(l.vao); gpu.freeBuffer(this.buffer); this.lib.sets.delete(this); }
}

// Model triangles in world coordinates, for the collision world.
export function solidTriangles(model, pos, quat, scale = 1, out = new Float32Array(model.solid.i.length * 3), from = 0, to = model.solid.i.length) {      // from, to: only these corners, for a large model a piece at a time
  const { v, i } = model.solid, [qx, qy, qz, qw] = quat, k = model.unit * scale;
  for (let n = from; n < to; n++) {
    const a = i[n] * 3, x = v[a] * k, y = v[a + 1] * k, z = v[a + 2] * k, cx = qy * z - qz * y + qw * x, cy = qz * x - qx * z + qw * y, cz = qx * y - qy * x + qw * z;
    out[n * 3] = x + 2 * (qy * cz - qz * cy) + pos[0]; out[n * 3 + 1] = y + 2 * (qz * cx - qx * cz) + pos[1]; out[n * 3 + 2] = z + 2 * (qx * cy - qy * cx) + pos[2];
  }
  return out;
}
