// Bands of a facade as relief in the shader: cut stone, corner stones, string courses, frieze, cornice seen from afar, base with basement windows, joints of panels.
// Sizes: docs/facades.md, sections 1 to 3.  Near the camera cornices and courses are geometry (near_mesh.js) with the same profiles.

// In a street the houses opposite hide the sky up to about 30 degrees, so its light comes from steeply above, and a ledge leaves a dark line under itself even without sun.  The light that a wall keeps x times the depth of the ledge
// below it: 1 - lost / (1 + fall x^2), fitted to the integral over sky (1), houses opposite (0.35) and ground (0.32); tests/facade.test.mjs compares.  The openness of the pieces (pipeline/kit/meshtool.cpp) was measured
// under an evenly bright sky: to the power "steep" it agrees with the same integral.
export const LEDGE = { lost: 0.65, fall: 2.2, steep: 1.45 };
export const BANDS = `
struct Band { vec2 slope; float hollow, shade, trim, shelter, tone; };      // slope to the right and up, depth of joints, share in the shadow of a ledge, share of trim, protection from rain, brightness
// Shadow of a ledge that is "below" metres higher and stands out by out_; l: direction to the sun (right, up, out of the wall)
float under(float below, float out_, float px, vec3 l) { return below > -px && l.z > 0.02 && l.y > 0.0 ? smoothstep(px, -px, below - out_ * l.y / l.z) : 0.0; }

// Share of the light of the sky that a wall keeps "below" metres under a ledge that stands out by out_ (LEDGE)
float roofed(float below, float out_, float px) { float x = max(below, 0.5 * px) / out_; return below > 0.0 ? 1.0 - ${LEDGE.lost} / (1.0 + ${LEDGE.fall} * x * x) : 1.0; }
const float STEEP = ${LEDGE.steep};

// Cut stone: rows from p.y = 0, blocks of length len (0: joints lie flat), joints w wide and deep, belly: how round the blocks are
void stones(inout Band b, vec2 p, float rowH, float len, float w, float deep, float belly, float px, vec3 l, float share) {
  float row = floor(p.y / rowH), y = p.y - row * rowH, ey = y > 0.5 * rowH ? y - rowH : y, gy = line(abs(ey), w, rowH, px), fine = smoothstep(0.07, 0.02, px), z = max(l.z, 0.03), sunny = step(0.03, l.z);     // ey: height above the nearest joint
  float bevel = 0.5 * w + 0.6 * deep, drop = deep * max(l.y, 0.0) / z, dark = gy * mix(saturate(drop / w), smoothstep(0.004, -0.004, 0.5 * w - ey - drop), saturate(w / px - 1.0));
  vec2 slope = vec2(0.0, -sign(ey) * smoothstep(bevel, 0.4 * w, abs(ey)) * 0.75); float groove = gy, c = 0.0;
  if (belly > 0.0) slope.y += belly * pow(abs(2.0 * y / rowH - 1.0), 3.0) * sign(2.0 * y / rowH - 1.0);
  if (len > 0.0) {
    float x = p.x + 0.5 * len * mod(row, 2.0); c = floor(x / len); x -= c * len; float ex = x > 0.5 * len ? x - len : x, gx = line(abs(ex), w, len, px), side = deep * abs(l.x) / z;
    groove = max(gy, gx); dark = max(dark, gx * mix(saturate(side / w), smoothstep(0.004, -0.004, 0.5 * w - ex * sign(l.x) - side), saturate(w / px - 1.0))); slope.x = -sign(ex) * smoothstep(bevel, 0.4 * w, abs(ex)) * 0.75;
    if (belly > 0.0) slope.x += belly * pow(abs(2.0 * x / len - 1.0), 5.0) * sign(2.0 * x / len - 1.0);
  }
  b.slope += slope * fine * share; b.hollow = max(b.hollow, groove * share * min(1.0, 0.35 + 8.0 * deep)); b.shade = max(b.shade, dark * sunny * share); b.tone *= 1.0 + share * 0.16 * (hash12(vec2(c, row) + 3.0) - 0.5) * smoothstep(0.4, 0.1, px);
}

// Corner stones.  x: metres from the end of the wall, from, to: height of the lowest and of the highest; dir: 1 at the left end, -1 at the right end
void quoin(inout Band b, int kind, float x, float v, float from, float to, float dir, float px, vec3 l) {
  if (v < from || v > to || x > 1.0) return;
  float row = (v - from) / 0.42, wide = kind == 2 ? 0.65 : fract(row * 0.5) < 0.5 ? 0.6 : 0.4, in_ = smoothstep(px, -px, x - wide), z = max(l.z, 0.03);
  if (l.z > 0.03 && l.x * dir < 0.0) b.shade = max(b.shade, smoothstep(px, -px, x - wide - 0.04 * abs(l.x) / z) * (1.0 - in_));
  b.trim = max(b.trim, in_); b.slope.x += dir * smoothstep(0.025 + px, 0.0, abs(x - wide + 0.012)) * 0.7 * smoothstep(0.05, 0.02, px) * in_;
  if (kind == 1) { float e = abs(fract(row + 0.5) - 0.5) * 0.42, g = line(e, 0.03, 0.42, px) * in_; b.hollow = max(b.hollow, 0.6 * g); b.shade = max(b.shade, 0.5 * g * step(0.03, l.z)); }
}

// Gaps between the dentils and between the brackets of a classic cornice.  t: height in the cornice (0..1), u: metres along the wall
float between(float t, float u, float px, float H) {
  float e = px / H, dentils = smoothstep(DENTIL_FROM - e, DENTIL_FROM + e, t) * smoothstep(DENTIL_TO + e, DENTIL_TO - e, t), brackets = smoothstep(BRACKET_FROM - e, BRACKET_FROM + e, t) * smoothstep(BRACKET_TO + e, BRACKET_TO - e, t);
  return max(dentils * (1.0 - line(abs(fract(u / DENTIL_EVERY) - 0.5) * DENTIL_EVERY, DENTIL_W, DENTIL_EVERY, px)), brackets * (1.0 - line(abs(fract(u / BRACKET_EVERY) - 0.5) * BRACKET_EVERY, BRACKET_W, BRACKET_EVERY, px)));
}

// Window of the cellar in the base: a dark hole with iron bars.  x: metres from the middle of the axis.  Returns the share of darkness; iron: share of bars
float cellar(float x, float v, float plinth, float px, out float iron) {
  vec2 half_ = vec2(0.42, 0.3 * plinth), p = vec2(abs(x), abs(v - 0.52 * plinth)); float in_ = smoothstep(px, -px, max(p.x - half_.x, p.y - half_.y)); iron = in_ * line(abs(fract(x / 0.12) - 0.5) * 0.12, 0.018, 0.12, px); return in_;
}
`;
