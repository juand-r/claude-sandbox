// Which files of data/ lie together in one pack of a release (release.mjs).  A page on claude.ai may hold at most 512 files, the game has more than a thousand.
// Files that are needed together go into one pack: neighbouring regions, layers of materials, landmarks that stand near each other.
//
//   group(files, places) -> {packs: [{name, files}], alone: [files that are only loaded once and gain nothing in a pack]}
//   files: [{rel, bytes}];  places: {landmark: [east, north]}
const KB = 1024, sum = (l) => l.reduce((a, f) => a + f.bytes.length, 0);

// Squares of `size` regions a side; one with more than `cap` bytes is cut into four until it fits.
function squares(name, list, size, cap) {
  const cells = Map.groupBy(list, (f) => `${Math.floor(f.x / size) * size}_${Math.floor(f.y / size) * size}`);
  return [...cells].flatMap(([k, l]) => (size > 1 && sum(l) > cap ? squares(name, l, size / 2, cap) : [{ name: `${name}${size}_${k}`, files: l }]));
}

// One file after the other until a pack holds `cap` bytes.
function row(name, list, cap) {
  const packs = [];
  for (const f of list) { if (!packs.length || sum(packs.at(-1).files) + f.bytes.length > cap) packs.push({ name: `${name}_${packs.length}`, files: [] }); packs.at(-1).files.push(f); }
  return packs;
}

// Number of a place on a curve that keeps neighbours together (Z order in squares of 250 m).
function along([e, n]) {
  const x = Math.floor(e / 250) + 128, y = Math.floor(n / 250) + 128; let k = 0;
  for (let b = 0; b < 8; b++) k |= (x >> b & 1) << (2 * b) | (y >> b & 1) << (2 * b + 1);
  return k;
}

// The regions that are loaded before the title can be left, four in its picture and the one where the skating begins, lie in packs of their own, so that nothing else comes with them: one for each of the two workers of world/city.js, by its rule.
const FIRST = [[[0, 0], [-1, -1], [1, 0]], [[0, -1], [-1, 0]]];

export function group(files, places) {
  const left = new Set(files), one = (rel) => /\.bin$/.test(rel);
  const take = (re, more) => { const l = []; for (const f of left) { const m = re.exec(f.rel); if (m) { l.push({ ...f, ...more?.(m) }); left.delete(f); } } return l; };
  const at = (m) => ({ x: +m[1], y: +m[2] });
  const place = (m) => { const name = m[1].replace(/_0$/, ''), p = places[name]; if (!p) throw new Error(`No place is known for the landmark ${name}`); return { k: along(p) }; };
  const near = (l) => l.sort((a, b) => a.k - b.k || (a.rel < b.rel ? -1 : 1));
  const first = FIRST.map((l, i) => ({ name: `region_first_${i}`, files: l.flatMap(([x, y]) => take(new RegExp(`^data/city/r_${x}_${y}\\.bin$`))) })).filter((p) => p.files.length);
  const packs = [
    ...first,
    ...squares('region', take(/^data\/city\/r_(-?\d+)_(-?\d+)\.bin$/, at), 2, 2000 * KB),
    ...squares('near', take(/^data\/city\/n_(-?\d+)_(-?\d+)\.bin$/, at), 4, 2600 * KB),
    ...squares('land', take(/^data\/far\/g_(-?\d+)_(-?\d+)\.webp$/, at), 4, 900 * KB),
    ...row('detail', near(take(/^data\/sights\/(\w+_0)\.bin$/, place)), 1500 * KB),
    ...row('sight', near(take(/^data\/sights\/(?!far\.bin)(\w+)\.bin$/, place)), 1000 * KB),
    ...row('surface', take(/^data\/tex\/\w+_[ab]\.webp$/), 900 * KB),
  ];
  // the rest: folders with many small files are joined, large files keep their own pack
  for (const [dir, l] of Map.groupBy(left, (f) => f.rel.split('/').slice(1, -1).join('_'))) {
    const small = l.length > 12 ? l.filter((f) => f.bytes.length < 200 * KB) : [];
    packs.push(...row(dir, small, 700 * KB));
    for (const f of l) if (!small.includes(f) && one(f.rel)) packs.push({ name: `${dir}_${f.rel.split('/').at(-1).replace('.bin', '')}`, files: [f] });
    for (const f of small) left.delete(f);
  }
  const names = new Set(packs.map((p) => p.name)); if (names.size !== packs.length) throw new Error('Two packs have the same name');
  return { packs, alone: [...left].filter((f) => !one(f.rel)) };
}
