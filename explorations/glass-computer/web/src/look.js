// How the chip looks: colours, and which layers are visible at which zoom.
//
// The model is a photograph of a die through a microscope: dark oxide, metals in
// muted interference colours, and only the screen giving off light of its own. A
// wire keeps the hue of its layer; its brightness tells its value (bright = one).
// Going in means focusing deeper: upper layers go soft and transparent.

/** sRGB hex to linear light. */
export function linear(hex) {
  const v = parseInt(hex.slice(1), 16);
  return [v >> 16, (v >> 8) & 255, v & 255].map((c) => { c /= 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
}

/** Piecewise linear in log(z): points are [z, value], z rising. */
export function curve(points) {
  const p = points.map(([z, v]) => [Math.log(z), v]);
  return (z) => {
    const t = Math.log(z);
    if (t <= p[0][0]) return p[0][1];
    for (let i = 1; i < p.length; i++) if (t <= p[i][0]) return p[i - 1][1] + ((p[i][1] - p[i - 1][1]) * (t - p[i - 1][0])) / (p[i][0] - p[i - 1][0]);
    return p.at(-1)[1];
  };
}

export const fade = (z, from, to) => { const t = Math.min(1, Math.max(0, Math.log(z / from) / Math.log(to / from))); return t * t * (3 - 2 * t); };

// Per layer: colour of a wire at zero and at one; opacity over zoom; blur in
// pixels over zoom; thickness, which sets how far its shadow falls.
const layer = (low, high, alpha, { soft = [[1, 0]], glass = [[1, 0]], raise = 0, metal = false } = {}) =>
  ({ low: linear(low), high: linear(high), alpha: curve(alpha), soft: curve(soft), glass: curve(glass), raise, metal });

export const LAYERS = {
  nwell: layer("#1b2029", "#1b2029", [[0.25, 0], [0.5, 0.85]]),
  ndiff: layer("#2c5146", "#8fe0bd", [[0.3, 0], [0.6, 1]]),
  pdiff: layer("#6a4426", "#f2bd86", [[0.3, 0], [0.6, 1]]),
  ntap: layer("#5a4326", "#8a6a3c", [[0.8, 0], [1.5, 1]]),
  ptap: layer("#27453c", "#27453c", [[0.8, 0], [1.5, 1]]),
  poly: layer("#7a2636", "#ff8d86", [[0.3, 0], [0.6, 1]], { raise: 0.5 }),
  cont: layer("#0b0a0c", "#fff3df", [[1.2, 0], [2.4, 1]]),
  m1: layer("#36455f", "#b4cdfa", [[0.2, 0], [0.4, 1], [10, 1], [28, 0.62]], { raise: 1, metal: true }),
  v1: layer("#0d1016", "#e8f0ff", [[1.2, 0], [2.4, 1], [10, 0.9], [28, 0.25]]),
  m2: layer("#6a3f2c", "#ffc394", [[3.6, 1], [9, 0.62], [30, 0.35]], { soft: [[8, 0], [40, 2]], glass: [[3.6, 0], [8, 1]], raise: 1.4, metal: true }),
  v2: layer("#1a0f0a", "#fff0e0", [[1.2, 0], [2.4, 1], [5, 0.8], [12, 0.1]]),
  m3: layer("#5f4a30", "#ffdd9c", [[0.09, 0.6], [0.4, 1], [2, 1], [6, 0.45], [20, 0.25]], { soft: [[4, 0], [25, 3]], glass: [[2, 0], [5, 1]], raise: 1.8, metal: true }),
  v3: layer("#15130a", "#fffbe6", [[1.2, 0], [2.4, 0.8], [6, 0]]),
  m4: layer("#474360", "#d6ccf7", [[0.09, 0.6], [0.4, 1], [1.5, 1], [5, 0.32], [20, 0.14]], { soft: [[3, 0], [20, 5]], glass: [[1.5, 0], [4, 1]], raise: 2.2, metal: true }),
  v4: layer("#100e16", "#f6f0ff", [[1.2, 0], [2.4, 0.7], [5, 0]]),
  m5: layer("#7d6c52", "#ffe6bd", [[1.5, 1], [5, 0.3], [20, 0.12]], { soft: [[3, 0], [20, 7]], glass: [[1.5, 0], [4, 1]], raise: 2.8, metal: true }),
};

// How much brighter a wire is that stays high. Seen from further away the steady ones
// step back, so that the screen and what changes are the brightest things.
export const steady = curve([[0.08, 0.2], [0.3, 0.3], [2, 0.5], [6, 1]]);
export const glint = curve([[0.08, 0.8], [0.5, 0.6], [3, 0.9]]);
// Seen from far the ones of a memory stand out more than their shapes alone would make
// them, as they do in photographs of dies: the program becomes visible as a texture.
export const etch = { ram: curve([[0.07, 0.9], [0.3, 0.5], [0.9, 0]]), rom: curve([[0.07, 1.5], [0.4, 0.7], [1.6, 0]]) };

// Iridescence: how strongly each kind of block splits light, and its phase.
export const FILM = { logic: [0.55, 0.93], ram_cell: [0.8, 0.02], ram_dec: [0.6, 0.5], ram_driver: [0.6, 0.55], ram_column: [0.6, 0.2], rom_cell: [0.85, 0.72], rom_dec: [0.8, 0.16], rom_foot: [0.6, 0.4], rom_head: [0.6, 0.4], block: [0.5, 0.3] };
export const filmAt = curve([[0.12, 1], [0.8, 0.55], [2.5, 0]]);

export const GROUND = linear("#0a090c");            // what lies under and around everything

// The two stripes of a pixel. Together they give a warm white.
export const TEAL = [0.015, 0.53, 0.59], AMBER = [1.0, 0.45, 0.12];
/** How long the picture is exposed: from far for the screen, near by for the metals. */
export const exposure = curve([[0.1, 2.2], [0.45, 1.3], [2.5, 1.25], [10, 1.6]]);

export const PAD = linear("#a39a8c"), PAD_LIT = linear("#ffce93");
export const PLATE = linear("#1a171e");             // a stripe that is off

// Opacity of the stripes: solid seen whole, then more and more like glass.
export const plateAlpha = curve([[1.1, 1], [3.2, 0.22], [12, 0.08], [40, 0.05]]);

// From this zoom on the memory blocks are drawn from their rectangles instead of
// from textures; between the two values both are shown.
export const CELLS_NEAR = [1.6, 2.4];
// The cells of the program are only 8 wide. So there the upper layers turn to glass
// earlier than elsewhere, as if the zoom were larger by this factor.
export const ROM_FOCUS = 2;

// The chip without colour: brightness times this, a cool and rather dark print, so that one
// wire in colour is found at once.
export const SILVER = [0.40, 0.42, 0.45];
export const silverAt = curve([[0.15, 1], [1.5, 0.72]]);      // the same by zoom: near by the wires fill the window, so the print is darker
export const SCREEN_IN_GREY = 0.45;                 // the light of the screen then, so that it does not outshine what is marked

// Marks (marks.js). Sizes in pixels of the page; [a, b]: a while hardly anything is marked, b when the chip is full of marks.
export const MARK = {
  low: curve([[0.12, 0.5], [0.8, 0.22]]),          // light of a marked wire that is low, against one that is high; from far away it has to be found first of all
  least: 1.6,                                      // no marked wire is drawn thinner than this
  spot: 2.8,                                       // radius of the dot on a thing that would be smaller than the dot
  halo: [3.5, 3], most: [0.17, 0.05], glow: curve([[0.12, 1], [0.8, 0]]),      // radius; how bright a field full of marks would be; that by zoom
  hair: 1.4, tone: 0.5, lift: 1.5, toneFrom: 0.2,  // frame of a thing; how strongly its inside is toned, and how much brighter that is than the print; from which zoom on
  many: 20000, ownColour: [0.6, 1.1],              // with more pieces than that, wires are no longer drawn twice once they are wide enough in their own layer
  overNets: curve([[0.8, 1], [3, 0.35]]), overBlocks: curve([[1.8, 1], [4, 0.35]]),   // how strongly wires show through what lies above them
  smallFrom: 0.5,                                  // zoom from which contacts are drawn too
};
