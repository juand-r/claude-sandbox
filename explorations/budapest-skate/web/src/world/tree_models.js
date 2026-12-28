// Shapes, pictures and colours of the trees: loads the files of pipeline/trees/build.py and keeps the row of colours of every species up to date.
import { DATA } from './city.js';
import { getFile, FILES } from '../core/net.js';
import { Compressor } from '../core/compress.js';
import { seasonAt, OLIVE } from '../core/season.js';
import { smooth, lerp, clamp } from '../core/math.js';
import { MESH_ATTRIBS as A } from './tree_shaders.js';
import { STRIDE } from './tree_unpack.js';
import { HEDGE } from './tree_field.js';

const LOOK_TEXELS = 6;
const DEAD = [0.14, 0.085, 0.042];                                  // leaves that stay on the twigs in winter
const linear = (hex) => [1, 3, 5].map((i) => { const v = parseInt(hex.slice(i, i + 2), 16) / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
const green = (hex) => linear(hex).map((v, i) => v * OLIVE[i]);
// How far leaves go towards the colour of buds in April.  With all of it crowns were twice as bright as in summer; on photographs of April and May they are as bright as in June to September.
const FRESH = 0.22;
// Shapes that differ from the height of the tree by less than this take part in the lot (difference of the logarithms: 0.3 = a third), or else the nearest one alone; a slim shape does not stand for a crown this many times wider.
const ALIKE = 0.3, SLIM = 2;
// Width of a crown against that of its shape.  The map of crowns was made from satellite pictures: it is blurred by half a metre and more, and joins small neighbours.  Half of the small trees
// were wider than high there and became flat balls; on photographs crowns are about as wide as they are high.  So more than the usual width counts only by its root, and up to a fifth;
// less is taken as it is, because a tree beside a wall has been cut back (ROOM in pipeline/pack_trees.py).
export const option = (set, height, radius) => ({ set, height, radius, ln: Math.log(height), broad: SLIM * radius / height });       // a shape that a species can have; broad: crowns up to this radius per height may use it
export const crownWidth = (w) => (w > 1 ? Math.min(1.2, Math.sqrt(w)) : Math.max(0.62, w));
const mix = (a, b, t) => a.map((v, i) => lerp(v, b[i], t));

export class TreeModels {
  constructor(g) { this.g = g; this.layersLeft = Infinity; }

  async load(maxInstances) {
    const { gpu } = this.g, gl = gpu.gl;
    const info = this.info = await getFile(DATA + 'trees/trees.json', (r) => r.json()), possible = Compressor.possible(this.g), drop = Math.max(possible ? 0 : 1, this.g.renderer.q.skip), side = info.layerSize >> drop, n = info.layers.length;
    this.instances = gpu.buffer(maxInstances * 48, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW);
    const pack = possible ? new Compressor(gpu, side) : null, levels = (s) => Math.log2(s) - 1, plain = pack && [side, side / 2].map((s) => gpu.texture({ format: gl.RG8, w: s, h: s, levels: levels(s), filter: gl.NEAREST_MIPMAP_NEAREST }));
    const tex = (s) => gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format: pack ? pack.formats.bc5 : gl.RG8, bytes: pack ? 1 : 2, w: s, h: s, d: n, levels: levels(s), filter: gl.LINEAR_MIPMAP_LINEAR, wrap: gl.REPEAT, aniso: 2 });
    const put = (tex, k, list, from) => {                          // one picture of twigs with its smaller ones, two channels; from: the plain texture that is packed
      const to = from ?? tex; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(to.target, to.t);
      list.forEach((b, i) => { const s = to.w >> i; if (from) gl.texSubImage2D(to.target, i, 0, 0, s, s, gl.RG, gl.UNSIGNED_BYTE, b); else gl.texSubImage3D(to.target, i, 0, 0, k, s, s, 1, gl.RG, gl.UNSIGNED_BYTE, b); });
      if (from) pack.layer('bc5', from, tex, k);
    };
    this.twig = tex(side); this.twigN = tex(side / 2); this.layersLeft = n;
    const worker = new Worker(new URL('./tree_worker.js', import.meta.url), { type: 'module', name: FILES });
    await new Promise((done, fail) => {
      worker.onerror = (e) => fail(new Error('Tree worker: ' + e.message));
      worker.onmessage = ({ data: d }) => {
        if (d.error) fail(new Error('Tree worker: ' + d.error));
        else if (d.models) this.meshes(d.models);
        else { put(this.twig, d.layer, d.look, plain?.[0]); put(this.twigN, d.layer, d.nor, plain?.[1]); if (!--this.layersLeft) { worker.terminate(); done(); } }
      };
      worker.postMessage({ base: new URL(DATA + 'trees/', document.baseURI).href, layers: n, size: info.layerSize, drop, models: info.models });
    });
    plain?.forEach((t) => gpu.free(t)); pack?.free();
    this.looks = [];                                               // by species code
    for (const l of info.looks) this.looks[l.code] = { ...l, summer: green(l.summer), autumn: linear(l.autumn), autumn2: linear(l.autumn2), spring: green(l.spring), wood: l.wood.map(linear) };
    this.colours = new Float32Array(this.looks.length * LOOK_TEXELS * 4);
    this.lookTex = gpu.texture({ format: gl.RGBA32F, w: LOOK_TEXELS, h: this.looks.length, filter: gl.NEAREST });
    this.makeSets(gl, gpu);
  }

  meshes(models) {
    const { gpu } = this.g, { gl } = gpu, U8 = gl.UNSIGNED_BYTE;
    this.models = models.map((levels, i) => ({
      ...this.info.models[i], ...levels[1].size,
      lod: levels.map(({ vb, ib }) => {
        const v = gpu.buffer(vb), x = gpu.buffer(ib, gl.ELEMENT_ARRAY_BUFFER);
        return {
          count: ib.length,
          vao: gpu.vao([{ loc: A.aPos, size: 4, type: gl.UNSIGNED_SHORT, normalized: true, stride: STRIDE, buffer: v }, { loc: A.aDir, size: 4, type: U8, normalized: true, stride: STRIDE, offset: 8, buffer: v },
            { loc: A.aInfo, size: 4, type: U8, normalized: true, stride: STRIDE, offset: 12, buffer: v }, { loc: A.aMore, size: 4, type: U8, integer: true, stride: STRIDE, offset: 16, buffer: v },
            ...[A.iPos, A.iSize, A.iLook].map((loc, k) => ({ loc, size: 4, type: gl.FLOAT, stride: 48, offset: k * 16, divisor: 1, buffer: this.instances }))], x),
        };
      }),
    }));
  }

  // A set is a shape as it is photographed for the distance: evergreen and leafy trees of one shape need pictures of their own.
  makeSets(gl, gpu) {
    this.sets = []; const by = new Map(), names = this.info.layers;
    for (const l of this.looks) {
      if (!l) continue;
      l.options = l.shapes.map((model) => {
        const key = model + (l.evergreen ? 'e' : ''), m = this.models[model];
        if (!by.has(key)) { by.set(key, this.sets.length); this.sets.push({ model, evergreen: l.evergreen, look: l.code, own: false }); }
        const id = by.get(key), s = this.sets[id];
        if (!s.own && names[l.leaf] === 'leaf_' + m.kind) { s.look = l.code; s.own = true; }           // the species this shape was grown for
        return option(id, m.height, m.radius);
      });
    }
    const t = new Float32Array(this.sets.length * 4); this.sets.forEach((s, i) => { const m = this.models[s.model]; s.half = m.top / 2; s.wide = m.wide; t.set([s.half, s.wide, m.height, m.radius], i * 4); });
    this.shapes = gpu.texture({ format: gl.RGBA32F, w: this.sets.length, h: 1, filter: gl.NEAREST }); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.shapes.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, this.sets.length, 1, gl.RGBA, gl.FLOAT, t);
  }

  // Which set stands for a tree of this species, height and crown, and how wide it is drawn.  lot: random whole number of the tree; it decides between shapes that fit about equally well.
  choose(code, height, radius, lot) {
    const l = this.looks[code]; if (!l) throw new Error('Trees: no look for species ' + code);
    const list = l.options, ln = Math.log(height), broad = radius / height; let near = Infinity, fit = 0, slim = 0;         // no arrays: a wood has thousands of trees in a region
    for (const o of list) near = Math.min(near, Math.abs(ln - o.ln));
    near = Math.max(near, ALIKE);
    for (const o of list) if (Math.abs(ln - o.ln) <= near) { fit++; if (broad < o.broad) slim++; }
    let n = lot % (slim || fit), o; for (o of list) if (Math.abs(ln - o.ln) <= near && (!slim || broad < o.broad) && n-- === 0) break;
    const k = height / o.height * o.radius; return { set: o.set, radius: k * (code >= HEDGE ? clamp(radius / k, 0.62, 1.5) : crownWidth(radius / k)) };
  }

  // Colours and leaves of one species on a day.
  dress(l, day) {
    const d = ((day - l.shift - 1) % 365 + 365) % 365 + 1, [leaves, autumn] = l.evergreen ? [1, 0] : seasonAt(d), late = d < 88 ? 1 : smooth(303, 336, d), brown = 0.25 + 0.65 * late, fresh = FRESH * smooth(152, 112, d) * smooth(70, 95, d);
    return { leaves: Math.max(leaves, l.keep), autumn: d < 88 ? 1 : autumn, leaf: mix(l.summer, l.spring, l.evergreen ? fresh * 0.5 : fresh), a: mix(l.autumn, DEAD, brown), b: mix(l.autumn2, DEAD, brown) };
  }

  update(day) {
    if (day === this.day) return false;
    this.day = day; const { gpu } = this.g, { gl } = gpu, C = this.colours;
    this.looks.forEach((l, i) => {
      const s = l.now = this.dress(l, day), o = i * LOOK_TEXELS * 4;
      C.set([...s.leaf, s.leaves, ...s.a, s.autumn, ...s.b, l.under, ...l.wood[0], l.leaf, ...l.wood[1], l.bare, l.bark, 0, 0, 0], o);
    });
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.lookTex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, LOOK_TEXELS, this.looks.length, gl.RGBA, gl.FLOAT, C);
    return true;
  }
}
