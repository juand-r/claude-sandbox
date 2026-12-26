// What stands in the streets, for the game without a browser (skate_world.mjs): lamps, benches, signs, parked cars, fences, walls, steps, trunks and hedges, solid
// and with the edges one can slide along.  The code is that of the game (world/props.js, lines.js, tree_trunks.js); only the drawing is left out.
//
//   const g = new Game([Edges, Street, Skate]);  await g.load([[0, 1]]);  await g.init();
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { parse } from '../web/src/core/container.js';
import { placeTrees, HEIGHT, RADIUS } from '../web/src/world/tree_field.js';
import { build } from '../web/src/world/tree_unpack.js';
import { Chunk, SURF } from '../web/src/world/collide.js';
import { solids, WORDS } from '../web/src/world/lines_build.js';
import { cityDir } from './skate_world.mjs';

globalThis.WebGL2RenderingContext ??= {};                          // models.js reads names of formats from it when it is loaded
const [{ Props }, { Lines }, { Trunks }, { TreeModels }] = await Promise.all(['props', 'lines', 'tree_trunks', 'tree_models'].map((f) => import(`../web/src/world/${f}.js`)));

const HERE = path.dirname(new URL(import.meta.url).pathname), DATA = [path.join(HERE, '../web/data'), '/home/user/claude-sandbox/explorations/budapest-skate/web/data'].find((d) => fs.existsSync(path.join(d, 'props/library.bin')));
if (!DATA) throw new Error('props/library.bin was not found');
const unpack = (file) => { const b = fs.readFileSync(file), raw = b[0] === 31 && b[1] === 139 ? zlib.gunzipSync(b) : b; return parse(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length), file); };

export class Street {
  name = 'street'; done = false;

  constructor(g) { this.g = g; this.props = new Props(g); this.lines = new Lines(g); this.trunks = new Trunks(g); this.fields = new Map(); g.tool = true; }

  async init(g) {
    const P = this.props, L = this.lines, a = unpack(path.join(DATA, 'props/library.bin')), b = unpack(path.join(DATA, 'lines/library.bin'));
    P.kinds = a.meta.kinds.map((k) => ({ ...k, solid: k.solid ? { v: a.arrays.cv.subarray(k.solid[0] * 3, (k.solid[0] + k.solid[1]) * 3), i: a.arrays.ci.subarray(k.solid[2], k.solid[2] + k.solid[3]) } : null }));
    L.kinds = b.meta.kinds; L.fill = () => {};                      // nothing is drawn
    const T = this.models = new TreeModels(g), info = T.info = JSON.parse(fs.readFileSync(path.join(DATA, 'trees/trees.json'), 'utf8')), t = unpack(path.join(DATA, 'trees/models.bin')).arrays, nothing = new Proxy({}, { get: () => () => ({}) });
    T.models = info.models.map((m) => ({ ...m, ...build(t, m, 1).size })); T.looks = []; for (const l of info.looks) T.looks[l.code] = l; T.makeSets(nothing, nothing);
    for (const key of g.city.regions.keys()) this.add(g, key);
  }

  ready(g) { const models = g.models; g.models = { addPalette: () => 0 }; this.lines.ready(g); g.models = models; }

  add(g, key) {
    const [rx, rn] = key.split(',').map(Number), file = path.join(cityDir(), `n_${rx}_${rn}.bin`), r = g.city.regions.get(key), at = { rx, rn, cx: r.center[0], cz: r.center[1] };
    if (fs.existsSync(file)) { const { meta, arrays } = unpack(file); this.props.add(key, at, meta, arrays); this.lines.add(key, at, meta, arrays); }
    const raw = unpack(path.join(cityDir(), `r_${rx}_${rn}.bin`)); if (!raw.arrays.trp || !r.solid.ground) return;
    const { rec, tiles } = placeTrees(raw.arrays, { vb: r.solid.ground.vb, ib: r.solid.ground.ib }, raw.meta), list = [];
    for (let o = 0; o < rec.length; o += 4) {                      // as Trees.take
      const c = this.models.choose(rec[o + 2] & 255, (rec[o + 1] >>> 16 & 255) * HEIGHT, (rec[o + 1] >>> 24) * RADIUS, rec[o + 2] >>> 24); rec[o + 2] = rec[o + 2] & ~0xff00 | c.set << 8; rec[o + 1] = rec[o + 1] & 0xffffff | Math.min(255, Math.max(1, Math.round(c.radius / RADIUS))) << 24;
    }
    tiles.forEach(([first, count], t) => { if (count) list.push({ first, count, x: r.center[0] - 512 + t % 8 * 128, z: r.center[1] - 512 + Math.floor(t / 8) * 128 }); });
    this.fields.set(key, { rec, tiles: list });
  }

  update(g) {
    const p = g.player?.pos ?? g.cam.pos; if (!g.solid) return;
    this.props.collide(g); this.lines.done = this.lines.build(p, Infinity); this.lines.collide(g); this.trunks.update(this.fields, p, this.models); this.done = this.trunks.done;
  }

  // Everything that stands in one tile of the city (256 m), wherever the player is: for whoever looks for ways (missions_way.mjs).
  tile(world, rx, rn, t) {
    const key = `${rx},${rn}`, X = rx * 1024 + (t % 4) * 256, Z = -(rn * 1024 + Math.floor(t / 4) * 256), inside = (x, z) => x >= X && x < X + 256 && z <= Z && z > Z - 256, tri = [];
    const P = this.props.regions.get(key + 'props'); if (P) this.props.around.call({ regions: new Map([[key, P]]), kinds: this.props.kinds }, X + 128, Z - 128, 182, (c) => {
      const s = c.kind.solid, e = c.kind.unit * c.scale, cy = Math.cos(c.yaw), sy = Math.sin(c.yaw); if (!s || !inside(c.x, c.z)) return;
      for (const i of s.i) { const x = s.v[i * 3] * e, y = s.v[i * 3 + 1] * e, z = s.v[i * 3 + 2] * e; tri.push(x * cy + z * sy + c.x, y + c.y, -x * sy + z * cy + c.z); }
    });
    const L = this.lines.regions.get(key); if (L?.tiles[t][1]) { this.lines.build([X + 128, 0, Z - 128], Infinity); const m = L.made[t]; for (let i = 0, o = 0; i < m.n; i++, o += WORDS) solids(this.lines.kinds[m.K[i]], m.D, o, L.cx, L.cz, tri); }
    if (tri.length) world.add(`street:${key}/${t}`, new Chunk(new Float32Array(tri), new Uint16Array(tri.length / 9).fill(SURF.prop), true));
    const f = this.fields.get(key); for (const q of f?.tiles ?? []) if (inside(q.x + 1, q.z + 127)) { const c = this.trunks.chunk(f, q, this.models); if (c) world.add(`trunks:${key}:${q.first}`, c); }
  }
}
