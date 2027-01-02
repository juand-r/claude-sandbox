// Draws one frame: shadows, surfaces, occlusion, light, sky, haze, transparent things, pencil, upscaling, tone curve.
import { FULLSCREEN_VS } from '../core/gl.js';
import { FRAME, deepTone } from '../core/glsl.js';
import { TIERS, qualityOf, ResolutionControl } from '../core/settings.js';
import { mul, invert, translation, perspective, viewRotation, frustumPlanes, cross, norm, halton, DEG } from '../core/math.js';
import * as P from './passes.js';
import { Shadows, LAST } from './shadows.js';
import { LIT_WINDOW } from './sky.js';
import { setPiers } from './piers.js';
import { Hidden } from './hidden.js';

const NEAR = 0.12;                                                 // must equal NEAR_PLANE in glsl.js
const JITTER = 16;
const ROOFS = 130;                                                 // metres above the sea: the roofs of Pest

const BYTES = { finished: 9.3, drawn: 30 };                        // of all targets together, for each pixel of the finished picture and for each one that is drawn

export class Renderer {
  constructor(g, tier) {
    this.g = g;
    const { gpu } = g, q = this.quality(tier);
    this.tier = q.name; this.q = q;                                // the level of quality and its values
    this.control = new ResolutionControl(tier); this.control.setTier(tier, q); this.control.room = (...a) => this.room(...a); if (g.options.picture) this.control.pictures = [g.options.picture];
    this.frameU = gpu.uniformBuffer(FRAME.floats, 0);
    this.viewU = gpu.uniformBuffer(20, 1);
    this.shadows = new Shadows(gpu, q.shadowSize, q.citySize);
    this.deep = 0;                                                 // strength of the deep tones of the day in this frame, deepTone() in glsl.js
    this.calmLeaves = true;                                        // smoothing over time has a rule of its own for leaves (TAA_FS in passes.js); off only for comparisons (tests/leaves.page.mjs)
    this.hooks = { light: {}, pencil: null };                      // filled by features before build()
    this.t = {}; this.fb = {};
    this.index = 0; this.reset = true; this.age = 1; this.lent = false;                     // age: frames since the last jump
    this.helpers = {
      full: (fb, w, h, prog, set) => { gpu.bindTarget(fb, w, h); const u = gpu.use(prog); set(u); gpu.fullscreen(); },
      tex: (u, name, unit, t) => { if (u[name]) { gpu.bind(unit, t); gpu.gl.uniform1i(u[name], unit); } },
    };
    this.hidden = new Hidden(g);
    this.look = { bloom: 0.045, sharpen: 0.55, vignette: 0.35, saturation: 1.2, gain: 1 };         // gain: exposure chosen by hand (photo mode)
  }

  tierPrograms(q) {
    const { gpu } = this.g, F = FULLSCREEN_VS;
    return {
      ao: gpu.program('ao', F, P.GTAO_FS, { defines: { AO_SLICES: q.ao[0], AO_STEPS: q.ao[1] } }),
      light: gpu.program('light', F, P.lightFs(this.hooks.light), { defines: { SHADOW_TAPS: q.shadowTaps } }),
    };
  }

  quality(tier) { const { g } = this; return qualityOf(tier, { touch: g.touch, thrift: g.settings.get('thrift') }); }

  // Another quality level while the game runs.  Parts that ask for the level only in their init follow at the next start.
  async setTier(wish) {
    const { gpu } = this.g, q = this.quality(wish), tier = q.name, was = this.q; if (tier === was.name && q.thrift === was.thrift) return; this.tier = tier; this.q = q;
    const p = this.tierPrograms(q); await gpu.allReady();          // the old programs go on drawing until the new ones are ready
    if (this.q !== q) return;                                      // changed again in the meantime
    Object.assign(this.p, p); this.control.setTier(tier, q); this.W = 0;
    if (q.shadowSize !== was.shadowSize || q.citySize !== was.citySize) { if (this.shadows.map) this.shadows.free(); this.shadows = new Shadows(gpu, q.shadowSize, q.citySize); }
    this.g.redraw();
  }

  build() {                                                        // programs that depend on what the features plugged in
    const { gpu } = this.g, F = FULLSCREEN_VS;
    this.p = {
      ...this.tierPrograms(this.q),
      aoBlur: gpu.program('aoBlur', F, P.AO_BLUR_FS),
      haze: gpu.program('haze', F, P.HAZE_FS),
      taa: gpu.program('taa', F, P.TAA_FS),
      down: gpu.program('bloomDown', F, P.BLOOM_DOWN_FS), up: gpu.program('bloomUp', F, P.BLOOM_UP_FS),
      meter: gpu.program('meter', F, P.METER_FS), final: gpu.program('final', F, P.FINAL_FS), debug: gpu.program('debug', F, P.DEBUG_FS),
    };
    this.hooks.light.reflect?.build(); this.hidden.build();
    const gl = gpu.gl;
    this.cloudShadow = gpu.texture({ format: gl.R8, w: 1, h: 1 });
    gl.bindTexture(gl.TEXTURE_2D, this.cloudShadow.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 1, 1, gl.RED, gl.UNSIGNED_BYTE, new Uint8Array([255]));
    this.cloudMap = [0, 0, 1 / 20000, 0];
    this.pbo = gpu.buffer(4, gl.PIXEL_PACK_BUFFER, gl.STREAM_READ); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    const m = gpu.texture({ format: gl.RGBA8, w: 1, h: 1 }); this.fb.meter = gpu.target([m]);
  }

  // Is there memory for a finished picture of so many megapixels?  Before the city is there nobody knows; a picture that stands already may be a little above the limit, so that it does not come and go.
  room(mp, share, stands) {
    if (this.lent || !this.W) return stands;                       // the town map has the canvas, or had it a moment ago
    const { g } = this, { textures, buffers } = g.gpu.stats, bytes = (n, s) => n * (BYTES.finished + BYTES.drawn * s * s), all = textures + buffers + this.shadows.owed + this.held * (bytes(mp, share) / bytes(this.W * this.H / 1e6, this.aw / this.W) - 1); if (stands) return all < this.q.memory * 1e6 * 1.06;
    return g.whole && g.city?.done !== false && all < this.q.memory * 1e6;
  }

  resize(cssW, cssH, dpr) {
    const { gpu } = this.g, gl = gpu.gl;
    const want = cssW * cssH * dpr * dpr, k = Math.min(1, Math.sqrt(this.control.output * 1e6 / want));
    const W = Math.max(16, Math.round(cssW * dpr * k)), H = Math.max(16, Math.round(cssH * dpr * k));
    if (W === this.W && H === this.H) return;
    this.W = W; this.H = H; this.drop(); gpu.canvas.width = W; gpu.canvas.height = H; if (!this.shadows.map) this.shadows.make();
    const before = gpu.stats.textures, w = Math.ceil(W * this.control.max), h = Math.ceil(H * this.control.max), T = this.t, near = { filter: gl.NEAREST };
    this.aw = w; this.ah = h;
    const tex = (format, tw = w, th = h, o = near) => gpu.texture({ format, w: tw, h: th, ...o });
    T.g0 = tex(gl.RGBA8); T.g1 = tex(gl.RGB10_A2); T.g2 = tex(gl.RGBA8); T.g3 = tex(gpu.hdrFormat, w, h, {}); T.vel = tex(gl.RG16F);
    T.depth = tex(gl.DEPTH_COMPONENT32F);
    T.hdr = tex(gpu.hdrFormat, w, h, {});
    this.hw = Math.ceil(w / 2); this.hh = Math.ceil(h / 2);
    T.ao = tex(gl.RG16F, this.hw, this.hh); T.ao2 = tex(gl.RG16F, this.hw, this.hh);
    T.hist = [0, 1].map(() => tex(gl.RGB10_A2, W, H, {}));
    T.bloom = []; for (let bw = W >> 1, bh = H >> 1, i = 0; i < 6 && bw > 8 && bh > 8; i++, bw >>= 1, bh >>= 1) T.bloom.push(tex(gpu.hdrFormat, bw, bh, {}));
    const B = this.fb;
    B.g = gpu.target([T.g0, T.g1, T.g2, T.g3], T.depth); B.gv = gpu.target([T.g0, T.g1, T.g2, T.g3, T.vel], T.depth); B.vel = gpu.target([T.vel]);
    B.ao = gpu.target([T.ao]); B.ao2 = gpu.target([T.ao2]);
    B.hdr = gpu.target([T.hdr]); B.drawn = gpu.target([T.g3]); B.hdrDepth = gpu.target([T.hdr], T.depth);
    B.hist = T.hist.map((x) => gpu.target([x])); B.bloom = T.bloom.map((x) => gpu.target([x]));
    this.held = gpu.stats.textures - before;                       // bytes of the targets: they follow the size of the picture
    this.reset = true; this.hidden.resize(w, h);
    this.g.features.forEach((f) => f.resize?.(this.g, this));
  }

  drop() {                                                         // gives back everything whose size follows the window
    const { gpu } = this.g, gl = gpu.gl;
    for (const v of Object.values(this.t)) for (const x of [v].flat()) gpu.free(x);
    for (const k of Object.keys(this.fb)) if (k !== 'meter') { for (const f of [this.fb[k]].flat()) gl.deleteFramebuffer(f); delete this.fb[k]; }
    this.t = {}; this.hidden.giveBack(); this.g.features.forEach((f) => f.giveBack?.(this.g));
  }

  // Something else takes the whole canvas and draws on it with the same context: the town map.  Until takeBack() no world is drawn, and its targets and shadows are given back
  // (`given`: how many bytes, 49 MB at tier low on a large tablet), so that opening the map lowers the memory.  The next frame of the world makes them again.
  lend(W, H) {
    const { gpu } = this.g; if (!this.lent) { const all = gpu.stats.textures; this.lent = true; this.W = this.H = 0; this.drop(); this.shadows.free(); this.given = all - gpu.stats.textures; }
    gpu.canvas.width = W; gpu.canvas.height = H;
  }
  takeBack() { this.lent = false; this.g.redraw(); }

  // cam: {pos, forward, right, up, fov}
  camera(cam) {
    const { gpu } = this.g, back = [-cam.forward[0], -cam.forward[1], -cam.forward[2]];
    cam.aspect = this.W / this.H;
    const s = this.control.scale; this.w = Math.max(8, Math.round(this.W * s)); this.h = Math.max(8, Math.round(this.H * s));
    const i = this.index % JITTER + 1, jx = this.still ? 0 : halton(i, 2) - 0.5, jy = this.still ? 0 : halton(i, 3) - 0.5;
    const proj = perspective(cam.fov, cam.aspect, NEAR, gpu.reversed), rot = viewRotation(cam.right, cam.up, back), now = mul(proj, rot);
    const pj = Float64Array.from(proj); pj[8] -= 2 * jx / this.w; pj[9] -= 2 * jy / this.h;
    const vp = mul(pj, rot);
    this.jitter = [jx, jy];
    return { vp, now };
  }

  setView(v) {                                                     // what the vertex shaders see
    const d = this.viewU.data; d.set(v.vp, 0); d[16] = v.origin[0]; d[17] = v.origin[1]; d[18] = v.origin[2]; d[19] = v.kind === 'main' ? 0 : v.kind === 'shadow' ? 1 : 2;
    this.g.gpu.upload(this.viewU);
  }

  frame(dt) {
    const g = this.g, { gpu, cam } = g, gl = gpu.gl, F = this.frameU.data, A = FRAME.at, T = this.t, B = this.fb;
    gpu.stats.draws = 0; gpu.stats.tris = 0;
    const { vp, now } = this.camera(cam), prev = this.prev ?? { now, pos: cam.pos };
    if (this.reset) { if (this.sync) gl.deleteSync(this.sync); this.sync = null; g.sky.metered = null; }      // what the meter saw before a jump says nothing about the new place
    const L = this.light = g.sky.light(g.air, g.night), x = this.reset ? g.sky.expose(L, 0, true) : g.sky.expose(L, dt, false);
    F.set(vp, A.uVP); F.set(now, A.uVPNow); F.set(invert(vp), A.uInvVP);
    F.set(mul(prev.now, translation([cam.pos[0] - prev.pos[0], cam.pos[1] - prev.pos[1], cam.pos[2] - prev.pos[2]])), A.uVPPrev);
    const put = (name, ...v) => v.forEach((n, i) => { F[A[name] + i] = n; });
    put('uCam', ...cam.pos, g.time); put('uRes', this.w, this.h, 1 / this.w, 1 / this.h);
    put('uScale', this.w / this.aw, this.h / this.ah, this.jitter[0], this.jitter[1]); const fine = this.control.scale; put('uFine', fine, Math.log2(fine));
    put('uSunDir', ...L.dir, L.isMoon ? 0 : 1);
    put('uSunCol', ...L.direct.map((c) => c * x / Math.PI), 0.0047 + 0.05 * L.grey);
    for (let i = 0; i < 9; i++) for (let k = 0; k < 3; k++) F[A.uSH + i * 4 + k] = L.sh[i][k] * x;
    const [haze, fog] = g.sky.fog(g.air, L); put('uFog', ...haze); put('uFog2', ...fog);
    this.deep = deepTone(g.night, g.air.rain);
    put('uWeather', g.air.wet, g.air.snow, g.air.cover, g.air.wind);
    put('uFall', g.air.rain, g.air.flakes, Math.sin(g.air.windDir), -Math.cos(g.air.windDir));
    put('uSeason', ...g.season, g.clock.day / 365);
    put('uNight', g.night, g.windows, LIT_WINDOW * x, g.clock.hour);
    put('uPaint', ...(g.paint?.uniform ?? [0, 0, 0, 0]));
    put('uMisc', this.still ? 0 : this.index, Object.keys(TIERS).indexOf(this.tier), x, g.paint?.outside ?? 0);

    gpu.depthTest(true);
    this.shadows.update(cam, L.dir, (v) => this.drawAll(v), this.looksFar() ? (v) => this.drawAll(v) : null, this.reset);
    this.shadows.write(F, A, cam);
    gpu.upload(this.frameU);
    g.sky.prepare(this);
    for (const f of g.features) f.prepare?.(g, this);              // passes of their own: probe, clouds, lamps, painting

    // surfaces
    gl.disable(gl.BLEND);
    gpu.depthTest(true);
    gpu.bindTarget(B.vel, this.w, this.h); gl.clearBufferfv(gl.COLOR, 0, [1000, 1000, 0, 0]);
    gpu.bindTarget(B.g, this.w, this.h);
    for (let i = 0; i < 4; i++) gl.clearBufferfv(gl.COLOR, i, [0, 0, 0, 0]);
    gpu.clearDepth();
    const view = this.view = { kind: 'main', vp, origin: cam.pos, planes: frustumPlanes(now), eye: cam.pos, reach: 1e9, hidden: g.options.hidden === false ? undefined : this.hidden.test(cam) };
    this.setView(view); g.materials.bind();
    for (const f of g.features) f.draw?.(g, view);
    gpu.bindTarget(B.gv, this.w, this.h);
    for (const f of g.features) f.drawMoving?.(g, view);
    gpu.depthTest(false, false); gl.bindVertexArray(null);
    this.hidden.make(this, now, cam);

    const { full, tex } = this.helpers;
    const hw = Math.ceil(this.w / 2), hh = Math.ceil(this.h / 2), half = [hw, hh, 1 / hw, 1 / hh], gbuf = (u) => this.surfaces(u);
    full(B.ao, hw, hh, this.p.ao, (u) => { gbuf(u); gl.uniform4f(u.uHalf, ...half); gl.uniform1f(u.uRadius, 1.6); });
    full(B.ao2, hw, hh, this.p.aoBlur, (u) => tex(u, 'tAo', 5, T.ao));

    // light, sky, haze
    this.shadows.bind();
    full(B.hdr, this.w, this.h, this.p.light, (u) => {
      gbuf(u); tex(u, 'tAo', 5, T.ao2); gl.uniform4f(u.uHalf, ...half); this.lightInputs(u);
    });
    if (g.lights) { gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gpu.bindTarget(B.hdr, this.w, this.h); g.lights.shine(this); gl.disable(gl.BLEND); }
    g.sky.draw(this);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.SRC_ALPHA);
    full(B.hdr, this.w, this.h, this.p.haze, (u) => { tex(u, 'tDepth', 0, T.depth); tex(u, 'tSky', 6, g.sky.tex); g.sky.uniforms(u, this); });
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gpu.bindTarget(B.hdrDepth, this.w, this.h); gpu.depthTest(true, false);
    for (const f of g.features) f.drawAfter?.(g, view);
    gl.disable(gl.BLEND); gpu.depthTest(false, false);

    let lit = T.hdr;
    const drawn = !!this.hooks.pencil?.(this, lit); if (drawn) lit = T.g3;                // drawn over the glow of the surfaces, which nobody needs after the light

    // upscaling and history
    const a = this.index & 1, src = T.hist[a ^ 1]; this.age = this.reset ? 1 : this.age + 1;
    full(B.hist[a], this.W, this.H, this.p.taa, (u) => {
      tex(u, 'tColor', 0, lit); tex(u, 'tHistory', 1, src); tex(u, 'tVelocity', 2, T.vel); tex(u, 'tDepth', 3, T.depth); tex(u, 'tG2', 4, T.g2); gl.uniform1f(u.uLeaves, this.calmLeaves && !drawn ? 1 : 0);
      gl.uniform4f(u.uOut, this.W, this.H, 1 / this.W, 1 / this.H); gl.uniform1f(u.uLeast, 1 / this.age); gl.uniform1f(u.uKeep, x / (prev.x ?? x));
    });
    const done = T.hist[a];
    // bloom
    T.bloom.forEach((b, i) => full(B.bloom[i], b.w, b.h, this.p.down, (u) => { const s = i ? T.bloom[i - 1] : done; tex(u, 'tIn', 0, s); gl.uniform2f(u.uTexel, 1 / s.w, 1 / s.h); gl.uniform1f(u.uFirst, i ? 0 : 1); }));
    this.meter(T.bloom[T.bloom.length - 1]);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    for (let i = T.bloom.length - 2; i >= 0; i--) full(B.bloom[i], T.bloom[i].w, T.bloom[i].h, this.p.up, (u) => { const s = T.bloom[i + 1]; tex(u, 'tIn', 0, s); gl.uniform2f(u.uTexel, 1 / s.w, 1 / s.h); gl.uniform1f(u.uGain, 1); });
    gl.disable(gl.BLEND);
    full(null, this.W, this.H, this.p.final, (u) => {
      tex(u, 'tIn', 0, done); tex(u, 'tBloom', 1, T.bloom[0]); gl.uniform4f(u.uOut, this.W, this.H, 1 / this.W, 1 / this.H);
      gl.uniform4f(u.uLook, this.look.bloom / T.bloom.length * 2, this.look.sharpen, this.look.vignette, this.look.saturation); gl.uniform1f(u.uGain, this.look.gain); gl.uniform1f(u.uDeep, this.deep);
    });
    for (const f of g.features) f.drawOver?.(g, this);             // over the finished picture: rain, snow
    if (this.debug) full(null, this.W, this.H, this.p.debug, (u) => { gbuf(u); tex(u, 'tAo', 5, T.ao2); tex(u, 'tLit', 6, lit); tex(u, 'tIn', 7, done); gl.uniform1i(u.uWhat, P.DEBUG.indexOf(this.debug)); });
    this.prev = { now, pos: [...cam.pos], x }; this.index++; this.reset = false;
  }

  surfaces(u) { const { tex } = this.helpers, T = this.t; tex(u, 'tDepth', 0, T.depth); tex(u, 'tG0', 1, T.g0); tex(u, 'tG1', 2, T.g1); tex(u, 'tG2', 3, T.g2); tex(u, 'tG3', 4, T.g3); }

  lightInputs(u) {                                                 // what the light pass needs beside the surfaces
    const { gpu, sky } = this.g, gl = gpu.gl;
    this.helpers.tex(u, 'tSkyPic', 6, sky.picture); this.helpers.tex(u, 'tCloudShadow', 7, this.cloudShadow);
    gl.uniform4f(u.uCloudMap, ...this.cloudMap); gl.uniform1f(u.uDeep, this.deep); setPiers(gl, u, this.g.cam.pos);
    this.hooks.light.lamps?.bind(u, this); this.hooks.light.reflect?.bind(u, this);
  }

  // Does anybody need shadows beyond the last of the near maps?  In the streets the houses hide all that, so the map of the city takes memory and is drawn only for an eye above the roofs of Pest that has ground so far away in its picture.
  looksFar() { const { far, cam } = this.g; return !!far?.whole && cam.pos[1] > ROOFS && far.sees > LAST * 0.88; }

  drawAll(view) {
    const g = this.g; this.setView(view);
    for (const f of g.features) f.draw?.(g, view);
    if (view.cascade < 3) for (const f of g.features) f.drawMoving?.(g, view);
  }

  meter(small) {                                                   // read one pixel a few frames late, without waiting for the graphics chip
    const { gpu } = this.g, gl = gpu.gl;
    if (this.sync) {
      const s = gl.clientWaitSync(this.sync, 0, 0);
      if (s === gl.TIMEOUT_EXPIRED) return;
      gl.deleteSync(this.sync); this.sync = null;
      const b = new Uint8Array(4); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo.b); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, b); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
      this.g.sky.metered = this.meterOff ? null : b[0] / 255 * 24 - 14 - this.meterStops;      // meterOff: set by a feature whose picture says nothing about the light
    }
    if (this.index % 4) return;
    this.helpers.full(this.fb.meter, 1, 1, this.p.meter, (u) => this.helpers.tex(u, 'tIn', 0, small));
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo.b); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    this.meterStops = Math.log2(this.g.sky.exposure); this.sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush();
  }
}
