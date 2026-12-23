// Loads region files off the main thread and turns them into arrays that go to the graphics chip unchanged.
import { load } from '../core/container.js';
import { placeTrees } from './tree_field.js';
import { groundCells, leafCells, turnPits } from './tree_ground.js';
import { lampMap } from './lampmap.js';

const u16 = (a) => new Uint16Array(a.buffer, a.byteOffset, a.length);

// Walls come as lines with a bottom and a top; here they become rectangles.
// 20 bytes per corner: x, z (i16, 2 cm) | y (cm), building (u16) | along the wall, its length (u16, cm) | normal (i8 x, z), kind, flags | top, bottom (u16, cm)
export function wallMesh(wl, tiles) {
  const n = wl.length / 9, src = u16(wl), out = new ArrayBuffer(n * 4 * 20), S = new Int16Array(out), U = new Uint16Array(out), B = new Int8Array(out), idx = new Uint32Array(n * 6);
  for (let i = 0, o = 0, k = 0; i < n; i++) {
    const a = i * 9, x0 = wl[a], z0 = wl[a + 1], x1 = wl[a + 2], z1 = wl[a + 3], y0 = src[a + 4], y1 = src[a + 5], dx = x1 - x0, dz = z1 - z0, l = Math.hypot(dx, dz) || 1;
    // the outside is on the right-hand side of p0 -> p1 seen from above (north up): normal = (-dz, dx) with z pointing south
    const nx = Math.round(-dz / l * 127), nz = Math.round(dx / l * 127), len = Math.min(65535, Math.round(l * 2)), v = i * 4;
    for (let c = 0; c < 4; c++, o += 10) {
      const right = c === 1 || c === 2, up = c > 1;
      S[o] = right ? x1 : x0; S[o + 1] = right ? z1 : z0; U[o + 2] = up ? y1 : y0; U[o + 3] = src[a + 6];
      U[o + 4] = right ? len : 0; U[o + 5] = len; B[o * 2 + 12] = nx; B[o * 2 + 13] = nz; B[o * 2 + 14] = src[a + 7] & 255; B[o * 2 + 15] = src[a + 7] >> 8;
      U[o + 8] = y1; U[o + 9] = y0;
    }
    idx[k++] = v; idx[k++] = v + 1; idx[k++] = v + 2; idx[k++] = v; idx[k++] = v + 2; idx[k++] = v + 3;
  }
  return { vb: out, ib: idx, tiles: tiles.map((t) => [t[0] * 6, t[1] * 6]) };
}

const absolute = (ib, tiles, first, count, base) => {              // tile-relative corners -> corners counted from the start of the region
  const out = new Uint32Array(ib.length);
  for (const t of tiles) for (let i = t[first], e = i + t[count]; i < e; i++) out[i] = ib[i] + t[base];
  return out;
};

const heights = (vb, stride, tiles, first, count) => tiles.map((t) => {
  const a = u16(vb); let lo = 65535, hi = 0;
  for (let i = t[first], e = i + t[count]; i < e; i++) { const y = a[i * stride + 2]; if (y < lo) lo = y; if (y > hi) hi = y; }
  return t[count] ? [lo / 100, hi / 100] : [1e9, -1e9];
});

async function region({ url, id, lamps }) {
  const { meta, arrays: a } = await load(url), out = { id, meta: { rx: meta.rx, rn: meta.rn } }, move = [];
  const G = meta.ground, B = meta.buildings;
  if (G) {
    out.ground = { vb: a.gv.slice().buffer, ib: absolute(a.gi, G, 2, 3, 0), tiles: G.map((t) => [t[2], t[3]]), y: heights(a.gv, 6, G, 0, 1) };
    move.push(out.ground.vb, out.ground.ib.buffer);
  }
  if (B) {
    out.walls = wallMesh(a.wl, B);
    out.roofs = { vb: a.rv.slice().buffer, ib: absolute(a.ri, B, 4, 5, 2), tiles: B.map((t) => [t[4], t[5]]) };
    out.built = B.map((t) => (t[1] || t[5] ? [t[8] / 100, t[9] / 100] : [1e9, -1e9]));
    out.firstBuilding = B.map((t) => [t[6], t[7]]);
    out.table = a.bt.slice();
    move.push(out.walls.vb, out.walls.ib.buffer, out.roofs.vb, out.roofs.ib.buffer, out.table.buffer);
  }
  if (a.trp) {
    const t = out.trees = placeTrees(a, out.ground, meta); turnPits(t.rec, t.tiles); t.cells = groundCells(out.ground); t.near = leafCells(t.rec, t.tiles);
    move.push(t.rec.buffer, t.cells.buffer, t.near.buffer);
  }
  if (a.sky) { out.sky = a.sky.slice(); move.push(out.sky.buffer); }
  if (lamps) { out.lampMap = lampMap(lamps, a.wl); move.push(out.lampMap.buffer); }
  postMessage(out, move);
}

onmessage = ({ data }) => { region(data).catch((e) => postMessage({ id: data.id, error: e.message })); };
