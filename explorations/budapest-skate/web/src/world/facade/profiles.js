// Mouldings that run along a wall.  The near mesh draws them as geometry, the wall shader as bands with the same height, overhang and shadow.
// points: [out, up] as shares of the overhang and of the height, from the lower edge at the wall to the upper edge at the wall
export const CORNICES = [
  { name: 'none', out: 0, points: [], simple: [] },
  { name: 'classic', out: 0.95, points: [[0, 0], [0.1, 0.02], [0.1, 0.16], [0.24, 0.3], [0.3, 0.42], [0.78, 0.46], [0.82, 0.6], [0.82, 0.74], [0.94, 0.88], [1, 0.93], [1, 1], [0, 1.06]], simple: [[0, 0.1], [0.8, 0.45], [1, 1], [0, 1.06]], brackets: 0.55 },
  { name: 'simple', out: 0.7, points: [[0, 0], [0.25, 0.05], [0.4, 0.4], [0.9, 0.55], [1, 0.8], [1, 1], [0, 1.05]], simple: [[0, 0.05], [0.9, 0.5], [1, 1], [0, 1.05]] },
  { name: 'slab', out: 1.6, points: [[0, 0.4], [1, 0.45], [1, 1], [0, 1.02]], simple: [[0, 0.4], [1, 0.45], [1, 1], [0, 1.02]] },      // flat concrete slab of the 1930s
  { name: 'eaves', out: 1.8, points: [[0, 0.5], [0.96, 0.62], [1, 0.62], [1, 1], [0, 1.05]], simple: [[0, 0.5], [1, 0.62], [1, 1], [0, 1.05]] },   // wooden eaves of small houses
];
export const COURSE = { height: 0.24, out: 0.11, points: [[0, 0], [0.45, 0.1], [0.55, 0.45], [1, 0.6], [1, 0.9], [0, 1.1]], simple: [[0, 0], [1, 0.55], [1, 0.9], [0, 1.1]] };
export const COURSES = { first: 1, every: 2, last: 4 };              // bits of `courses`: above the ground floor, at every floor, below the last storey
export const GALLERY = { depth: 1.1, thick: 0.16, rail: 1.0 };       // access gallery in a courtyard ("gang")
export const PIPE = { r: 0.055, out: 0.1, at: 0.22 };                // downpipe: radius, distance of its middle from the wall and from the end of the wall

// Heights of the string courses of a house above floor 0.
export function courseLevels(house) {
  const out = [], { courses, levels, groundH, floorH } = house;
  for (let j = 1; j < levels; j++) if (courses & COURSES.every || (j === 1 && courses & COURSES.first) || (j === levels - 1 && levels > 2 && courses & COURSES.last)) out.push(groundH + (j - 1) * floorH);
  return out;
}
const f = (x) => x.toFixed(4);
export const PROFILES_GLSL = `
const float CORNICE_OUT[${CORNICES.length}] = float[](${CORNICES.map((c) => f(c.out)).join(', ')});
#define COURSE_H ${f(COURSE.height)}
#define COURSE_OUT ${f(COURSE.out)}
#define GALLERY_DEPTH ${f(GALLERY.depth)}
#define GALLERY_THICK ${f(GALLERY.thick)}
`;
