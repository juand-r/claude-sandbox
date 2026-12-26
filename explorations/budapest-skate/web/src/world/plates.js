// Number plates: every car has its own number, three letters and three digits, written by the shader on faces with the pattern "number" (pipeline/props/cars.py: number_plate).
//
// A program that draws cars defines PLATE_NUMBER (uint, the same in every picture for the same car) and has PLATE_GLSL before MODEL_MAIN of models.js.
// Texture coordinates of such a face: u counts the seven signs, v runs from 0 at the foot of the letters to 1.6 at their top; one unit of v is the width of a letter.
const LINES = [                                                    // strokes of which all signs are made, in a field of 1 x 1.6
  [0.15, 1.6, 0.85, 1.6], [1, 1.45, 1, 0.85], [1, 0.75, 1, 0.15], [0.15, 0, 0.85, 0], [0, 0.75, 0, 0.15], [0, 1.45, 0, 0.85], [0.1, 0.8, 0.5, 0.8], [0.5, 0.8, 0.9, 0.8],
  [0.05, 1.55, 0.5, 0.8], [0.95, 1.55, 0.5, 0.8], [0.5, 0.8, 0.05, 0.05], [0.5, 0.8, 0.95, 0.05], [0.5, 1.6, 0.5, 0.8], [0.5, 0.8, 0.5, 0],
];
const DIGITS = [[0, 1, 2, 3, 4, 5], [12, 13], [0, 1, 6, 7, 4, 3], [0, 1, 7, 6, 2, 3], [5, 6, 7, 1, 2], [0, 5, 6, 7, 2, 3], [0, 5, 4, 3, 2, 6, 7], [0, 9, 13], [0, 1, 2, 3, 4, 5, 6, 7], [0, 5, 1, 6, 7, 2, 3]];
const LETTERS = {                                                  // no vowels, so that no words come out
  C: [0, 5, 4, 3], F: [0, 5, 4, 6], G: [0, 5, 4, 3, 2, 7], H: [5, 4, 6, 7, 1, 2], J: [1, 2, 3, 4], K: [5, 4, 6, 9, 11], L: [5, 4, 3], M: [5, 4, 8, 9, 1, 2], N: [5, 4, 8, 11, 1, 2], P: [0, 5, 4, 1, 6, 7],
  R: [0, 5, 4, 1, 6, 7, 11], S: [0, 5, 6, 7, 2, 3], T: [0, 12, 13], W: [5, 4, 10, 11, 1, 2], X: [8, 9, 10, 11], Y: [8, 9, 13], Z: [0, 9, 10, 3],
};
const mask = (lines) => lines.reduce((s, i) => s | 1 << i, 0), GLYPHS = [...DIGITS, ...Object.values(LETTERS)].map(mask), COUNT = Object.keys(LETTERS).length;
const WIDE = (0.0625 / 0.046).toFixed(4);                          // a sign with its gap, in widths of a letter (step / size in number_plate)
const THICK = 0.12;                                                // half the width of a stroke

export const PLATE_GLSL = `
const vec4 LINES[${LINES.length}] = vec4[](${LINES.map((l) => `vec4(${l.map((v) => v.toFixed(2)).join(', ')})`).join(', ')});
const int GLYPHS[${GLYPHS.length}] = int[](${GLYPHS.join(', ')});
float plateInk(vec2 uv, uint number, float px) {
  int place = clamp(int(uv.x), 0, 6); uint n = number; n ^= n >> 15; n *= 2246822519u; n ^= n >> 13; n *= 3266489917u; n ^= n >> 16;      // neighbours in number are far apart in what they show
  const uint DIV[7] = uint[](1u, ${COUNT}u, ${COUNT ** 2}u, 1u, ${COUNT ** 3}u, ${COUNT ** 3 * 10}u, ${COUNT ** 3 * 100}u); int which = int(n / DIV[place]);
  int glyph = place == 3 ? 192 : place < 3 ? GLYPHS[10 + which % ${COUNT}] : GLYPHS[which % 10];                                           // 192: the two lines of the hyphen
  vec2 p = vec2(fract(uv.x) * ${WIDE} - ${((0.0625 / 0.046 - 1) / 2).toFixed(4)}, uv.y); float d = 9.0;
  for (int i = 0; i < ${LINES.length}; i++) if ((glyph >> i & 1) == 1) { vec4 l = LINES[i]; vec2 a = p - l.xy, b = l.zw - l.xy; d = min(d, length(a - b * saturate(dot(a, b) / dot(b, b)))); }
  float field = step(0.0, uv.x) * step(uv.x, 7.0); return field * mix(smoothstep(${THICK} + px * 0.6, ${THICK} - px * 0.6, d), step(-0.1, uv.y) * step(uv.y, 1.7) * 0.32, saturate(px * 2.5 - 0.6));    // too small to read: an even grey
}
`;
