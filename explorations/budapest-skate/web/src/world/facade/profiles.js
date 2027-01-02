// Mouldings that run along a wall.  The near mesh draws them as geometry, the wall shader as bands with the same height, overhang and shadow.
// points: [out, up] as shares of the overhang and of the height, from the lower edge at the wall to the upper edge at the wall
export const CORNICES = [
  { name: 'none', out: 0, points: [], simple: [] },
  // lower moulding, ground of the dentils, back wall between the brackets, hanging plate, gutter moulding (0.76 m high and 0.73 m out on an eclectic house)
  { name: 'classic', out: 0.96, points: [[0, 0], [0.07, 0.01], [0.11, 0.06], [0.11, 0.115], [0.12, 0.12], [0.12, 0.235], [0.2, 0.25], [0.2, 0.6], [0.83, 0.605], [0.85, 0.625], [0.85, 0.77], [0.89, 0.8], [0.93, 0.88], [1, 0.93], [1, 1], [0, 1.06]],
    simple: [[0, 0.02], [0.18, 0.24], [0.2, 0.6], [0.85, 0.61], [0.87, 0.78], [1, 0.95], [0, 1.06]],
    dentils: { every: 0.18, width: 0.1, from: 0.125, to: 0.232, back: 0.12, out: 0.19 }, brackets: { every: 0.75, width: 0.2, from: 0.27, to: 0.6, back: 0.2, out: 0.76 } },
  { name: 'simple', out: 0.7, points: [[0, 0], [0.25, 0.05], [0.4, 0.4], [0.9, 0.55], [1, 0.8], [1, 1], [0, 1.05]], simple: [[0, 0.05], [0.9, 0.5], [1, 1], [0, 1.05]] },
  { name: 'slab', out: 1.6, points: [[0, 0.4], [1, 0.45], [1, 1], [0, 1.02]], simple: [[0, 0.4], [1, 0.45], [1, 1], [0, 1.02]] },      // flat concrete slab of the 1930s
  { name: 'eaves', out: 1.8, points: [[0, 0.5], [0.96, 0.62], [1, 0.62], [1, 1], [0, 1.05]], simple: [[0, 0.5], [1, 0.62], [1, 1], [0, 1.05]] },   // wooden eaves of small houses
];
export const COURSE = { height: 0.24, out: 0.11, points: [[0, 0], [0.45, 0.1], [0.55, 0.45], [1, 0.6], [1, 0.9], [0, 1.1]], simple: [[0, 0], [1, 0.55], [1, 0.9], [0, 1.1]] };
export const COURSES = { first: 1, every: 2, last: 4 };              // bits of `courses`: above the ground floor, at every floor, below the last storey
export const GALLERY = { depth: 1.1, thick: 0.16, rail: 1.0, bracket: 2.2 };     // access gallery in a courtyard ("gang"); bracket: distance of the brackets that carry it
export const PARAPETS = [null,                                       // above the cornice, by the field `parapet`
  { name: 'balustrade', height: 0.95, out: 0.12, open: true, foot: 0.16, rail: 0.14, every: 0.26, post: 3.2 }, { name: 'solid', height: 0.9, out: 0.1 },
  // Art Nouveau: a low wall and in the middle of the front a curved gable.  outline: right half, [share of half the width, share of the height]
  { name: 'gable', height: 0.35, out: 0.1, gable: { height: 3, width: 6, deep: 0.3, outline: [[0, 1], [0.16, 0.985], [0.32, 0.92], [0.46, 0.78], [0.56, 0.6], [0.66, 0.46], [0.8, 0.39], [0.93, 0.34], [1, 0.2], [1, 0]] } },
  { name: 'panel', height: 0.9, out: 0.08 }];
// Balcony before several windows (LONG in designed.js): how far it stands out, its slab, two consoles for each axis (distance of each from the middle of the axis, share of its width), height of the parapet; balusters as above the cornice
export const LONG_BALCONY = { out: 0.95, thick: 0.17, console: { at: 0.3, width: 0.24, high: 0.55, out: 0.8 }, high: 1.0, foot: 0.12, rail: 0.11, every: 0.24, post: 0.26, wall: 0.12, iron: 'rings' };
// Colour of the cap of a turret (pipeline/facade_crowns.py) by its covering; the roof below it has the colour of the house
export const CAP_COLOURS = { metal_green: [0.2, 0.33, 0.27], metal_grey: [0.27, 0.28, 0.29], metal_red: [0.24, 0.08, 0.05], slate: [0.08, 0.085, 0.095], tile_red: [0.33, 0.13, 0.07], tile_brown: [0.2, 0.11, 0.07] };
export const AWNING = { low: 2.6, height: 0.9, out: 1.2, valance: 0.22 };     // of a shop: height of the front edge, rise to the wall, reach, hanging strip; which shops have one stands in the table of fronts (layout.js)
export const PIPE = { r: 0.055, out: 0.1, at: 0.22, iron: 1.6 };     // downpipe: radius, distance of its middle from the wall and from the end of the wall, height of the part of cast iron

// Heights of the string courses of a house above floor 0.
export function courseLevels(house) {
  const out = [], { courses, levels, groundH, floorH } = house;
  for (let j = 1; j < levels; j++) if (courses & COURSES.every || (j === 1 && courses & COURSES.first) || (j === levels - 1 && levels > 2 && courses & COURSES.last)) out.push(groundH + (j - 1) * floorH);
  return out;
}
const f = (x) => x.toFixed(4), { dentils: D, brackets: B } = CORNICES[1];
export const PROFILES_GLSL = `
const float CORNICE_OUT[${CORNICES.length}] = float[](${CORNICES.map((c) => f(c.out)).join(', ')});
#define COURSE_H ${f(COURSE.height)}
#define COURSE_OUT ${f(COURSE.out)}
#define GALLERY_DEPTH ${f(GALLERY.depth)}
#define GALLERY_THICK ${f(GALLERY.thick)}
#define DENTIL_EVERY ${f(D.every)}
#define DENTIL_W ${f(D.width)}
#define DENTIL_FROM ${f(D.from)}
#define DENTIL_TO ${f(D.to)}
#define BRACKET_EVERY ${f(B.every)}
#define BRACKET_W ${f(B.width)}
#define BRACKET_FROM ${f(B.from)}
#define BRACKET_TO ${f(B.to)}
`;
