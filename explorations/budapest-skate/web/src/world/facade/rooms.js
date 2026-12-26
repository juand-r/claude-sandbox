// What one sees in a window: glass that is not quite flat, blinds, curtains, plants, a room behind it, a shop.  GLSL for the wall shader and the near mesh.
import { colour } from './surfaces.js';

const GLASS = ['#4d5d66', '#566a5f', '#3b4349'];                    // coated glass of offices, in the order of docs/facades.json, styles.new_office; field glass of a house: 0 clear, k = number k

export const PANE = `
const vec3 GLASS[${GLASS.length}] = vec3[](${GLASS.map(colour).join(', ')});
#define P_ROOM 0
#define P_SHOP 1
#define P_STAIRS 2
// at: place on the front of the room, from its lower left corner; room: width and height of that front; in01, size: place in the hole (0..1) and its size; dir: right, up, inwards
struct Pane { vec2 at, room, in01, size; vec3 dir; float px; uint seed; int what; };

vec3 lampColour(float t, uint use) { return use == USE_OFFICE ? (t < 0.7 ? vec3(0.86, 0.93, 1.0) : vec3(1.0, 0.8, 0.56)) : t < 0.55 ? vec3(1.0, 0.63, 0.31) : t < 0.8 ? vec3(1.0, 0.74, 0.46) : t < 0.93 ? vec3(1.0, 0.88, 0.72) : t < 0.97 ? vec3(0.62, 0.76, 1.0) : vec3(0.95, 0.5, 0.55); }

// Is the lamp on, and how much light is in the room?  The same for a window that fills the picture and for one that is smaller than a pixel.
// Shops (tenantOf in surfaces.js) open between 6 and 10 and close between 18 and 20, some at 22 or at midnight; two of three let a shutter down then.  Guessed.
bool openNow(House h) { float a = hashU(h.tenant + 7u), b = hashU(h.tenant + 8u); return uNight.w > (a < 0.2 ? 6.0 : 7.5 + 2.5 * a) && uNight.w < (b < 0.12 ? 24.0 : b < 0.28 ? 22.0 : 17.4 + 2.6 * b); }
bool shutterDown(House h) { return !openNow(h) && hashU(h.tenant + 9u) < 0.65; }
vec3 lampIn(House h, uint seed, int what) {
  bool shop = what == P_SHOP; if (shop) seed = h.tenant; float r0 = hashU(seed), r1 = hashU(seed + 1u), r4 = hashU(seed + 4u); if (shop && shutterDown(h)) return vec3(0.0);
  if (shop) return r0 < (openNow(h) ? 0.95 : 0.4) ? mix(vec3(1.0, 0.9, 0.76), vec3(0.9, 0.95, 1.0), r1) * 1.5 * uNight.z : vec3(0.0);
  if (what == P_STAIRS) return uNight.x > 0.5 ? vec3(0.5, 0.43, 0.31) * uNight.z : vec3(0.0);
  return r0 < h.lit * uNight.y * 2.0 ? lampColour(r1, h.use) * (0.45 + 0.8 * r4) * uNight.z : vec3(0.0);
}
float blinds(House h) { return h.use == USE_OFFICE ? 0.6 : 0.12 + 0.5 * hashU(h.seed + 31u); }                               // share of the windows with a blind that is let down
// What a window looks like on average, for pixels that hold more than one: curtains, blinds and a little sky in the glass.
float paneMean(House h, int what) { return what == P_SHOP ? (shutterDown(h) ? 0.2 : 0.13) : 0.06 + 0.46 * (0.66 * h.curtain + 0.13 * (1.0 - h.curtain) + 0.45 * blinds(h) * (1.0 - 0.6 * h.curtain)); }

// One thing for sale.  f: place in its cell (0..1, from the shelf up), cell: size of the cell in metres, q: number of the thing, kind: what this shelf holds (0..1), fine: 1 close by, 0 where its details are smaller than a pixel.
// Returns its colour and whether the ray meets it: bottles, folded clothes, tins in two layers, or boxes with a printed front.
vec4 ware(vec2 f, vec2 cell, uint q, float kind, float fine) {
  float many = kind < 0.3 ? 3.0 : kind < 0.55 ? 1.0 : kind < 0.75 ? 2.0 : 1.0, c = floor(f.x * many), x = (f.x * many - c - 0.5) / many * cell.x, y = f.y * cell.y; q += uint(c) * 57u;       // x, y: metres from the middle of the foot
  vec3 paint = vec3(hashU(q), hashU(q + 1u), hashU(q + 2u)), print = 0.10 + 0.75 * paint.zxy; float tone = hashU(q + 3u); paint = 0.10 + 0.72 * mix(vec3(lum(paint)), paint, 0.7);
  if (kind < 0.3) {                                                // bottles: shoulder, neck, label
    float high = cell.y * (0.55 + 0.2 * hashU(q - uint(c) * 57u)), w = 0.40 * cell.x / many * (y < 0.62 * high ? 1.0 : mix(1.0, 0.36, smoothstep(0.62, 0.74, y / high))); if (y > high || abs(x) > w) return vec4(0.0);
    float r = x / w, label = step(abs(y / high - 0.32), 0.16); vec3 a = mix(paint * paint * 0.6, vec3(0.62, 0.59, 0.52) * (1.0 - 0.5 * fine * step(0.6, fract(y * 55.0)) * step(abs(r), 0.55)), label); a = y > 0.93 * high ? print : a;
    return vec4(a * mix(0.8, 0.35 + 0.65 * sqrt(1.0 - r * r), fine) + 0.35 * fine * smoothstep(0.12, 0.0, abs(r + 0.45)) * (1.0 - 0.7 * label), 1.0);
  }
  if (kind < 0.55) {                                               // folded clothes in a pile
    float sheet = 0.045, k = floor(y / sheet), high = sheet * (2.0 + floor(4.0 * tone)); if (y > min(high, 0.85 * cell.y) || abs(x) > 0.45 * cell.x) return vec4(0.0); uint z = q + uint(k) * 13u;
    vec3 a = 0.08 + 0.6 * mix(vec3(hashU(z)), vec3(hashU(z + 1u), hashU(z + 2u), hashU(z + 3u)), 0.45); float e = fract(y / sheet); return vec4(a * mix(0.85, 0.35 + 0.65 * sqrt(max(0.0, 1.0 - sq(2.0 * e - 1.0))), fine), 1.0);
  }
  if (kind < 0.75) {                                               // tins
    float high = 0.115, k = floor(y / high), w = 0.42 * cell.x / many; if (k > (tone < 0.5 ? 0.0 : 1.0) || abs(x) > w) return vec4(0.0); float e = fract(y / high), r = x / w, rim = step(0.46, abs(e - 0.5));
    return vec4(mix(mix(paint, print, step(abs(e - 0.45), 0.13)), vec3(0.55), rim) * mix(0.8, 0.3 + 0.7 * sqrt(1.0 - r * r), fine), 1.0);
  }
  float high = cell.y * (0.35 + 0.5 * tone), w = 0.5 * cell.x * (0.62 + 0.3 * hashU(q + 4u)); if (y > high || abs(x) > w) return vec4(0.0); vec2 b = vec2(x / w, y / high);
  float line_ = step(abs(b.y - 0.78), 0.07) * step(abs(b.x), 0.7) + step(0.55, fract(b.y * 11.0)) * step(b.y, 0.32) * step(abs(b.x + 0.15), 0.55 * hashU(q + uint(b.y * 11.0))), pic = step(length((b - vec2(0.0, 0.5)) * vec2(w, high)) , 0.32 * min(w, high));
  return vec4(mix(mix(paint, print, pic), tone > 0.5 ? vec3(0.8) : paint * 0.3, 0.75 * fine * min(line_, 1.0)) * (1.0 - 0.45 * fine * smoothstep(0.9, 1.0, max(abs(b.x), b.y))), 1.0);
}

// The ray goes on into a box: walls, floor, ceiling, furniture or shelves.  Returns the light that comes back out of it.
vec3 inside(Pane p, House h, vec3 lamp, vec3 day, float r1, float r2, float r3) {
  bool shop = p.what == P_SHOP; vec3 paper = mix(vec3(0.60, 0.54, 0.44), vec3(0.42, 0.44, 0.42), r2) * (0.65 + 0.5 * r3);
  if (p.px > (uNight.y > 0.02 || shop ? 0.09 : 0.035)) return paper * (lamp * (shop ? 1.6 : 0.95) + day * 0.45);                                                 // too small to see anything in it
  vec3 size = vec3(p.room, shop ? 2.6 : 4.2), o = vec3(p.at, 0.0), d = p.dir, inv = 1.0 / (abs(d) + 1e-4) * sign(d + 1e-6), t3 = (step(0.0, d) * size - o) * inv;
  float t = min(t3.x, min(t3.y, max(t3.z, 0.0))); vec3 hit = o + d * t, n = t == t3.y ? vec3(0.0, -sign(d.y), 0.0) : t == t3.x ? vec3(-sign(d.x), 0.0, 0.0) : vec3(0.0, 0.0, -1.0), a = n.y > 0.5 ? vec3(0.13, 0.075, 0.04) : n.y < -0.5 ? vec3(0.62) : paper;
  if (shop) {
    if (n.y > 0.5) a = vec3(0.3, 0.28, 0.25);
    if (abs(n.y) < 0.5 && hit.y < 2.3) {                           // shelves with goods
      vec2 g = vec2(n.z < -0.5 ? hit.x : hit.z, hit.y) / vec2(0.21, 0.44), c = floor(g), f = g - c; uint q = pcg(p.seed + uint(int(c.x)) * 31u + uint(int(c.y)) * 1021u); float fine = saturate(1.6 - p.px * 160.0);
      vec4 g_ = ware(vec2(f.x, f.y / 0.92), vec2(0.21, 0.40), q, hashU(h.tenant + uint(int(c.y)) * 5u + uint(int(floor(c.x / 5.0))) * 11u), fine); a = f.y > 0.92 ? vec3(0.5) : mix(vec3(0.10, 0.09, 0.08), g_.rgb, g_.a) * (1.0 - 0.5 * fine * smoothstep(0.45, 0.92, f.y)); a = mix(a, vec3(0.3), smoothstep(0.015, 0.06, p.px));
    }
  } else if (n.z < -0.5) {
    vec2 pic = hit.xy - vec2(size.x * (0.3 + 0.4 * r3), 1.55); a = mix(a, vec3(0.12, 0.1, 0.09) + 0.3 * vec3(r1, r2, r3), step(max(abs(pic.x) - 0.45, abs(pic.y) - 0.33), 0.0));
    if (hit.y < 0.85 + 1.2 * step(0.6, r1) && abs(hit.x - size.x * r2) < 0.8) a = mix(vec3(0.17, 0.1, 0.06), vec3(0.12, 0.14, 0.2), r1);                 // a sofa or a cupboard
  }
  vec3 bulb = vec3(size.x * 0.5, size.y - (shop ? 0.12 : 0.6), shop ? 1.1 : 2.1), l = bulb - hit; float q = dot(l, l);
  vec3 c = a * (lamp * (shop ? 9.0 : 5.0) * saturate(dot(n, l) / sqrt(q)) / (q + 0.6) + lamp * (shop ? 1.1 : 0.4) + day * exp(-hit.z * 0.45)), m = bulb - o - d * dot(bulb - o, d);
  return c + lamp * 9.0 * smoothstep(0.02, 0.0, dot(m, m)) * step(dot(bulb - o, d), t);
}

// What a shop shows behind the glass or has stuck on it: its colour, and whether there is anything.  Dummies, goods on steps, posters, a film or a short curtain; one shop in six shows only its room.
// q: metres from the lower left corner of the hole; the door takes the right part of it.
vec4 display(Pane p, House h) {
  const float BACK = 0.4, DOOR = 0.62; float kind = hashU(h.tenant + 20u); vec2 on = p.in01 * p.size, q = on + p.dir.xy / p.dir.z * BACK; uint r; vec3 none = vec3(0.0);
  if (kind < 0.52 && (q.x > DOOR * p.size.x || on.x > DOOR * p.size.x || p.px > 0.12)) return vec4(vec3(0.22), p.px > 0.12 && on.x < DOOR * p.size.x ? 0.3 : 0.0);
  if (kind < 0.24) {                                                // dummies in clothes
    float c = floor(q.x / 0.62), y = q.y - 0.42; r = pcg(h.tenant + p.seed + uint(int(c) + 8)); float x = abs(q.x - (c + 0.5) * 0.62 - 0.1 * (hashU(r + 7u) - 0.5)); if (hashU(r) < 0.2 || y < 0.0) return vec4(vec3(0.35, 0.33, 0.30), step(y, 0.0));
    vec3 upper = 0.05 + 0.4 * sq(hashU(r + 1u)) * mix(vec3(1.0), vec3(hashU(r + 2u), hashU(r + 3u), hashU(r + 4u)), 0.6), lower = 0.04 + 0.2 * vec3(hashU(r + 5u)), skin = vec3(0.50, 0.46, 0.42); bool skirt = hashU(r + 6u) < 0.45;
    float body = y > 1.36 ? 0.19 - 1.1 * sq(y - 1.30) * 6.0 : y > 1.02 ? mix(0.115, 0.17, (y - 1.02) / 0.34) : mix(0.155, 0.115, saturate((y - 0.82) / 0.2)), fine = saturate(1.6 - p.px * 160.0), side = q.x - (c + 0.5) * 0.62 - 0.1 * (hashU(r + 7u) - 0.5), turn = 0.25 + 0.75 * sqrt(max(0.0, 1.0 - sq(saturate(x / (y > 1.44 ? 0.075 : 0.21))))) * (1.0 - 0.25 * sign(side) * saturate(x / 0.2));          // half its width; lit from the front and a little from the left
    float fold = 1.0 - 0.3 * fine * sq(0.5 + 0.5 * sin(side * 55.0 + 9.0 * (y - 1.0) * sign(side) + 3.0 * vnoise(vec2(side * 9.0, y * 5.0) + hashU(r + 8u) * 40.0))) * smoothstep(1.35, 0.95, y);
    if (length(vec2(x / 0.068, (y - 1.63) / 0.105)) < 1.0) return vec4(skin * turn * (1.0 - 0.28 * fine * (smoothstep(0.016, 0.004, abs(y - 1.645)) * step(0.012, x) * step(x, 0.045) + smoothstep(0.012, 0.004, abs(side - 0.012)) * step(abs(y - 1.62), 0.03))), 1.0);          // hollows of the eyes, nose
    if (y > 1.40 && y < 1.56 && x < 0.04) return vec4(skin * 0.7 * turn, 1.0);
    if (y > 0.80 && y < 1.44 && x < body) {
      bool open_ = x < 0.42 * (y - 1.24), row = fine > 0.0 && y < 1.24 && x < 0.008 && fract(y * 11.0) < 0.16;                  // neck of the garment, buttons
      return vec4((open_ ? mix(skin, vec3(0.62), step(0.5, hashU(r + 9u))) : row ? vec3(0.45) : upper * (1.0 - 0.5 * fine * smoothstep(0.012, 0.004, abs(x - 0.42 * (y - 1.24))) * step(1.24, y))) * turn * fold * (y < 1.03 && y > 0.99 ? 0.5 : 1.0), 1.0);
    }
    if (y > 0.72 && y < 1.40 && abs(x - 0.215 + 0.03 * (y - 0.72)) < 0.034) return vec4((y < 0.8 ? skin : upper * fold) * (1.0 - 0.6 * sq((x - 0.215 + 0.03 * (y - 0.72)) / 0.034)) * 0.85, 1.0);                                       // arms
    if (y <= 0.82 && skirt && y > 0.38) return x < 0.155 + 0.10 * (0.82 - y) ? vec4(upper * turn * (0.8 + 0.2 * sin(x * 70.0)), 1.0) : vec4(none, 0.0);
    return y <= 0.82 && abs(x - 0.075) < 0.035 + 0.045 * y ? vec4((skirt ? skin : lower) * (1.0 - 0.4 * abs(x - 0.075) / 0.07), 1.0) : vec4(none, 0.0);
  }
  if (kind < 0.52) {                                                // goods on two steps and a glass shelf
    float level = q.y < 1.12 ? 0.55 + 0.25 * step(0.5, fract(q.x * 0.9 + hashU(h.tenant + 21u))) : 1.3, wide = mix(0.13, 0.3, hashU(h.tenant + 22u)), c = floor(q.x / wide); r = pcg(h.tenant + uint(int(c) + 64) * 7u + uint(level > 1.0));
    if (q.y < level) return vec4(vec3(0.42, 0.40, 0.36), level < 1.0 ? 1.0 : step(level - 0.03, q.y)); float up = (q.y - level) / 0.40; if (up > 1.0 || hashU(r + 4u) < 0.12) return vec4(none, 0.0);
    return ware(vec2(fract(q.x / wide), up), vec2(wide, 0.40), r, hashU(h.tenant + 23u + uint(level > 1.0)), saturate(1.6 - p.px * 160.0));
  }
  if (kind < 0.72) {                                                // posters on the glass, on the door as well
    float wide = 0.62, c = floor(on.x / 0.78); r = pcg(h.tenant + p.seed + uint(int(c) + 8)); vec2 b = vec2(on.x - (c + 0.5) * 0.78, on.y - 0.8 - 0.35 * hashU(r + 1u)) / vec2(wide, 0.88); if (hashU(r) < 0.4 || abs(b.x) > 0.5 || b.y < 0.0 || b.y > 1.0) return vec4(none, 0.0);
    vec3 a = 0.05 + 0.65 * vec3(hashU(r + 2u), hashU(r + 3u), hashU(r + 4u)); bool edge = abs(b.x) > 0.46 || b.y < 0.03 || b.y > 0.97, text = b.y < 0.3 && b.y > 0.08 && fract(b.y * 14.0) < 0.5 && abs(b.x) < 0.3 + 0.1 * hashU(uint(b.y * 14.0) + r);
    return vec4(edge ? vec3(0.7) : text ? vec3(0.62) : mix(a, vec3(0.6) * hashU(r + 5u) + 0.4 * a.zxy, smoothstep(0.1, 0.0, length(b - vec2(0.1, 0.62)) - 0.22)), 1.0);
  }
  if (kind < 0.84) { float top = 0.75 + 0.75 * hashU(h.tenant + 23u); bool curtain = hashU(h.tenant + 24u) < 0.4; return vec4(curtain ? vec3(0.62, 0.58, 0.5) * (0.85 + 0.15 * sin(on.x * 60.0) * saturate(1.0 - p.px * 40.0)) : vec3(0.56, 0.58, 0.58), (curtain ? 1.0 : 0.85) * step(on.y, top + (curtain ? 0.4 : 0.0)) * step(0.45, on.y)); }
  return vec4(none, 0.0);
}

void pane(inout Surface s, House h, Pane p, vec3 right) {
  float r1 = hashU(p.seed + 1u), r2 = hashU(p.seed + 2u), r3 = hashU(p.seed + 3u), r4 = hashU(p.seed + 4u), type = hashU(h.seed + 32u), y = p.in01.y * p.size.y, fromTop = p.size.y - y;
  bool shop = p.what == P_SHOP, stairs = p.what == P_STAIRS, old = h.style == STYLE_ECLECTIC || h.style == STYLE_SECESSION || h.style == STYLE_BAROQUE || h.style == STYLE_PALACE || h.style == STYLE_VILLA;
  vec3 lamp = lampIn(h, p.seed, p.what), day = uSH[0].rgb * (shop ? 0.18 : 0.045);
  // ---- blinds and curtains, just behind the glass ----
  float fine = saturate(1.0 - p.px * 30.0), cover = 0.0, through = 0.5; vec3 cloth = vec3(0.7);
  if (!shop && !stairs) {
    float x = p.in01.x, side = 0.10 + 0.26 * r1 * r1, fold = 1.0 - 0.28 * fine * (0.5 + 0.5 * sin(p.at.x * 48.0 + 9.0 * r3 + 1.5 * sin(p.at.x * 13.0)));
    if (r2 < h.curtain) { cover = 0.72; cloth = vec3(0.74, 0.72, 0.67) * fold; if (r3 < 0.35) cover *= smoothstep(0.52 + p.px, 0.52 - p.px, p.in01.y); }                        // thin white curtain, some only in the lower half
    else if (r3 > 0.45) { cover = smoothstep(side + p.px, side, min(x, 1.0 - x) + 0.05 * p.in01.y); cloth = mix(vec3(0.62, 0.58, 0.5), mix(vec3(0.42, 0.26, 0.16), vec3(0.3, 0.33, 0.36), r1), step(0.5, r4)) * fold; }
    if (hashU(p.seed + 5u) < blinds(h)) {                               // blind or shutter, let down to any height
      float r5 = hashU(p.seed + 6u), down = (r5 < 0.18 ? 1.0 : 0.1 + 0.75 * r5) * p.size.y, in_ = smoothstep(-p.px, p.px, down - fromTop), slats = type < 0.55 ? 0.052 : 0.0;
      vec3 b = type < 0.35 ? vec3(0.60, 0.56, 0.47) : type < 0.5 ? vec3(0.55, 0.53, 0.5) : type < 0.57 ? vec3(0.17, 0.1, 0.06) : vec3(0.72, 0.7, 0.66); b *= 0.9 + 0.2 * r5;
      if (slats > 0.0) b *= 1.0 - 0.45 * fine * smoothstep(0.75, 1.0, fract(y / slats));
      b *= 1.0 - 0.5 * fine * smoothstep(0.05, 0.03, down - fromTop); cloth = mix(cloth, b, in_); cover = mix(cover, 1.0, in_); through = mix(through, slats > 0.0 ? 0.06 : 0.4, in_);
    }
    if (r4 > 0.9 && y < 0.42 && p.px < 0.05) {                      // plants on the sill inside
      float leaf = vnoise(p.at * vec2(21.0, 17.0) + r1 * 50.0) + 0.5 * vnoise(p.at * 47.0), pot = step(y, 0.1) * step(abs(fract(p.at.x * 3.1 + r2) - 0.5), 0.27); float g = max(pot, step(0.5 + 1.5 * y, leaf) * step(0.06, y));
      cover = mix(cover, 1.0, g); cloth = mix(cloth, pot > 0.5 ? vec3(0.3, 0.12, 0.07) : vec3(0.05, 0.12, 0.03) * (0.5 + leaf), g); through = mix(through, 0.02, g);
    }
  }
  if (shop) { vec4 show = display(p, h); cloth = show.rgb; cover = show.a; }
  vec3 room = cover < 0.98 ? inside(p, h, lamp, day, r1, r2, r3) : vec3(0.0);
  s.albedo = cloth * cover * 0.7; s.glow = mix(room, cloth * lamp * through, cover); s.metal = 0.0; s.model = MODEL_GLASS; s.rough = old ? 0.08 : 0.04;
  if (shop && shutterDown(h)) { float rib = fract(y / 0.09); s.albedo = vec3(0.30, 0.31, 0.32) * (0.45 + 0.4 * hashU(h.tenant + 10u)) * (1.0 - 0.35 * fine * smoothstep(0.6, 1.0, rib)); s.glow = vec3(0.0); s.model = MODEL_STANDARD; s.rough = 0.5; return; }     // its shutter
  if (h.glass > 0) { vec3 tint = GLASS[min(h.glass, ${GLASS.length}) - 1]; s.albedo = mix(s.albedo * tint * 4.0, tint, 0.45); s.glow *= 0.3 + tint * 4.0; }
  // ---- every pane hangs a little askew, and old glass is wavy ----
  uint leaf = p.seed + 40u + uint(p.in01.x > 0.5) + 2u * uint(p.in01.y > 0.74); vec2 tilt = (vec2(hashU(leaf), hashU(leaf + 9u)) - 0.5) * (old ? 0.030 : 0.012);
  if (old && p.px < 0.05) tilt += 0.007 * vec2(sin(p.at.x * 9.0 + 6.0 * r1 + 2.0 * sin(p.at.y * 4.0)), sin(p.at.y * 7.0 + 6.0 * r2 + 2.0 * sin(p.at.x * 5.0)));
  s.normal = normalize(s.normal + right * tilt.x + vec3(0.0, tilt.y, 0.0));
}
`;
