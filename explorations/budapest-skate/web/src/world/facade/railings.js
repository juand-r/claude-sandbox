// Railings as patterns: the near mesh has flat panels, railing() says how much of a pixel is iron.  Same order as RAILINGS in pipeline/modules/base.py.
//
// Two things make a flat panel look like wrought iron.  Each bar is averaged over the footprint of the pixel in its own direction, so it is sharp from 3 m and a calm
// tint from 60 m, also when one skates along the wall and the panel is strongly foreshortened.  And bars have depth: seen from the side a square bar covers more of what is
// behind it.  How far the panel is turned away follows from the derivatives of the place on it, in the picture as well as in the shadow map.
//
// p: metres along the railing, height within it (0..1; a railing is about 1 m high).  The start of p.x is arbitrary, so motifs are short and symmetrical.
export const RAILING_KINDS = ['bars', 'rings', 'scrolls', 'lyre', 'tubes', 'sheet', 'whiplash', 'volutes', 'mesh', 'glass', 'flats'];

const NUMBER = Object.fromEntries(RAILING_KINDS.map((name, i) => [name, i]));

// Which railing a house has.  A piece knows only that its iron is old (rings) or rich (scrolls); the smith is chosen by the house, so that two neighbours seldom have the same balconies.  Houses of the
// 1930s and later that borrow the old piece have plain bars.  Needs HOUSE of surfaces.js; used in the vertex shader.
export const FORGED = `
int forged(int kind, House h) {
  if (kind != ${NUMBER.rings} && kind != ${NUMBER.scrolls}) return kind;
  if (h.style != STYLE_ECLECTIC && h.style != STYLE_SECESSION && h.style != STYLE_BAROQUE && h.style != STYLE_PALACE) return ${NUMBER.bars};
  float t = hashU(h.seed + 57u) + (kind == ${NUMBER.scrolls} ? 0.0 : 0.35);                     // plain pieces begin further down the list
  return t < 0.45 ? ${NUMBER.scrolls} : t < 0.6 ? ${NUMBER.volutes} : t < 0.75 ? ${NUMBER.lyre} : t < 1.15 ? ${NUMBER.rings} : ${NUMBER.bars};
}
`;

export const RAILINGS_GLSL = `
struct Panel { float xx, xy, yy; vec2 lean; float wide; };          // footprint of a pixel as a quadratic form; shift of the far edge of a bar for each metre of its depth; longest side of the footprint
Panel panel(vec2 p) {
  vec2 a = dFdx(p), b = dFdy(p); Panel v; v.xx = a.x * a.x + b.x * b.x + 1e-8; v.xy = a.x * a.y + b.x * b.y; v.yy = a.y * a.y + b.y * b.y + 1e-8;
  float m = 0.5 * (v.xx + v.yy), q = sqrt(max(m * m - v.xx * v.yy + v.xy * v.xy, 0.0)), s = max(m - q, 1e-8);                        // s: a pixel that is not foreshortened, squared
  v.lean = vec2(min(sqrt(max(v.xx / s - 1.0, 0.0)), 8.0), min(sqrt(max(v.yy / s - 1.0, 0.0)), 8.0) * (v.xy < 0.0 ? -1.0 : 1.0)); v.wide = sqrt(m + q); return v;
}
float over(float d, float h, float px) { return clamp((h - d) / px + 0.5, 0.0, 1.0) - clamp((-h - d) / px + 0.5, 0.0, 1.0); }        // share of a pixel at the distance d from the middle of a bar 2 h wide
float iron(float d, vec2 g, float r, Panel v) {                    // d: distance to the middle line, g: direction of the shortest way to it, r: half the thickness
  return over(abs(d), r * (1.0 + abs(dot(v.lean, g))), sqrt(max(v.xx * g.x * g.x + 2.0 * v.xy * g.x * g.y + v.yy * g.y * g.y, 1e-8)));
}
float level(float y, float at, float r, Panel v) { return iron(y - at, vec2(0.0, 1.0), r, v); }                                       // horizontal rail
float upright(float x, float step_, float r, float deep, Panel v) {  // bars at all multiples of step_, r: half their width, deep: half their depth
  float h = min(r + deep * abs(v.lean.x), 0.5 * step_) / step_, w = 0.5 * sqrt(v.xx) / step_, u = x / step_ + 0.5, a = u - w, b = u + w;
  return (2.0 * h * (floor(b) - floor(a)) + clamp(fract(b) - 0.5 + h, 0.0, 2.0 * h) - clamp(fract(a) - 0.5 + h, 0.0, 2.0 * h)) / (2.0 * w);
}
float ring(vec2 q, float r, float half_, Panel v) { float l = max(length(q), 1e-4); return iron(l - r, q / l, half_, v); }             // q: from its centre
float blob(vec2 q, vec2 size, Panel v) { float l = length(vec2(q.x / size.x, q.y / size.y)); return clamp((1.0 - l) * min(size.x, size.y) / v.wide + 0.5, 0.0, 1.0) * min(1.0, 2.0 * min(size.x, size.y) / v.wide); }
// Volute of forged iron: a spiral that winds inwards from the radius r at the angle from (0 = right, anticlockwise if hand > 0), shrinking to 1/e in each radian * k, turns long.
float volute(vec2 q, float r, float from, float hand, float k, float turns, float half_, Panel v) {
  float l = max(length(q), 1e-4), a = (atan(q.y, q.x) - from) * hand, w = (log(r / l) / k - a) / 6.28318, t = a + 6.28318 * floor(w + 0.5);
  if (t < 0.0) t += 6.28318; if (t > turns * 6.28318) t -= 6.28318; if (t < 0.0) return 0.0;
  return iron(l - r * exp(-k * t), q / l, half_, v);
}
float between(float y, float a, float b, Panel v) { float px = sqrt(v.yy); return clamp((y - a) / px + 0.5, 0.0, 1.0) * clamp((b - y) / px + 0.5, 0.0, 1.0); }
float multiple(vec2 q, float step_) { return abs(fract(q.x / step_ + 0.5) - 0.5) * step_; }                                             // distance to the nearest multiple of step_

float railing(vec2 p, int kind, float px) {
  float post = kind == 2 ? 1.32 : kind == 3 ? 1.36 : kind == 7 ? 1.26 : kind == 10 ? 1.1 : 1.2;                                         // stronger posts, always on the border between two motifs
  Panel v = panel(p); float x = p.x, y = p.y, c = max(level(y, 0.978, 0.021, v), upright(x, post, 0.014, 0.014, v)), lo = 0.09;
  if (kind == 9) return max(c, max(between(y, 0.05, 0.955, v) * step(0.012, multiple(p, post)), level(y, 0.05, 0.012, v)));             // dark glass in clamps; closed, as a half covered pane is a chequerboard in motion
  if (kind == 5) return max(c, between(y, 0.1, 0.93, v) * step(0.03, multiple(p, post)));                                                // painted sheets between posts
  c = max(c, level(y, lo, 0.011, v));
  if (kind == 4) return max(c, max(level(y, 0.31, 0.012, v), max(level(y, 0.53, 0.012, v), level(y, 0.75, 0.012, v))));               // tubes of the 1930s
  if (kind == 0) return max(c, upright(x, 0.12, 0.008, 0.008, v) * between(y, lo, 0.97, v));
  if (kind == 10) return max(c, upright(x, 0.11, 0.004, 0.02, v) * between(y, lo, 0.97, v));                                           // flat bars of new houses, deeper than wide
  float fine = 1.0 - smoothstep(0.035, 0.1, v.wide), soft = 0.0;                                                                       // ornament melts into its average when pixels grow
  if (kind == 1) {                                                                                                                     // bars, a frieze of rings on top, collars half way up
    float t = 0.815; c = max(c, max(level(y, t, 0.009, v), upright(x, 0.12, 0.008, 0.008, v) * between(y, lo, t, v)));
    vec2 q = vec2(abs(fract(x / 0.12) - 0.5) * 0.12, y);
    if (fine > 0.0) soft = max(ring(q - vec2(0.0, 0.886), 0.058, 0.0065, v), blob(vec2(0.06 - q.x, y - 0.45), vec2(0.019, 0.03), v));
    return max(c, mix(0.24 * between(y, t, 0.96, v), soft, fine));
  }
  if (kind == 2) {                                                                                                                     // the rich railing of the 1880s: friezes of rings, diagonals and C-shaped scrolls
    float t = 0.845, b = 0.205; c = max(c, max(level(y, t, 0.009, v), max(level(y, b, 0.009, v), upright(x, 0.44, 0.009, 0.009, v) * between(y, lo, 0.97, v))));
    if (fine > 0.0) {
      vec2 q = vec2(abs(fract(x / 0.11) - 0.5) * 0.11, y); soft = max(ring(q - vec2(0.0, 0.9), 0.045, 0.006, v), ring(q - vec2(0.0, 0.1475), 0.047, 0.006, v));
      vec2 m = vec2(abs(fract(x / 0.44) - 0.5) * 0.44, abs(y - 0.525));                                                                // a quarter of a field, 0.22 x 0.32
      if (m.y < 0.32) {
        soft = max(soft, iron(m.x * 0.824 - m.y * 0.566, vec2(0.824, -0.566), 0.006, v));
        soft = max(soft, volute(m - vec2(0.066, 0.222), 0.0713, -0.602, 1.0, 0.17, 1.6, 0.0065, v)); soft = max(soft, volute(m - vec2(0.146, 0.078), 0.0762, 2.54, -1.0, 0.17, 1.6, 0.0065, v));   // both leave the diagonal
        soft = max(soft, blob(m, vec2(0.022, 0.022), v));
      }
    }
    return max(c, mix(0.3 * between(y, lo, 0.96, v), soft, fine));
  }
  if (kind == 3) {                                                                                                                     // cast-iron lyres
    float s = 0.34; vec2 m = vec2(abs(fract(x / s) - 0.5) * s, y); c = max(c, upright(x, s, 0.008, 0.008, v) * between(y, lo, 0.97, v));
    if (fine > 0.0) {
      float u = clamp((y - 0.17) / 0.58, 0.0, 1.0), w = 0.012 + 0.105 * sin(3.4 * pow(u, 0.72)) + 0.07 * u * u, dw = (0.105 * 3.4 * 0.72 * pow(max(u, 0.02), -0.28) * cos(3.4 * pow(u, 0.72)) + 0.14 * u) / 0.58, n = 1.0 / sqrt(1.0 + dw * dw);
      soft = iron((m.x - w) * n, vec2(n, -dw * n), 0.0105, v) * between(y, 0.17, 0.75, v);                                             // its arm
      soft = max(soft, volute(m - vec2(0.094, 0.757), 0.039, 3.14, -1.0, 0.2, 1.3, 0.008, v));
      soft = max(soft, max(iron(m.x, vec2(1.0, 0.0), 0.004, v), iron(m.x - 0.026, vec2(1.0, 0.0), 0.004, v)) * between(y, 0.3, 0.72, v));  // strings
      soft = max(soft, iron(y - 0.72, vec2(0.0, 1.0), 0.008, v) * step(m.x, 0.06)); soft = max(soft, blob(m - vec2(0.0, 0.2), vec2(0.045, 0.035), v));
      soft = max(soft, ring(m - vec2(0.0, 0.885), 0.05, 0.007, v)); soft = max(soft, blob(vec2(0.17 - m.x, y - 0.52), vec2(0.02, 0.045), v));
    }
    return max(c, mix(0.26 * between(y, lo, 0.96, v), soft, fine));
  }
  if (kind == 6) {                                                                                                                     // Art Nouveau: whiplash curves that cross and end in loops
    float s = 0.6; vec2 m = vec2(abs(fract(x / s) - 0.5) * s, y); c = max(c, upright(x, s, 0.009, 0.009, v) * between(y, lo, 0.97, v));
    if (fine > 0.0) {
      float u = clamp((y - lo) / 0.62, 0.0, 1.0), w = 0.02 + 0.2 * u * u * (3.0 - 2.0 * u), dw = 0.2 * 6.0 * u * (1.0 - u) / 0.62, n = 1.0 / sqrt(1.0 + dw * dw);
      soft = iron((m.x - w) * n, vec2(n, -dw * n), 0.009, v) * between(y, lo, 0.725, v);                                               // from the foot out to the top
      soft = max(soft, volute(m - vec2(0.135, 0.765), 0.095, -0.45, 1.0, 0.13, 1.7, 0.008, v));
      float e = clamp((y - 0.2) / 0.7, 0.0, 1.0), z = 0.285 - 0.24 * e * e * (3.0 - 2.0 * e), dz = -0.24 * 6.0 * e * (1.0 - e) / 0.7, o = 1.0 / sqrt(1.0 + dz * dz);
      soft = max(soft, iron((m.x - z) * o, vec2(o, -dz * o), 0.007, v) * between(y, 0.2, 0.96, v));                                    // against it
      soft = max(soft, volute(m - vec2(0.2, 0.2), 0.085, 0.0, -1.0, 0.13, 1.5, 0.007, v)); soft = max(soft, blob(m - vec2(0.0, 0.86), vec2(0.03, 0.05), v));
      soft = max(soft, ring(m - vec2(0.0, 0.33), 0.045, 0.007, v));
    }
    return max(c, mix(0.24 * between(y, lo, 0.96, v), soft, fine));
  }
  if (kind == 7) {                                                                                                                     // old bars that split into scrolls at both ends, a collar in the middle
    float s = 0.18; vec2 m = vec2(abs(fract(x / s) - 0.5) * s, abs(y - 0.525)); c = max(c, upright(x + 0.5 * s, s, 0.0075, 0.0075, v) * between(y, 0.2, 0.85, v));
    if (fine > 0.0) {
      soft = volute(m - vec2(0.05, 0.375), 0.048, 1.7, -1.0, 0.2, 1.4, 0.0065, v); soft = max(soft, iron(length(m - vec2(0.085, 0.29)) - 0.085, normalize(m - vec2(0.085, 0.29)), 0.0065, v) * step(m.x, 0.06) * step(0.29, m.y));
      soft = max(soft, blob(m, vec2(0.02, 0.028), v));
    }
    return max(c, mix(0.2 * (between(y, lo, 0.25, v) + between(y, 0.8, 0.96, v)), soft, fine));
  }
  vec2 g = vec2(0.7071, 0.7071); float a = multiple(vec2(dot(p, g), 0.0), 0.075), b = multiple(vec2(p.x * g.x - p.y * g.y, 0.0), 0.075);    // kind 8: wire mesh in a frame, 1950s
  soft = v.wide > 0.05 ? 0.09 : max(iron(a, g, 0.0022, v), iron(b, vec2(g.x, -g.y), 0.0022, v));
  return max(c, soft * between(y, lo, 0.96, v));
}
`;
