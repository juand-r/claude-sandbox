// Pictures of the trees for the distance, taken in the browser: 16 views of each shape for the eye, 4 outlines for the sun.
// Nothing of this is downloaded, and the pictures follow the season: they are taken again when leaves come or fall.
import { VIEWS, GRID, TURNS, BAKE_VS, BAKE_FS, BAKE_ATTRIBS } from './tree_shaders.js';

const VIEW = 128;                                                  // texels of a finished view
const SUN_STEP = 1.2 * Math.PI / 180, LEAF_STEP = 0.03;            // changes after which a picture is taken again

export class TreePictures {
  constructor(g, models) {
    this.g = g; this.models = models; const { gpu } = g, o = { attribs: BAKE_ATTRIBS };
    this.big = gpu.software ? VIEW : VIEW * 2;                     // size at which a view is drawn first: twice as large, so that thin twigs get true shares
    this.prog = gpu.program('treeBake', BAKE_VS, BAKE_FS, o); this.outline = gpu.program('treeOutline', BAKE_VS, BAKE_FS, { ...o, defines: { OUTLINE: 1 } });
    this.eyes = new Float32Array(64); let k = 0;
    for (const [el, n] of VIEWS) for (let i = 0; i < n; i++, k += 4) { const e = el * Math.PI / 180, a = i / n * 2 * Math.PI; this.eyes.set([Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a), e], k); }
  }

  init() {
    const { gpu } = this.g, { gl } = gpu, n = this.models.sets.length, arr = (format, s, cells) => gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format, w: s, h: s, d: n, levels: Math.log2(s / cells) - 1, filter: gl.LINEAR_MIPMAP_LINEAR });
    this.view = arr(gl.RG8, GRID * VIEW, GRID); this.viewN = arr(gl.RGB565, GRID * VIEW / 2, GRID); this.shade = arr(gl.RGB565, TURNS * VIEW, TURNS);
    this.state = this.models.sets.map(() => ({ leaves: -1, shadeLeaves: -1, sun: 9 }));
    this.read = gl.createFramebuffer(); this.write = gl.createFramebuffer();
  }

  // The large pictures are only needed while the camera is still being set up and when the season turns: they are given back afterwards.
  open() {
    if (this.temp) return; const { gpu } = this.g, { gl } = gpu, S = GRID * this.big, t = (format) => gpu.texture({ format, w: S, h: S, filter: gl.NEAREST });
    this.temp = [t(gl.RG8), t(gl.RGB565), t(gl.DEPTH_COMPONENT24)]; this.fb = gpu.target([this.temp[0], this.temp[1]], this.temp[2]); this.fb2 = gpu.target([this.temp[1]]);
  }
  close() { if (!this.temp) return; const { gpu } = this.g; this.temp.forEach((t) => gpu.free(t)); gpu.gl.deleteFramebuffer(this.fb); gpu.gl.deleteFramebuffer(this.fb2); this.temp = null; }

  // Halves a square again and again with the box filter of the blit, first into level 0 of a layer, then through its smaller levels.
  shrink(src, from, tex, layer) {
    const { gl } = this.g.gpu; let s = from, read = src;
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.read);
    const step = (attach, target, to) => { attach(gl.READ_FRAMEBUFFER, read); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.write); attach(gl.DRAW_FRAMEBUFFER, target); gl.blitFramebuffer(0, 0, s, s, 0, 0, to, to, gl.COLOR_BUFFER_BIT, gl.LINEAR); read = target; s = to; };
    const attach = (where, t) => (t.layer === undefined ? gl.framebufferTexture2D(where, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t.tex.t, 0) : gl.framebufferTextureLayer(where, gl.COLOR_ATTACHMENT0, t.tex.t, t.level, t.layer));
    while (s > tex.w * 2) { const half = this.half(tex.format, s / 2); step(attach, { tex: half }, s / 2); }
    for (let level = 0; level < tex.levels; level++) step(attach, { tex, level, layer }, tex.w >> level);
  }
  half(format, size) { this.halves ??= new Map(); const k = format + ',' + size; if (!this.halves.has(k)) this.halves.set(k, this.g.gpu.texture({ format, w: size, h: size, filter: this.g.gpu.gl.LINEAR })); return this.halves.get(k); }
  freeHalves() { for (const t of this.halves?.values() ?? []) this.g.gpu.free(t); this.halves = null; }

  draw(prog, set, views, cells, count) {
    const { gpu } = this.g, { gl } = gpu, m = this.models, s = m.sets[set], u = gpu.use(prog), mesh = m.models[s.model], l = mesh.lod[1];
    gpu.bind(0, m.twig); gl.uniform1i(u.tTwig, 0); gpu.bind(1, m.twigN); if (u.tTwigN) gl.uniform1i(u.tTwigN, 1); gpu.bind(2, m.lookTex); gl.uniform1i(u.tLook, 2);
    gl.uniform1f(u.uBox, mesh.box); gl.uniform4fv(u.uViews, views); gl.uniform4f(u.uSize, s.half, s.wide, this.big, 0); gl.uniform2f(u.uCells, cells, 0); gl.uniform1i(u.uLook, s.look);
    gl.disable(gl.CULL_FACE); gl.bindVertexArray(l.vao); gpu.elements(l.count, gl.UNSIGNED_SHORT, 0, count); gl.bindVertexArray(null); gl.enable(gl.CULL_FACE);
  }

  takeViews(set) {
    const { gpu } = this.g, { gl } = gpu, S = GRID * this.big; this.open();
    gpu.bindTarget(this.fb, S, S); gpu.depthTest(true); gl.disable(gl.BLEND);
    gl.clearBufferfv(gl.COLOR, 0, [0, 0, 0, 0]); gl.clearBufferfv(gl.COLOR, 1, [0.5, 0.6, 0.5, 1]); gpu.clearDepth();
    this.draw(this.prog, set, this.eyes, GRID, GRID * GRID);
    this.shrink({ tex: this.temp[0] }, S, this.view, set); this.shrink({ tex: this.temp[1] }, S, this.viewN, set);
  }

  takeShade(set, height) {                                         // height of the sun in radians
    const { gpu } = this.g, { gl } = gpu, S = TURNS * this.big, v = new Float32Array(64); this.open();
    for (let i = 0; i < TURNS * TURNS; i++) { const a = i * Math.PI / 2; v.set([Math.cos(height) * Math.cos(a), Math.sin(height), Math.cos(height) * Math.sin(a), height], i * 4); }
    gpu.bindTarget(this.fb2, S, S); gpu.depthTest(false, false); gl.clearBufferfv(gl.COLOR, 0, [0, 0, 0, 0]);
    gl.enable(gl.BLEND); gl.blendEquation(gl.MAX); gl.blendFunc(gl.ONE, gl.ONE);
    this.draw(this.outline, set, v, TURNS, TURNS * TURNS);
    gl.blendEquation(gl.FUNC_ADD); gl.disable(gl.BLEND); gpu.depthTest(true);
    this.shrink({ tex: this.temp[1] }, S, this.shade, set);
  }

  // Takes at most `most` pictures of the sets in use; returns how many are still to be taken.
  update(used, sun, most) {
    const m = this.models, height = Math.max(0, Math.asin(sun[1])); let left = 0, n = 0;
    for (const i of used) {
      const s = this.state[i], leaves = m.looks[m.sets[i].look].now.leaves, turned = Math.abs(leaves - s.leaves) > LEAF_STEP || (leaves !== s.leaves && (leaves === 0 || leaves === 1));
      if (turned) { if (n < most) { this.takeViews(i); s.leaves = leaves; n++; } else left++; }
      if (Math.abs(height - s.sun) > SUN_STEP || Math.abs(leaves - s.shadeLeaves) > LEAF_STEP) { if (n < most) { this.takeShade(i, height); s.sun = height; s.shadeLeaves = leaves; n++; } else left++; }
    }
    if (!n) this.idle = (this.idle ?? 0) + 1; else this.idle = 0;
    if (this.idle === 60) { this.close(); this.freeHalves(); }
    this.g.gpu.gl.bindFramebuffer(this.g.gpu.gl.FRAMEBUFFER, null);
    return left;
  }
}
