// The pieces of the facades (made by pipeline/modules and pack_pieces.py): relief pictures for the shaders, near meshes for the region workers.
import { load } from '../../core/container.js';
import { getFile } from '../../core/net.js';
import { FULLSCREEN_VS } from '../../core/gl.js';
import { COMMON } from '../../core/glsl.js';
import { Compressor } from '../../core/compress.js';
import { WINDOW, shutterHoles } from './shutters.js';

const PUT_FS = `${COMMON}
uniform sampler2D tA, tB, tC, tD; uniform ivec2 uAt, uSize; layout(location = 0) out vec4 a; layout(location = 1) out vec4 b;
void main() {                                                      // the pictures have their first row on top, the arrays at the bottom
  ivec2 p = uAt + ivec2(int(gl_FragCoord.x), uSize.y - 1 - int(gl_FragCoord.y));
  a = vec4(texelFetch(tA, p, 0).rgb, texelFetch(tD, p, 0).r); b = vec4(texelFetch(tC, p, 0).r, texelFetch(tB, p, 0).gbr);                 // trim last: iPads keep the fourth channel best, and its edge is the one seen most
}`;
const OPEN_TEXELS = 4;
const MIXED = { pan_loggia: 'pan_loggia_glazed' };                  // every owner glazed his loggia himself, or left it open: both stand in one column

// Definitions for the programs that read the relief: packed, it is two textures of two channels each, which keeps the edges of the ornaments (BC7 with four unlike channels loses 5 of 255 there).
export const reliefDefines = (g) => (Compressor.wanted(g) ? { RELIEF_SPLIT: 1 } : {});

export class Pieces {
  // The program is ready after gpu.allReady(); finish() fills the textures.
  async init(g, dir) {
    const { gpu } = g;
    const [head, file, ...pics] = await Promise.all([getFile(dir + 'pieces.json', (r) => r.json()), load(dir + 'pieces.bin'),
      ...['a', 'b', 'c', 'd'].map(async (n) => createImageBitmap(await getFile(`${dir}${n}.webp`, (r) => r.blob()), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))]);
    this.head = head; this.list = head.pieces; this.pics = pics;
    this.meshes = this.list.map((p, k) => (k ? { cell: p.cell, shutters: shutterHoles(p), twin: MIXED[p.name] ? Math.max(0, this.list.findIndex((q) => q?.name === MIXED[p.name])) : 0, mesh: [0, 1].map((l) => (file.arrays[`v${k}_${l}`] ? { v: file.arrays[`v${k}_${l}`].slice(), i: file.arrays[`i${k}_${l}`].slice() } : null)) } : null));
    this.prog = gpu.program('putPieces', FULLSCREEN_VS, PUT_FS); if (Compressor.wanted(g)) this.pack = new Compressor(gpu, Math.max(...head.pixels));
  }

  finish(g) {
    const { gpu } = g, gl = gpu.gl, [w, h] = this.head.pixels, d = this.list.length, all = 1 + Math.floor(Math.log2(Math.max(w, h))), skip = g.renderer.q.skip;
    const temp = [0, 1].map(() => gpu.texture({ format: gl.RGBA8, w, h, levels: all, filter: gl.LINEAR_MIPMAP_LINEAR })), fb = gpu.target(temp), one = temp.map((tex) => Array.from({ length: all }, (_, level) => gpu.target([{ tex, level }])));
    const make = (packed) => Object.assign(gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format: packed ? this.pack.formats[packed] : gl.RGBA8, bytes: packed ? 1 : 4, w: w >> skip, h: h >> skip, d, levels: all - skip, filter: gl.LINEAR_MIPMAP_LINEAR, aniso: 8 }), { packed });
    this.shares = make(this.pack && 'bc7raw'); this.relief = make(this.pack && 'bc5ba'); this.normals = this.pack && make('bc5');          // relief: height and openness, and also the normals when nothing is packed
    const src = this.pics.map((b) => { const t = gpu.texture({ format: gl.RGBA8, w: b.width, h: b.height, filter: gl.NEAREST }); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); return t; });
    gl.disable(gl.BLEND);
    for (let k = 0; k < d; k++) {
      const u = gpu.use(this.prog); gpu.depthTest(false, false); src.forEach((t, i) => { gpu.bind(i, t); gl.uniform1i(u['t' + 'ABCD'[i]], i); }); gl.uniform2i(u.uSize, w, h);
      gpu.bindTarget(fb, w, h); gl.uniform2i(u.uAt, (k % this.head.columns) * w, Math.floor(k / this.head.columns) * h); gpu.fullscreen(); gl.activeTexture(gl.TEXTURE0);
      [[this.relief, 0], [this.shares, 1], ...(this.normals ? [[this.normals, 0]] : [])].forEach(([dst, i]) => {
        gl.bindTexture(gl.TEXTURE_2D, temp[i].t); gl.generateMipmap(gl.TEXTURE_2D);
        if (dst.packed) this.pack.layer(dst.packed, temp[i], dst, k, skip);
        else for (let l = 0; l < dst.levels; l++) { gl.bindFramebuffer(gl.FRAMEBUFFER, one[i][l + skip]); gl.bindTexture(dst.target, dst.t); gl.copyTexSubImage3D(dst.target, l, 0, 0, k, 0, 0, Math.max(1, dst.w >> l), Math.max(1, dst.h >> l)); }
      });
    }
    [...src, ...temp].forEach((t) => gpu.free(t)); [fb, ...one.flat()].forEach((f) => gl.deleteFramebuffer(f)); this.pack?.free(); this.pack = this.pics = null;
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
