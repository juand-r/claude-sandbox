// Pictures of the trees for the distance, taken in the browser: 16 views of each shape for the eye, 4 outlines for the sun.
// Nothing of this is downloaded, and the pictures follow the season: they are taken again when leaves come or fall.
import { FULLSCREEN_VS } from '../core/gl.js';
import { VIEWS, GRID, TURNS, BAKE_VS, BAKE_FS, BAKE_ATTRIBS, PRESS_FS } from './tree_shaders.js';

const VIEW = 128;                                                  // texels of a finished view
const RGTC2 = 0x8DBD;                                              // two channels in blocks of 4 x 4 texels, half the size
const SUN_STEP = 1.2 * Math.PI / 180, LEAF_STEP = 0.03;            // changes after which a picture is taken again
const REST = 60;                                                   // frames without work after which the large pictures are given back

export class TreePictures {
  constructor(g, models) {
    this.g = g; this.models = models; const { gpu } = g, o = { attribs: BAKE_ATTRIBS };
    this.fine = gpu.software ? 1 : 4;                              // views are drawn larger by this factor first, so that thin twigs get their true share of each texel
    this.prog = gpu.program('treeBake', BAKE_VS, BAKE_FS, o); this.outline = gpu.program('treeOutline', BAKE_VS, BAKE_FS, { ...o, defines: { OUTLINE: 1 } });
    this.packed = !!gpu.ext.rgtc; if (this.packed) this.presser = gpu.program('treePress', FULLSCREEN_VS, PRESS_FS);
    this.eyes = new Float32Array(64); let k = 0;
    for (const [el, n] of VIEWS) for (let i = 0; i < n; i++, k += 4) { const e = el * Math.PI / 180, a = i / n * 2 * Math.PI; this.eyes.set([Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a), e], k); }
  }

  init() {
    const { gpu } = this.g, { gl } = gpu, n = this.models.sets.length, arr = (format, s, cells) => Object.assign(gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format, w: s, h: s, d: n, levels: Math.log2(s / cells) - 1, filter: gl.LINEAR_MIPMAP_LINEAR }), { cells });
    this.view = arr(this.packed ? RGTC2 : gl.RG8, GRID * VIEW, GRID); this.viewN = arr(gl.RGB565, GRID * VIEW / 2, GRID); this.shade = arr(gl.RGB565, TURNS * VIEW, TURNS);
    this.read = gl.createFramebuffer(); this.write = gl.createFramebuffer(); this.again();
  }
  again() { this.state = this.models.sets.map(() => ({ leaves: -1, shadeLeaves: -1, sun: 9 })); }
  quality(fine) { this.close(); this.fine = fine; this.again(); }   // for pictures of the tools, where the default saves time

  // One row of views, large.  It is only needed while the city loads and when the season turns.
  open() {
    if (this.temp) return; const { gpu } = this.g, { gl } = gpu, h = VIEW * this.fine, t = (format, w, h) => gpu.texture({ format, w, h, filter: gl.LINEAR });
    this.temp = { a: t(gl.RG8, h * GRID, h), b: t(gl.RGB565, h * GRID, h), z: t(gl.DEPTH_COMPONENT24, h * GRID, h) }; this.fb = gpu.target([this.temp.a, this.temp.b], this.temp.z); this.fb2 = gpu.target([this.temp.b]);
    if (this.packed) {
      const s = GRID * VIEW, { levels } = this.view; this.temp.sheet = Object.assign(gpu.texture({ format: gl.RG8, w: s, h: s, levels, filter: gl.NEAREST_MIPMAP_NEAREST }), { cells: GRID });
      this.temp.blocks = t(gl.RGBA32UI, s / 4, s / 4); this.fbBlocks = gpu.target([this.temp.blocks]);
      this.pipe = gl.createBuffer(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pipe); gl.bufferData(gl.PIXEL_PACK_BUFFER, s * s * 2, gl.STREAM_COPY); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    }
    for (let k = h / 2; k > VIEW / 2; k /= 2) { this.temp['a' + k] = t(gl.RG8, k * GRID, k); this.temp['b' + k] = t(gl.RGB565, k * GRID, k); }
  }
  close() {
    if (!this.temp) return; const { gpu } = this.g, { gl } = gpu; Object.values(this.temp).forEach((t) => gpu.free(t)); [this.fb, this.fb2, this.fbBlocks].forEach((f) => f && gl.deleteFramebuffer(f)); if (this.pipe) gl.deleteBuffer(this.pipe); this.temp = null;
  }

  // Copies a rectangle of one picture into another; half the size is the mean of four texels.
  copy(from, to, [w, h], [x, y, W, H]) {
    const { gl } = this.g.gpu, attach = (fb, where, { tex, level = 0, layer }) => { gl.bindFramebuffer(where, fb); if (layer === undefined) gl.framebufferTexture2D(where, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex.t, level); else gl.framebufferTextureLayer(where, gl.COLOR_ATTACHMENT0, tex.t, level, layer); };
    attach(this.read, gl.READ_FRAMEBUFFER, from); attach(this.write, gl.DRAW_FRAMEBUFFER, to); gl.blitFramebuffer(0, 0, w, h, x, y, x + W, y + H, gl.COLOR_BUFFER_BIT, gl.LINEAR);
  }
  // A finished row goes into its place, halved until it fits.
  file(name, tex, layer, row) {
    const n = tex.cells, c = tex.w / n; let k = VIEW * this.fine, tex0 = this.temp[name];
    while (k > c * 2) { const next = this.temp[name + k / 2]; this.copy({ tex: tex0 }, { tex: next }, [k * n, k], [0, 0, k * n / 2, k / 2]); tex0 = next; k /= 2; }
    this.copy({ tex: tex0 }, { tex, layer }, [k * n, k], [0, row * c, c * n, c]);
  }
  smaller(tex, layer) { for (let l = 1; l < tex.levels; l++) { const s = tex.w >> l; this.copy({ tex, layer, level: l - 1 }, { tex, layer, level: l }, [s * 2, s * 2], [0, 0, s, s]); } }

  // Finished views go into the compressed texture: a shader works out the blocks, and a buffer on the graphics chip carries them over.
  press(set) {
    const { gpu } = this.g, { gl } = gpu, u = gpu.use(this.presser), sizes = Array.from({ length: this.view.levels }, (_, l) => this.view.w >> l); let at = 0;
    gpu.bind(0, this.temp.sheet); gl.uniform1i(u.tIn, 0); gpu.depthTest(false); gl.bindVertexArray(gpu.emptyVao); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pipe);
    sizes.forEach((s, l) => { gpu.bindTarget(this.fbBlocks, s / 4, s / 4); gl.uniform1i(u.uLevel, l); gpu.arrays(gl.TRIANGLES, 0, 3); gl.readPixels(0, 0, s / 4, s / 4, gl.RGBA_INTEGER, gl.UNSIGNED_INT, at); at += s * s; });
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, this.pipe); gpu.bind(0, this.view); at = 0;
    sizes.forEach((s, l) => { gl.compressedTexSubImage3D(gl.TEXTURE_2D_ARRAY, l, 0, 0, set, s, s, 1, RGTC2, s * s, at); at += s * s; });
    gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null); gl.bindVertexArray(null); gpu.depthTest(true);
  }

  draw(prog, set, views, count) {
    const { gpu } = this.g, { gl } = gpu, m = this.models, s = m.sets[set], u = gpu.use(prog), mesh = m.models[s.model], l = mesh.lod[1];
    gpu.bind(0, m.twig); gl.uniform1i(u.tTwig, 0); gpu.bind(1, m.twigN); if (u.tTwigN) gl.uniform1i(u.tTwigN, 1); gpu.bind(2, m.lookTex); gl.uniform1i(u.tLook, 2);
    gl.uniform1f(u.uBox, mesh.box); gl.uniform2f(u.uDense, ...mesh.dense); gl.uniform4fv(u.uViews, views); gl.uniform4f(u.uSize, s.half, s.wide, VIEW * this.fine, count); gl.uniform1i(u.uLook, s.look);
    gl.disable(gl.CULL_FACE); gl.bindVertexArray(l.vao); gpu.elements(l.count, gl.UNSIGNED_SHORT, 0, count); gl.bindVertexArray(null); gl.enable(gl.CULL_FACE);
  }

  takeViews(set) {
    const { gpu } = this.g, { gl } = gpu, h = VIEW * this.fine; this.open(); gl.disable(gl.BLEND);
    for (let row = 0; row < GRID; row++) {
      gpu.bindTarget(this.fb, h * GRID, h); gpu.depthTest(true); gl.clearBufferfv(gl.COLOR, 0, [0, 0, 0, 0]); gl.clearBufferfv(gl.COLOR, 1, [0.5, 0.6, 0.5, 1]); gpu.clearDepth();
      this.draw(this.prog, set, this.eyes.subarray(row * GRID * 4, (row + 1) * GRID * 4), GRID);
      if (this.packed) this.file('a', this.temp.sheet, undefined, row); else this.file('a', this.view, set, row);
      this.file('b', this.viewN, set, row);
    }
    if (this.packed) { this.smaller(this.temp.sheet); this.press(set); } else this.smaller(this.view, set);
    this.smaller(this.viewN, set);
  }

  takeShade(set, height) {                                         // height of the sun in radians
    const { gpu } = this.g, { gl } = gpu, h = VIEW * this.fine; this.open();
    for (let row = 0; row < TURNS; row++) {
      const v = new Float32Array(TURNS * 4); for (let i = 0; i < TURNS; i++) { const a = (row * TURNS + i) * Math.PI / 2; v.set([Math.cos(height) * Math.cos(a), Math.sin(height), Math.cos(height) * Math.sin(a), height], i * 4); }
      gpu.bindTarget(this.fb2, h * TURNS, h); gpu.depthTest(false, false); gl.clearBufferfv(gl.COLOR, 0, [0, 0, 0, 0]);
      gl.enable(gl.BLEND); gl.blendEquation(gl.MAX); gl.blendFunc(gl.ONE, gl.ONE); this.draw(this.outline, set, v, TURNS);
      gl.blendEquation(gl.FUNC_ADD); gl.disable(gl.BLEND); gpu.depthTest(true); this.file('b', this.shade, set, row);
    }
    this.smaller(this.shade, set);
  }

  // Takes at most `most` pictures of the sets in use; returns how many are still to be taken.
  update(used, sun, most) {
    const m = this.models, height = Math.max(0, Math.asin(sun[1])); let left = 0, n = 0;
    for (const i of used) {
      const s = this.state[i], leaves = m.looks[m.sets[i].look].now.leaves, turned = Math.abs(leaves - s.leaves) > LEAF_STEP || (leaves !== s.leaves && (leaves === 0 || leaves === 1));
      if (turned) { if (n < most) { this.takeViews(i); s.leaves = leaves; n++; } else left++; }
      if (Math.abs(height - s.sun) > SUN_STEP || Math.abs(leaves - s.shadeLeaves) > LEAF_STEP) { if (n < most) { this.takeShade(i, height); s.sun = height; s.shadeLeaves = leaves; n++; } else left++; }
    }
    this.idle = n ? 0 : (this.idle ?? 0) + 1; if (this.idle === REST) this.close();
    this.g.gpu.gl.bindFramebuffer(this.g.gpu.gl.FRAMEBUFFER, null);
    return left;
  }
}
