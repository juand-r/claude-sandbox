// The pieces of the facades (made by pipeline/modules and pack_pieces.py): relief pictures for the shaders, near meshes for the region workers.
import { load } from '../../core/container.js';
import { FULLSCREEN_VS } from '../../core/gl.js';
import { COMMON } from '../../core/glsl.js';
import { WINDOW, shutterHoles } from './shutters.js';

const PUT_FS = `${COMMON}
uniform sampler2D tA, tB, tC, tD; uniform ivec2 uAt, uSize; layout(location = 0) out vec4 a; layout(location = 1) out vec4 b;
void main() {                                                      // the pictures have their first row on top, the arrays at the bottom
  ivec2 p = uAt + ivec2(int(gl_FragCoord.x), uSize.y - 1 - int(gl_FragCoord.y));
  a = vec4(texelFetch(tA, p, 0).rgb, texelFetch(tD, p, 0).r); b = vec4(texelFetch(tB, p, 0).rgb, texelFetch(tC, p, 0).r);
}`;
const OPEN_TEXELS = 4;
const MIXED = { pan_loggia: 'pan_loggia_glazed' };                  // every owner glazed his loggia himself, or left it open: both stand in one column

export class Pieces {
  // The program is ready after gpu.allReady(); finish() fills the textures.
  async init(gpu, dir) {
    const get = async (n) => { const r = await fetch(dir + n); if (!r.ok) throw new Error(`${dir}${n}: ${r.status}`); return r; };
    const [head, file, ...pics] = await Promise.all([get('pieces.json').then((r) => r.json()), load(dir + 'pieces.bin'),
      ...['a', 'b', 'c', 'd'].map(async (n) => createImageBitmap(await (await get(n + '.webp')).blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))]);
    this.head = head; this.list = head.pieces; this.pics = pics;
    this.meshes = this.list.map((p, k) => (k ? { cell: p.cell, shutters: shutterHoles(p), twin: MIXED[p.name] ? Math.max(0, this.list.findIndex((q) => q?.name === MIXED[p.name])) : 0, mesh: [0, 1].map((l) => (file.arrays[`v${k}_${l}`] ? { v: file.arrays[`v${k}_${l}`].slice(), i: file.arrays[`i${k}_${l}`].slice() } : null)) } : null));
    this.prog = gpu.program('putPieces', FULLSCREEN_VS, PUT_FS);
  }

  finish(gpu) {
    const gl = gpu.gl, [w, h] = this.head.pixels, d = this.list.length, levels = 1 + Math.floor(Math.log2(Math.max(w, h)));
    const make = () => gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format: gl.RGBA8, w, h, d, levels, filter: gl.LINEAR_MIPMAP_LINEAR, aniso: 8 });
    this.relief = make(); this.shares = make();
    const src = this.pics.map((b) => { const t = gpu.texture({ format: gl.RGBA8, w: b.width, h: b.height, filter: gl.NEAREST }); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); return t; });
    gl.disable(gl.BLEND); gpu.depthTest(false, false);
    const u = gpu.use(this.prog); src.forEach((t, i) => { gpu.bind(i, t); gl.uniform1i(u['t' + 'ABCD'[i]], i); }); gl.uniform2i(u.uSize, w, h);
    for (let k = 0; k < d; k++) {
      const fb = gpu.target([{ tex: this.relief, layer: k }, { tex: this.shares, layer: k }]);
      gpu.bindTarget(fb, w, h); gpu.use(this.prog); gl.uniform2i(u.uAt, (k % this.head.columns) * w, Math.floor(k / this.head.columns) * h); gpu.fullscreen(); gl.deleteFramebuffer(fb);
    }
    src.forEach((t) => gpu.free(t)); this.pics = null; gl.activeTexture(gl.TEXTURE0);
    for (const t of [this.relief, this.shares]) { gl.bindTexture(gl.TEXTURE_2D_ARRAY, t.t); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); }
    // holes and sizes, read by the shaders with texelFetch(tOpen, ivec2(k, piece), 0)
    const o = new Float32Array(d * OPEN_TEXELS * 4);
    this.list.forEach((p, k) => {
      const [a, b] = p.openings, m = Math.max(this.head.materials.indexOf(p.special), 0) + (shutterHoles(p).length ? WINDOW : 0);
      let most = 0; for (let v = this.meshes[k]?.mesh[0]?.v, c = 2; c < v?.length; c += 6) most = Math.max(most, v[c] / 1000);          // how far the piece stands out of the wall: no shadow comes from further out
      o.set([...(a ? a.slice(0, 4) : [0, -1e3, 0, 0]), a?.[4] ?? 0, a?.[5] ?? 0, ...p.cell, m, p.openings.length, b?.[4] ?? 0, most, ...(b ? b.slice(0, 4) : [0, -1e3, 0, 0])], k * OPEN_TEXELS * 4);
    });
    this.open = gpu.texture({ format: gl.RGBA32F, w: OPEN_TEXELS, h: d, filter: gl.NEAREST });
    gl.bindTexture(gl.TEXTURE_2D, this.open.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, OPEN_TEXELS, d, gl.RGBA, gl.FLOAT, o);
  }
}
