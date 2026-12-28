// The city as a pencil drawing, and the border where paint turns it into reality.  How it works: docs/PENCIL.md
import { FRAME, keepGrey, deepen, undeepen } from '../core/glsl.js';
import { FULLSCREEN_VS } from '../core/gl.js';
import { clamp, damp, dot, mix3, smooth, DEG } from '../core/math.js';
import { WORLD } from '../game/paint.js';
import { GRAIN, MARKS } from './pencil_marks.js';
import { TRACE_FS, DRAW_FS, LINE_VS, LINE_FS, SPRAY_VS, SPRAY_FS, DROPS, DIRS, FRAMES, CURVE, LOW, HIGH } from './pencil_shaders.js';

const WRAP = 8192, PIECE = 64;                                     // metres after which patterns repeat; part of it that is kept apart for precision
const BOIL = 2.6;                                                  // how often per second a stroke is drawn anew
// Colours on the screen.  By day dark pencil on white paper; at dusk the paper turns grey and light marks are added; at night light pencil on blue paper.
const PAPER = { day: [0.949, 0.938, 0.912], dusk: [0.52, 0.535, 0.575], night: [0.125, 0.155, 0.22] }, LEAD = [0.15, 0.165, 0.195], CHALK = [0.90, 0.915, 0.93];

// Drops that fly from a splat: longest flight in seconds, smallest splat that has them, most splats at once; colours on the tips of Pamacs' cords
const SPRAY = { time: 0.96, least: 4, most: 8 }, TIPS = [[1.0, 0.753, 0.129], [0.933, 0.373, 0.204], [0.2, 0.722, 0.576], [0.227, 0.588, 0.871], [0.847, 0.345, 0.624]];

export class Pencil {
  name = 'pencil';

  constructor(g) { this.g = g; this.frames = new Float32Array(FRAMES * 12); this.curve = null; this.lines = new Map(); this.busy = null; this.loaded = false; this.sprays = []; this.seed = 0; }

  init(g) {
    const { gpu } = g, gl = gpu.gl;
    this.p = { trace: gpu.program('pencilTrace', FULLSCREEN_VS, TRACE_FS), draw: gpu.program('pencilDraw', FULLSCREEN_VS, DRAW_FS), line: gpu.program('pencilLine', LINE_VS, LINE_FS), spray: gpu.program('pencilSpray', SPRAY_VS, SPRAY_FS) };
    const pattern = (format, n) => gpu.texture({ format, w: n, h: n, levels: Math.log2(n) + 1, filter: gl.LINEAR_MIPMAP_LINEAR, wrap: gl.REPEAT });
    this.grain = pattern(gl.RGBA8, GRAIN); this.marks = pattern(gl.R8, MARKS);
    g.renderer.hooks.pencil = (r, lit) => this.sketch(r, lit);
    this.worker = new Worker(new URL('./pencil_worker.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = (e) => (e.data.key ? this.receive(e.data) : this.patterns(e.data)); this.worker.onerror = (e) => { throw new Error('Pencil worker: ' + e.message); };
    this.worker.postMessage({});
    g.on('paint', ({ pos, radius }) => { if (radius >= SPRAY.least && g.mode === 'play') { this.sprays.push({ pos, radius, t: 0, seed: this.seed++ & 1023 }); if (this.sprays.length > SPRAY.most) this.sprays.shift(); } });
  }

  patterns({ grain, leaves }) {
    const gl = this.g.gpu.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.grain.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, GRAIN, GRAIN, gl.RGBA, gl.UNSIGNED_BYTE, grain); gl.generateMipmap(gl.TEXTURE_2D);
    gl.bindTexture(gl.TEXTURE_2D, this.marks.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, MARKS, MARKS, gl.RED, gl.UNSIGNED_BYTE, leaves); gl.generateMipmap(gl.TEXTURE_2D);
    this.loaded = true;
  }

  // The edges of the houses near the camera, one region at a time.
  get far() { return this.g.renderer.q.near * 1.5; }
  update(g, dt) {
    this.done = this.loaded;
    for (const s of this.sprays) s.t += dt; this.sprays = this.sprays.filter((s) => s.t < SPRAY.time);
    const paper = g.paint && g.paint.outside > 0 && g.paint.around < 0.9;                // white paper says nothing about the light of the scene
    g.renderer.meterOff = paper;
    if (paper && !g.tool) g.sky.trim = damp(g.sky.trim ?? 1, 1, 1.5, dt);
    if (!g.paint || g.paint.outside <= 0) { for (const key of this.lines.keys()) this.drop(key); return; }
    for (const key of this.lines.keys()) if (g.city.regions.get(key)?.solid !== this.lines.get(key).solid) this.drop(key);
    for (const [key, r] of g.city.regions) {
      if (r.state !== 'ready' || !r.solid.walls || this.lines.has(key) || g.city.distance(r.x, g.cam.pos) > this.far) continue;
      this.done = false;
      if (this.busy) return;
      this.busy = { key, solid: r.solid, center: r.center }; this.worker.postMessage({ key, walls: r.solid.walls, roofs: r.solid.roofs });
      return;
    }
  }
  receive({ key, data, tiles }) {
    const { gpu } = this.g, gl = gpu.gl, rows = Math.max(1, Math.ceil(data.length / 1024)), full = new Uint16Array(rows * 1024); full.set(data);
    const tex = gpu.texture({ format: gl.RGBA16UI, w: 256, h: rows, filter: gl.NEAREST });
    gl.bindTexture(gl.TEXTURE_2D, tex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 256, rows, gl.RGBA_INTEGER, gl.UNSIGNED_SHORT, full);
    this.lines.set(key, { tex, tiles, solid: this.busy.solid, center: this.busy.center }); this.busy = null;
  }
  drop(key) { this.g.gpu.free(this.lines.get(key).tex); this.lines.delete(key); }

  strokes(r, set) {
    const { gpu, cam, city } = this.g, gl = gpu.gl, u = gpu.use(this.p.line), far = this.far, view = r.view;
    set(u); gl.uniform1f(u.uFar, far); gl.uniform1i(u.tLines, 6);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(gpu.emptyVao); gl.disable(gl.CULL_FACE);
    for (const [key, m] of this.lines) {
      const region = city.regions.get(key); if (!region || region.dist > far) continue;
      const bits = city.visible(region, view); let run = null;
      gpu.bind(6, m.tex); gl.uniform3f(u.uOrigin, m.center[0] - cam.pos[0], -cam.pos[1], m.center[1] - cam.pos[2]);
      const flush = () => { if (run) gpu.arrays(gl.TRIANGLES, run[0] * 12, run[1] * 12); run = null; };
      m.tiles.forEach(([first, n], t) => {
        const b = region.box[t], near = Math.hypot(Math.max(b[0] - cam.pos[0], 0, cam.pos[0] - b[3]), Math.max(b[2] - cam.pos[2], 0, cam.pos[2] - b[5])) < far;
        if (!n || !near || !(bits >> t & 1)) return;
        if (run && run[0] + run[1] === first) run[1] += n; else { flush(); run = [first, n]; }
      });
      flush();
    }
    gl.disable(gl.BLEND); gl.bindVertexArray(null); gl.enable(gl.CULL_FACE);
  }

  spray(r, lit) {
    const { gpu, cam } = this.g, gl = gpu.gl; if (!this.sprays.length) return;
    const u = gpu.use(this.p.spray), light = TIPS.map((c) => c.map((v) => 2 ** this.curveAt(v))); r.helpers.tex(u, 'tLit', 1, lit); gl.uniform3fv(u.uColour, light.flat());
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(gpu.emptyVao); gl.disable(gl.CULL_FACE); gpu.bindTarget(this.over, r.w, r.h); gpu.depthTest(true, false);
    for (const s of this.sprays) {
      gl.uniform4f(u.uSplat, ...s.pos.map((v, i) => v - cam.pos[i]), s.radius); gl.uniform4f(u.uDrops, s.t, s.seed, 2 * Math.tan(cam.fov / 2) / r.h, 0);
      gpu.arrays(gl.TRIANGLES, 0, 6 * Math.round(DROPS * clamp(0.25 + s.radius / 60, 0, 1)));
    }
    gpu.depthTest(false, false); gl.disable(gl.BLEND); gl.bindVertexArray(null); gl.enable(gl.CULL_FACE);
  }
  curveAt(v) { const x = v * CURVE, i = Math.min(CURVE - 1, Math.floor(x)); return this.curve[i] + (this.curve[i + 1] - this.curve[i]) * (x - i); }      // colour on the screen -> log2 of the light

  giveBack() { if (!this.trace) return; const { gpu } = this.g; gpu.free(this.trace); gpu.gl.deleteFramebuffer(this.fb); gpu.gl.deleteFramebuffer(this.over); this.trace = null; }

  resize(g, r) {
    this.giveBack(); const { gpu } = g; if (!(g.paint?.outside > 0)) return;                                               // where nothing is drawn with the pencil its picture would only take room
    this.trace = gpu.texture({ format: gpu.gl.RGBA8, w: r.aw, h: r.ah }); this.fb = gpu.target([this.trace]); this.over = gpu.target([r.t.g3], r.t.depth);
  }

  // Directions of the strokes for walls, roofs and ground, with the place of the camera along them.  Computed in double precision:
  // the shader only sees numbers that are exact near the camera.
  directions(cam) {
    const F = this.frames, mod = (v) => ((v % WRAP) + WRAP) % WRAP;
    const put = (i, across, along) => {
      const c = mod(dot(across, cam.pos)), a = mod(dot(along, cam.pos)), ch = Math.floor(c / PIECE) * PIECE, ah = Math.floor(a / PIECE) * PIECE;
      F.set([...across, c - ch, ...along, a - ah, ch, ah, 0, 0], i * 12);
    };
    // strokes at an angle in the plane of two axes
    const plane = (i, right, up, angles) => angles.forEach((deg, k) => {
      const c = Math.cos(deg * DEG), s = Math.sin(deg * DEG);
      put(i + k, right.map((v, q) => v * s - up[q] * c), right.map((v, q) => v * c + up[q] * s));
    });
    for (let k = 0; k < DIRS; k++) {                               // seen from outside, so that strokes lean the same way on all walls
      const az = k * 45 * DEG, right = [-Math.cos(az), 0, -Math.sin(az)];
      plane(k * 3, right, [0, 1, 0], [61, -38, 0]);
      plane((DIRS + k) * 3, right, [0, 1.3, 0], [82, 8, 0]);
    }
    const turn = cam.yaw / (22.5 * DEG), k0 = Math.floor(turn);
    for (let k = 0; k < 2; k++) { const az = (k0 + k) * 22.5 * DEG; plane((2 * DIRS + k) * 3, [Math.cos(az), 0, Math.sin(az)], [Math.sin(az), 0, -Math.cos(az)], [4, 24, 0]); }
    return smooth(0.35, 0.65, turn - k0);
  }

  // Light on level ground in the sun, as it comes through clouds and fog at this moment.  The drawing leaves such places white.
  sunlit(F) {
    const A = FRAME.at, lum = (at) => F[at] * 0.2126 + F[at + 1] * 0.7152 + F[at + 2] * 0.0722, [fog, top, soft, share] = F.subarray(A.uFog2, A.uFog2 + 4), high = Math.max(F[A.uSunDir + 1], 0);
    const clear = Math.exp(-fog * Math.max(soft + top - this.g.cam.pos[1], 0) / Math.max(high, 0.06));             // share of the sun that the fog lets through, see FOG_LAYERS in sky.js
    const sky = lum(A.uSH) + lum(A.uSH + 4) - lum(A.uSH + 24) - lum(A.uSH + 32);
    return lum(A.uSunCol) * (0.8 * clear * smooth(0.02, 0.15, share) + 0.65 * share * high * (1 - clear)) + sky;
  }

  sketch(r, lit) {
    const g = this.g, paint = g.paint;
    if (!paint || paint.outside <= 0 || !this.loaded) { this.giveBack(); return false; } if (!this.trace) this.resize(g, r);
    this.plain ??= this.measure(r); if (this.deep !== r.deep) this.bend(r.deep);
    const { gpu, cam } = g, gl = gpu.gl, { full, tex } = r.helpers, T = r.t;
    const N = g.night, paper = N < 0.5 ? mix3(PAPER.day, PAPER.dusk, N * 2) : mix3(PAPER.dusk, PAPER.night, N * 2 - 1);
    const second = this.directions(cam), size = 2 * Math.tan(cam.fov / 2) / r.H, S = clamp(r.h / 1080, 0.62, 2);
    const common = (u) => {
      gl.uniform4f(u.uPen, size, S, g.time * BOIL, second);
      tex(u, 'tDepth', 0, T.depth); tex(u, 'tLit', 1, lit); tex(u, 'tFine', 2, paint.fine); tex(u, 'tCoarse', 3, paint.coarse); gl.uniform4f(u.uCoarse, -WORLD.x / WORLD.w, -WORLD.z / WORLD.h, 1 / WORLD.w, 1 / WORLD.h);
      gl.uniform1f(u.uSkyPaint, paint.sky);
    };
    const hand = (u) => {
      common(u); tex(u, 'tTrace', 4, this.trace); tex(u, 'tGrain', 5, this.grain);
      gl.uniform4fv(u.uCurve, this.curve); gl.uniform4fv(u.uView, this.view); gl.uniform4f(u.uSheet, r.W, r.H, 1 / r.aw, 1 / r.ah);
      gl.uniform3f(u.uPaper, ...paper); gl.uniform3f(u.uLead, ...LEAD); gl.uniform3f(u.uChalk, ...CHALK); gl.uniform2f(u.uDusk, N, smooth(0.5, 0.75, N));
    };
    full(this.fb, r.w, r.h, this.p.trace, (u) => { common(u); tex(u, 'tG0', 4, T.g0); tex(u, 'tG1', 5, T.g1); tex(u, 'tG2', 6, T.g2); gl.uniform4f(u.uFull, 1 / this.sunlit(r.frameU.data), N, 0, 0); });
    full(r.fb.drawn, r.w, r.h, this.p.draw, (u) => { hand(u); tex(u, 'tMarks', 6, this.marks); tex(u, 'tSkyPic', 7, g.sky.picture); gl.uniform4fv(u.uStroke, this.frames); gl.uniform3f(u.uPlace, ...cam.pos.map((v) => v - Math.floor(v / PIECE) * PIECE)); });
    this.strokes(r, hand); this.spray(r, lit);
    return true;
  }

  // The drawing is defined by its colours on the screen, but it is made before the tone curve.  So the curve is measured once:
  // a row of greys goes through the renderer's last step, and the result is turned round.  Log2 of the light for 33 levels, and the levels for 33 steps of light.
  measure(r) {
    const { gpu } = this.g, gl = gpu.gl, n = 256, lo = LOW, hi = HIGH, src = gpu.texture({ format: gl.RGBA16F, w: n, h: 1, filter: gl.NEAREST }), dst = gpu.texture({ format: gl.RGBA8, w: n, h: 1 }), fb = gpu.target([dst]);
    const v = new Float32Array(n * 4), at = (i) => lo + (hi - lo) * i / (n - 1), out = new Uint8Array(n * 4);
    for (let i = 0; i < n; i++) v.fill(keepGrey(2 ** at(i)), i * 4, i * 4 + 4);               // the last step reads the picture as it is kept for the next frame
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, n, 1, gl.RGBA, gl.FLOAT, v);
    r.helpers.full(fb, n, 1, r.p.final, (u) => { r.helpers.tex(u, 'tIn', 0, src); r.helpers.tex(u, 'tBloom', 1, src); gl.uniform4f(u.uOut, n, 1, 1 / n, 1); gl.uniform4f(u.uLook, 0, 0, 0, r.look.saturation); gl.uniform1f(u.uGain, 1); gl.uniform1f(u.uDeep, 0); });
    gl.readPixels(0, 0, n, 1, gl.RGBA, gl.UNSIGNED_BYTE, out);
    gpu.free(src); gpu.free(dst); gl.deleteFramebuffer(fb);
    const curve = new Float32Array(CURVE + 4);
    for (let k = 0, i = 0; k <= CURVE; k++) {
      const want = k / CURVE * 255; while (i < n - 1 && out[i * 4 + 1] < want) i++;
      const a = out[Math.max(0, i - 1) * 4 + 1], b = out[i * 4 + 1]; curve[k] = i === 0 ? lo : at(i - 1 + (b > a ? clamp((want - a) / (b - a), 0, 1) : 1));
    }
    const view = Float32Array.from({ length: CURVE + 4 }, (_, k) => out[Math.min(n - 1, Math.round(k / CURVE * (n - 1))) * 4 + 1] / 255);
    if (out[(n - 1) * 4 + 1] < 240 || curve[CURVE / 2] < -6 || curve[CURVE / 2] > 1) throw new Error('Pencil: the tone curve of the renderer could not be measured: ' + curve);
    return { curve, view };
  }

  // By day the renderer deepens the tones after the measured curve (deepen() in glsl.js), and by how much changes with the hour and the rain: that part is computed.
  bend(deep) {
    const { curve, view } = this.plain; this.deep = deep; this.view = view.map((v) => deepen(v, deep));
    this.curve = Float32Array.from({ length: CURVE + 4 }, (_, k) => { const x = undeepen(Math.min(k / CURVE, 1), deep) * CURVE, i = Math.min(CURVE - 1, Math.floor(x)); return curve[i] + (curve[i + 1] - curve[i]) * (x - i); });
  }
}
