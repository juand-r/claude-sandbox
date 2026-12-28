// The room behind the glass of a shop: flat pictures of goods, furniture and people at true distances, so that they move against each other when one walks by, in a box with walls, floor and ceiling.
// From the street inwards: what sticks on the glass, the display, a row of furniture with lamps above it, a second row, the walls with shelves or pictures.
// The pictures lie side by side on one sheet, tRooms (pipeline/pack_rooms.py).  Which of them stand in which shop, in which colours and light, is told by outfits.js; the shader reads that from tPlan:
//   row 0     from column TRADES for each trade: number of its first outfit, how many it has, its first old-fashioned one, how many
//   row 1     from column TRADES for each trade: opens, closes (24.5: half past midnight), hours by which both differ from shop to shop, share of the shops that let a shutter down
//   row 2...  two texels for each thing: x, y, width, height on the sheet in texels | width, height, height of its lower edge in metres, flags + SHINE * share by which it shines itself
//   then      one row for each outfit, with the columns COLUMN and three texels for each of the SLOTS: [width of a cell (negative: the things stand in the order of the list, the first in the first cell, and
//             not by chance), height of the feet, share of the cells that are filled, how far a thing may stand off the middle of its cell (FILL: it fills it)], [four things while the shop is open, -1: none],
//             [the same when it is closed]
import { TRADE } from './trades.js';
import { OUTFITS } from './outfits.js';

const WIDTH = 64, PER_ROW = WIDTH / 2, FIRST_THINGS = 2;            // texels of a row, things in a row
const TRADES = 4;
const FLAG = { paint: 1, own: 2, fixed: 4 };                        // its colours are shares of three paints; each piece has paints of its own; it must not be mirrored (letters)
const SHINE = 0.9;
const SLOTS = ['low', 'top', 'sheet', 'door', 'pull', 'front', 'near', 'lamps', 'far', 'back'];          // on the glass: its foot, above, between; on the door: at eye height, below; then as said above
const COLUMN = { room: 0, lamp: 1, more: 2, panel: 3, floor: 4, joint: 5, c: 6, walls: 7, a: 10, b: 14, ink: 17, slots: 20, upper: 50, window: 51 };
const MANY = { walls: 3, a: 4, b: 3, ink: 3 };                      // colours of which each shop takes one
const FILL = -1, NEVER = 99;
const WINDOW = [0, 0.62], DAY_FALL = 0.7;                          // the window takes this part of the glass, from the left, the door the rest; how fast daylight fades into the room
const FLOORS = ['boards', 'tiles', 'chequers', 'plain'], CURTAINS = [undefined, 'cloth', 'lace'];
const DAY_BLUE = 0.4;                                              // how much of the blue of the sky the daylight in a room keeps: it comes from the sunlit street as well
const NIGHT_LAMP = 0.95, DAY_LAMP = 0.6, DAY_IN = 0.8, LED_DAY = 2; // light in a shop: of its lamps, as a share of a lit window (uNight.z) and by day of the light of the sky; of the sky just behind the glass; of a luminous sign by day
export const COARSEST = 2;                                          // smaller copies of the sheet (MIPS in pack_rooms.py)

const LIST = Object.entries(OUTFITS).flatMap(([trade, o]) => ['now', 'old'].flatMap((age) => (o[age] ?? []).map((outfit) => ({ trade, age, ...outfit }))));
for (const t of Object.keys(TRADE)) if (!OUTFITS[t]?.now?.length) throw new Error(`outfits.js: nothing for the trade "${t}"`);
const srgb = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
export const linear = (hex, k = 1) => [1, 3, 5].map((i) => srgb(parseInt(hex.slice(i, i + 2), 16) / 255) * k);

// The numbers of tPlan.  things: from things.json; null while the sheet is not here yet: then the rooms are empty.  size: which of the two sheets.
export function plan(things, size, closed) {
  const names = Object.keys(things ?? {}), first = FIRST_THINGS + Math.ceil(names.length / PER_ROW), h = first + LIST.length, out = new Float32Array(WIDTH * h * 4);
  const put = (x, y, ...v) => out.set(v, (y * WIDTH + x) * 4), number = (n) => { if (!n || !things) return -1; const k = names.indexOf(n); if (k < 0) throw new Error(`outfits.js: there is no thing called "${n}"`); return k; };
  for (const [name, k] of Object.entries(TRADE)) {
    const at = (age) => LIST.findIndex((o) => o.trade === name && o.age === age), many = (age) => LIST.filter((o) => o.trade === name && o.age === age).length;
    put(TRADES + k, 0, first + at('now'), many('now'), first + at('old'), many('old')); put(TRADES + k, 1, ...OUTFITS[name].hours);
  }
  names.forEach((n, k) => {
    const t = things[n], x = (k % PER_ROW) * 2, y = FIRST_THINGS + Math.floor(k / PER_ROW);
    put(x, y, ...t[size]); put(x + 1, y, ...t.size, t.foot, (t.paint ? FLAG.paint : 0) + (t.own ? FLAG.own : 0) + (t.letters ? FLAG.fixed : 0) + SHINE * (t.glow ?? 0));
  });
  LIST.forEach((o, i) => {
    const y = first + i, [kind, floor, joint = floor] = o.floor; if (!FLOORS.includes(kind)) throw new Error(`outfits.js: no floor called "${kind}"`);
    put(COLUMN.room, y, o.deep, o.rows[0], o.rows[1], o.hang ?? 0); put(COLUMN.lamp, y, ...linear(o.light[0], o.light[1]), o.even ?? 0.5); put(COLUMN.more, y, o.lamps?.[0] ?? 2, o.after ?? 0.12, o.panel?.[0] ?? 0, FLOORS.indexOf(kind));
    put(COLUMN.panel, y, ...linear(o.panel?.[1] ?? '#000000'), o.lowTo ?? 0); put(COLUMN.floor, y, ...linear(floor), o.film ?? 0); put(COLUMN.joint, y, ...linear(joint), o.topFrom ?? 9); put(COLUMN.c, y, ...linear(o.c ?? '#e8e2d6'), CURTAINS.indexOf(o.curtain));
    const near = 0.05 + 0.1 * (o.front?.[2] ?? 0) + (o.curtain ? 0.15 : 0);                             // how much daylight a shop throws back on average, seen from afar: display and curtain are what the day reaches
    for (const [n, many] of Object.entries(MANY)) { const l = o[n] ?? ['#d8d4c8']; for (let k = 0; k < many; k++) put(COLUMN[n] + k, y, ...linear(l[k % l.length]), n === 'walls' ? near : 0); }
    put(COLUMN.upper, y, ...linear(o.upper?.[1] ?? '#000000'), o.fall ?? DAY_FALL); put(COLUMN.window, y, ...(o.window ?? WINDOW), o.upper?.[0] ?? NEVER, o.day ?? 1);
    SLOTS.forEach((s, k) => {
      const x = COLUMN.slots + 3 * k, [cell, foot, share, off, ...what] = o[s] ?? [1, 0, 0, 0], four = Array.from({ length: 4 }, (_, j) => what[j % what.length]);
      put(x, y, o.inOrder ? -cell : cell, foot, things ? share : 0, off === 'fill' ? FILL : off); put(x + 1, y, ...four.map(number)); put(x + 2, y, ...four.map((n) => number(n in closed ? closed[n] : n)));
    });
  });
  return { w: WIDTH, h, data: out };
}

const slot = (n) => { if (!SLOTS.includes(n)) throw new Error(n); return COLUMN.slots + 3 * SLOTS.indexOf(n); };
export const FURNISH = `
uniform mediump sampler2D tRooms; uniform highp sampler2D tPlan;
#define PLAN(x, y) texelFetch(tPlan, ivec2(x, y), 0)
const float DISPLAY = 0.4, FLOOR = 0.08;                           // metres from the glass to the display; the floor lies so much above the pavement
struct Shop { int row; uint who; bool open; vec3 a, b, c; };       // who: number of the shop, from which all chance comes; a, b, c: its three paints
vec3 dayInside() { return mix(vec3(dot(uSH[0].rgb, vec3(0.2126, 0.7152, 0.0722))), uSH[0].rgb, ${DAY_BLUE}) * ${DAY_IN}; }
struct Lights { vec3 day, lamp; float fall, even, cell, high, deep; };   // the lamps hang in a row, in the middle of cells of this width

bool openNow(House h) { vec4 t = PLAN(${TRADES} + h.trade, 1); float a = t.x + t.z * hashU(h.tenant + 7u), b = t.y + t.z * hashU(h.tenant + 8u), now = uNight.w; return b > 24.0 ? now > a || now < b - 24.0 : now > a && now < b; }
bool shutterDown(House h) { return !openNow(h) && hashU(h.tenant + 9u) < PLAN(${TRADES} + h.trade, 1).w; }
int outfit(House h) { vec4 n = PLAN(${TRADES} + h.trade, 0); bool old = h.old && n.w > 0.5; return int((old ? n.z : n.x) + floor(hashU(h.tenant + 31u) * (old ? n.w : n.y))); }
// Light of the lamps.  By day they are shown a few times brighter than they are: against the street one would hardly see that there is a room.  After closing half of the shops leave a lamp on in the window, the others next to nothing.
vec3 shopLamp(House h, int row) { return PLAN(${COLUMN.lamp}, row).rgb * (openNow(h) ? 1.0 : PLAN(${COLUMN.more}, row).y * (hashU(h.tenant + 12u) < 0.5 ? 1.8 : 0.25)) * max(uNight.z * ${NIGHT_LAMP}, uSH[0].g * ${DAY_LAMP}); }
vec3 lightAt(Lights l, vec3 q) { vec3 v = q - vec3((floor(q.x / l.cell) + 0.5) * l.cell, l.high, l.deep); return l.day / (1.0 + sq(l.fall * q.z)) + l.lamp * (l.even + (1.0 - l.even) * 1.5 / (0.35 + dot(v, v))); }

// A short curtain at the foot of the window, on a rod at the height top: lace, or cloth with chequers in the dye of the shop.  p: metres along the glass and up.  Drawn here and not on the sheet, because one stands right before it.
vec4 curtain(vec2 p, float top, bool lace, vec3 dye, float px) {
  float y = top - p.y, sway = p.x * 46.0 + 2.5 * sin(p.x * 9.0), fine = saturate(1.4 - px * 70.0), fold = 1.0 - 0.36 * fine * (0.5 - 0.5 * sin(sway)); if (y < 0.0) return vec4(0.0); if (y < 0.014) return vec4(0.30, 0.19, 0.07, 1.0);
  p.x += 0.009 * cos(sway);
  if (lace) {
    vec2 g = vec2(p.x, y) / 0.12, c = fract(vec2(g.x + 0.5 * floor(g.y), g.y)) - 0.5; float r = length(c), leaf = 0.30 + 0.10 * cos(5.0 * atan(c.y, c.x)), e = 0.03 + px / 0.12;
    return vec4(vec3(0.80, 0.77, 0.69) * fold, mix(0.66, mix(0.46, 0.93, smoothstep(e, -e, r - leaf) * smoothstep(0.05 - e, 0.05 + e, r)), fine) * (1.0 - 0.25 * fine * (fold - 0.64)));
  }
  vec2 q = vec2(p.x, y) / 0.09, w = abs(fract(q) - 0.5), s = mix(vec2(0.5), smoothstep(0.25 - px / 0.09, 0.25 + px / 0.09, w), fine); return vec4(mix(vec3(0.74, 0.71, 0.64), dye, 0.5 * (s.x + s.y)) * fold, 1.0);
}

// One picture out of a row of cells.  p: along the row and up; span: where the row begins and how long it is; before: how many such rows stand before it; px: size of a pixel there.
// Returns its colour and how much of the view it covers; glow: how much of it shines by itself.
vec4 stands(Shop s, int slot, vec2 p, vec2 span, int before, float px, out float glow) {
  glow = 0.0; vec4 l = PLAN(slot, s.row); float n = max(1.0, floor(span.y / abs(l.x) + 0.5)), w = span.y / n, c = floor((p.x - span.x) / w); int cell = int(c) + before * int(n); uint r = pcg(s.who + uint(slot) * 977u + uint(cell) * 131u);
  if (c < 0.0 || c >= n || hashU(r) >= l.z) return vec4(0.0);
  int t = int(PLAN(slot + (s.open ? 1 : 2), s.row)[(int(l.x < 0.0 ? 0.0 : hashU(s.who + uint(slot)) * 4.0) + cell) & 3]); if (t < 0) return vec4(0.0);
  ivec2 at = ivec2((t & ${PER_ROW - 1}) * 2, ${FIRST_THINGS} + t / ${PER_ROW}); vec4 b = PLAN(at.x + 1, at.y); int flags = int(b.w); float k = l.w < 0.0 ? w / b.x : min(1.0, 0.98 * w / b.x);
  vec2 q = vec2(p.x - span.x - (c + 0.5) * w - (hashU(r + 1u) - 0.5) * max(l.w, 0.0) * max(0.0, w - b.x * k), p.y - l.y) / k - vec2(0.0, b.z); if (abs(q.x) > 0.5 * b.x || q.y < 0.0 || q.y > b.y) return vec4(0.0);
  if ((flags & ${FLAG.fixed}) == 0 && hashU(r + 2u) < 0.5) q.x = -q.x;
  vec4 a = PLAN(at.x, at.y); float dense = px * a.w / (b.y * k), lod = clamp(log2(dense), 0.0, ${COARSEST}.0), rim = 0.5 * exp2(lod);
  vec4 v = textureLod(tRooms, (a.xy + clamp(vec2(q.x / b.x + 0.5, 1.0 - q.y / b.y) * a.zw, vec2(rim), a.zw - rim)) / vec2(textureSize(tRooms, 0)), lod); v.a = saturate((v.a - 0.5) * clamp(0.5 / dense, 1.0, 4.0) + 0.5);
  if ((flags & ${FLAG.own}) != 0) {                                 // a dummy: clothes, and the skin that all dummies of this shop have
    vec3 dye = vec3(hashU(r + 4u), hashU(r + 5u), hashU(r + 6u)); s.a = 0.03 + 0.5 * sq(hashU(r + 3u)) * mix(vec3(1.0), dye, 0.65); s.b = 0.025 + 0.22 * sq(hashU(r + 7u)) * mix(vec3(1.0), dye.zyx, 0.4);
  }
  if ((flags & ${FLAG.paint}) != 0) v.rgb = v.r * s.a + v.g * s.b + v.b * s.c;
  glow = fract(b.w) * ${(1 / SHINE).toFixed(4)}; return v;
}

// What the floor is made of.  g: metres; fine: 1 close by, 0 where its pattern is smaller than a pixel
vec3 floorAt(vec2 g, int row, float kind, float fine, uint who) {
  vec3 a = PLAN(${COLUMN.floor}, row).rgb, joint = PLAN(${COLUMN.joint}, row).rgb;
  if (kind < 0.5) { float b = g.x / 0.11; return a * mix(1.0, (0.75 + 0.5 * hashU(uint(int(floor(b)) + 900) + who)) * (1.0 - 0.4 * step(0.95, fract(b))), fine); }                       // boards that run away from the street
  if (kind < 1.5) { vec2 e = abs(fract(g / 0.4) - 0.5); return mix(a, joint, fine * step(0.48, max(e.x, e.y))); }
  if (kind < 2.5) { vec2 e = floor(g / 0.3); return mix(0.5 * (a + joint), mod(e.x + e.y, 2.0) < 0.5 ? a : joint, fine); }
  return a * (1.0 + 0.2 * fine * (hash12(floor(g / 0.03)) - 0.5));
}

// lit: how much light of the street it throws back; shine: light that comes out of the room
void shopRoom(Pane p, House h, out vec3 lit, out vec3 shine) {
  int row = outfit(h); vec4 room = PLAN(${COLUMN.room}, row), more = PLAN(${COLUMN.more}, row), panel = PLAN(${COLUMN.panel}, row), upper = PLAN(${COLUMN.upper}, row), part = PLAN(${COLUMN.window}, row); lit = shine = vec3(0.0); float left = 1.0, glow = 0.0; bool there = textureSize(tRooms, 0).x > 1;
  Shop s = Shop(row, h.tenant, openNow(h), PLAN(${COLUMN.a} + int(${MANY.a}.0 * hashU(h.tenant + 41u)), row).rgb, PLAN(${COLUMN.b} + int(${MANY.b}.0 * hashU(h.tenant + 42u)), row).rgb, PLAN(${COLUMN.c}, row).rgb);
  float wide = p.room.x * float(h.wide), high = p.room.y - 0.2, steep = 1.0 / p.dir.z, turn = 2.0 / (length(vec3(uVPNow[0][1], uVPNow[1][1], uVPNow[2][1])) * uRes.y), px0 = p.px * sqrt(p.dir.z);          // turn: size of a pixel 1 m away; px0: at flat angles between the length and the width of what a pixel covers
  vec3 o = vec3(p.room.x * float(h.nth) + p.at.x, p.at.y - FLOOR, 0.0), box = vec3(wide, high, room.x), t3 = (step(0.0, p.dir) * box - o) / (p.dir + (step(0.0, p.dir) * 2.0 - 1.0) * 1e-4); vec2 slope = p.dir.xy * steep, on = p.in01 * p.size;
  float end = min(t3.x, min(t3.y, max(t3.z, 0.0))), cell = wide / max(1.0, floor(wide / more.x + 0.5)); Lights light = Lights(dayInside() * part.w, shopLamp(h, row), upper.w, PLAN(${COLUMN.lamp}, row).w, cell, room.w > 0.0 ? room.w : high + room.w, room.y);
  vec2 window = part.xy * p.size.x, pane_ = on.x < window.x ? vec2(0.0, window.x) : on.x > window.y ? vec2(window.y, p.size.x - window.y) : vec2(window.x, window.y - window.x); bool door = on.x < window.x || on.x > window.y;
  if (there) {
    // ---- on the glass ----
    if (p.px < 0.05) {
      float film = PLAN(${COLUMN.floor}, row).w, cloth = PLAN(${COLUMN.c}, row).w; Shop g = s; bool above = p.at.y > PLAN(${COLUMN.joint}, row).w, low = p.at.y < panel.w; int at = door ? (p.at.y > 1.42 ? ${slot('door')} : ${slot('pull')}) : above ? ${slot('top')} : low ? ${slot('low')} : ${slot('sheet')};
      g.a = PLAN(${COLUMN.ink} + int(${MANY.ink}.0 * hashU(h.tenant + 44u)), row).rgb; vec4 v = low && !door && cloth > 0.5 ? curtain(vec2(o.x, p.at.y), panel.w, cloth > 1.5, s.a, px0) : stands(g, at, vec2(on.x, p.at.y), pane_, h.nth, px0, glow);
      lit = v.a * v.rgb; shine = v.a * v.rgb * mix(light.lamp * 0.2, vec3(s.open ? max(6.0 * uNight.z, ${LED_DAY.toFixed(1)} * uSH[0].g) : 0.0), glow); left = 1.0 - v.a;
      lit += left * film * s.a; shine += left * film * s.a * light.lamp * 0.25; left *= 1.0 - film;
    }
    // ---- the display, beside the door ----
    vec2 q = on + slope * DISPLAY; vec4 want = PLAN(${slot('front')}, row);
    if (left > 0.02 && want.z > 0.0 && !door && q.x < window.y && DISPLAY * steep < end) {
      vec4 v = stands(s, ${slot('front')}, vec2(q.x, o.y + slope.y * DISPLAY), pane_, h.nth, px0 + DISPLAY * steep * turn, glow); if (o.y + slope.y * DISPLAY < want.y) v = vec4(mix(s.b, vec3(0.6), 0.5), 1.0);
      lit += left * v.a * v.rgb * 0.8; shine += left * v.a * v.rgb * light.lamp * 1.1; left *= 1.0 - v.a;
    }
    // ---- two rows of furniture, lamps above the first ----
    for (int i = 0; i < 3 && left > 0.02; i++) {
      float z = i < 2 ? room.y : room.z; if (z * steep > end) break; vec2 q = o.xy + slope * z; float px = px0 + z * steep * turn;
      vec4 v = stands(s, i == 0 ? ${slot('near')} : i == 1 ? ${slot('lamps')} : ${slot('far')}, i == 1 ? vec2(q.x, q.y - light.high) : q, vec2(0.0, wide), 0, px, glow); v.rgb *= mix(lightAt(light, vec3(q, z)), light.lamp * (i == 1 && s.open ? 5.0 : 2.2), glow);
      if (i == 1 && room.w > 0.0 && q.y > light.high + 0.12) { float cord = saturate((0.006 - abs(q.x - (floor(q.x / cell) + 0.5) * cell)) / px + 0.5) * min(1.0, 0.012 / px); v = mix(vec4(0.02 * light.lamp, cord), v, v.a); }
      shine += left * v.a * v.rgb; left *= 1.0 - v.a;
    }
    if (left < 0.02) return;
  }
  // ---- walls, floor, ceiling ----
  vec3 hit = o + p.dir * end; float px = px0 + end * turn, fine = saturate(1.6 - px * 40.0); bool lies = end == t3.y, side = end == t3.x && !lies; vec3 a = vec3(0.6); glow = 0.0;
  if (lies && p.dir.y < 0.0) a = floorAt(hit.xz, row, more.w, fine, h.tenant);
  else if (!lies) {
    vec2 g = vec2(!side ? hit.x : p.dir.x < 0.0 ? hit.z : room.x - hit.z, hit.y); a = PLAN(${COLUMN.walls} + int(${MANY.walls}.0 * hashU(h.tenant + 43u)), row).rgb; if (g.y > part.z) a = upper.rgb; a *= 0.94 + 0.12 * vnoise(g * 1.7 + float(h.tenant & 63u));
    if (g.y < more.z) a = panel.rgb * (1.0 - 0.35 * fine * step(0.94, fract(g.x / 0.13))) * (g.y > more.z - 0.05 ? 1.35 : 1.0);
    if (there) { vec4 v = stands(s, ${slot('back')}, g, vec2(0.0, side ? room.x : wide), side ? 1 : 0, px, glow); a = mix(a, v.rgb, v.a); glow *= v.a; }
  }
  shine += left * a * mix(lightAt(light, hit), light.lamp * 1.6, glow);
}

// A shop on average, for pixels that hold much of it.
void shopMean(House h, out vec3 lit, out vec3 shine) {
  if (shutterDown(h)) { lit = vec3(0.2); shine = vec3(0.0); return; }
  int row = outfit(h); float film = PLAN(${COLUMN.floor}, row).w; vec4 paper = PLAN(${COLUMN.walls} + int(${MANY.walls}.0 * hashU(h.tenant + 43u)), row); vec3 foil = PLAN(${COLUMN.a} + int(${MANY.a}.0 * hashU(h.tenant + 41u)), row).rgb, lamp = shopLamp(h, row);
  lit = mix(vec3(paper.w), foil, film); shine = mix((paper.rgb + 0.15) * (0.42 * lamp + 0.03 * uSH[0].rgb), (foil + 0.03) * lamp * 0.3, film);   // measured with  tools/rooms.mjs --mean yes
}

void shopWindow(Pane p, House h, out vec3 lit, out vec3 shine) {
  float far = smoothstep(0.08, 0.16, p.px * sqrt(p.dir.z)); if (far > 0.99) { shopMean(h, lit, shine); return; }
  shopRoom(p, h, lit, shine); if (far > 0.0) { vec3 a, b; shopMean(h, a, b); lit = mix(lit, a, far); shine = mix(shine, b, far); }
}

// For looking at rooms: shopDefines() in room_sheet.js
void chosen(inout House h) {
#ifdef SHOW_TRADES
  const int SHOW[] = SHOW_TRADES; int k = SHOW[int(h.tenant >> 3) % SHOW.length()]; h.trade = k & 63; h.old = k > 63;
#endif
}
`;
