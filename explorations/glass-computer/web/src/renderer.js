// Draws the chip with WebGL2.
//
// Order of a frame: the dark ground, the memory blocks seen from far (one quad per
// block, from precomputed pictures of a cell), then layer by layer from the
// silicon up to metal 5: the rectangles of the visible tiles and, when close
// enough, the rectangles of the visible memory cells; then the stripes of the
// screen and their glow; then the highlighted net and the marks (marks.js) with
// their halo; last the optics pass that turns linear light into the picture.
// Geometry is uploaded once. Per frame only three small textures change: net values,
// RAM bits, and row and column lines. Which wire is marked, and in which ink, stands
// in textures of the same shape, so that thousands of marked wires cost no geometry.
import { LINES, LINES_W, NO_NET, TILE } from "./data.js";
import { AMBER, CELLS_NEAR, FILM, GROUND, LAYERS, MARK, PAD, PAD_LIT, PLATE, ROM_FOCUS, SCREEN_IN_GREY, SILVER, TEAL, curve, etch, exposure, fade, filmAt, glint, linear, plateAlpha, silverAt, steady } from "./look.js";
import * as S from "./shaders.js";

const STRIDE = 12;                          // bytes per static rectangle: 4 x i16, net, spare
const SHAPES_W = 1024;                      // texture width, also written in the shaders
const PICTURE_LAYERS = 5;                   // 0 all lines low, then with bit, row line, column line, second column line high
const RELIEF_FROM = 0.6;                    // px per lambda from which wires cast shadows
const CHANNELS = [3.5, 7];                  // px per lambda where transistor channels fade in
const GLOW_MARGIN = 26;                     // screen pixels around the screen that catch its light
const MARK_STRIDE = 16;                     // bytes per marked shape: 4 x i16, number, kind, time, place; see MARK_VS
export const INK = 12, INKS_W = 256, INKS_H = 16;      // floats per ink, that is three texels; 16 rows of 256 inks
const HALO = 4;                             // the halo is computed with this many pixels in one

// Where the value of a template node comes from, by its role:
// [source, base texel, step along i, step along j, modulus of i, divisor of i, inverted].
// Sources: 1 always high, 3 the bit, 4 its complement, 5 row line, 6 column line,
// 7 second column line, 8 pin. The texels are those of LINES in data.js.
const pin = (base, i = 0, mod = 0, div = 0) => [8, base, i, 0, mod, div, 0];
export const ROLES = {
  gnd: [0], vdd: [1], q: [3], qb: [4],
  r: [5, 0, 0, 1], wl: [5, 0, 0, 1], rn: [5, 0, 0, 1, 0, 0, 1],
  bl: [6, 256, 1, 0], blb: [7, 512, 1, 0], x: [7, 512, 1, 0, 0, 0, 1],
  at: pin(768, 1), ac: pin(776, 1), dis: pin(784), en: pin(785), ws: pin(792, 1, 0, 32), gbl: pin(800, 1),
  bl_even: [6, 256, 2, 0], bl_odd: [6, 257, 2, 0], gbl_even: pin(800, 2), gbl_odd: pin(801, 2),     // tiles that are two columns wide
  d: pin(800, 1, 32), dn: pin(832, 1, 32), rdl: pin(864, 1, 32), we: pin(896, 1, 0, 8), wa: [0], wb: [0], xa: [0],
};
const HOLES = 2;                       // in the plate of one stripe; the same number stands in SCREEN_FS
const WHEN = { bit: 1, row0: 2, row1: 3 };

export class Renderer {
  constructor(canvas, chip) {
    const gl = canvas.getContext("webgl2", { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: "high-performance" });
    if (!gl) throw new Error("This page needs WebGL 2, which this browser does not offer.");
    Object.assign(this, { canvas, gl, chip, scale: 1, grey: 0, owned: false, split: false, silver: SILVER, inkLight: 1, inkLow: 0, crowd: 0, stats: { draws: 0, instances: 0 } });
    // Half floats hold bright light without clipping. Without them, eight bits in sRGB steps do.
    this.hdr = !!(gl.getExtension("EXT_color_buffer_float") || gl.getExtension("EXT_color_buffer_half_float"));
    this.format = this.hdr ? [gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT] : [gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE];
    this.programs = {
      rect: program(gl, S.STATIC_VS, S.RECT_FS), array: program(gl, S.ARRAY_VS, S.RECT_FS),
      channel: program(gl, S.CHANNEL_VS, S.CHANNEL_FS), arrayChannel: program(gl, S.ARRAY_CHANNEL_VS, S.CHANNEL_FS),
      shade: program(gl, S.QUAD_VS, S.SHADE_FS), far: program(gl, S.QUAD_VS, S.FAR_FS), screen: program(gl, S.QUAD_VS, S.SCREEN_FS), pad: program(gl, S.QUAD_VS, S.PAD_FS),
      glow: program(gl, S.QUAD_VS, S.GLOW_FS), blur: program(gl, S.FULL_VS, S.BLUR_FS), final: program(gl, S.FULL_VS, S.FINAL_FS),
      mark: program(gl, S.MARK_VS, S.MARK_FS), tone: program(gl, S.MARK_VS, S.TONE_FS), haze: program(gl, S.FULL_VS, S.HAZE_FS), halo: program(gl, S.FULL_VS, S.HALO_FS),
    };
    this.empty = gl.createVertexArray();
    this.makeBuffers();
    this.makeTextures();
    this.makeTemplates();
    this.makePictures();
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  }

  // -- one-time uploads --------------------------------------------------------

  makeBuffers() {
    const { gl, chip } = this, { rects, cells, transistors: t } = chip;
    const pack = (n, get) => {
      const buffer = new ArrayBuffer(n * STRIDE), s = new Int16Array(buffer), u = new Uint16Array(buffer);
      for (let i = 0; i < n; i++) get(i, s, u, i * 6);
      return this.instances(buffer, gl.STATIC_DRAW);
    };
    this.rectBuffer = pack(rects.total, (i, s, u, o) => { s[o] = rects.x0[i]; s[o + 1] = rects.y0[i]; s[o + 2] = rects.x1[i]; s[o + 3] = rects.y1[i]; u[o + 4] = rects.net[i]; });
    // From far a gate is one small block that carries the value of its output.
    this.cellBuffer = pack(cells.count, (i, s, u, o) => {
      const type = chip.cellTypes[cells.types[cells.type[i]]], out = type.inputs.length;
      s[o] = cells.x[i] + 1; s[o + 1] = cells.y[i] + 9; s[o + 2] = cells.x[i] + cells.w[i] - 1; s[o + 3] = cells.y[i] + chip.rowHeight - 9;
      u[o + 4] = type.outputs.length ? cells.pins[i][out] : NO_NET;
    });
    this.transistorBuffer = pack(t.count, (i, s, u, o) => { s[o] = t.x0[i]; s[o + 1] = t.y0[i]; s[o + 2] = t.x1[i]; s[o + 3] = t.y1[i]; u[o + 4] = t.net[i]; u[o + 5] = t.kind[i]; });
    this.hotBuffer = this.instances(new ArrayBuffer(STRIDE), gl.DYNAMIC_DRAW);
    this.hotCount = 0;
    this.markBuffer = this.instances(new ArrayBuffer(MARK_STRIDE), gl.DYNAMIC_DRAW, MARK_STRIDE);
    this.marked = { nets: [0, 0], lines: [0, 0], things: [0, 0], spots: [0, 0], small: [0, 0] };
  }

  instances(data, usage, stride = STRIDE) {
    const { gl } = this, vao = gl.createVertexArray(), vbo = gl.createBuffer();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
    gl.bufferData(gl.ARRAY_BUFFER, data, usage);
    gl.enableVertexAttribArray(0); gl.vertexAttribDivisor(0, 1);
    gl.enableVertexAttribArray(1); gl.vertexAttribDivisor(1, 1);
    const buffer = { vao, vbo, stride, at: -1 };
    this.pointAt(buffer, 0);
    gl.bindVertexArray(null);
    return buffer;
  }

  /** WebGL has no "first instance", so the attributes are moved instead. */
  pointAt(buffer, first) {
    if (buffer.at === first) return;
    const { gl } = this;
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer.vbo);
    const { stride } = buffer;
    gl.vertexAttribIPointer(0, 4, gl.SHORT, stride, first * stride);
    gl.vertexAttribIPointer(1, (stride - 8) / 2, gl.UNSIGNED_SHORT, stride, first * stride + 8);
    buffer.at = first;
  }

  texture(format, w, h, type, data, { filter = "NEAREST", mip = false, wrap = "CLAMP_TO_EDGE" } = {}) {
    const { gl } = this, t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    const base = { [gl.RG8]: gl.RG, [gl.R8]: gl.RED, [gl.RGBA16I]: gl.RGBA_INTEGER, [gl.RGBA16F]: gl.RGBA, [gl.RGBA32F]: gl.RGBA, [gl.SRGB8_ALPHA8]: gl.RGBA, [gl.R16UI]: gl.RED_INTEGER }[format];
    gl.texImage2D(gl.TEXTURE_2D, 0, format, w, h, 0, base, type, data);
    if (mip) gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl[filter]);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl[filter]);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl[wrap]);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl[wrap]);
    return { t, w, h, format, base, type };
  }

  makeTextures() {
    const { gl, chip } = this;
    const rows = Math.ceil(chip.nets.length / 256);
    this.netTexture = this.texture(gl.RG8, 256, rows, gl.UNSIGNED_BYTE, new Uint8Array(512 * rows));
    this.ramTexture = this.texture(gl.RG8, 256, 192, gl.UNSIGNED_BYTE, new Uint8Array(256 * 192 * 2), { filter: "LINEAR", mip: true });
    this.lineTexture = this.texture(gl.RG8, LINES_W, chip.macros.length, gl.UNSIGNED_BYTE, new Uint8Array(LINES_W * chip.macros.length * 2));
    this.romTexture = this.texture(gl.R8, 256, 768, gl.UNSIGNED_BYTE, new Uint8Array(256 * 768), { filter: "LINEAR", mip: true });
    const numbers = (w, h) => this.texture(gl.R16UI, w, h, gl.UNSIGNED_SHORT, new Uint16Array(w * h));
    this.marks = { inks: this.texture(gl.RGBA32F, INK / 4 * INKS_W, INKS_H, gl.FLOAT, new Float32Array(INK * INKS_W * INKS_H)), nets: numbers(256, rows), lines: numbers(LINES_W, chip.macros.length), bits: numbers(256, 192), owners: numbers(128, 144) };
    const [f, , type] = this.format;
    const glow = (w, h) => this.target(this.texture(f, w, h, type, null, { filter: "LINEAR" }));
    this.glowSize = [128 + 2 * GLOW_MARGIN, 144 + 2 * GLOW_MARGIN];
    const [w, h] = this.glowSize;
    this.glowNear = [glow(w, h), glow(w, h)];
    this.glowWide = [glow(w >> 1, h >> 1), glow(w >> 1, h >> 1)];
  }

  target(texture) {
    const { gl } = this, fb = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture.t, 0);
    const state = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
    if (state !== gl.FRAMEBUFFER_COMPLETE) throw new Error(`Cannot draw into a texture (framebuffer status 0x${state.toString(16)})`);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return { ...texture, fb };
  }

  /** The bits of the program and table memory: 32 to a row, one bank beside the other. */
  setRom(rom, tables) {
    const { gl } = this, data = new Uint8Array(256 * 768);
    const put = (words, bank0) => words.forEach((word, i) => {
      const bank = bank0 + (i >> 8);
      for (let k = 0; k < 32; k++) if ((word >>> k) & 1) data[((bank >> 3) * 256 + (i & 255)) * 256 + (bank & 7) * 32 + k] = 255;
    });
    put(rom, 0);
    put(tables, 16);
    gl.bindTexture(gl.TEXTURE_2D, this.romTexture.t);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 256, 768, gl.RED, gl.UNSIGNED_BYTE, data);
    gl.generateMipmap(gl.TEXTURE_2D);
  }

  /** Flattens the templates into one integer texture and lists what to draw per layer. */
  makeTemplates() {
    const { gl, chip } = this, texels = [];
    this.shapes = {};
    const add = (list) => {
      const first = texels.length / 12;
      for (const [x0, y0, x1, y1, role, isP] of list) {
        const code = role == null ? [0] : ROLES[role];
        if (!code) throw new Error(`Unknown role "${role}" in a memory template`);
        const [src, base = 0, i = 0, j = 0, mod = 0, div = 0, inv = 0] = code;
        texels.push(x0, y0, x1, y1, src, base, i, j, mod, div, inv, isP ? 1 : 0);
      }
      return { first, count: list.length };
    };
    for (const [name, t] of Object.entries(chip.templates)) {
      const byLayer = {};
      const own = name === "ram_plate" ? "m5" : null;            // the stripes are drawn by their own program
      if (own) Object.assign(this, plateOf(t));
      for (const [layer, x0, y0, x1, y1, role] of t.rects) if (layer !== own) (byLayer[layer] ??= []).push([x0, y0, x1, y1, role]);
      this.shapes[name] = { w: t.w, h: t.h, layers: Object.fromEntries(Object.entries(byLayer).map(([l, list]) => [l, add(list)])) };
    }
    // Transistors belong to an array of a kind of block, not to a template: the program
    // memory has its row line in one template and the diffusion of a one in another.
    const gates = {};
    for (const a of chip.arrays) gates[a.kindSlot] ??= add(gatesOf(a, chip.arrays.filter((b) => b.row === a.row && sameGrid(a, b)), chip.templates));
    const rows = Math.ceil(texels.length / 4 / SHAPES_W), data = new Int16Array(SHAPES_W * rows * 4);
    data.set(texels);
    this.shapeTexture = this.texture(gl.RGBA16I, SHAPES_W, rows, gl.SHORT, data);
    this.arrays = chip.arrays.map((v) => ({ ...v, shapes: this.shapes[v.template], gates: gates[v.kindSlot], whenCode: v.when ? WHEN[v.when] : 0, near: CELLS_NEAR, focus: v.macro.kind === "ram" ? 1 : ROM_FOCUS }));
  }

  /** Pictures of each repeated cell group for the view from far. The colour of a
   *  pixel is a sum over the lines that are high, so one picture per line is enough. */
  makePictures() {
    const { gl } = this;
    this.far = [];
    const groups = {};                      // kind of block, upside down or not -> [{ slot of the leading array, members, picture }]
    this.chip.macros.forEach((m, row) => {
      const arrays = this.arrays.filter((a) => a.row === row);
      const form = groups[`${m.kind} ${!!m.flipy}`] ??= groupArrays(arrays).map((g) => ({ ...g, picture: this.paintPicture(g.members) }));
      for (const g of form) this.far.push({ ...arrays[g.slot], picture: g.picture, group: pictureCells(arrays[g.slot]) });
    });
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  paintPicture(members) {
    const { gl } = this, f = members[0], [gx, gy] = pictureCells(f), cw = Math.abs(f.dx) * gx, ch = Math.abs(f.dy) * gy;
    const scale = Math.min(8, Math.max(3, 128 / Math.min(cw, ch)), 1024 / Math.max(cw, ch));
    const w = Math.round(cw * scale), h = Math.round(ch * scale);
    const texture = gl.createTexture(), [format, base, type] = this.format, fb = gl.createFramebuffer();
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, texture);
    gl.texImage3D(gl.TEXTURE_2D_ARRAY, 0, format, w, h, PICTURE_LAYERS, 0, base, type, null);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.viewport(0, 0, w, h);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    // Seen as a small window onto the group, with the opacities of the zoom where the pictures hand over.
    const low = f.dy < 0 ? f.y + f.dy * (gy - 1) : f.y;
    const view = { camI: [f.x, low], camF: [cw / 2, ch / 2], z: scale, size: [w, h], look: f.near[0] };
    for (let k = 0; k < PICTURE_LAYERS; k++) {
      gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, texture, 0, k);
      gl.clearColor(...GROUND, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      for (const name of this.chip.layerNames) for (const a of members) {
        if (a.when === "bit" && k !== 1) continue;
        const half = a.when && a.when !== "bit" ? 0.5 : 1;
        // Neighbours reach over the edge of the picture, so draw one cell more on each side.
        this.drawArray(a, name, view, { cell0: [-gx, -gy], cells: [3 * gx, 3 * gy], forced: [99, 3, 5, 6, 7][k], alpha: LAYERS[name].alpha(f.near[0]) * half, when: 0 });
      }
    }
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, texture);
    gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.REPEAT);
    gl.deleteFramebuffer(fb);
    return texture;
  }

  // -- per frame ----------------------------------------------------------------

  resize(width, height, pixelRatio) {
    const { gl, canvas } = this, w = Math.round(width * pixelRatio), h = Math.round(height * pixelRatio);
    if (canvas.width === w && canvas.height === h && this.scene) return;
    canvas.width = w;
    canvas.height = h;
    this.ratio = pixelRatio;
    if (this.scene) { gl.deleteTexture(this.scene.t); gl.deleteFramebuffer(this.scene.fb); }
    const [format, , type] = this.format;
    this.scene = this.target(this.texture(format, w, h, type, null, { filter: "LINEAR" }));
    for (const t of this.haze ?? []) { gl.deleteTexture(t.t); gl.deleteFramebuffer(t.fb); }
    this.haze = [0, 1].map(() => this.target(this.texture(format, Math.ceil(w / HALO), Math.ceil(h / HALO), type, null, { filter: "LINEAR" })));
  }

  upload(texture, data) {
    const { gl } = this;
    gl.bindTexture(gl.TEXTURE_2D, texture.t);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, texture.w, texture.h, texture.base, texture.type, data);
  }

  /** Values from the simulation, two bytes each: value and recent change. */
  setValues({ nets, ram, lines }) {
    const { gl } = this;
    this.nets = nets;
    this.upload(this.netTexture, nets);
    this.upload(this.ramTexture, ram);
    gl.generateMipmap(gl.TEXTURE_2D);
    this.upload(this.lineTexture, lines);
  }

  /** Rectangles to show on top: [[x0, y0, x1, y1], ...] in chip units. With `live` each one
   *  has a net as fifth number, and it is bright only while that net is high. */
  setHighlight(rects, live = false) {
    const { gl } = this, n = rects.length, buffer = new ArrayBuffer(Math.max(1, n) * STRIDE), s = new Int16Array(buffer), u = new Uint16Array(buffer);
    rects.forEach((r, i) => { s.set(r.slice(0, 4), i * 6); u[i * 6 + 4] = live ? r[4] : NO_NET; });
    gl.bindBuffer(gl.ARRAY_BUFFER, this.hotBuffer.vbo);
    gl.bufferData(gl.ARRAY_BUFFER, buffer, gl.DYNAMIC_DRAW);
    this.hotCount = n;
    this.hotLow = live ? [HOT_HALO.map((c) => 0.08 * c), HOT_ZERO] : [HOT_HALO, HOT];
  }

  /** From marks.js: numbers of inks for all nets, lines, bits and pixels, and the inks. Only what is given changes. */
  setMarks(parts) { for (const [name, data] of Object.entries(parts)) this.upload(this.marks[name], data); }
  /** The shapes of everything that is marked. sections: name -> [first, count]: `nets` the large pieces of nets,
   *  `lines` those of lines in memory blocks, `things` gates, bits and so on, `spots`, and `small` the contacts of nets.
   *  Besides, `crowd` is 0 if there is so little that it needs help to be found, and 1 if the chip is full of it. */
  setMarkShapes(data, sections) {
    const { gl } = this;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.markBuffer.vbo);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW);
    this.marked = sections;
  }

  /** Draw one frame. look: { dim 0..1 how much the rest steps back, hot 0..1, time }. */
  draw(camera, look = {}) {
    const { gl, chip } = this, { dim = 0, hot = 0 } = look, ratio = this.ratio;
    this.stats = { draws: 0, instances: 0 };
    const z = camera.z, size = [this.canvas.width, this.canvas.height];
    // The middle of the free window part is the camera point; the shaders want the middle of the canvas.
    const [cx, cy] = camera.toChip(camera.width / 2, camera.height / 2);
    const camI = [Math.floor(cx), Math.floor(cy)];
    const view = { camI, camF: [cx - camI[0], cy - camI[1]], z: z * ratio, size, look: z };
    const [x0, y0, x1, y1] = camera.bounds();
    this.inkLight = 1 / exposure(z);
    this.inkLow = MARK.low(z);
    this.silver = SILVER.map((c) => c * silverAt(z));
    this.current = null;                         // so that every program gets the grey and the inks of this frame
    this.paintGlow();
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.scene.fb);
    gl.viewport(0, 0, ...size);
    gl.clearColor(...GROUND, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);

    const visible = this.arrays.map((a) => ({ a, range: visibleCells(a, x0, y0, x1, y1) })).filter((v) => v.range);
    for (const f of this.far) this.drawFar(f, view, [x0, y0, x1, y1]);
    const cellsFar = 1 - fade(z, 0.28, 0.6);
    if (cellsFar > 0) this.drawRects(this.cellBuffer, [[0, chip.cells.count]], view, { low: CELL_LOW, high: CELL_HIGH, alpha: 0.8 * cellsFar, film: FILM.logic, marked: false });

    const margin = TILE / 2, ranges = (layer, tiny) => this.tileRanges(layer, x0 - margin, y0 - margin, x1 + margin, y1 + margin, tiny);
    // The pictures of the memory cells have no relief. It comes when the cells themselves have taken over.
    const relief = fade(z, RELIEF_FROM, RELIEF_FROM * 2.2), cellRelief = fade(z, CELLS_NEAR[1], 1.5 * CELLS_NEAR[1]);
    for (const layer of chip.layers) {
      const look = LAYERS[layer.name], alpha = look.alpha(z);
      const near = visible.map(({ a, range }) => ({ a, range, alpha: look.alpha(z * a.focus) * fade(z, a.near[0], Math.sqrt(a.near[0] * a.near[1])), soft: look.soft(z * a.focus) * ratio, glass: look.glass(z * a.focus), relief: cellRelief })).filter((v) => v.alpha > 0.004 && v.a.shapes.layers[layer.name]);
      if (alpha > 0.004 || near.length) {
        const list = alpha > 0.004 ? ranges(layer, z > 0.5) : [], film = look.metal ? FILM.logic : null, own = { alpha, soft: look.soft(z) * ratio, glass: look.glass(z), relief };
        // options: what is drawn, from how far out of focus, how glassy and how raised the layer is there
        const pass = (options, among = near) => {
          this.drawRects(this.rectBuffer, list, view, { low: look.low, high: look.high, alpha, ...options(own) });
          for (const v of among) this.drawArray(v.a, layer.name, view, { cell0: v.range.cell0, cells: v.range.cells, alpha: v.alpha, ...options(v) });
        };
        if (relief > 0 && look.raise) {
          const px = Math.min(1.6, 0.5 + 0.07 * z) * ratio, drop = look.raise * Math.min(z, 14) * 0.22 * ratio;
          const raised = cellRelief > 0 ? near : [];
          pass(({ soft, glass, relief }) => ({ tone: [0, 0, 0.7 * relief * (1 - 0.7 * glass)], shift: [drop * 0.7, -drop], soft: soft + drop * 0.6 }), raised);
          pass(({ soft, glass, relief }) => ({ tone: [1.7, 0.015, relief * (1 - glass)], shift: [-px * 0.7, px], soft }), raised);
        }
        pass(({ soft, glass, relief }) => ({ grow: 0.35 * relief, grain: (look.metal ? 0.22 : 0.12) * fade(z, 0.5, 2), glass, film, soft }));
      }
      if (layer.name === "poly") this.drawChannels(view, visible, ranges);
      if (layer.name === "m5") { this.drawPads(view, [x0, y0, x1, y1]); this.drawScreen(view, z); }
    }
    if (dim > 0.004) {
      gl.blendColor(dim, dim, dim, dim);
      gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE_MINUS_CONSTANT_ALPHA);
      this.quad("shade", view, [x0 - 1, y0 - 1, x1 + 1, y1 + 1]);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    }
    if (hot > 0.004 && this.hotCount) {
      const all = [[0, this.hotCount]], px = Math.max(1, 0.16 * z) * ratio;
      const [halo, wire] = this.hotLow;
      this.drawRects(this.hotBuffer, all, view, { low: halo, high: HOT_HALO, alpha: 0.34 * hot, soft: 2.5 * px, grow: 1.5 * px, additive: true, lit: 1, marked: false });
      this.drawRects(this.hotBuffer, all, view, { low: wire, high: HOT, alpha: 0.95 * hot, grow: 0.4 * ratio, lit: 1, marked: false });
    }
    this.drawMarks(view, z);
    this.finish(z, look);
  }

  /** What is marked, above everything else: its halo, the tone inside of things, then the shapes. Near by a wire has
   *  the colour in its own layer already, and this pass only lets the parts through that are hidden under others. */
  drawMarks(view, z) {
    const { nets, lines, things, spots, small } = this.marked;
    if (!lines[1] && !things[1] && !spots[1] && !nets[1]) return;
    const { gl, ratio } = this, rest = MARK.least * ratio, few = nets[1] <= MARK.many, crowd = (a, b) => a + (b - a) * this.crowd;
    const wires = few ? MARK.overNets(z) : 1 - fade(z, ...MARK.ownColour), shown = [...(wires > 0.01 ? [nets] : []), lines, things, spots, ...(z > MARK.smallFrom && few ? [small] : [])];
    const shapes = (name, ranges, view, scale, over) => {
      const u = this.use(name);
      this.setView(u, view);
      u.sampler("u_nets", 0, this.netTexture.t); u.sampler("u_lines", 2, this.lineTexture.t); u.sampler("u_ram", 3, this.ramTexture.t);
      u.f("u_least", Math.max(1, rest * scale)); u.f("u_spot", MARK.spot * ratio * scale); u.i("u_haze", scale < 1 ? 1 : 0); u.f("u_pixel", ratio * scale); u.vec4("u_over", over);
      u.f("u_hair", MARK.hair * ratio * scale); u.f("u_lift", MARK.lift); u.f("u_tone", MARK.tone);
      gl.bindVertexArray(this.markBuffer.vao);
      let from = 0, count = 0;
      const paint = () => { if (count) { this.pointAt(this.markBuffer, from); this.strip(count, this.markBuffer.vao); } };
      for (const [first, n] of ranges) if (n) { if (first === from + count) count += n; else { paint(); from = first; count = n; gl.bindVertexArray(this.markBuffer.vao); } }
      paint();
    };
    const glow = MARK.glow(z);
    if (glow > 0.01) {
      const [a, b] = this.haze, [w, h] = [a.w, a.h];
      gl.bindFramebuffer(gl.FRAMEBUFFER, a.fb);
      gl.viewport(0, 0, w, h);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      shapes("mark", shown.filter((s) => s !== small), { ...view, z: view.z / HALO, size: [w, h] }, 1 / HALO, [1, 1, 1, 1]);
      gl.disable(gl.BLEND);
      const u = this.use("haze");
      for (const [from, to, dir] of [[a, b, [1 / w, 0]], [b, a, [0, 1 / h]]]) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, to.fb);
        u.sampler("u_source", 0, from.t); u.vec2("u_dir", dir); u.f("u_sigma", crowd(...MARK.halo) * ratio / HALO);
        this.strip(1);
      }
      gl.enable(gl.BLEND);
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.scene.fb);
      gl.viewport(0, 0, ...view.size);
      const v = this.use("halo");
      v.sampler("u_source", 0, a.t); v.f("u_most", crowd(...MARK.most) * glow); v.vec2("u_view", view.size); v.vec2("u_whole", [w * HALO, h * HALO]);
      this.strip(1);
    }
    if (things[1] && z > MARK.toneFrom) {
      gl.blendFunc(gl.DST_COLOR, gl.ZERO);
      shapes("tone", [things], view, 1, [1, 1, 1, 1]);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    }
    const inBlocks = MARK.overBlocks(z);
    shapes("mark", shown, view, 1, [wires, inBlocks, 1, 1]);
  }

  finish(z, { brightness = 1 }) {
    const { gl } = this;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    gl.disable(gl.BLEND);
    const u = this.use("final");
    u.sampler("u_scene", 0, this.scene.t);
    u.f("u_exposure", exposure(z)); u.f("u_dim", brightness);
    u.vec2("u_size", [this.canvas.width, this.canvas.height]);
    this.strip(1);
  }

  use(name) {
    const p = this.programs[name];
    if (this.current !== p) {
      this.gl.useProgram(p.program);
      this.current = p;
      const { inks, nets, lines, bits, owners } = this.marks;
      p.sampler("u_inks", 6, inks.t); p.sampler("u_netMarks", 7, nets.t); p.sampler("u_lineMarks", 8, lines.t); p.sampler("u_bitMarks", 9, bits.t); p.sampler("u_owners", 10, owners.t);
      p.f("u_inkLight", this.inkLight); p.f("u_inkLow", this.inkLow); p.f("u_grey", this.grey); p.vec3("u_silver", this.silver); p.i("u_owned", this.owned ? 1 : 0); p.i("u_split", this.split ? 1 : 0);
    }
    return p;
  }

  strip(count, vao = this.empty) {
    this.gl.bindVertexArray(vao);
    this.gl.drawArraysInstanced(this.gl.TRIANGLE_STRIP, 0, 4, count);
    this.stats.draws++;
    this.stats.instances += count;
  }

  setView(u, view) {
    u.ivec2("u_camI", view.camI); u.vec2("u_camF", view.camF); u.f("u_z", view.z); u.vec2("u_view", view.size);
  }

  quad(name, view, box, more = () => {}) {
    const u = this.use(name);
    this.setView(u, view);
    u.vec4("u_box", box);
    more(u);
    this.strip(1);
  }

  setPaint(u, view, { low, high, alpha, soft = 0, grow = 0, shift = [0, 0], tone = [1, 0, 1], grain = 0, glass = 0, film = null, lit = steady(view.look), marked = true }) {
    this.setView(u, view);
    u.i("u_marked", marked ? 1 : 0);
    u.vec3("u_low", low); u.vec3("u_high", high); u.f("u_alpha", alpha); u.f("u_steady", lit); u.f("u_glint", glint(view.look));
    u.vec4("u_tone", [...tone, 0]); u.f("u_soft", soft); u.f("u_grow", grow); u.vec2("u_shift", shift); u.f("u_grain", grain); u.f("u_glass", glass); u.f("u_rim", Math.max(1.5, 0.45 * view.z));
    u.vec3("u_film", film ? [film[0] * filmAt(view.look), film[1], view.size[1]] : [0, 0, 1]);
    u.vec2("u_camChip", [(view.camI[0] % 1024) + view.camF[0], (view.camI[1] % 1024) + view.camF[1]]);
  }

  drawRects(buffer, ranges, view, paint) {
    const { gl } = this, u = this.use("rect");
    this.setPaint(u, view, paint);
    u.sampler("u_nets", 0, this.netTexture.t);
    if (paint.additive) gl.blendFunc(gl.ONE, gl.ONE);
    gl.bindVertexArray(buffer.vao);
    for (const [first, count] of ranges) if (count) { gl.bindVertexArray(buffer.vao); this.pointAt(buffer, first); this.strip(count, buffer.vao); }
    if (paint.additive) gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  }

  /** Instance ranges of a layer that can touch the box: the long rectangles and one run per tile row. */
  tileRanges({ base, start, tiles }, x0, y0, x1, y1, tiny) {
    const { x: nx, y: ny } = this.chip.tiles;
    const a = Math.max(0, Math.floor(x0 / TILE)), b = Math.min(nx - 1, Math.floor(x1 / TILE));
    const c = Math.max(0, Math.floor(y0 / TILE)), d = Math.min(ny - 1, Math.floor(y1 / TILE));
    const out = [[base + start[0], start[1] - start[0]]];
    if (a > b || c > d) return out;
    for (const offset of tiny ? [1, 1 + tiles] : [1]) for (let y = c; y <= d; y++) {
      const first = base + start[offset + y * nx + a], end = base + start[offset + y * nx + b + 1], last = out.at(-1);
      // A short gap costs less than another draw call.
      if (first - (last[0] + last[1]) < 400) last[1] = end - last[0]; else out.push([first, end - first]);
    }
    return out;
  }

  bindArray(u, a, { cell0, cells, forced = -1, when = a.whenCode }) {
    u.sampler("u_shapes", 1, this.shapeTexture.t); u.sampler("u_lines", 2, this.lineTexture.t); u.sampler("u_ram", 3, this.ramTexture.t); u.sampler("u_rom", 4, this.romTexture.t);
    u.ivec2("u_origin", [a.x, a.y]); u.ivec2("u_step", [a.dx, a.dy]); u.ivec2("u_size", [a.w, a.h]); u.ivec2("u_flip", a.flips);
    u.ivec2("u_cell0", cell0); u.ivec2("u_cells", cells);
    u.i("u_when", when); u.i("u_bank", a.bank); u.i("u_row", a.row); u.i("u_forced", forced);
  }

  drawArray(a, layerName, view, options) {
    const part = a.shapes.layers[layerName];
    if (!part) return;
    const look = LAYERS[layerName], u = this.use("array");
    this.setPaint(u, view, { low: look.low, high: look.high, ...options });
    this.bindArray(u, a, options);
    u.i("u_first", part.first); u.i("u_count", part.count);
    u.vec3("u_teal", TEAL); u.vec3("u_amber", AMBER);
    u.i("u_screenRows", a.macro.kind === "ram" && options.forced === undefined ? 144 : 0);
    this.strip(part.count * options.cells[0] * options.cells[1]);
  }

  drawFar(f, view, box) {
    const z = view.look, middle = Math.sqrt(f.near[0] * f.near[1]);
    const alpha = 1 - fade(z, middle, f.near[1]);
    if (alpha <= 0) return;
    const w = Math.abs(f.dx) * f.nx, h = Math.abs(f.dy) * f.ny, left = f.x, low = f.dy < 0 ? f.y + f.dy * (f.ny - 1) : f.y;
    if (left > box[2] || left + w < box[0] || low > box[3] || low + h < box[1]) return;
    this.quad("far", view, [left, low, left + w, low + h], (u) => {
      const { gl } = this;
      u.f("u_alpha", alpha);
      const [strength, phase] = FILM[f.template] ?? FILM.block;
      u.vec3("u_film", [strength * filmAt(z), phase, view.size[1]]);
      u.vec2("u_first", [f.x, f.dy < 0 ? f.y - f.dy : f.y]);
      u.vec2("u_step", [f.dx, f.dy]);
      u.vec2("u_group", [f.group[0], f.dy < 0 ? -f.group[1] : f.group[1]]);
      gl.activeTexture(gl.TEXTURE5);
      gl.bindTexture(gl.TEXTURE_2D_ARRAY, f.picture);
      u.i("u_picture", 5);
      u.sampler("u_lines", 2, this.lineTexture.t); u.sampler("u_ram", 3, this.ramTexture.t); u.sampler("u_rom", 4, this.romTexture.t);
      const cells = f.template === "ram_cell" ? 1 : f.template === "rom_cell" ? 2 : 0;
      u.i("u_row", f.row); u.i("u_bank", f.bank); u.i("u_kind", cells);
      const columns = cells === 1 || f.template === "ram_column" ? [LINES.colA, LINES.colB] : cells === 2 || f.template === "rom_head" ? [LINES.colA, -1] : [-1, -1];
      u.f("u_columnGain", 0.12 + 0.88 * fade(z, 0.4, f.near[0]));
      u.f("u_etch", cells === 1 ? etch.ram(z) : cells === 2 ? etch.rom(z) : 0);
      // A single lit row must stay visible when rows are thinner than a pixel.
      u.vec4("u_bases", [f.ny > 1 ? LINES.row : -1, ...columns, 1 + 5 * (1 - fade(z, 0.05, 0.6))]);
    });
  }

  drawChannels(view, visible, ranges) {
    const z = view.look, alpha = fade(z, ...CHANNELS);
    if (alpha <= 0) return;
    const set = (u) => { this.setView(u, view); u.f("u_alpha", alpha); u.vec3("u_nOn", N_ON); u.vec3("u_pOn", P_ON); };
    let u = this.use("channel");
    set(u);
    u.sampler("u_nets", 0, this.netTexture.t);
    const { start } = this.chip.transistors;
    this.gl.bindVertexArray(this.transistorBuffer.vao);
    for (const [first, count] of ranges({ base: 0, start: this.transistorStart ??= Uint32Array.from([0, ...start]), tiles: start.length - 1 }, false)) if (count) {
      this.gl.bindVertexArray(this.transistorBuffer.vao);
      this.pointAt(this.transistorBuffer, first);
      this.strip(count, this.transistorBuffer.vao);
    }
    u = this.use("arrayChannel");
    set(u);
    for (const { a, range } of visible) if (a.gates.count) {
      this.bindArray(u, a, range);
      u.i("u_first", a.gates.first); u.i("u_count", a.gates.count);
      this.strip(a.gates.count * range.cells[0] * range.cells[1]);
    }
  }

  drawPads(view, box) {
    for (const p of this.chip.pads) {
      if (p.x > box[2] || p.x + p.w < box[0] || p.y > box[3] || p.y + p.h < box[1]) continue;
      // A key that is held lights its pad. The supply pads never change, so they stay metal.
      const value = p.net > 1 && p.net !== NO_NET ? this.nets[2 * p.net] / 255 : 0;
      this.quad("pad", view, [p.x, p.y, p.x + p.w, p.y + p.h], (u) => { u.f("u_value", value); u.vec3("u_metal", PAD); u.vec3("u_lit", PAD_LIT); });
    }
  }

  /** The array of stripes, or null while the chip has none. */
  get plates() { return this.platesArray ??= this.arrays.find((a) => a.template === "ram_plate"); }

  drawScreen(view, z) {
    const lamp = 1 - (1 - SCREEN_IN_GREY) * this.grey, a = this.plates, top = a.y + a.h, low = a.y + a.dy * (a.ny - 1), right = a.x + a.dx * a.nx;
    this.quad("screen", view, [a.x, low, right, top], (u) => {
      // Seen from far the dark gaps between the stripes would beat against the pixel grid, so they close.
      const open = fade(z, 0.1, 0.5), [px0, py0, px1, py1] = this.plate;
      u.vec2("u_first", [a.x, a.dy < 0 ? a.y - a.dy : a.y]); u.vec2("u_step", [a.dx, a.dy]); u.vec4("u_plate", [px0 * open, py0 * open, a.w + (px1 - a.w) * open, a.h + (py1 - a.h) * open]); u.vec2("u_cells", [a.nx, a.ny]);
      u.f("u_alpha", plateAlpha(z));
      this.holes.forEach((h, k) => u.vec4(`u_holes[${k}]`, h));
      u.f("u_open", open);
      u.sampler("u_ram", 3, this.ramTexture.t);
      u.vec3("u_teal", TEAL.map((c) => c * LAMP(z) * lamp)); u.vec3("u_amber", AMBER.map((c) => c * LAMP(z) * lamp)); u.vec3("u_dark", PLATE);
    });
    const { gl } = this, mx = (GLOW_MARGIN / 128) * (right - a.x), my = (GLOW_MARGIN / 144) * (top - low);
    this.quad("glow", view, [a.x - mx, low - my, right + mx, top + my], (u) => {
      u.sampler("u_near", 0, this.glowNear[1].t); u.sampler("u_wide", 1, this.glowWide[1].t);
      u.vec3("u_teal", TEAL); u.vec3("u_amber", AMBER);
      u.f("u_strength", GLOW * lamp * (this.owned ? 1 - this.grey : 1) * (1 - 0.86 * fade(z, 0.16, 1.4)));
    });
    gl.activeTexture(gl.TEXTURE0);
  }

  paintGlow() {
    const { gl } = this, u = this.use("blur"), [w, h] = this.glowSize;
    gl.disable(gl.BLEND);
    const pass = (to, from, dir, sigma, gather) => {
      gl.bindFramebuffer(gl.FRAMEBUFFER, to.fb);
      gl.viewport(0, 0, to.w, to.h);
      u.sampler("u_source", 0, from.t);
      u.vec2("u_dir", dir); u.f("u_sigma", sigma); u.i("u_gather", gather ? 1 : 0);
      u.vec4("u_field", [GLOW_MARGIN / w, GLOW_MARGIN / h, 128 / w, 144 / h]);
      this.strip(1);
    };
    pass(this.glowNear[0], this.ramTexture, [1 / w, 0], 1.6, true);
    pass(this.glowNear[1], this.glowNear[0], [0, 1 / h], 1.6, false);
    pass(this.glowWide[0], this.glowNear[1], [1 / w, 0], 8, false);
    pass(this.glowWide[1], this.glowWide[0], [0, 1 / h], 8, false);
  }
}

const CELL_LOW = linear("#4a4450"), CELL_HIGH = linear("#c4a78f");
const HOT = [1.5, 1.42, 1.25], HOT_HALO = [0.9, 0.75, 0.5], HOT_ZERO = [0.17, 0.14, 0.11];
const N_ON = linear("#8ff2cd").map((c) => c * 1.1), P_ON = linear("#ffc27d").map((c) => c * 1.1);
const LAMP = curve([[0.12, 1.55], [0.5, 1.05], [2, 0.9]]), GLOW = 1.0;

/** Outline of the metal 5 plate of one RAM cell and the slots in it, which the design
 *  rules ask for in a plate as wide as this. The template lists them as `slots`, or
 *  has the plate in pieces with the slots between them. */
export function plateOf({ w, h, rects, slots = [] }) {
  const m5 = rects.filter((r) => r[0] === "m5"), side = (k, pick) => pick(...m5.map((r) => r[k]));
  if (!m5.length) throw new Error("No m5 plate in the template ram_plate");
  const plate = [side(1, Math.min), side(2, Math.min), side(3, Math.max), side(4, Math.max)], holes = [...slots], [x0, y0, x1, y1] = plate;
  const covered = (x, y) => [...m5.map((r) => r.slice(1, 5)), ...holes].some((r) => x >= r[0] && x < r[2] && y >= r[1] && y < r[3]);
  if (!slots.length) for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) if (!covered(x, y)) {
    let right = x + 1, top = y + 1;
    while (right < x1 && !covered(right, y)) right++;
    while (top < y1 && !covered(x, top)) top++;
    holes.push([x, y, right, top]);
  }
  if (holes.length > HOLES) throw new Error(`The m5 plate has ${holes.length} holes, more than the ${HOLES} the page can draw`);
  // The program for the stripes knows nothing of turned cells.
  const same = ([a, b, c, d]) => [plate, ...holes].some((r) => r[0] === a && r[1] === b && r[2] === c && r[3] === d);
  for (const [a, b, c, d] of [plate, ...holes]) if (!same([w - c, b, w - a, d]) || !same([a, h - d, c, h - b])) throw new Error("The m5 plate must be symmetrical");
  while (holes.length < HOLES) holes.push([0, 0, 0, 0]);
  return { plate, holes };
}

/** Range of cells of an array that touch the box, or null. */
function visibleCells(a, x0, y0, x1, y1) {
  const span = (at, step, size, n, lo, hi) => {
    // cell k covers [at + step k, at + step k + size]
    const k1 = step > 0 ? Math.floor((lo - at - size) / step) : Math.floor((hi - at) / step), k2 = step > 0 ? Math.ceil((hi - at) / step) : Math.ceil((lo - at - size) / step);
    return [Math.max(0, k1), Math.min(n - 1, k2)];
  };
  const [i0, i1] = span(a.x, a.dx, a.w, a.nx, x0, x1), [j0, j1] = span(a.y, a.dy, a.h, a.ny, y0, y1);
  return i0 > i1 || j0 > j1 ? null : { cell0: [i0, j0], cells: [i1 - i0 + 1, j1 - j0 + 1] };
}

/** Arrays on the same grid share a picture. A narrow array inside the cells of a wider one belongs to it. */
function groupArrays(arrays) {
  const groups = [];
  arrays.forEach((a, slot) => {
    if (a.template === "ram_plate") return;
    const lead = groups.find(({ members: [f] }) => f.dx === a.dx && f.dy === a.dy && f.ny === a.ny && f.y === a.y && a.x >= f.x && a.x < f.x + Math.abs(f.dx));
    if (lead) lead.members.push(a); else groups.push({ slot, members: [a] });
  });
  return groups;
}

/** Cells per picture: two where neighbours are mirrored. */
const pictureCells = (a) => a.flips.map((f) => (f === 1 || f === 2 ? 2 : 1));

const sameGrid = (a, b) => a.dx === b.dx && a.dy === b.dy && a.y === b.y && Math.abs(a.x - b.x) < Math.abs(a.dx);

/** Transistors of the array `a`: where poly crosses n or p diffusion, in its own template
 *  or together with the other arrays that lie on the same grid. A crossing of two arrays
 *  belongs to the one that is drawn only for some bits, otherwise to the one with the diffusion. */
export function gatesOf(a, neighbours, templates) {
  const found = new Map(), shapes = neighbours.flatMap((b) => templates[b.template].rects.map((r) => ({ from: b, layer: r[0], x0: r[1] + b.x - a.x, y0: r[2], x1: r[3] + b.x - a.x, y1: r[4], role: r[5] })));
  for (const p of shapes) if (p.layer === "poly") for (const d of shapes) if (d.layer === "ndiff" || d.layer === "pdiff") {
    if ((d.from.when || !p.from.when ? d.from : p.from) !== a) continue;
    const x0 = Math.max(p.x0, d.x0), y0 = Math.max(p.y0, d.y0), x1 = Math.min(p.x1, d.x1), y1 = Math.min(p.y1, d.y1);
    if (x0 < x1 && y0 < y1) found.set(`${x0},${y0},${x1},${y1}`, [x0, y0, x1, y1, p.role, d.layer === "pdiff"]);
  }
  return [...found.values()];
}

function program(gl, vs, fs) {
  const p = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(type);
    gl.shaderSource(s, source);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
      const log = gl.getShaderInfoLog(s), line = Number(/ERROR: \d+:(\d+)/.exec(log)?.[1] ?? 0);
      throw new Error(`Shader: ${log}\n${source.split("\n").slice(Math.max(0, line - 3), line + 2).join("\n")}`);
    }
    gl.attachShader(p, s);
  }
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(`Shader link: ${gl.getProgramInfoLog(p)}`);
  const at = new Map();
  const loc = (name) => { if (!at.has(name)) at.set(name, gl.getUniformLocation(p, name)); return at.get(name); };
  return {
    program: p,
    f: (n, v) => gl.uniform1f(loc(n), v), i: (n, v) => gl.uniform1i(loc(n), v),
    vec2: (n, v) => gl.uniform2fv(loc(n), v), vec3: (n, v) => gl.uniform3fv(loc(n), v), vec4: (n, v) => gl.uniform4fv(loc(n), v), ivec2: (n, v) => gl.uniform2iv(loc(n), v),
    sampler(n, unit, texture) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, texture); gl.uniform1i(loc(n), unit); },
  };
}
