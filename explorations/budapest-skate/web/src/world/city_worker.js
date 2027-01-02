// Loads region files off the main thread and turns them into arrays that go to the graphics chip unchanged.
import { load } from '../core/container.js';
import { placeTrees } from './tree_field.js';
import { groundCells, leafCells, turnPits } from './tree_ground.js';
import { lampMap } from './lampmap.js';
import { houseReader, shopLamps, wallMesh } from './facade/layout.js';
import { nearMesh } from './facade/near_mesh.js';
import { ROOF_STRIDE, roofMesh } from './roof_mesh.js';
import { farGround } from './ground_far.js';
import { shorten, lengthen } from './short_list.js';

const CELLS_WIDTH = 1024;                                          // of the texture with the pieces of all fields
const kept = new Map();                                            // region -> what the near meshes need
let read, pieces, looks, kerb;

const u16 = (a) => new Uint16Array(a.buffer, a.byteOffset, a.length);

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

// Where the faces of the kerbs lie among the triangles of each tile, for kerbstones.js: [first corner, counted from the start of the tile, number], from the first to the last of them.
// The first one is even, as the starts of the tiles are (short_list.js).
const kerbFaces = (vb, ib, tiles) => tiles.map(([first, count]) => {
  const v = u16(vb); let a = -1, b = -1;
  for (let i = first; i < first + count; i += 3) { const k = v[ib[i] * 6 + 4]; if ((k & 255) === kerb && (k >> 8 & 3) === 1) { if (a < 0) a = i; b = i + 3; } }
  a -= (a - first) % 2 * 3; return b < 0 ? [0, 0] : [a - first, b - a];
});

async function region({ url, id }) {
  const { meta, arrays: a } = await load(url), out = { id, meta: { rx: meta.rx, rn: meta.rn } }, move = [];
  const G = meta.ground, B = meta.buildings;
  if (G) {
    out.ground = { stride: 12, vb: a.gv.slice().buffer, ib: absolute(a.gi, G, 2, 3, 0), tiles: G.map((t) => [t[2], t[3]]), y: heights(a.gv, 6, G, 0, 1) };
    out.ground.kerbs = kerbFaces(a.gv, out.ground.ib, out.ground.tiles);
  }
  if (B) {
    const w = wallMesh(a.wl.slice(), a.bt.slice(), B, read, pieces.map((p) => p?.twin), a.sf.slice(), { dw: a.dw.slice(), dc: a.dc.slice(), bp: a.bp.slice() });
    out.walls = { table: w.table, tiles: w.tiles }; move.push(w.table.buffer); kept.set(id, w.keep);
    out.cells = new Uint8Array(Math.max(1, Math.ceil(w.cells.length / CELLS_WIDTH)) * CELLS_WIDTH); out.cells.set(w.cells); move.push(out.cells.buffer);
    out.blocks = blockList(w, B);
    out.roofs = { stride: ROOF_STRIDE, vb: roofMesh(a.rv), ib: absolute(a.ri, B, 4, 5, 2), tiles: B.map((t) => [t[4], t[5]]) };
    out.built = B.map((t) => (t[1] || t[5] ? [t[8] / 100, t[9] / 100] : [1e9, -1e9]));
    out.firstBuilding = B.map((t) => [t[6], t[7]]);
    out.table = a.bt.slice();
    move.push(out.table.buffer);
  }
  if (a.trp) {
    const t = out.trees = placeTrees(a, out.ground, meta); turnPits(t.rec, t.tiles); t.cells = groundCells(out.ground, looks); t.near = leafCells(t.rec, t.tiles);
    move.push(t.rec.buffer, t.cells.buffer, t.near.buffer);
  }
  if (a.sky) { out.sky = a.sky.slice(); move.push(out.sky.buffer); }
  for (const part of ['ground', 'roofs']) if (out[part]) { const m = out[part] = shorten(out[part]); move.push(m.vb, m.ib.buffer); }
  postMessage(out, move);
}

// For each block with walls: number, lowest and highest point (m), tiles its walls belong to (bits)
function blockList({ keep }, tiles) {
  const tileOf = new Uint8Array(keep.grid.length); tiles.forEach((t, k) => tileOf.fill(k, t[0], t[0] + t[1]));
  return [...keep.byBlock].map(([b, parts]) => {
    let lo = 65535, hi = 0, bits = 0;
    for (const p of parts) { const i = keep.parts[p * 4]; lo = Math.min(lo, keep.src[i * 9 + 4]); hi = Math.max(hi, keep.src[i * 9 + 5]); bits |= 1 << tileOf[i]; }
    return [b, lo / 100, hi / 100, bits];
  });
}

function near({ id, block, level }) {
  const m = nearMesh(kept.get(id), block, level, pieces);
  postMessage({ near: true, id, block, level, vb: m.vb, ib: m.ib, base: m.base, centre: m.centre }, [m.vb, m.ib.buffer]);
}

function light({ id, lamps, hour }) {                              // the light of the street lamps and of the windows of open shops on the ground, asked for by lamps.js
  const keep = kept.get(id), map = lampMap(keep ? Float32Array.from([...lamps, ...shopLamps(keep, hour)]) : lamps, keep?.wl); postMessage({ light: true, id, map }, [map.buffer]);
}

const fail = (id, e) => postMessage({ id, error: `${e.message}\n${e.stack}` });
onmessage = ({ data }) => {
  if (data.init) { read = houseReader(data.init.fields); pieces = data.init.pieces; looks = data.init.looks; kerb = data.init.kerb; } else if (data.drop) kept.delete(data.drop);
  else if (data.far) { try { const m = shorten(farGround(lengthen(data.far.ground))); postMessage({ id: data.far.id, far: m }, [m.vb, m.ib.buffer]); } catch (e) { fail(data.far.id, e); } }
  else if (data.near || data.light) { try { if (data.near) near(data.near); else light(data.light); } catch (e) { fail((data.near ?? data.light).id, e); } } else region(data).catch((e) => fail(data.id, e));
};
