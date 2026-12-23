// All shader programs. Colours are linear light; pass FINAL turns them into sRGB.
//
// Positions: a rectangle corner minus the whole part of the camera point is exact
// in 32-bit floats, then the fraction is subtracted. That keeps edges steady at
// every zoom. Edges are not drawn by the rasteriser but computed per fragment as
// the overlap of the pixel with the rectangle, so thin wires keep their exact
// share of light and nothing shimmers while zooming.

/** The tone curve of the final pass, y = c (1 + a c) / (1 + b c) with [a, b]. */
export const CURVE = [0.12, 0.78];
/** The part of the final pass that is a colour: a warm lamp. */
export const LAMP_COLOUR = [1.03, 1.0, 0.95];

const HEAD = `#version 300 es
precision highp float; precision highp int;
`;

const VIEW = `
uniform ivec2 u_camI; uniform vec2 u_camF; uniform float u_z; uniform vec2 u_view;
vec2 toPixels(vec2 chipMinusCam) { return (chipMinusCam - u_camF) * u_z + 0.5 * u_view; }
`;

// Regular structures split white light like a grating. The colour depends on the
// angle, so it stays with the lamp while the chip slides under it. u_film: strength,
// phase of the block, height of the picture in pixels.
const FILM = `
uniform vec3 u_film;
vec3 film(vec2 p) {
  vec2 d = (p / u_film.z - vec2(0.2, 1.1));
  float t = 0.66 * length(d * vec2(1.0, 0.8)) + 0.16 * d.x + u_film.y;
  // Gold, copper, violet, blue, pale blue and back to gold: the order of thin copper and oxide films.
  vec3 s = 0.5 + 0.5 * cos(6.2832 * (t + vec3(0.0, 0.13, 0.31)));
  return mix(vec3(1.0), 0.22 + 1.6 * s, u_film.x);
}
`;

// The chip without colour, like a silver print: every colour becomes its brightness, times the
// tone of the print. Brightness is a plain sum of linear light, so it makes no difference
// whether single shapes turn grey or the finished picture does.
const GREY = `
uniform float u_grey; uniform vec3 u_silver;
vec3 print(vec3 c) { return mix(c, dot(c, vec3(0.2126, 0.7152, 0.0722)) * u_silver, u_grey); }
`;

// Marks (marks.js). Nets, lines, bits and pixels of the screen carry the number of an ink, 0 for
// none. u_inks holds two texels per ink: its light and its strength; its heat, which is the bright
// front of a wave, and 1 if it is bright whatever the value of the wire.
const INKS = `
uniform highp sampler2D u_inks; uniform float u_inkLight, u_inkLow;
struct Ink { vec3 light; float strength, heat, always; };
Ink inkOf(uint number) {
  int n = int(number); ivec2 at = ivec2((n & 255) * 2, n >> 8);
  vec4 a = texelFetch(u_inks, at, 0), b = texelFetch(u_inks, at + ivec2(1, 0), 0);
  return Ink(a.rgb * u_inkLight, a.a, b.r, b.g);
}
vec3 lightOf(Ink k, float value) { return k.light * (mix(u_inkLow, 1.0, max(value, k.always)) + k.heat); }
`;

// `open`: sides (left, bottom, right, top) at which the shape goes on in the next
// cell of an array, so that no rim is drawn there.
const RECT_OUT = `
uniform float u_soft, u_grow; uniform vec2 u_shift;
flat out vec4 v_edge; flat out vec4 v_rim; flat out vec4 v_color;
void emit(ivec4 r, vec4 color, vec4 open) {
  vec2 lo = toPixels(vec2(r.xy - u_camI)) + u_shift - u_grow, hi = toPixels(vec2(r.zw - u_camI)) + u_shift + u_grow;
  float reach = 0.5 + u_soft;
  vec2 a = max(lo - reach, vec2(-2.0)), b = min(hi + reach, u_view + 2.0);
  vec2 corner = vec2(gl_VertexID & 1, gl_VertexID >> 1);
  gl_Position = vec4(mix(a, b, corner) / u_view * 2.0 - 1.0, 0.0, 1.0);
  v_edge = vec4(lo, hi);
  v_rim = v_edge + open * vec4(-1e5, -1e5, 1e5, 1e5);
  v_color = color;
}
void drop() { gl_Position = vec4(2.0, 2.0, 0.0, 1.0); v_edge = v_rim = v_color = vec4(0.0); }
`;

// Colour of a shape from its value: x = value, y = how much it changed lately.
// u_steady: how much brighter a wire is that simply stays high; u_glint: the same for a change.
// v_keep: how much a marked shape has of its ink, and keeps when the rest goes grey.
const PAINT = INKS + `
uniform vec3 u_low, u_high; uniform float u_alpha, u_steady, u_glint; uniform vec4 u_tone; uniform int u_marked;
flat out float v_keep;
vec4 paint(vec2 v, uint ink) {
  vec3 c = mix(u_low, u_high, v.x * v.x * u_steady) + u_high * v.y * u_glint;
  v_keep = 0.0;
  if (ink > 0u && u_marked == 1) { Ink k = inkOf(ink); v_keep = k.strength; c = mix(c, lightOf(k, v.x), v_keep); }
  return vec4(c * u_tone.x + u_tone.y, u_alpha * u_tone.z);
}
`;

export const STATIC_VS = HEAD + VIEW + RECT_OUT + PAINT + `
layout(location=0) in ivec4 a_rect; layout(location=1) in uint a_net;
uniform sampler2D u_nets; uniform highp usampler2D u_netMarks;
void main() {
  ivec2 at = ivec2(int(a_net) & 255, int(a_net) >> 8); bool none = a_net == 65535u;
  emit(a_rect, paint(none ? vec2(0.0) : texelFetch(u_nets, at, 0).rg, none ? 0u : texelFetch(u_netMarks, at, 0).r), vec4(0.0));
}`;

// One shape of a repeated template: instance = cell * shapes + shape.
// u_shapes holds three texels per shape: the rectangle; where the value comes
// from (source, base, step along i, step along j); (modulus and divisor of i, flags).
const ARRAY = `
uniform highp isampler2D u_shapes; uniform sampler2D u_lines, u_ram, u_rom; uniform highp usampler2D u_lineMarks, u_bitMarks;
uniform ivec2 u_origin, u_step, u_size, u_flip, u_cell0, u_cells;
uniform int u_first, u_count, u_when, u_bank, u_row, u_forced;
struct Shape { ivec4 rect; ivec4 src; ivec4 more; ivec2 cell; vec4 open; bool skip; };
ivec2 bitTexel(int bank, int row, int bit) { return ivec2((bank & 7) * 32 + bit, (bank >> 3) * 256 + row); }
Shape shape() {
  Shape s;
  int k = gl_InstanceID % u_count, c = gl_InstanceID / u_count;
  s.cell = u_cell0 + ivec2(c % u_cells.x, c / u_cells.x);
  int at = (u_first + k) * 3;
  s.rect = texelFetch(u_shapes, ivec2(at & 1023, at >> 10), 0);
  s.src = texelFetch(u_shapes, ivec2((at + 1) & 1023, (at + 1) >> 10), 0);
  s.more = texelFetch(u_shapes, ivec2((at + 2) & 1023, (at + 2) >> 10), 0);
  // Flips: 0 none, 1 odd ones, 2 even ones, 3 all.
  bvec2 turn = bvec2(u_flip.x == 3 || u_flip.x == 1 + ((s.cell.x + 1) & 1), u_flip.y == 3 || u_flip.y == 1 + ((s.cell.y + 1) & 1));
  if (turn.x) s.rect.xz = u_size.x - s.rect.zx;
  if (turn.y) s.rect.yw = u_size.y - s.rect.wy;
  s.open = vec4(lessThanEqual(s.rect.xy, ivec2(0)), greaterThanEqual(s.rect.zw, u_size));
  s.rect += (u_origin + u_step * s.cell).xyxy;
  s.skip = false;
  if (u_when == 1) s.skip = texelFetch(u_rom, bitTexel(u_bank, s.cell.y, s.cell.x), 0).r < 0.5;
  else if (u_when >= 2) s.skip = ((s.cell.y >> s.cell.x) & 1) != u_when - 2;
  return s;
}
ivec2 lineTexel(Shape s) {
  int i = s.more.x > 0 ? s.cell.x % s.more.x : s.cell.x;
  return ivec2(s.src.y + (i / max(1, s.more.y)) * s.src.z + s.cell.y * s.src.w, u_row);
}
uint inkNumber(Shape s) {
  return s.src.x == 3 || s.src.x == 4 ? texelFetch(u_bitMarks, s.cell, 0).r : s.src.x >= 5 ? texelFetch(u_lineMarks, lineTexel(s), 0).r : 0u;
}
vec2 valueOf(Shape s) {
  int src = s.src.x;
  if (u_forced >= 0) return vec2(src == 1 ? 0.35 : src == u_forced || (src == 4 && u_forced != 3) ? 1.0 : 0.0, 0.0);
  if (src == 1) return vec2(0.35, 0.0);              // supply, see SUPPLY in sim.js
  if (src == 3 || src == 4) {
    vec2 v = texelFetch(u_ram, s.cell, 0).rg;
    return src == 3 ? v : vec2(1.0 - v.x, v.y);
  }
  if (src >= 5) {
    vec2 v = texelFetch(u_lines, lineTexel(s), 0).rg;
    return s.more.z == 1 ? vec2(1.0 - v.x, v.y) : v;
  }
  return vec2(0.0);
}
`;

export const ARRAY_VS = HEAD + VIEW + RECT_OUT + PAINT + ARRAY + `
uniform vec3 u_teal, u_amber; uniform int u_screenRows; uniform highp usampler2D u_owners;
void main() {
  Shape s = shape();
  if (s.skip) { v_keep = 0.0; drop(); return; }
  vec2 v = valueOf(s);
  uint ink = inkNumber(s);
  bool stripe = s.src.x == 3 && s.cell.y < u_screenRows;
  if (stripe && ink == 0u) ink = texelFetch(u_owners, ivec2(s.cell.x >> 1, s.cell.y), 0).r;
  vec4 c = paint(v, ink);
  // The node under a stripe shines in the colour of the stripe.
  if (stripe) c.rgb = mix(mix(u_low, (s.cell.x & 1) == 0 ? u_teal : u_amber, v.x) * u_tone.x + u_tone.y, c.rgb, v_keep);
  emit(s.rect, c, s.open);
}`;

export const RECT_FS = HEAD + VIEW + FILM + GREY + `
uniform float u_soft, u_grain, u_glass, u_rim; uniform vec2 u_camChip;
flat in vec4 v_edge; flat in vec4 v_rim; flat in vec4 v_color; flat in float v_keep;
out vec4 color;
float hash(vec2 p) { p = fract(p * vec2(0.3183, 0.3678)); p += dot(p, p.yx + 19.19); return fract(p.x * p.y * 95.43); }
float noise(vec2 p) {
  vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void main() {
  vec2 p = gl_FragCoord.xy; float w = 1.0 + 2.0 * u_soft;
  vec2 c = clamp((min(p + 0.5 * w, v_edge.zw) - max(p - 0.5 * w, v_edge.xy)) / w, 0.0, 1.0);
  float a = c.x * c.y * v_color.a;
  vec3 rgb = v_color.rgb;
  if (u_glass > 0.0) {
    // Out of focus, a wire turns to glass: its body clears, its edges stay.
    vec2 d = min(p - v_rim.xy, v_rim.zw - p);
    float rim = 1.0 - smoothstep(0.0, u_rim, min(d.x, d.y));
    a *= mix(1.0, 0.17 + 0.95 * rim, u_glass);
  }
  if (u_grain > 0.0) {
    vec2 q = (p - 0.5 * u_view) / u_z + u_camChip;
    rgb *= 1.0 + u_grain * (1.4 * noise(q * 0.11) + 0.8 * noise(q * vec2(0.9, 2.3)) + 0.6 * noise(q * 5.1) - 1.4);
  }
  if (u_film.x > 0.0) rgb *= mix(film(p), vec3(1.0), v_keep);
  rgb = mix(print(rgb), rgb, v_keep);
  color = vec4(rgb * a, a);
}`;

/** One channel per transistor: a passage that opens and closes under the gate. */
const CHANNEL = `
uniform vec3 u_nOn, u_pOn;
flat out vec4 v_edge; flat out vec4 v_state;
void emitChannel(ivec4 r, bool isP, float gate) {
  vec2 lo = toPixels(vec2(r.xy - u_camI)), hi = toPixels(vec2(r.zw - u_camI));
  vec2 a = max(lo - 1.0, vec2(-2.0)), b = min(hi + 1.0, u_view + 2.0);
  gl_Position = vec4(mix(a, b, vec2(gl_VertexID & 1, gl_VertexID >> 1)) / u_view * 2.0 - 1.0, 0.0, 1.0);
  v_edge = vec4(lo, hi);
  v_state = vec4(isP ? u_pOn : u_nOn, isP ? 1.0 - gate : gate);
}
`;
export const CHANNEL_VS = HEAD + VIEW + CHANNEL + `
layout(location=0) in ivec4 a_rect; layout(location=1) in uvec2 a_info;   // net, kind
uniform sampler2D u_nets;
void main() { emitChannel(a_rect, a_info.y == 1u, texelFetch(u_nets, ivec2(int(a_info.x) & 255, int(a_info.x) >> 8), 0).r); }`;
export const ARRAY_CHANNEL_VS = HEAD + VIEW + CHANNEL + ARRAY + `
void main() {
  Shape s = shape();
  if (s.skip) { gl_Position = vec4(2.0, 2.0, 0.0, 1.0); v_edge = vec4(0.0); v_state = vec4(0.0); return; }
  emitChannel(s.rect, s.more.w == 1, valueOf(s).x);
}`;
export const CHANNEL_FS = HEAD + GREY + `
uniform float u_alpha, u_z, u_time;
flat in vec4 v_edge; flat in vec4 v_state;
out vec4 color;
void main() {
  vec2 p = gl_FragCoord.xy, size = v_edge.zw - v_edge.xy, mid = 0.5 * (v_edge.xy + v_edge.zw);
  vec2 c = clamp(min(p + 0.5, v_edge.zw) - max(p - 0.5, v_edge.xy), 0.0, 1.0);
  // Current runs along the short side; the passage opens along the long side.
  bool upright = size.y >= size.x;
  float across = abs(upright ? p.y - mid.y : p.x - mid.x), half_ = 0.5 * (upright ? size.y : size.x);
  float open = v_state.a, edge = half_ * open;
  float in_ = clamp(edge - across + 0.5, 0.0, 1.0) * step(0.004, open);
  float rim = exp(-abs(edge - across) / max(1.0, 0.18 * u_z)) * open;
  vec3 rgb = mix(vec3(0.004, 0.003, 0.006), v_state.rgb * (0.75 + 0.6 * rim), in_);
  // A thin frame, so that a closed transistor can be found too.
  vec2 d = min(p - v_edge.xy, v_edge.zw - p);
  rgb = mix(rgb, v_state.rgb * 0.5, (1.0 - in_) * (1.0 - smoothstep(0.0, max(1.2, 0.09 * u_z), min(d.x, d.y))));
  float a = c.x * c.y * u_alpha * mix(0.78, 0.92, in_);
  color = vec4(print(rgb) * a, a);
}`;

/** A plain rectangle in chip units, for quads whose fragments know the chip position. */
export const QUAD_VS = HEAD + VIEW + `
uniform vec4 u_box; uniform vec2 u_camChip;
out vec2 v_chip;
void main() {
  vec2 cam = vec2(u_camI);
  vec2 lo = max(toPixels(u_box.xy - cam) - 1.0, vec2(-2.0)), hi = min(toPixels(u_box.zw - cam) + 1.0, u_view + 2.0);
  vec2 p = mix(lo, hi, vec2(gl_VertexID & 1, gl_VertexID >> 1));
  v_chip = (p - 0.5 * u_view) / u_z + u_camF;             // relative to u_camI
  gl_Position = vec4(p / u_view * 2.0 - 1.0, 0.0, 1.0);
}`;

/** The die itself: dark oxide with a slow drift of interference colour. */
export const DIE_FS = HEAD + GREY + `
uniform ivec2 u_camI; uniform vec4 u_box; uniform vec3 u_base; uniform float u_z;
in vec2 v_chip; out vec4 color;
void main() {
  vec2 q = v_chip + vec2(u_camI);
  vec2 c = clamp((min(q + 0.5 / u_z, u_box.zw) - max(q - 0.5 / u_z, u_box.xy)) * u_z, 0.0, 1.0);
  float phase = dot(q, vec2(0.00031, 0.00017)) + 0.5 * sin(q.y * 0.0004);
  vec3 film = 0.75 + 0.25 * cos(6.2832 * (phase + vec3(0.0, 0.31, 0.62)));
  color = vec4(print(u_base * film) * c.x * c.y, c.x * c.y);
}`;

/** A block of repeated cells seen from far: precomputed pictures of one cell
 *  group, mixed by the values of the bit, the row line and the column lines. */
export const FAR_FS = HEAD + FILM + GREY + `
precision highp sampler2DArray;
uniform ivec2 u_camI; uniform float u_z, u_alpha;
uniform vec4 u_box;                         // the array on the die
uniform vec2 u_first, u_step, u_group;      // corner of cell (0,0); step; cells per picture
uniform sampler2DArray u_picture; uniform sampler2D u_lines, u_ram, u_rom;
uniform int u_row, u_bank, u_kind;          // kind: 0 plain, 1 RAM bits, 2 ROM bits
uniform float u_columnGain, u_etch;            // light of the column lines; how much more a one stands out from far
uniform vec4 u_bases;                       // first texel of the row line, column line and second column line, -1 when absent
in vec2 v_chip; out vec4 color;
float line(float base, float index) { return base < 0.0 ? 0.0 : texelFetch(u_lines, ivec2(int(base) + int(index), u_row), 0).r; }
void main() {
  vec2 q = v_chip + (vec2(u_camI) - u_first);           // relative to the array
  vec2 g = q / u_step;                                   // cell coordinates, j counts downwards when the step is negative
  vec2 cell = floor(g);
  vec2 px = 1.0 / (u_z * abs(u_step));                   // one pixel in cells
  vec2 e = clamp((min(v_chip + vec2(u_camI) + 0.5 / u_z, u_box.zw) - max(v_chip + vec2(u_camI) - 0.5 / u_z, u_box.xy)) * u_z, 0.0, 1.0);
  vec3 uv = vec3(g / u_group, 0.0);
  vec3 c = texture(u_picture, uv).rgb;
  float bit = 0.0;
  if (u_kind == 1) bit = max(px.x, px.y) > 1.0 ? texture(u_ram, g / vec2(256.0, 192.0)).r : texelFetch(u_ram, ivec2(clamp(cell, vec2(0.0), vec2(255.0, 191.0))), 0).r;
  if (u_kind == 2) {
    vec2 corner = vec2(float(u_bank & 7) * 32.0, float(u_bank >> 3) * 256.0);
    float lod = max(0.0, log2(max(px.x, px.y)));
    vec2 at = clamp(g, vec2(0.5), vec2(31.5, 255.5));
    bit = lod > 0.0 ? textureLod(u_rom, (corner + at) / vec2(256.0, 768.0), lod).r : texelFetch(u_rom, ivec2(corner + clamp(cell, vec2(0.0), vec2(31.0, 255.0))), 0).r;
  }
  uv.z = 1.0; vec3 withBit = texture(u_picture, uv).rgb - c;
  uv.z = 2.0; vec3 withRow = texture(u_picture, uv).rgb - c;
  uv.z = 3.0; vec3 withCol = texture(u_picture, uv).rgb - c;
  uv.z = 4.0; vec3 withCol2 = texture(u_picture, uv).rgb - c;
  c = (c + withBit * bit) * (1.0 + u_etch * (bit - 0.35));
  if (u_bases.x >= 0.0) {
    // Several rows may fall into one pixel: take their sum of light, not one of them.
    float n = max(1.0, px.y), first = floor(g.y - 0.5 * n + 0.5), sum = 0.0;
    for (float k = 0.0; k < min(n, 8.0); k++) sum += line(u_bases.x, clamp(first + k, 0.0, 255.0));
    c += withRow * sum / min(n, 8.0) * u_bases.w;
  }
  // Column lines rest high. From far that would drown everything else, so their light is held back.
  c += (withCol * line(u_bases.y, cell.x) + withCol2 * line(u_bases.z, cell.x)) * u_columnGain;
  float a = e.x * e.y * u_alpha;
  if (u_film.x > 0.0) c *= film(gl_FragCoord.xy);
  color = vec4(print(max(c, 0.0)) * a, a);
}`;

/** A bond pad: a square of bare metal with the scratch that the test needle left. */
export const PAD_FS = HEAD + GREY + `
uniform ivec2 u_camI; uniform vec4 u_box; uniform float u_z, u_value; uniform vec3 u_metal, u_lit;
in vec2 v_chip; out vec4 color;
void main() {
  vec2 q = v_chip + vec2(u_camI), size = u_box.zw - u_box.xy, t = (q - u_box.xy) / size;
  vec2 c = clamp((min(q + 0.5 / u_z, u_box.zw) - max(q - 0.5 / u_z, u_box.xy)) * u_z, 0.0, 1.0);
  vec2 d = min(t, 1.0 - t);
  float rim = min(d.x, d.y), px = 1.0 / (u_z * size.x);
  float open = smoothstep(0.07 - px, 0.07 + px, rim);                           // the window in the glass over the pad
  vec2 s = (t - vec2(0.56, 0.4)) * mat2(0.94, 0.34, -0.34, 0.94);
  float scratch = exp(-pow(length(s / vec2(0.17, 0.055)), 4.0));
  float light = 0.72 + 0.4 * (t.y - 0.4 * t.x) - 0.4 * scratch;
  vec3 rgb = mix(u_metal * 0.35, u_metal * light, open);
  rgb = mix(rgb, u_lit * (0.55 + 0.6 * light), u_value * open);
  color = vec4(print(rgb) * c.x * c.y, c.x * c.y);
}`;

/** The stripes of the screen: exact pixel averages of a field of plates. */
export const SCREEN_FS = HEAD + GREY + INKS + `
uniform ivec2 u_camI; uniform float u_z, u_alpha;
uniform vec2 u_first, u_step; uniform vec4 u_plate;      // where cell (0,0) begins, step, plate inside its cell
uniform vec2 u_cells;
uniform vec4 u_holes[2]; uniform float u_open;           // slots in the plate, and how far they are open at this zoom
uniform sampler2D u_ram; uniform vec3 u_teal, u_amber, u_dark;
uniform highp usampler2D u_owners; uniform int u_owned;                   // the ink of every pixel, if there are any
in vec2 v_chip; out vec4 color;
void main() {
  vec2 q = v_chip + (vec2(u_camI) - u_first), g = q / u_step, cell = floor(g);
  float h = 0.5 / u_z;
  vec3 sum = vec3(0.0), rimSum = vec3(0.0); float cover = 0.0, rimCover = 0.0;
  for (int dj = -1; dj <= 1; dj++) for (int di = -1; di <= 1; di++) {
    vec2 id = cell + vec2(di, dj);
    if (id.x < 0.0 || id.y < 0.0 || id.x >= u_cells.x || id.y >= u_cells.y) continue;
    vec2 corner = id * u_step + min(u_step, vec2(0.0));
    vec2 lo = corner + u_plate.xy, hi = corner + u_plate.zw;
    vec2 c = clamp((min(q + h, hi) - max(q - h, lo)) * u_z, 0.0, 1.0);
    float k = c.x * c.y, edge = min(min(q.x - lo.x, hi.x - q.x), min(q.y - lo.y, hi.y - q.y));
    if (k <= 0.0) continue;
    for (int n = 0; n < 2; n++) if (u_holes[n].z > u_holes[n].x) {
      vec2 a = corner + u_holes[n].xy, b = corner + u_holes[n].zw, s = clamp((min(q + h, b) - max(q - h, a)) * u_z, 0.0, 1.0), away = max(a - q, q - b);
      k -= s.x * s.y * u_open;
      if (u_open > 0.5) edge = min(edge, abs(max(away.x, away.y)));
    }
    vec2 v = texelFetch(u_ram, ivec2(id), 0).rg;
    // Brightest along the middle of the stripe; a thin bright rim stays when it turns to glass.
    float middle = 1.0 - pow(abs(2.0 * (q.x - lo.x) / (hi.x - lo.x) - 1.0), 2.0);
    float rim = 1.0 - smoothstep(0.0, max(1.6 / u_z, 0.35), edge);
    vec3 lamp = (int(id.x) & 1) == 0 ? u_teal : u_amber;
    float detail = smoothstep(0.25, 0.8, u_z);
    float body = mix(1.0, 0.72 + 0.42 * middle, detail);
    vec3 light = print(mix(u_dark * (1.0 + 0.7 * detail * middle), lamp * body, v.x)), edgeLight = print(lamp);
    uint owner = u_owned == 1 ? texelFetch(u_owners, ivec2(int(id.x) >> 1, int(id.y)), 0).r : 0u;
    if (owner > 0u) {
      // The colour of the owner, on both stripes, so that a pixel with one stripe has it too.
      Ink o = inkOf(owner);
      float other = texelFetch(u_ram, ivec2(int(id.x) ^ 1, int(id.y)), 0).r;
      light = mix(light, o.light * mix(u_inkLow * 0.5, 1.0, max(v.x, 0.55 * other)) * body, o.strength);
      edgeLight = mix(edgeLight, o.light, o.strength);
    }
    sum += k * light;
    rimSum += k * rim * detail * (0.35 + v.x) * edgeLight;
    rimCover += k * rim * detail * (0.35 + v.x);
    cover += k;
  }
  float a = cover * u_alpha;
  color = vec4(sum * u_alpha + rimSum * (1.0 - u_alpha) * 0.5, clamp(a + rimCover * 0.3 * (1.0 - u_alpha), 0.0, 1.0));
}`;

/** Light that the screen throws on its surroundings. */
export const GLOW_FS = HEAD + GREY + `
uniform ivec2 u_camI; uniform float u_strength; uniform vec4 u_box; uniform sampler2D u_near, u_wide;
uniform vec3 u_teal, u_amber;
in vec2 v_chip; out vec4 color;
void main() {
  vec2 uv = (v_chip + (vec2(u_camI) - u_box.xy)) / (u_box.zw - u_box.xy);
  vec2 v = texture(u_near, uv).rg * 0.16 + texture(u_wide, uv).rg * 0.30;
  color = vec4(print(u_teal * v.x + u_amber * v.y) * u_strength, 0.0);
}`;

export const FULL_VS = HEAD + `
out vec2 v_uv;
void main() { v_uv = vec2(gl_VertexID & 1, gl_VertexID >> 1); gl_Position = vec4(v_uv * 2.0 - 1.0, 0.0, 1.0); }`;

/** Gaussian blur along one direction. With u_ram as the source it first gathers
 *  the two planes of each pixel into the two channels. */
export const BLUR_FS = HEAD + `
uniform sampler2D u_source; uniform vec2 u_dir; uniform float u_sigma; uniform int u_gather; uniform vec4 u_field;
in vec2 v_uv; out vec4 color;
vec2 fetch(vec2 uv) {
  if (u_gather == 0) return texture(u_source, uv).rg;
  vec2 p = (uv - u_field.xy) / u_field.zw;               // position on the screen, row 0 at the top
  if (p.x < 0.0 || p.y < 0.0 || p.x >= 1.0 || p.y >= 1.0) return vec2(0.0);
  ivec2 at = ivec2(p.x * 128.0, (1.0 - p.y) * 144.0);
  return vec2(texelFetch(u_source, ivec2(at.x * 2, at.y), 0).r, texelFetch(u_source, ivec2(at.x * 2 + 1, at.y), 0).r);
}
void main() {
  vec2 sum = vec2(0.0); float weight = 0.0;
  for (int i = -8; i <= 8; i++) {
    float x = float(i) * 0.375 * u_sigma, w = exp(-0.5 * x * x / (u_sigma * u_sigma));
    sum += w * fetch(v_uv + u_dir * x); weight += w;
  }
  color = vec4(sum / weight, 0.0, 1.0);
}`;

/** Optics and film: light falls off towards the corners, highlights roll off
 *  softly, a little noise hides banding. */
export const FINAL_FS = HEAD + `
uniform sampler2D u_scene; uniform float u_exposure, u_dim; uniform vec2 u_size;
in vec2 v_uv; out vec4 color;
float hash(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
void main() {
  vec3 c = texture(u_scene, v_uv).rgb;
  vec2 d = (v_uv - vec2(0.5, 0.52)) * vec2(u_size.x / u_size.y, 1.0);
  float lens = 1.0 / (1.0 + 0.42 * dot(d, d));
  c *= u_exposure * lens * lens * vec3(${LAMP_COLOUR.map((v) => v.toFixed(3))}) * u_dim;
  c = c * (1.0 + c * ${CURVE[0]}) / (1.0 + c * ${CURVE[1]});
  c = mix(12.92 * c, 1.055 * pow(max(c, 1e-6), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  color = vec4(c + (hash(gl_FragCoord.xy) - 0.5) / 255.0 * 1.5, 1.0);
}`;

/** One marked shape, drawn above everything else. u_least: it never gets thinner than so many
 *  pixels, so that a wire can be found from far away. a_mark: a number; what it is the number of
 *  (0 a net, 1 a line of a memory block, 2 a bit of the RAM, 3 an ink). */
export const MARK_VS = HEAD + VIEW + INKS + `
layout(location=0) in ivec4 a_rect; layout(location=1) in uvec4 a_mark;
uniform sampler2D u_nets, u_lines, u_ram; uniform highp usampler2D u_netMarks, u_lineMarks, u_bitMarks;
uniform float u_least, u_alpha;
flat out vec4 v_edge; flat out vec4 v_color; flat out float v_frame;
void main() {
  int n = int(a_mark.x), kind = int(a_mark.y);
  uint ink = a_mark.x; float value = 1.0;
  if (kind == 0) { ivec2 at = ivec2(n & 255, n >> 8); ink = texelFetch(u_netMarks, at, 0).r; value = texelFetch(u_nets, at, 0).r; }
  else if (kind == 1) { ivec2 at = ivec2(n & 1023, n >> 10); ink = texelFetch(u_lineMarks, at, 0).r; value = texelFetch(u_lines, at, 0).r; }
  else if (kind == 2) { ivec2 at = ivec2(n & 255, n >> 8); ink = texelFetch(u_bitMarks, at, 0).r; value = texelFetch(u_ram, at, 0).r; }
  Ink k = inkOf(ink);
  if (ink == 0u || k.strength < 0.004) { gl_Position = vec4(2.0, 2.0, 0.0, 1.0); v_edge = v_color = vec4(0.0); v_frame = 0.0; return; }
  vec2 lo = toPixels(vec2(a_rect.xy - u_camI)), hi = toPixels(vec2(a_rect.zw - u_camI));
  vec2 more = 0.5 * max(vec2(0.0), u_least - (hi - lo));
  lo -= more; hi += more;
  vec2 a = max(lo - 1.0, vec2(-2.0)), b = min(hi + 1.0, u_view + 2.0);
  gl_Position = vec4(mix(a, b, vec2(gl_VertexID & 1, gl_VertexID >> 1)) / u_view * 2.0 - 1.0, 0.0, 1.0);
  v_edge = vec4(lo, hi);
  v_color = vec4(lightOf(k, value), k.strength * u_alpha);
  v_frame = kind == 3 ? 1.0 : 0.0;
}`;
export const MARK_FS = HEAD + `
uniform float u_hair;                       // width of the frame around a thing, in pixels
flat in vec4 v_edge; flat in vec4 v_color; flat in float v_frame;
out vec4 color;
void main() {
  vec2 p = gl_FragCoord.xy, c = clamp(min(p + 0.5, v_edge.zw) - max(p - 0.5, v_edge.xy), 0.0, 1.0), d = min(p - v_edge.xy, v_edge.zw - p);
  float line = 1.0 - smoothstep(u_hair - 0.5, u_hair + 0.5, min(d.x, d.y));
  float a = c.x * c.y * v_color.a * mix(1.0, max(line, 0.12), v_frame);
  color = vec4(v_color.rgb * a, a);
}`;

/** The halo of the marks: the marks alone, small, blurred along one direction and then the other. */
export const HAZE_FS = HEAD + `
uniform sampler2D u_source; uniform vec2 u_dir; uniform float u_sigma;
in vec2 v_uv; out vec4 color;
void main() {
  vec3 sum = vec3(0.0); float weight = 0.0;
  for (int i = -6; i <= 6; i++) {
    float x = float(i) * 0.5 * u_sigma, w = exp(-0.5 * x * x / (u_sigma * u_sigma));
    sum += w * texture(u_source, v_uv + u_dir * x).rgb; weight += w;
  }
  color = vec4(sum / weight, 1.0);
}`;
export const HALO_FS = HEAD + `
uniform sampler2D u_source; uniform float u_gain; uniform vec2 u_view, u_whole;    // size of the picture, and of the halo at the same scale
out vec4 color;
void main() { color = vec4(texture(u_source, (gl_FragCoord.xy - 0.5 * u_view) / u_whole + 0.5).rgb * u_gain, 0.0); }`;
