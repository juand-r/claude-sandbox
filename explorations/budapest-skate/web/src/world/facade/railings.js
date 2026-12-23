// Railings as patterns: the near mesh has flat panels, this function says how much of a pixel is iron.  Same order as RAILINGS in pipeline/modules/base.py.
// p: metres along the railing and height within it (0..1, a railing is about 1 m high); px: size of a pixel in metres.
export const RAILINGS_GLSL = `
float line_(float d, float half_, float px) { return clamp((half_ - d) / px + 0.5, 0.0, 1.0) * min(1.0, 2.0 * half_ / px); }                                  // d: distance to its middle
float ring_(vec2 p, vec2 c, float r, float half_, float px) { return line_(abs(length(p - c) - r), half_, px); }
float every(float x, float step_) { return abs(fract(x / step_ + 0.5) - 0.5) * step_; }                                                                         // distance to the nearest multiple
float railing(vec2 p, int kind, float px) {
  px = max(px, 1e-4); float x = p.x, y = p.y, c = max(line_(abs(y - 0.985), 0.02, px), line_(abs(y - 0.09), 0.012, px)); c = max(c, line_(every(x, 1.2), 0.016, px));
  if (kind == 5) return max(c, step(0.1, y));                                                                                                                  // painted sheet
  if (kind == 4) return max(c, max(line_(abs(y - 0.33), 0.012, px), max(line_(abs(y - 0.55), 0.012, px), line_(abs(y - 0.77), 0.012, px))));                       // three tubes, 1930s
  float top = kind == 1 ? 0.84 : kind == 2 ? 0.8 : 0.98;
  if (kind == 0 || kind == 1) c = max(c, line_(every(x, 0.12), 0.008, px) * step(0.09, y) * step(y, top));
  if (kind == 1) { vec2 q = vec2(mod(x, 0.12), y); c = max(c, max(ring_(q, vec2(0.06, 0.91), 0.05, 0.007, px), line_(abs(y - top), 0.009, px))); q = vec2(mod(x + 0.06, 0.12), y); c = max(c, line_(length((q - vec2(0.06, 0.48)) * vec2(1.0, 0.55)), 0.02, px)); }
  if (kind == 2) {                                                                                                                                             // C-shaped scrolls, mirrored, 40 cm wide
    float m = abs(mod(x, 0.4) - 0.2); vec2 q = vec2(m, y); c = max(c, line_(abs(y - top), 0.01, px)); c = max(c, line_(m, 0.008, px) * step(0.09, y));
    c = max(c, ring_(q, vec2(0.1, 0.27), 0.085, 0.009, px)); c = max(c, ring_(q, vec2(0.1, 0.62), 0.085, 0.009, px)); c = max(c, ring_(q, vec2(0.13, 0.445), 0.05, 0.008, px)); c = max(c, ring_(q, vec2(0.2, 0.9), 0.07, 0.008, px)); c = max(c, line_(length(q - vec2(0.0, 0.445)), 0.03, px));
  }
  if (kind == 3) {                                                                                                                                             // lyre: bars that swing apart, about 1900
    float s = 0.3, m = abs(mod(x, s) - s * 0.5), w = 0.035 + 0.075 * sin(3.1416 * clamp((y - 0.12) / 0.8, 0.0, 1.0)); c = max(c, line_(abs(m - w), 0.009, px) * step(0.09, y)); c = max(c, line_(m, 0.006, px) * step(0.09, y)); c = max(c, line_(length(vec2(m, y - 0.55)), 0.034, px));
  }
  return c;
}
`;
