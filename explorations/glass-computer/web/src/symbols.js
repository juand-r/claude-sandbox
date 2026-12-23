// Logic symbols, drawn into a box from (-1, -0.6) to (1, 0.6), signal from left to right.

const bubble = (c, x) => { c.moveTo(x + 0.16, 0); c.arc(x + 0.08, 0, 0.08, 0, 7); };
const andBody = (c, y = 0, h = 0.5, x0 = -0.6, x1 = 0.1) => { c.moveTo(x1, y - h); c.lineTo(x0, y - h); c.lineTo(x0, y + h); c.lineTo(x1, y + h); c.ellipse(x1, y, h * 1.05, h, 0, Math.PI / 2, -Math.PI / 2, true); };
const orBody = (c) => {
  c.moveTo(-0.6, -0.5); c.quadraticCurveTo(0.2, -0.5, 0.58, 0); c.quadraticCurveTo(0.2, 0.5, -0.6, 0.5); c.quadraticCurveTo(-0.32, 0, -0.6, -0.5);
};
const triangle = (c) => { c.moveTo(-0.5, -0.45); c.lineTo(0.42, 0); c.lineTo(-0.5, 0.45); c.closePath(); };
const inputs = (c, n, x = -0.6, bend = 0) => { for (let i = 0; i < n; i++) { const y = n === 1 ? 0 : -0.32 + (0.64 * i) / (n - 1); c.moveTo(-1, y); c.lineTo(x + bend * (0.25 - y * y), y); } };
const out = (c, x) => { c.moveTo(x, 0); c.lineTo(1, 0); };
const box = (c, x0, y0, x1, y1) => { c.moveTo(x0, y0); c.lineTo(x1, y0); c.lineTo(x1, y1); c.lineTo(x0, y1); c.closePath(); };

const and = (n, not) => (c) => { andBody(c); inputs(c, n); if (not) bubble(c, 0.62); out(c, not ? 0.78 : 0.62); };
const or = (n, not) => (c) => { orBody(c); inputs(c, n, -0.6, 0.8); if (not) bubble(c, 0.58); out(c, not ? 0.74 : 0.58); };
const xor = (not) => (c) => { or(2, not)(c); c.moveTo(-0.74, -0.5); c.quadraticCurveTo(-0.46, 0, -0.74, 0.5); };
const not = (invert) => (c) => { triangle(c); inputs(c, 1, -0.5); if (invert) bubble(c, 0.42); out(c, invert ? 0.58 : 0.42); };
const complex = (second) => (c) => {                       // two small AND shapes into an OR shape with a bubble
  andBody(c, -0.28, 0.2, -0.72, -0.4);
  if (second) andBody(c, 0.28, 0.2, -0.72, -0.4); else { c.moveTo(-1, 0.28); c.lineTo(0.0, 0.28); }
  c.moveTo(-0.05, -0.42); c.quadraticCurveTo(0.4, -0.4, 0.62, 0); c.quadraticCurveTo(0.4, 0.4, -0.05, 0.42); c.quadraticCurveTo(0.12, 0, -0.05, -0.42);
  c.moveTo(-0.19, -0.28); c.lineTo(0.02, -0.28); if (second) { c.moveTo(-0.19, 0.28); c.lineTo(0.02, 0.28); }
  for (const y of second ? [-0.38, -0.18, 0.18, 0.38] : [-0.38, -0.18]) { c.moveTo(-1, y); c.lineTo(-0.72, y); }
  bubble(c, 0.62); out(c, 0.78);
};
const memory = (clock) => (c) => {
  box(c, -0.5, -0.55, 0.5, 0.55);
  c.moveTo(-1, -0.28); c.lineTo(-0.5, -0.28); c.moveTo(-1, 0.28); c.lineTo(-0.5, 0.28); c.moveTo(0.5, -0.28); c.lineTo(1, -0.28);
  if (clock) { c.moveTo(-0.5, 0.14); c.lineTo(-0.28, 0.28); c.lineTo(-0.5, 0.42); }
};

const SYMBOLS = {
  INV: not(true), INV4: not(true), BUF4: not(false), NAND2: and(2, true), NAND3: and(3, true), NAND4: and(4, true), AND2: and(2, false),
  NOR2: or(2, true), NOR3: or(3, true), OR2: or(2, false), XOR2: xor(false), XNOR2: xor(true), AOI21: complex(false), AOI22: complex(true), OAI21: complex(false),
  MUX2: (c) => { c.moveTo(-0.35, -0.6); c.lineTo(0.35, -0.32); c.lineTo(0.35, 0.32); c.lineTo(-0.35, 0.6); c.closePath(); c.moveTo(-1, -0.28); c.lineTo(-0.35, -0.28); c.moveTo(-1, 0.28); c.lineTo(-0.35, 0.28); out(c, 0.35); c.moveTo(0, 0.46); c.lineTo(0, 0.75); },
  DFF: memory(true), LAT: memory(false),
  REGBIT: (c) => {                                          // two inverters in a ring
    c.moveTo(-0.3, -0.5); c.lineTo(0.2, -0.28); c.lineTo(-0.3, -0.06); c.closePath(); c.moveTo(0.36, -0.28); c.arc(0.28, -0.28, 0.08, 0, 7);
    c.moveTo(0.3, 0.06); c.lineTo(-0.2, 0.28); c.lineTo(0.3, 0.5); c.closePath(); c.moveTo(-0.2, 0.28); c.arc(-0.28, 0.28, 0.08, 0, 7);
    c.moveTo(0.36, -0.28); c.lineTo(0.65, -0.28); c.lineTo(0.65, 0.28); c.lineTo(0.3, 0.28); c.moveTo(-0.36, 0.28); c.lineTo(-0.65, 0.28); c.lineTo(-0.65, -0.28); c.lineTo(-0.3, -0.28);
  },
  LOAD: (c) => { c.moveTo(0, -0.6); c.lineTo(0, -0.38); for (let i = 0; i < 5; i++) c.lineTo(i % 2 ? -0.16 : 0.16, -0.3 + i * 0.14); c.lineTo(0, 0.38); c.lineTo(0, 0.6); c.moveTo(-0.25, -0.6); c.lineTo(0.25, -0.6); },
};

/** Strokes the symbol of a gate, centred at (x, y), `size` pixels from the middle to its end. */
export function strokeSymbol(c, type, x, y, size) {
  const draw = SYMBOLS[type];
  if (!draw) throw new Error(`No symbol for ${type}`);
  c.save();
  c.translate(x, y);
  c.scale(size, size);
  c.beginPath();
  draw(c);
  c.restore();                                              // so that the line width is in pixels
  c.stroke();
}
