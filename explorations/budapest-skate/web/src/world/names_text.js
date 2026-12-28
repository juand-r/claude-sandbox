// Where each letter of a sign stands.  Pure arithmetic, no graphics: tests/names_text.test.mjs.
// A sign is a record of 14 words of 16 bits (pipeline/pack_names.py); the letters are glyphs of glyphs.bin (pipeline/names_glyphs.py).
export const COLUMNS = 14;
export const FORM = { panel: 0, lightbox: 1, letters: 2, wood: 3, awning: 4, valance: 5, blade: 6, cross: 7, plate: 8, street: 9, number: 10, stop: 11, oval: 12 };        // as in pipeline/names_rules.py
export const FONT = { plain: 0, narrow: 1, serif: 2, script: 3, heavy: 4, plate: 5, deco: 6, icon: 7 };
const CAPS = 1;
export const HANGING = 2, DARK = 4;                                  // flags: capital letters; fixed to a post and not to a wall; single letters in the darker colour
export const VALANCE = 0.24;                                         // hanging strip of an awning (OWN_VALANCE in pack_names.py)
const MARGIN = 0.05;                                                  // share of the height above and below the ink
const NARROWEST = 0.72;                                              // how far the letters of a street name are pressed together

export class Letters {
  constructor(meta, rec) {
    this.meta = meta; this.rec = rec;
    this.faces = meta.faces.map((f) => ({ ...f, at: new Map([...f.chars].map((c, i) => [c, f.first + i])), kern: f.kern ?? {} }));
  }
  glyph(face, c) { const k = this.faces[face].at.get(c); if (k === undefined) throw new Error(`the typeface ${this.faces[face].name} has no glyph "${c}"`); return k; }
  advance(k) { return this.rec[k * 7 + 6] / 1000; }
  width(face, text, track = 0) {                                     // in em
    const { at, kern } = this.faces[face]; let w = 0, last = '';
    for (const c of text) { w += this.advance(at.get(c) ?? this.glyph(face, c)) + (kern[last + c] ?? 0) + (last ? track : 0); last = c; }
    return w;
  }
  extent(face, text) {                                               // lowest and highest ink from the base line, in em: accents and tails need room
    const { at } = this.faces[face], { em, pad } = this.meta; let low = 0, high = 0;
    for (const c of text) if (c !== ' ') { const g = at.get(c) * 7, top = this.rec[g + 5] / 1000 - pad / em; high = Math.max(high, top); low = Math.min(low, top - (this.rec[g + 3] - 2 * pad) / em); }
    return [low, high];
  }
  // Puts a line of text; x: its left end, y: its base line, in metres.
  line(face, text, x, y, size, squeeze, track, put) {
    const { at, kern } = this.faces[face]; let last = '';
    for (const c of text) { const k = at.get(c); x += ((kern[last + c] ?? 0) + (last ? track : 0)) * size * squeeze; if (c !== ' ') put(k, x, y, size); x += this.advance(k) * size * squeeze; last = c; }
    return x;
  }
}

export function split(text) {                                         // the best place to break a text into two lines of about the same length
  let best = null;
  for (let i = 1; i < text.length - 1; i++) if (text[i] === ' ') { const a = text.slice(0, i).replace(/ [–-]$/, ''), b = text.slice(i + 1).replace(/^[–-] /, ''), l = Math.max(a.length, b.length); if (!best || l < best[2]) best = [a, b, l]; }
  return best && [best[0], best[1]];
}

export function wrap(text, longest) {
  const out = ['']; for (const w of text.split(' ')) { const l = out[out.length - 1]; if (l && l.length + 1 + w.length > longest) out.push(w); else out[out.length - 1] = l ? l + ' ' + w : w; }
  return out;
}

// record r (Uint16Array) at o.  words: list of the city.  put(glyph, x, y, size): x to the right and y upwards from the middle of the board, base line of the glyph.  -> how much the letters are pressed together
export function lettering(L, words, r, o, put) {
  const W = r[o + 5] / 100, H = r[o + 6] / 100, form = r[o + 7] & 15, flags = r[o + 7] >> 8, seed = r[o + 11] >> 8;
  const face = r[o + 7] >> 4 & 7, caps = flags & CAPS, up = (t) => (caps && face !== FONT.icon ? t.toUpperCase() : t), text = up(words[r[o + 8]]), sub = words[r[o + 9]], third = words[r[o + 10]], cap = L.faces[face].cap;
  if (!text) return 1;
  const icon = (name) => L.glyph(FONT.icon, name);
  const settle = (f, t, y, size) => { const [low, high] = L.extent(f, t), half = H * (0.5 - MARGIN), s = Math.min(size, 2 * half / (high - low)); return [Math.max(-half - low * s, Math.min(half - high * s, y)), s]; };                    // moves and shrinks a line until its accents and tails lie on the board
  const row = (f, t, y, size, sq = 1, track = 0) => { const [v, s] = settle(f, t, y, size); L.line(f, t, -L.width(f, t, track) * s * sq / 2, v, s, sq, track, put); };           // in the middle
  if (form === FORM.cross) { const s = W / 0.68; put(icon('cross'), -0.5 * s, -0.5 * s, s); return 1; }
  if (form === FORM.blade && face === FONT.icon) {
    const k = icon(text), w = L.advance(k), s = Math.min(0.66 * W / w, 0.62 * H), low = sub ? 0.1 * H : 0; put(k, -w * s / 2, -0.36 * s + low, s);
    if (sub) { const w2 = L.width(FONT.plain, sub), z = Math.min(0.86 * W / w2, 0.17 * H / L.faces[FONT.plain].cap); row(FONT.plain, sub, -H / 2 + 0.11 * H, z); }
    return 1;
  }
  if (form === FORM.blade && H > 1.2) {                                // letters below each other
    const list = [...text.replace(/[ –-]+/g, '')], step = (H - 0.16) / list.length, s = Math.min(step * 0.8 / cap, 0.68 * W / Math.max(...list.map((c) => L.width(face, c))));
    list.forEach((c, i) => row(face, c, H / 2 - 0.08 - (i + 0.5) * step - cap * s / 2, s)); return 1;
  }
  if (form === FORM.street) {
    const wide = W - 0.07, d = L.width(face, text), s = Math.min(0.315 * H / cap, wide / (d * NARROWEST)), sq = Math.min(1, wide / (d * s)), t = Math.min(0.135 * H / cap, wide * 0.95 / (L.width(face, sub) * sq));
    row(face, text, H * (third ? -0.13 : -0.17), s, sq); row(face, sub, H * 0.265, t, sq);
    const low = -0.38 * H, z = 0.14 * H / cap, cut = third.search(/[<>]/);
    if (cut > 0) {
      const a = third.slice(0, cut), b = third.slice(cut + 1), k = icon(third[cut] === '>' ? 'arrow' : 'back'), q = z * 1.05, wa = L.width(face, a) * z * sq, wk = L.advance(k) * q * sq, g = z * 0.35, x = -wk / 2;
      put(k, x, low - 0.03 * z, q); L.line(face, a, x - g - wa, low, z, sq, 0, put); L.line(face, b, x + wk + g, low, z, sq, 0, put);
    } else if (third) row(face, third, low, z, sq);
    else { const k = icon('ornament'), q = z * 1.25; put(k, -L.advance(k) * q * sq / 2, low - 0.04 * z, q); }
    return sq;
  }
  if (form === FORM.number) {
    const s = Math.min((sub ? 0.42 : 0.56) * H / cap, 0.8 * W / L.width(face, text)); row(face, text, (sub ? -0.09 * H : 0) - cap * s / 2, s);
    if (sub) row(face, sub, 0.24 * H, Math.min(0.12 * H / cap, 0.86 * W / L.width(face, sub)));
    return 1;
  }
  if (form === FORM.plate) {
    const lines = wrap(text, text.length > 40 ? 26 : 20).slice(0, 4), s = Math.min(0.052 / cap, 0.84 * W / Math.max(...lines.map((l) => L.width(face, l))), 0.62 * H / (lines.length * cap * 1.75)), step = cap * s * 1.75, all = lines.length * step + (sub ? step * 0.9 : 0);
    lines.forEach((l, i) => row(face, l, all / 2 - (i + 0.5) * step - cap * s / 2, s));
    if (sub) { const z = Math.min(s * 0.62, 0.8 * W / L.width(FONT.plain, sub)); row(FONT.plain, sub, -all / 2 + step * 0.12, z); }
    return 1;
  }
  if (form === FORM.valance || form === FORM.awning) {
    const h = form === FORM.awning ? VALANCE : H, y = form === FORM.awning ? -H / 2 + h / 2 : 0, s = Math.min(0.5 * h / cap, 0.9 * W / L.width(face, text)); row(face, text, y - cap * s / 2, s, 1, 0); return 1;
  }
  if (form === FORM.oval) {                                          // the name in a slight arch, up to two smaller lines below it
    const half = 0.37 * W, s = Math.min(2 * half / L.width(face, text, 0.03), 0.2 * H / cap), wide = L.width(face, text, 0.03) * s / 2;
    L.line(face, text, -wide, -0.03 * H, s, 1, 0.03, (k, x, y, size) => put(k, x, y + 0.05 * H * (1 - ((x + L.advance(k) * size / 2) / wide) ** 2), size));
    [[sub, 0.27, 0.05, -0.17], [third, 0.2, 0.04, -0.25]].forEach(([t, w, h, y]) => { if (t) { const z = Math.min(2 * w * W / L.width(face, t, 0.12), h * H / cap); L.line(face, t, -L.width(face, t, 0.12) * z / 2, y * H, z, 1, 0.12, put); } });
    return 1;
  }
  if (form === FORM.stop) {
    const lines = L.width(face, text) * 0.36 * H / cap > W * 0.94 && split(text) || [text], s = Math.min((lines.length > 1 ? 0.3 : 0.42) * H / cap, 0.94 * W / Math.max(...lines.map((l) => L.width(face, l)))), step = cap * s * 1.5;
    lines.forEach((l, i) => row(face, l, ((lines.length - 1) / 2 - i) * step - cap * s / 2, s)); return 1;
  }
  // ---- boards above the windows ----
  const edge = form === FORM.wood ? 0.1 : form === FORM.letters ? 0.1 + 0.12 * H : 0.05 + 0.08 * H, room = Math.max(W - 2 * edge, 0.3 * W), tall = form === FORM.letters ? 0.74 : form === FORM.wood ? 0.46 : 0.46 + 0.12 * (seed & 7) / 7, track = caps && face !== FONT.script ? 0.02 + 0.05 * (seed >> 3 & 3) : 0;
  const goal = tall * H / cap, w1 = L.width(face, text, track), s1 = Math.min(goal, room / w1), two = s1 < goal * 0.62 && split(text);
  if (two) {
    const [[low1, high1], [low2, high2]] = two.map((t) => L.extent(face, t)), half = H * (0.5 - MARGIN), apart = Math.max(1.42 * cap, high2 - low1 + 0.12 * cap);     // from base line to base line, in em: no accent touches the line above it
    const s2 = Math.min(0.31 * H / cap, room / Math.max(L.width(face, two[0], track), L.width(face, two[1], track)), 2 * half / (high1 + apart - low2)), y = Math.min(half - high1 * s2, Math.max(0.09 * H, (apart - low2) * s2 - half));
    if (s2 > s1 * 1.12) { row(face, two[0], y, s2, 1, track); row(face, two[1], y - apart * s2, s2, 1, track); return 1; }
  }
  if (sub) {                                                         // the word of the shop beside the name, or below it
    const f = face === FONT.script || face === FONT.deco ? FONT.plain : face, t = sub, c = L.faces[f].cap, z = s1 * cap * 0.46 / c, w2 = L.width(f, t, 0.06) * z, gap = Math.max(0.18, 0.7 * s1);
    if (w1 * s1 + gap + w2 < room) { const x = -(w1 * s1 + gap + w2) / 2, [y, s] = settle(face, text, -cap * s1 / 2, s1); L.line(face, text, x, y, s, 1, track, put); L.line(f, t, x + w1 * s1 + gap, y, z, 1, 0.06, put); return 1; }
    if (H > 0.52) { const m = Math.min(0.42 * H / cap, s1), q = Math.min(0.15 * H / c, room / L.width(f, t, 0.1)); row(face, text, -0.04 * H, m, 1, track); row(f, t, -0.33 * H, q, 1, 0.1); return 1; }
  }
  row(face, text, -cap * s1 / 2, s1, 1, track);
  return 1;
}
