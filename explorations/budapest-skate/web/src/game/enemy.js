// The Meszelo, a whitewasher's brush as tall as a house.  This file puts him together: what he does (enemy_brain.js, with the streets in
// enemy_streets.js), his body (enemy_rig.js), the colour on him (enemy_skin.js), everything wet around him (enemy_lime.js), and draws him
// (enemy_mesh.js, enemy_shaders.js).  Interface: docs/ENEMY.md
import { load } from '../core/container.js';
import { boxVisible, clamp, damp, smooth } from '../core/math.js';
import { Touch } from './enemy_touch.js';
import { Brain } from './enemy_brain.js';
import { Lime } from './enemy_lime.js';
import { STRANDS, STRAND_FLOATS, stiffParts, strands } from './enemy_mesh.js';
import { REACH, ROWS, Shown, TAILS, WIDTH } from './enemy_rig.js';
import * as S from './enemy_shaders.js';
import { SKIN, Skin } from './enemy_skin.js';
import { Streets } from './enemy_streets.js';

const STREETS = 'data/enemy/streets.bin';
const FULL = 22, LEAST = 48;                                       // all bristles are drawn up to this distance, metres; never fewer than this
const SHADOW_STRANDS = 150;
const NET_MS = 1;                                                  // time for preparing the net of streets in one frame, until it is ready
const SUN_EVERY = 8;                                                // frames between two looks at the sun; the light on him follows softly anyway
const OUT = 3.4;                                                   // the test whether the sun reaches him starts so far outside of him, metres

export class Enemy {
  name = 'enemy';

  constructor(g) {
    this.g = g; this.brain = new Brain(g); this.skin = new Skin(); this.lime = new Lime(); this.shown = new Shown();
    this.at = [0, 0, 0]; this.atWas = [0, 0, 0]; this.visible = this.moved = false; this.fresh = true; this.sunny = 1; this.free = true; this.beat = 0; this.key = [0, 1, 0, 0];
  }

  // ---- for the other parts ----
  get active() { return this.brain.active; }
  get pos() { return this.brain.pos; }
  get colour() { return this.brain.colour; }
  get top() { return this.brain.active ? Math.max(0, this.brain.rig.tip.p[1] + 0.6) : 0; }                    // how high the crown of his hat is above his feet, metres: for the camera
  get hem() { return this.brain.rig.hem; }                         // radius of his skirt on the ground, metres: for the camera
  get friendly() { return this.brain.turned; }                     // full of colour: he dances and paints
  call(where, options) { this.brain.call(where, options); if (this.broken) this.loading = this.broken = null; this.streets(); }
  dismiss() { this.brain.dismiss(); }
  slippery(x, z) { return this.brain.slippery(x, z); }             // his whitewash on the ground: 0 dry .. 1
  // Puts him into any pose without a player, for pictures and tests: docs/ENEMY.md
  async demo(name, t, options) { this.demonstration = null; this.ready = false; const { Demo } = await import('./enemy_demo.js'); this.demonstration = new Demo(this, name, t, options); this.streets(); this.ready = true; }

  // Fails loudly and once.  He is gone then, and the next call tries again.
  streets() { this.loading ??= load(STREETS).then((d) => { this.net = new Streets(d, { now: false }); }, (e) => { this.broken = true; this.brain.stranded(); throw e; }); }

  init() {
    const { g } = this, { gpu } = g, gl = gpu.gl, m = stiffParts(), s = gpu.buffer(strands()), size = STRAND_FLOATS * 4;
    this.strandVao = gpu.vao([0, 1].map((k) => ({ loc: k, size: 4, type: gl.FLOAT, stride: size, offset: k * 16, divisor: 1, buffer: s })));
    const vb = gpu.buffer(m.vertices), ib = gpu.buffer(m.index, gl.ELEMENT_ARRAY_BUFFER); this.corners = m.index.length;
    this.bodyVao = gpu.vao([{ loc: 0, size: 3, type: gl.FLOAT, stride: 24, buffer: vb }, { loc: 1, size: 3, type: gl.BYTE, normalized: true, stride: 24, offset: 12, buffer: vb }, { loc: 2, size: 3, type: gl.BYTE, normalized: true, stride: 24, offset: 16, buffer: vb }, { loc: 3, size: 4, type: gl.UNSIGNED_BYTE, integer: true, stride: 24, offset: 20, buffer: vb }], ib);
    this.state = [0, 1].map(() => gpu.texture({ format: gl.RGBA32F, w: WIDTH, h: ROWS, filter: gl.NEAREST }));
    this.splashes = gpu.texture({ format: gl.RGBA8, w: SKIN.w, h: SKIN.h, wrap: gl.REPEAT }); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.open = gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format: gl.R8, w: 1, h: 1, d: 1 }); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, 0, 1, 1, 1, gl.RED, gl.UNSIGNED_BYTE, new Uint8Array([255]));   // the sky where no city is
    const both = (name, vs, fs, attribs) => ({ full: gpu.program('enemy ' + name, vs, fs, { attribs, samplers: { tNow: 0, tWas: 1, tSkyVis: 2, tSplash: 3 } }), depth: gpu.program(`enemy ${name} depth`, vs, S.DEPTH_FS, { attribs, defines: { DEPTH_ONLY: 1 }, samplers: { tNow: 0, tWas: 1 } }) });
    this.prog = { strands: both('bristles', S.STRAND_VS, S.STRAND_FS, S.STRAND_ATTRIBS), body: both('body', S.BODY_VS, S.BODY_FS, S.BODY_ATTRIBS) };
    this.lime.init(gpu);
    this.touch = new Touch(g, this); g.on('save', () => this.brain.restart());
    g.on('comboEnd', (c) => this.brain.combo(c)); g.on('trick', () => this.brain.trick(g.player.pos)); g.on('land', () => this.brain.land(g.player.pos)); for (const n of ['comboLost', 'bail']) g.on(n, () => this.brain.lost());
  }

  update(g, dt) {
    if (g.mode === 'play') this.streets();
    if (this.net && !this.brain.streets && this.net.go(this.demonstration ? Infinity : NET_MS)) this.brain.streets = this.net;
    this.moved = false; this.done = this.ready !== false;
    if (this.demonstration) this.done = this.demonstration.update(dt); else { this.advance(dt); this.touch.update(dt); }
    if (this.visible) this.light(g, this.demonstration?.still ? 1 : dt);
  }

  advance(dt) {
    const { brain, lime, skin } = this; brain.update(dt);
    if (!brain.active && !lime.drops.length) { if (this.visible) { skin.clear(); lime.clear(); this.voice?.stop(); this.voice = null; } this.visible = false; this.fresh = true; return; }
    this.visible = true; lime.update(dt, brain, skin, (x, z) => brain.height(x, z)); skin.update(dt);
    if (!brain.active) return;
    this.sound(); this.upload();
  }

  upload() {
    const { gpu } = this.g, gl = gpu.gl, first = this.shown.take(this.brain.rig, this.fresh), { data, pos } = this.shown;
    this.atWas = first ? [...pos] : this.at; this.at = [...pos]; this.state.reverse(); gl.activeTexture(gl.TEXTURE0);
    for (const t of first ? this.state : [this.state[0]]) { gl.bindTexture(gl.TEXTURE_2D, t.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, WIDTH, ROWS, gl.RGBA, gl.FLOAT, data); }
    if (this.skin.dirty) { this.skin.dirty = false; gl.bindTexture(gl.TEXTURE_2D, this.splashes.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, SKIN.w, SKIN.h, gl.RGBA, gl.UNSIGNED_BYTE, this.skin.data); }
    this.moved = true; this.fresh = false;
  }

  sound() {
    const { brain, g } = this; if (!g.audio) return;
    this.voice ??= g.audio.source('brush'); this.voice.setPosition(...brain.pos); this.voice.setSpeed(Math.hypot(...brain.vel));
  }

  // The drawing has one main light: the sun when it reaches him, else the open sky above the street (as for the hero).
  light(g, dt) {
    const L = g.renderer.light, world = g.solid?.world; if (!L) return;
    const c = [this.at[0], this.at[1] + 4.6, this.at[2]], out = this.sunHit ??= {}, sun = L.direct[1] * Math.max(0.1, L.dir[1]) / Math.PI, sky = Math.max(1e-9, L.zenith[1]);
    if (dt === 1 || this.beat++ % SUN_EVERY === 0) this.free = world?.list.length && L.dir[1] > 0.02 ? !world.ray(c.map((v, k) => v + L.dir[k] * OUT), L.dir, 160, out) : true;
    this.sunny = damp(this.sunny, this.free ? 1 : 0, 4, dt);
    const share = this.sunny * smooth(0.1, 1.2, sun / sky), r = g.cam.right ?? [1, 0, 0], k = [L.dir[0] * share * 1.15 - r[0] * 0.30, L.dir[1] * share * 0.7 + 0.62, L.dir[2] * share * 1.15 - r[2] * 0.30], l = Math.hypot(...k);   // a little from the left of the picture, as is usual in drawings
    this.key = [k[0] / l, k[1] / l, k[2] / l, share];
  }

  drawMoving(g, view) {
    if (!this.visible || view.kind === 'probe') return;
    const { gpu } = g, gl = gpu.gl, o = view.origin, p = this.at, at = [p[0] - o[0], p[1] - o[1], p[2] - o[2]], main = view.kind === 'main', w = this.moved ? this.atWas : p, far = Math.hypot(...at), { brain } = this;
    const v = view.vp, l = Math.hypot(v[2], v[6], v[10]), eye = main ? [0, 0, 0, 1] : [-v[2] / l, -v[6] / l, -v[10] / l, 0];               // in a shadow map he is seen along the light: the depth row of its matrix
    const line = [0.0042, 0.00135 * Math.tan(g.cam.fov / 2) / 0.6], street = main && this.street(g);
    gpu.bind(0, this.state[0]); gpu.bind(1, this.state[this.moved ? 1 : 0]); if (main) { gpu.bind(2, street ? g.city.skyVis : this.open); gpu.bind(3, this.splashes); }
    const set = (prog) => {
      const u = gpu.use(prog); if (u.uAt) gl.uniform3f(u.uAt, ...at); if (u.uAtWas) gl.uniform3f(u.uAtWas, w[0] - o[0], w[1] - o[1], w[2] - o[2]); if (u.uEye) gl.uniform4f(u.uEye, ...eye);
      if (main) { gl.uniform2f(u.uLine, ...line); gl.uniform4f(u.uKey, ...this.key); gl.uniform3f(u.uStreet, ...(street || [0, 0, 0])); if (u.uFill) gl.uniform1f(u.uFill, brain.shown); }
      return u;
    };
    if (brain.active && boxVisible(view.planes, at[0] - REACH.side, at[1] - REACH.down, at[2] - REACH.side, at[0] + REACH.side, at[1] + REACH.up, at[2] + REACH.side)) {
      const n = main ? Math.round(clamp(STRANDS * FULL / Math.max(1, far), LEAST, STRANDS)) : SHADOW_STRANDS, wide = STRANDS / n, k = main ? 'full' : 'depth';
      const s = set(this.prog.strands[k]); gl.uniform2f(s.uCoarse, wide, 0.05 + 0.06 * wide); if (main) gl.uniform1f(s.uVeil, this.touch.veil); gl.bindVertexArray(this.strandVao); gl.disable(gl.CULL_FACE); gpu.arrays(gl.TRIANGLE_STRIP, 0, main ? S.STRAND_CORNERS : S.STRAND_SHADOW_CORNERS, TAILS + n); gl.enable(gl.CULL_FACE);
      const u = set(this.prog.body[k]); gl.bindVertexArray(this.bodyVao); gl.uniform1f(u.uHull, 0); if (main) gl.uniform1f(u.uVeil, this.touch.veil); gpu.elements(this.corners, gl.UNSIGNED_SHORT);
      if (main) { gl.uniform1f(u.uHull, 1); gl.cullFace(gl.FRONT); gpu.elements(this.corners, gl.UNSIGNED_SHORT); gl.cullFace(gl.BACK); }
    }
    if (main) this.lime.render(g, brain, set, this.moved, o);
    gl.bindVertexArray(null);
  }

  // The share of the sky that is open above him: which layer of the city's map, and where in it
  street(g) {
    const [x, , z] = this.at, r = g.city?.regions.get(Math.floor(x / 1024) + ',' + Math.floor(-z / 1024));
    return r?.state === 'ready' ? [(x - r.center[0]) / 1024 + 0.5, (z - r.center[1]) / 1024 + 0.5, r.layer] : null;
  }
}
