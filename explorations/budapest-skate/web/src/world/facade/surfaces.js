// What walls are made of and what time did to them.  Used by the wall shader, by the near mesh and by the gable walls in the roof shader, so that one runs into the other.
// All dirt is noise with a known mean, so a wall has the same mean colour at every distance.
export const STAIN_SIZE = 24;                                      // metres after which the noise of the dirt repeats (stains.js)
export const TAGS = { columns: 4, rows: 8, w: 256, h: 128 };        // cells of the picture with the graffiti, and their size in texels

const num = (x) => x.toFixed(4);
const srgb = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
export const vec = (v) => `vec3(${v.map(num).join(', ')})`;
export const colour = (hex) => vec([1, 3, 5].map((i) => srgb(parseInt(hex.slice(i, i + 2), 16) / 255)));

const AWNINGS = ['#8d3b32', '#2f4f3c', '#d9d2c0', '#2b3036'];       // in the order of docs/facades.json, ground_floor_things.awnings; field awning of a house: 0 none, k = number k

// ---- one row of the building table, unpacked (byte layout: pipeline/facade_table.py) ----
export const HOUSE = (index) => `
${index.styles.map((s, i) => `#define STYLE_${s.toUpperCase()} ${i}`).join('\n')}
${index.uses.map((s, i) => `#define USE_${s.toUpperCase()} ${i}u`).join('\n')}
#define FLAG_SHOPS 1u
#define FLAG_GALLERY 2u
struct House { vec3 wall, trim, frame, base; float eave, levels, floorH, groundH, low, plinth, cornice, dirt, lit, curtain; int style, plaster, baseMat, rustic, quoins, corniceKind, courses, parapet, shop, shopB, shut, glass, awning, trade, nth, wide; uint seed, flags, use, tenant; bool lined, old; };          // tenant: a number for each shop, 0 where there is none; trade: trades.js; nth: this axis is the how many-th of the wide axes of the shop; old: a shop of the old kind (étkezde, söröző); all set by tenantOf()
float u8at(uint v, int i) { return float((v >> uint(8 * i)) & 255u); }
vec3 rgbAt(uint v) { return toLinear(vec3(float(v & 255u), float((v >> 8u) & 255u), float((v >> 16u) & 255u)) / 255.0); }
House house(uvec4 a, uvec4 b, uvec4 c, uvec4 d) {
  House h; h.eave = float(a.x >> 16u) * 0.01; h.style = int(a.y & 255u); h.levels = u8at(a.y, 1); h.flags = a.y >> 24u; h.floorH = max(u8at(a.z, 0) / 32.0, 0.5); h.groundH = max(u8at(a.z, 1) / 32.0, 0.5);
  h.seed = a.w & 65535u; h.plinth = u8at(a.w, 2) * 0.01; h.cornice = u8at(a.w, 3) * 0.01;
  h.wall = rgbAt(b.x); h.dirt = u8at(b.x, 3) / 255.0; h.trim = rgbAt(b.y); h.plaster = int(b.y >> 24u); h.frame = rgbAt(b.z); h.glass = int(b.z >> 24u); h.base = rgbAt(b.w); h.baseMat = int(b.w >> 24u); h.shop = int((c.y >> 8u) & 255u);
  h.corniceKind = int(c.z & 255u); h.courses = int((c.z >> 8u) & 255u); h.quoins = int((c.z >> 16u) & 255u); h.rustic = int((c.z >> 24u) & 7u); h.lined = h.rustic == 4 || ((c.z >> 27u) & 1u) != 0u; h.parapet = int(c.w & 255u); h.awning = int(c.w >> 24u);
  h.low = h.groundH + (h.rustic > 0 && h.rustic < 4 && h.levels > 3.5 && hashU(h.seed + 71u) < 0.3 ? h.floorH : 0.0);          // up to here the wall has the colour and the stones of the ground floor; on some houses one storey more
  h.lit = u8at(d.y, 2) / 255.0; h.curtain = u8at(d.y, 3) / 255.0; h.use = (d.z >> 8u) & 255u; h.shopB = int(d.x >> 24u); h.shut = int(d.w & 255u); h.tenant = 0u; h.trade = h.nth = 0; h.wide = 1; h.old = false;
  return h;
}
`;

// colour and share, for graffiti and signs
const pick = (name, list) => { let sum = 0; const total = list.reduce((a, b) => a + b[1], 0); return `vec3 ${name}(float t) { return ${list.slice(0, -1).map(([c, w]) => `t < ${num((sum += w / total))} ? ${colour(c)} : `).join('')}${colour(list[list.length - 1][0])}; }`; };

const shares = (n) => { const all = n.reduce((a, b) => a + b); let sum = 0; return n.map((x) => num((sum += x) / all)).join(', '); };
const INVERSE = 36113;                                             // 1009 * 36113 = 1 + 556 * 65536
export function surfaces(index, materials) {
  const old = materials.layers[materials.number.plaster_weathered], NEED = ['tint_above', 'mean_tinted']; for (const n of NEED) if (!old[n]) throw new Error(`materials.json: plaster_weathered has no ${n}`);
  return `${materials.glsl}${HOUSE(index)}
#define M_WALL 0
#define M_TRIM 1
#define M_FRAME 2
#define M_GLASS 3
#define M_IRON 4
#define M_WOOD 5
#define M_STONE 6
#define M_SIGN 7
#define M_CLOTH 8
#define M_BARS 9
#define M_PIPE 10
#define M_CORNICE 11
uniform mediump sampler2D tStains, tTags;                          // stains.js: r soft tone, g ragged islands of two sizes, b upright streaks, a small islands, all with a mean near 0.5 | graffiti
vec4 stain(vec2 p, float px) { return textureLod(tStains, p / ${num(STAIN_SIZE)}, log2(max(1.0, px * ${num(512 / STAIN_SIZE)}))); }
vec2 gentle(vec2 a, vec2 b) { float k = 0.25 * length(b) / max(length(a), 1e-7); return k > 1.0 ? a * k : a; }     // derivative a made at least a quarter as long as b: at flat angles a little blur is cheaper than many samples
// Share of a pixel that a line of width w covers, d metres from its middle.  Lines come back every "every" metres; pixels that hold many of them get the mean.
float line(float d, float w, float every, float px) { return mix(saturate((0.5 * w - d) / px + 0.5) * min(1.0, w / px), w / every, smoothstep(0.3, 0.7, px / every)); }
float above(float t) { return 1.0 / (1.0 + exp(clamp((t - 0.473) * 8.1, -20.0, 20.0))); }                                  // share of the ragged islands above t

const vec3 SOOT = vec3(0.30, 0.275, 0.245), EARTH = vec3(0.50, 0.42, 0.33), UNDERCOAT = ${colour('#b0a693')}, DUST = ${colour('#a89a88')}, OLD_BRICK = ${vec([0.267, 0.213, 0.168])}, ZINC = ${colour('#77766f')};
${pick('paintOf', [['#1d1d20', 0.6], ['#c9cacb', 0.1], ['#31538f', 0.1], ['#8f2f2f', 0.08], ['#e8e6e0', 0.07], ['#4c7a4a', 0.05]])}
${pick('signOf', [['#262626', 0.3], ['#d8d4ca', 0.2], ['#4a3527', 0.16], ['#8b8578', 0.12], ['#3a4a44', 0.08], ['#6e2f2b', 0.06], ['#2f3f58', 0.04], ['#a8322b', 0.02], ['#b88a35', 0.02]])}

// A place on a wall.  p: metres along the house and above floor 0, q: place on the surface texture (the same, but on ledges the ground plan), dx, dy: derivatives of q, px: size of a pixel in metres; right, up: directions of q;
// shelter: a ledge above keeps the rain off, so soot stays; hollow: depth in the relief; loose: how easily plaster falls here
struct Spot { vec2 p, q, dx, dy; float px; vec3 right, up; float shelter, hollow, loose; };

// Colour of the ornament.  On half of the neglected houses it is much darker than the wall, because soot stays on what stands out.
vec3 trimSoot(House h) { return mix(vec3(1.0), SOOT, hashU(h.seed + 51u) < 0.5 ? 0.55 * smoothstep(0.25, 0.8, h.dirt) : 0.0); }
vec3 trimTint(House h) { return h.trim * trimSoot(h); }
// Hoods, strips and cornices of houses that nobody has painted for decades are black with soot, while the frames beside the windows keep the colour of the wall.  juts: 1 on what stands out by a hand or more.
// On photographs without sun (five eclectic fronts) they have 0.15 to 0.6 of the light of the wall, median 0.35.  Soot lies there once: where trimTint has
// blackened all the ornament already, only what is missing is added (both together made the hoods of Erzsébet körút 8 four times darker than on its photograph).
vec3 sooty(House h, float juts) { return min(vec3(1.0), mix(vec3(1.0), SOOT, 0.35 * juts * smoothstep(0.15, 0.65, h.dirt)) / trimSoot(h)); }
const vec2 JUTS = vec2(0.06, 0.16);                                // metres in front of the wall: frames of windows stay below, hoods and sills above
bool isPlaster(int k) { return k == MAT_PLASTER_SMOOTH || k == MAT_PLASTER_ROUGH || k == MAT_PLASTER_WEATHERED || k == MAT_PLASTER_DIRTY; }

const float GRAINS = 0.02;      // metres per pixel (17 m away with 1080 lines and a field of view of 65 degrees) from which the slope of the surface is no longer read.  What this saves and changes: docs/ENGINE.md, "Cost"
// The skin of a wall: layer k of the surfaces in the colour tint, soiled, mended and broken as much as the house is neglected.  1 to 3 reads: noise, colour, close by the slope; 2 more where bare brick shows
void skin(inout Surface s, House h, int k, vec3 tint, Spot w) {
  float d = h.dirt, near = smoothstep(0.11, 0.06, w.px), way = hashU(h.seed * 5u + 1u); vec2 o = vec2(float(h.seed & 255u), float(h.seed >> 8u)) * 0.37, p = w.p;
  vec4 n = stain(p + o, w.px); Material m = Material(vec3(1.0), 0.0, vec2(0.0), uMatN[k].z); if (near > 0.0) {
    if (w.px < GRAINS) m = material(k, w.q, w.dx, w.dy); else m = materialFlat(k, w.q, w.dx, w.dy);
    m.slope *= smoothstep(GRAINS, 0.6 * GRAINS, w.px); m.colour = mix(vec3(1.0), m.colour, near);
  }
  bool plaster = isPlaster(k); vec3 c = tint * m.colour; float detail = clamp(m.height * 25.0, -0.05, 0.05);                    // the surface itself makes edges ragged
  if (k == MAT_PLASTER_WEATHERED) {                                // only the plaster has the colour of the house.  Not every hole of the texture is there, so its repeat cannot be seen
    vec3 own = uMat[k].rgb * m.colour; float whole = smoothstep(${num(old.tint_above[0])}, ${num(old.tint_above[1])}, m.height / uMatN[k].y + 0.5), hole = smoothstep(0.50, 0.66, n.g + 0.3 * (d - 0.5) + 0.1 * w.loose);
    c = mix(tint * mix(vec3(1.0), own / ${vec(old.mean_tinted)}, whole), mix(OLD_BRICK, own, near), (1.0 - whole) * hole); m.slope *= max(whole, hole);
  }
  // ---- soft differences of tone, mended patches ----
  c *= 1.0 + (0.12 + 0.2 * d) * (n.r - 0.55);
  float mended = 0.0; const vec2 CELL = vec2(4.3, 3.4);
  if (plaster) {
    vec2 cell = floor((p + o) / CELL), f = p + o - (cell + 0.5) * CELL; uint r = pcg(uint(int(cell.x)) * 1597u + uint(int(cell.y)) * 51749u + h.seed);
    if (hashU(r) < 0.10 + 0.4 * d) {
      vec2 q = abs(f) - vec2(0.25 + 1.3 * hashU(r + 1u), 0.2 + 1.0 * sq(hashU(r + 2u))); mended = smoothstep(0.03 + w.px, -0.03 - w.px, max(q.x, q.y) + 0.4 * (n.a - 0.5));
      c *= 1.0 + mended * (hashU(r + 3u) - 0.5) * 0.36;
    }
  }
  // ---- soot: under ledges, in hollows, in streaks; more on some houses, none on others ----
  float soot = d * (0.10 + 0.75 * w.shelter * (0.3 + 1.4 * n.b) + 0.45 * w.hollow + mix(0.04, 0.24, way) * (n.b - 0.5) + mix(0.42, 0.2, way) * (n.g - 0.47)); soot = saturate(soot) * (1.0 - 0.6 * mended);
  c *= mix(vec3(1.0), SOOT, soot);
  // ---- foot of the wall: splashes, damp that rises ----
  if (p.y < 3.0) {
    float low = p.y + 0.8 * (n.a - 0.5); c *= mix(vec3(1.0), EARTH, smoothstep(0.7, 0.0, low) * (0.2 + 0.7 * d));
    float damp = smoothstep(0.62, 0.5, hashU(h.seed + 21u) - 0.3 * d) * smoothstep(0.12, -0.12, p.y - 1.4 + 2.0 * (n.g - 0.47)); c *= 1.0 - damp * vec3(0.24, 0.25, 0.30);
  }
  // ---- cracks and fallen plaster ----
  // Of 35 eclectic fronts in photos.json, three have lost plaster in the middle of the wall, one of them much of it; docs/facades.md counts one of six with bare brick, mostly at the foot.  So 12 % of the neglected
  // houses get large patches and the others small ones; both factors were chosen by eye.  The thin paint on concrete slabs does not fall.
  bool young = h.style == STYLE_PANEL || h.style == STYLE_SLAB60 || h.style == STYLE_NEW_RES || h.style == STYLE_NEW_OFFICE; float worn = plaster && !young ? smoothstep(0.55, 1.0, d) * (hashU(h.seed + 83u) < 0.12 ? 1.0 : 0.3) + (k == MAT_PLASTER_WEATHERED ? 0.12 : 0.0) : 0.0;
  if (worn > 0.0) {
    float t = mix(1.02, 0.78, worn), v = n.g + detail + 0.16 * w.loose + 0.10 * smoothstep(1.6, 0.0, p.y), e = 0.004 + 0.25 * w.px, far = smoothstep(0.12, 0.4, w.px);
    float flaked = mix(smoothstep(t - 0.05 - e, t - 0.05 + e, v), above(t - 0.05), far) * (1.0 - mended), gone = mix(smoothstep(t - e, t + e, v), above(t), far) * (1.0 - mended);
    if (w.px < 0.012) c *= 1.0 - 0.55 * worn * smoothstep(0.005 + 0.6 * w.px, 0.0, abs(n.a - 0.47 + 0.3 * detail)) * smoothstep(0.5, 0.6, n.r);
    c = mix(c, UNDERCOAT * m.colour * (0.85 + 0.3 * n.a) * mix(vec3(1.0), SOOT, 0.5 * soot), flaked);
    if (gone > 0.0) {
      vec3 brick = uMat[MAT_BRICK_OLD].rgb; vec2 slope = vec2(0.0); if (near > 0.0) { Material b = material(MAT_BRICK_OLD, w.q, w.dx, w.dy); brick *= mix(vec3(1.0), b.colour, near); slope = b.slope * near; }
      c = mix(c, mix(brick, DUST, 0.15 + 0.4 * n.a) * mix(vec3(1.0), SOOT, 0.6 * soot), gone); m.slope = mix(m.slope, slope, gone);
      if (w.px < 0.03) s.extra = max(s.extra, gone * smoothstep(t + 0.04, t, v) * 0.6);                                         // the edge of the plaster throws a little shadow into the hole
    }
  }
  s.albedo = c; s.normal = bump(s.normal, w.right, w.up, m.slope); s.rough = m.rough;
}

// Everything that is not wall: joinery, iron, signs, cloth.
const vec3 AWNINGS[${AWNINGS.length}] = vec3[](${AWNINGS.map(colour).join(', ')});
struct Look { vec3 tint; int k; };
// Two window axes make one shop (shopAxes in layout.js), and each shop has its own paint: these colours for its frames, seen on photographs of about 30 ground floors.  field: seed of the field (fieldSeed in
// near_mesh.js), from which the number of the axis is found again: ${INVERSE} is the inverse of 1009 among the numbers of 16 bits.
${pick('shopPaint', [['#2c2d2f', 0.26], ['#d8d4c8', 0.13], ['#4a3024', 0.13], ['#6d4a31', 0.09], ['#2d4636', 0.11], ['#8b8d8c', 0.1], ['#6a2a27', 0.06], ['#2f6a68', 0.04], ['#2f4666', 0.04], ['#b58f3c', 0.02], ['#a9967a', 0.02]])}
bool sells(House h, int piece) { return piece > 0 && (piece == h.shop || piece == h.shopB); }                             // a shop that is not closed for good
${pick('shutterPaint', [['#8f9090', 0.5], ['#c9c6bd', 0.2], ['#6b5442', 0.18], ['#4c5a50', 0.12]])}
// Stand-in until the pipeline tells the trade of every shop: by chance, with the shares that the trades have in the whole city (number of places in the order of trades.js).
const float SHARES[] = float[](${shares([483, 1607, 780, 409, 763, 962, 397, 1172, 137, 146, 107, 417, 260, 572, 121, 227, 404, 685, 558, 189, 360, 231, 1824, 466, 334, 1218, 449, 255, 2293, 504, 803, 1600, 506, 62, 72, 134])});
void tenantOf(inout House h, int piece, uint field) {
  if (!sells(h, piece) && (piece == 0 || piece != h.shut)) return;
  uint axis = ((field - h.seed * 31u) * ${INVERSE}u) & 65535u; h.tenant = pcg(h.seed * 977u + (axis >> 1u)) | 1u; if (piece == h.shut) { h.frame = shutterPaint(hashU(h.tenant + 3u)); return; }
  h.frame = mix(h.frame, shopPaint(hashU(h.tenant + 3u)), step(0.2, hashU(h.tenant + 4u)));       // one in five has the paint of the house
  h.nth = int(axis & 1u); h.wide = 2; h.old = hashU(h.tenant + 18u) < 0.12; float t = hashU(h.tenant + 19u); while (h.trade < SHARES.length() - 1 && t > SHARES[h.trade]) h.trade++;
}
// Some tenants have changed their windows: white plastic in old houses, brown foil in the blocks.
vec3 frameTint(House h, uint seed) {
  bool block = h.style == STYLE_PANEL || h.style == STYLE_SLAB60 || h.style == STYLE_SOCREAL, old = h.style == STYLE_ECLECTIC || h.style == STYLE_SECESSION || h.style == STYLE_MODERN30; float t = hashU(pcg(seed + 811u));
  if (h.tenant > 0u) return h.frame;
  return block && t < 0.2 ? ${colour('#54402f')} : (block && t < 0.75) || (old && t < 0.35 * hashU(h.seed + 37u) - 0.08) ? ${colour('#dedcd5')} : h.frame;
}
Look look(int m, House h, uint seed) {
  float t = hashU((h.tenant > 0u ? h.tenant : h.seed) + 5u);
  if (m == M_FRAME) return Look(frameTint(h, seed), MAT_WOOD_PAINTED);
  if (m == M_IRON || m == M_BARS) return Look(t < 0.75 ? vec3(0.022, 0.024, 0.026) : t < 0.9 ? vec3(0.02, 0.045, 0.034) : vec3(0.11), MAT_METAL_PAINTED);
  if (m == M_WOOD) return Look(t < 0.45 ? ${colour('#5a3b28')} : t < 0.65 ? ${colour('#3a2a20')} : t < 0.8 ? ${colour('#33453a')} : t < 0.9 ? ${colour('#7d5b3c')} : ${colour('#8b8a84')}, MAT_WOOD_PAINTED);
  if (m == M_PIPE) return Look(t < 0.6 ? ${colour('#8d8f90')} : h.wall * 0.8, MAT_METAL_PAINTED);
  if (m == M_STONE) return Look(mix(h.base, ${colour('#a39b8c')}, 0.5), MAT_LIMESTONE_ROUGH);
  if (m == M_SIGN) return Look(signOf(hashU(seed + 11u)), MAT_METAL_PAINTED);
  return Look(h.awning > 0 ? AWNINGS[min(h.awning, ${AWNINGS.length}) - 1] : signOf(hashU(seed + 11u)), MAT_FABRIC);
}
void finish(inout Surface s, House h, int m, uint seed, Spot w) {
  Look l = look(m, h, seed); Material a = Material(vec3(1.0), 0.0, vec2(0.0), uMatN[l.k].z); if (w.px < 0.05) a = material(l.k, w.q, w.dx, w.dy);
  vec4 n = stain(w.p * 6.0 + float(h.seed & 63u), w.px * 6.0); vec3 c = l.tint * a.colour * (1.0 + (0.1 + 0.4 * h.dirt) * (n.r - 0.55));
  if (m == M_IRON || m == M_BARS || m == M_PIPE) { float rust = smoothstep(0.62, 0.8, n.g + 0.35 * (h.dirt - 0.6)); c = mix(c, (0.5 * c + vec3(0.055, 0.026, 0.014)) * (0.7 + 0.6 * n.a), rust * 0.8); s.rough = mix(0.45, 0.9, rust); }
  else s.rough = m == M_CLOTH ? 0.95 : m == M_SIGN ? 0.4 : 0.5;
  s.albedo = c * mix(vec3(1.0), SOOT, h.dirt * (0.3 * w.shelter + 0.3 * w.hollow)); s.normal = bump(s.normal, w.right, w.up, a.slope);
}

// Tags and big letters on the ground floors of some houses, and the squares of paint that cover older ones.
void graffiti(inout Surface s, House h, vec2 p, float px, float room) {
  const float CELL = 2.6; float much = hashU(h.seed + 91u); if (p.y > 2.3 || p.y < 0.1 || px > 0.15 || h.style == STYLE_BAROQUE || much > 0.22 + 0.35 * h.dirt) return;      // the baroque houses stand in the Castle, where walls are kept clean
  float i = floor(p.x / CELL); uint r = pcg(uint(int(i)) * 7919u + h.seed * 31u); float here = hashU(r), many = 0.25 + 2.0 * much; if (here > many) return;
  float t = hashU(r + 1u); bool fat = hashU(r + 2u) < 0.25; float wide = fat ? 1.5 + 0.9 * t : 0.45 + 1.1 * t * t; vec2 size = vec2(wide, wide * 0.5), from = vec2((i + 0.05) * CELL + (CELL * 0.9 - wide) * hashU(r + 3u), fat ? 0.3 + 0.3 * t : 0.7 + 0.9 * hashU(r + 4u));
  vec2 q = (p - from) / size; if (min(q.x, q.y) < 0.0 || max(q.x, q.y) > 1.0) return;
  if (here > many * 0.75) { s.albedo = mix(s.albedo, s.albedo * 0.6 + vec3(0.10 + 0.07 * t), 0.75); return; }                      // painted over in a tone that does not quite fit
  float cell = floor(hashU(r + 5u) * ${num((TAGS.columns * TAGS.rows) / 4)}); cell = fat ? cell * 4.0 + 3.0 : cell * 4.0 + floor(hashU(r + 6u) * 3.0);
  vec2 uv = (vec2(mod(cell, ${num(TAGS.columns)}), floor(cell / ${num(TAGS.columns)})) + vec2(q.x, 1.0 - q.y)) / vec2(${num(TAGS.columns)}, ${num(TAGS.rows)});
  vec2 t2 = textureLod(tTags, uv, log2(max(1.0, px * ${num(TAGS.w)} / wide))).rg; vec3 ink = paintOf(hashU(r + 7u));
  t2 *= smoothstep(0.15, 0.08, px); s.albedo = mix(s.albedo, paintOf(0.58 + 0.42 * hashU(r + 8u)), 0.85 * t2.g); s.albedo = mix(s.albedo, ink, 0.9 * t2.r); s.rough = mix(s.rough, 0.6, max(t2.r, t2.g));
}

// Blocks of slabs and new houses have end walls like their fronts; other blank walls are party walls.
bool ownBlankWalls(House h) { return h.style == STYLE_PANEL || h.style == STYLE_SLAB60 || h.style == STYLE_NEW_RES || h.style == STYLE_NEW_OFFICE || h.style == STYLE_BOX || h.style == STYLE_GLASSHOUSE || h.style == STYLE_CHURCH; }

// Party walls: rough grey plaster or bare brick, with the marks of old chimneys and of a house that is gone.  u: along the wall, len: its length
void partyWall(inout Surface s, House h, Spot w, float u, float len, float top) {
  uint r = pcg(h.seed + 177u); float a = hashU(r), b = hashU(r + 1u); bool brick = a < 0.3 && h.style != STYLE_MODERN30 && h.style != STYLE_SOCREAL; int k = brick ? MAT_BRICK_OLD : MAT_PLASTER_ROUGH;
  vec3 tint = brick ? mix(uMat[MAT_BRICK_OLD].rgb * 1.25, DUST, 0.35) : a < 0.62 ? ${colour('#a69c8c')} : a < 0.85 ? ${colour('#b8ad9a')} : ${colour('#94867a')}; if (!brick) tint = mix(tint, h.wall * 0.8, 0.15); float at = w.p.y;
  House g = h; g.dirt = 0.45 + 0.5 * b;
  if (hashU(r + 2u) < 0.5) { float gap = 3.1 + 1.7 * b, x = abs(fract(u / gap + a) - 0.5) * gap; tint *= 1.0 - 0.28 * smoothstep(0.24 + w.px, 0.2 - w.px, x) * step(1.0, at); }
  if (hashU(r + 3u) < 0.35 && len > 6.0) {                         // rooms of the house that stood here: washed paint, dark lines where the floors were
    float eave = top * (0.35 + 0.35 * a), mid = len * (0.3 + 0.4 * b), roof = eave + max(0.0, 3.2 - abs(u - mid) * 0.62), in_ = smoothstep(w.px + 0.06, -w.px - 0.06, at - roof), y = at / 3.4, x = u / 4.6 + 0.37 * b;
    uint c = pcg(uint(int(floor(y))) * 131u + uint(int(floor(x))) * 17u + r); float t = hashU(c); vec3 room = t < 0.3 ? ${colour('#c9c3a8')} : t < 0.5 ? ${colour('#a9b9a6')} : t < 0.65 ? ${colour('#9fb0bd')} : t < 0.8 ? ${colour('#c7a78a')} : tint;
    float edge = max(line(abs(fract(y + 0.5) - 0.5) * 3.4, 0.22, 3.4, w.px), line(abs(fract(x + 0.5) - 0.5) * 4.6, 0.16, 4.6, w.px)), rim = smoothstep(0.35 + w.px, 0.1, abs(at - roof));
    tint = mix(tint, mix(room * 0.8, ${colour('#7d6f63')}, edge), 0.6 * in_); tint *= 1.0 - 0.4 * rim;
  }
  skin(s, g, k, tint, w);
}
`;
}
