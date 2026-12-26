// What makes cloth look like cloth close by: creases where a body bends or pulls it, and the seams.  Everything is computed from the place on the undressed figure
// (the pose in which it was modelled), so the creases stay on the cloth while somebody walks.  Used by people_shaders.js.
//
// All places are given in heights of the head joint (`tall`, 1.57 m for the man); the three figures have the same proportions in this measure (pipeline/people/figure.py).
export const CLOTH = `
const vec2 ARM_DOWN = vec2(0.342, -0.940), SHOULDER = vec2(0.109, 0.887);        // the arms are modelled 20 degrees from the body
const float ELBOW = 0.182, WRIST = 0.345, WAIST = 0.672, HIP = 0.594, KNEE = 0.320;
float bell(float x, float w) { x /= w; return exp(-x * x); }
// A field of ridges with sharp valleys between them, 0..1: cloth that is pushed together
float ridges(vec2 p) { float n = 1.0 - abs(2.0 * vnoise(p) - 1.0); return n * n * (3.0 - 2.0 * n); }

// How far a place lies beyond the seam between sleeve and body
float beyond(vec3 q) { return abs(q.x) - (SHOULDER.x - 0.008 + max(0.835 - q.y, 0.0) * 0.27); }

// Place on an arm: along it, angle round it, distance from its middle outwards; x < 0: not on an arm
vec3 onArm(vec3 q) {
  vec2 d = vec2(abs(q.x), q.y) - SHOULDER; float t = dot(d, ARM_DOWN), across = d.y * ARM_DOWN.x - d.x * ARM_DOWN.y;
  return vec3(beyond(q) > 0.0 ? t : -1.0, atan(q.z, across), across);
}

// Height of the cloth over its smooth shape, 0..1; kind: 0 top, 1 trousers, 2 cloth that hangs free below the hips.  side: angle round the body, 0 in front
float creases(vec3 q, float side, int kind, float seed) {
  float o = seed * 17.0, s = o + (q.x > 0.0 ? 3.7 : 0.0), h = 0.0, sum = 0.0;
  if (kind == 1) {                                                 // rings above and below the knee and over the shoe, rays from the crotch
    float b = atan(q.z, abs(q.x) - 0.0606), lean = b * 0.9 + 0.8 * sin(b * 2.0 + s);
    float knee = bell(q.y - KNEE + 0.012, 0.062), shoe = bell(q.y - 0.070, 0.045) * 1.2, w = knee + shoe + 0.22;
    h += w * ridges(vec2(q.y * 30.0 + lean, b * 0.8 + s)); sum += w;
    vec2 c = vec2(abs(q.x) * 0.9 + 0.35 * abs(q.z), 0.555 - q.y); float r = length(c), near = exp(-r * 11.0) * 1.5;
    h += near * ridges(vec2(atan(c.x, c.y) * 4.5 + s, r * 9.0)); sum += near;
    h += 0.35 * vnoise(vec2(b * 1.3 + s, q.y * 11.0)); sum += 0.35;
  } else {
    vec3 a = onArm(q);
    if (a.x > 0.0) {                                               // rings that lean about the elbow and above the cuff
      float elbow = bell(a.x - ELBOW, 0.060), cuff = bell(a.x - WRIST + 0.022, 0.036), pit = bell(a.x - 0.035, 0.05), w = elbow + cuff + 0.6 * pit + 0.30;
      h += w * ridges(vec2(a.x * 34.0 + 1.1 * sin(a.y + s) + 0.5 * a.y, a.y * 0.7 + s)); sum += w; h += 0.4 * vnoise(vec2(a.y * 1.1 + s, a.x * 12.0)); sum += 0.4;
    } else {
      float l = abs(side), hang = kind == 2 ? smoothstep(HIP + 0.10, HIP - 0.02, q.y) : 0.0;                                           // rays from the arm pit, slack over the waist, long pipes where it hangs
      vec2 c = vec2((l - 1.45) * 0.105, 0.845 - q.y); float r = length(c), ray = exp(-r * 6.5) * 1.5 * (1.0 - hang) * smoothstep(0.0, 0.035, abs(q.x)), slack = (bell(q.y - WAIST + 0.015, 0.052) + 0.25) * (1.0 - hang);
      h += ray * ridges(vec2(atan(c.x, c.y) * 3.4 + s, r * 7.0)); sum += ray;
      h += slack * ridges(vec2(q.y * 21.0 + 1.5 * sin(side * 2.0 + o) + 0.8 * sin(side * 3.0), side * 0.9 + o)); sum += slack;
      h += hang * 1.2 * ridges(vec2(side * 3.6 + 0.5 * sin(q.y * 14.0 + o), q.y * 3.0 + o)); sum += hang * 1.2;
      h += 0.5 * vnoise(vec2(side * 1.4 + q.y * 7.0 + o, q.y * 8.0)); sum += 0.5;
    }
  }
  h /= max(sum, 0.6); return kind == 1 ? h : mix(0.42, h, smoothstep(0.0, 0.016, abs(beyond(q))));                                // the creases of sleeve and body run out at their seam
}

// The same from a place on the figure (metres).  dx, dy: how that place changes to the next pixel -> height here, its change to both sides.
// (dFdx of the height itself is the same for blocks of 2 x 2 pixels: the folds had steps.)
vec3 folds(vec3 p, vec3 dx, vec3 dy, float tall, int kind, float seed) {
  float h = creases(p / tall, atan(p.x, -p.z), kind, seed); vec3 a = p + dx, b = p + dy;
  return vec3(h, creases(a / tall, atan(a.x, -a.z), kind, seed) - h, creases(b / tall, atan(b.x, -b.z), kind, seed) - h);
}

// Turns a normal by the slope of a surface (Mikkelsen 2010).  at: place in the world; rise: change of the height (metres) to the next pixel in x and y
vec3 bumped(vec3 n, vec3 at, vec2 rise) {
  vec3 x = dFdx(at), y = dFdy(at), a = cross(y, n), b = cross(n, x); float d = dot(x, a);
  vec3 r = abs(d) * n - sign(d) * (rise.x * a + rise.y * b); return dot(r, r) > 0.0 ? normalize(r) : n;
}
`;
