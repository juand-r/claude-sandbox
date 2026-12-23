// Pamacs, the hero: a puli on inline skates whose cords paint the city.  Reads g.player (docs/ENGINE.md), moves the skeleton
// (pamacs_rig.js, pamacs_poses.js) and the coat (pamacs_cords.js), and draws both (pamacs_shaders.js).  Interface: docs/PAMACS.md
import { boxVisible, clamp, damp, smooth } from '../core/math.js';
import { Rig, BONE, BONES } from './pamacs_rig.js';
import { Cords, NODES } from './pamacs_cords.js';
import { P } from './pamacs_poses.js';
import { bodyMesh, MATERIAL } from './pamacs_body.js';
import * as S from './pamacs_shaders.js';

const REACH = 1.6;                                                 // nothing of him is farther from g.player.pos than this, metres
const LOOK_AHEAD = 1.3;                                            // the light pass looks for shadows from this far towards the sun (see MODEL_TOON in passes.js)
const GALE = 11;                                                   // wind at full strength, m/s
const GHOST = 0.7;                                                 // how far he fades when the camera has to come close behind him, or one would see nothing but coat
const HEAD = 1.0, INSIDE = [0.6, 0.35];                            // height of his head; closer than this to the line from his wheels to his head the camera is inside him, metres

export class Pamacs {
  name = 'pamacs';
  shown = null;                                                    // true or false overrides the rule "not in explore mode"
  paint = 0;                                                       // how full of paint the coat is, 0..1; rises with tricks, gone when the combo is over
  soaked = 0;                                                      // 1: fell into the water and has not shaken himself yet

  constructor(g) { this.g = g; this.rig = new Rig(); this.cords = new Cords(); this.aside = new Float64Array(this.cords.count); this.pos = [0, 0, 0]; this.posWas = [0, 0, 0]; this.visible = false; this.fresh = true; this.sunny = 1; }

  init() {
    const { gpu } = this.g, gl = gpu.gl, { list } = this.cords, m = bodyMesh();
    // chains in the order in which they are drawn: cords and tongue first, the edges of the scarf last
    this.drawn = list.filter((c) => c.part !== 'scarf').length; if (list.slice(0, this.drawn).some((c) => c.part === 'scarf')) throw new Error('Pamacs: the scarf must be the last chains');
    const middle = { head: 'head', fringe: 'head', ear: 'head', whisker: 'jaw', body: 'chest', tongue: 'jaw', arm: 'fore', leg: 'shin', tail: 'tail' }, data = new Float32Array(this.drawn * 8);
    for (let i = 0; i < this.drawn; i++) {
      const c = list[i], side = +(/\d$/.exec(c.bone)?.[0] ?? 0), b = BONE[middle[c.part]] + (c.part === 'arm' || c.part === 'leg' ? side : c.part === 'tail' ? 2 : 0), dipped = !c.load ? -1 : c.part === 'tail' ? 0 : [0, 0, 1, 1, 2, 2, 3, 4][Math.floor(c.seed * 977) % 8];
      data.set([c.r, c.len, c.seed, c.cover, b, dipped, MATERIAL[c.part === 'tongue' ? 'tongue' : 'coat'], c.load], i * 8);
    }
    const look = gpu.buffer(data); this.cordVao = gpu.vao([{ loc: 0, size: 4, type: gl.FLOAT, stride: 32, divisor: 1, buffer: look }, { loc: 1, size: 4, type: gl.FLOAT, stride: 32, offset: 16, divisor: 1, buffer: look }]);
    const vb = gpu.buffer(m.vertices), ib = gpu.buffer(m.index, gl.ELEMENT_ARRAY_BUFFER); this.corners = m.index.length;
    this.bodyVao = gpu.vao([{ loc: 0, size: 3, type: gl.FLOAT, stride: 20, buffer: vb }, { loc: 1, size: 3, type: gl.BYTE, normalized: true, stride: 20, offset: 12, buffer: vb }, { loc: 2, size: 4, type: gl.UNSIGNED_BYTE, integer: true, stride: 20, offset: 16, buffer: vb }], ib);
    // positions of all chains and bones, for this frame and the last one
    this.rows = list.length + Math.ceil(BONES / 2); this.data = new Float32Array(NODES * this.rows * 4);
    this.state = [0, 1].map(() => gpu.texture({ format: gl.RGBA32F, w: NODES, h: this.rows, filter: gl.NEAREST }));
    const both = (name, vs, fs, attribs) => ({ full: gpu.program('pamacs ' + name, vs, fs, { attribs, samplers: { tNow: 0, tWas: 1, tSkyVis: 2 } }), depth: gpu.program(`pamacs ${name} depth`, vs, S.DEPTH_FS, { attribs, defines: { DEPTH_ONLY: 1 }, samplers: { tNow: 0, tWas: 1 } }) });
    this.prog = { cords: both('cords', S.CORD_VS, S.CORD_FS, S.CORD_ATTRIBS), cloth: both('cloth', S.CLOTH_VS, S.CLOTH_FS, {}), body: both('body', S.BODY_VS, S.BODY_FS, S.BODY_ATTRIBS) };
    this.open = gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format: gl.R8, w: 1, h: 1, d: 1 }); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, 0, 1, 1, 1, gl.RED, gl.UNSIGNED_BYTE, new Uint8Array([255]));   // where no city is
    const { g } = this;
    g.on('trick', ({ name }) => { this.paint = Math.min(1, this.paint + 0.22); if (name === 'Ledge catch') this.rig.s.haul = 0; }); g.on('comboEnd', () => { this.spent = true; }); g.on('comboLost', () => { this.spent = true; }); g.on('bail', () => { this.spent = true; });
    g.on('land', ({ clean = 1 }) => { this.rig.s.wobble = Math.max(this.rig.s.wobble, clamp(1.2 - 2 * clean, 0, 1)); }); g.on('splash', () => { this.soaked = 1; });
  }

  // Does something once while he stands: 'shake' 'look' 'stretch' 'wave'
  act(name) { this.rig.act(name); }

  // Where a part of him is in the world: 'head', 'pelvis', 'chest', 'skate' and so on; side 1 is the right one
  where(bone, side = 0, out = [0, 0, 0]) { if (!(bone in BONE)) throw new Error('Pamacs has no ' + bone); for (let k = 0; k < 3; k++) out[k] = this.pos[k] + this.rig.bones[(BONE[bone] + side) * 12 + 9 + k]; return out; }

  // Calls fn(x, y, z, speed) for the tips of the cords of the body, which carry the paint.  speed in m/s against the ground.
  tips(fn) {
    const { N, list, lastStep } = this.cords, p = this.pos;
    list.forEach((c, i) => { if (c.part !== 'body' && c.part !== 'arm') return; const o = (i * NODES + NODES - 1) * 6; fn(p[0] + N[o], p[1] + N[o + 1], p[2] + N[o + 2], Math.hypot(N[o] - N[o + 3], N[o + 1] - N[o + 4], N[o + 2] - N[o + 5]) / lastStep); });
  }

  // Puts him into any state without the game, for pictures and tests: docs/PAMACS.md
  async demo(name, t, options) { const { Demo } = await import('./pamacs_demo.js'); this.demonstration = new Demo(this.g, name, t, options); this.g.player = this.demonstration.player; }

  update(g, dt) {
    this.done = true; this.moved = false;
    if (this.demonstration) this.done = this.demonstration.update(dt);
    const still = this.demonstration?.still;
    if (!still && (dt > 0 || this.fresh)) this.advance(dt || 1 / 60);      // dt = 0: the world stands still behind a menu, and he keeps his pose
    if (this.visible) this.light(g, still ? 1 : dt);
  }

  // 0: he is seen as he is .. 1: not at all, because the camera is too close
  get fade() {
    const c = this.g.cam.pos, p = this.pos, u = this.g.player.up, h = clamp((c[0] - p[0]) * u[0] + (c[1] - p[1]) * u[1] + (c[2] - p[2]) * u[2], 0, HEAD);
    return Math.max(GHOST * (this.g.chase?.near ?? 0), smooth(...INSIDE, Math.hypot(c[0] - p[0] - u[0] * h, c[1] - p[1] - u[1] * h, c[2] - p[2] - u[2] * h)));
  }

  advance(dt) {
    const { g, rig, cords } = this, p = g.player;
    this.visible = !!p && (this.shown ?? g.mode !== 'explore');
    if (!this.visible) { this.fresh = true; return; }
    const first = this.fresh, move = first ? [0, 0, 0] : p.pos.map((v, k) => v - this.pos[k]);
    this.posWas = first ? [...p.pos] : this.pos; this.pos = [...p.pos];
    const { wet, wind, windDir } = g.air, world = g.solid?.world, hit = this.hit ??= { n: [0, 1, 0], y: 0 };
    rig.update(p, dt, { eye: g.cam.pos, wet, ground: world ? (x, y, z) => (world.down(x, z, y, hit) ? hit.y : undefined) : null });
    // a gust now and then
    const blow = GALE * wind * (0.7 + 0.3 * Math.sin(rig.s.time * 0.9) + 0.25 * Math.sin(rig.s.time * 2.3 + 1)), X = rig.X;
    const n = rig.S, high = p.state === 'air' || p.state === 'grind' ? Math.max(0, p.height ?? 0) : 0, floor = p.state === 'grind' ? [0, 1, 0, Math.max(0.35, high)] : [n[3], n[4], n[5], high];
    cords.list.forEach((c, i) => { this.aside[i] = c.part === 'fringe' ? Math.sign(c.p[0] || c.seed - 0.5) * X[P.peek] * 1.1 : 0; });
    cords.update(dt, rig.bones, { move, wind: [Math.sin(windDir) * blow, 0, -Math.cos(windDir) * blow], wet, floor: high > 3 ? null : floor, turn: this.aside, spread: rig.s.glide, tongue: clamp(X[P.tongue], 0, 1) });
    this.paint = damp(this.paint, 0, this.spent ? 5 : 0.04, dt); if (this.paint < 0.02) this.spent = false;                // at the end of a combo the paint is on the city, not on him
    if (this.soaked > 0 && p.state === 'ride' && Math.hypot(...p.vel) < 1) { rig.act('shake'); this.soaked = 0; }
    this.upload(first);
    this.fresh = false;
  }

  // The drawing has one main light: the sun when it reaches him, else the open sky above the street.
  light(g, dt) {
    const L = g.renderer.light, world = g.solid?.world; if (!L) return;
    const c = [this.pos[0], this.pos[1] + 0.7, this.pos[2]], out = this.sunHit ??= {}, sun = L.direct[1] * L.share * Math.max(0.1, L.dir[1]) / Math.PI, sky = Math.max(1e-9, L.zenith[1]);
    const free = world?.list.length && L.dir[1] > 0.02 ? !world.ray([c[0] + L.dir[0] * LOOK_AHEAD, c[1] + L.dir[1] * LOOK_AHEAD, c[2] + L.dir[2] * LOOK_AHEAD], L.dir, 160, out) : true;
    this.sunny = damp(this.sunny, free ? 1 : 0, 9, dt);
    const share = this.sunny * smooth(0.1, 1.2, sun / sky), r = g.cam.right ?? [1, 0, 0], k = [L.dir[0] * share * 1.15 - r[0] * 0.22, L.dir[1] * share * 0.8 + 0.75, L.dir[2] * share * 1.15 - r[2] * 0.22], l = Math.hypot(...k);   // a little from the left of the picture, as is usual in drawings
    this.key = [k[0] / l, k[1] / l, k[2] / l, share];
  }

  upload(first) {
    const { gpu } = this.g, gl = gpu.gl, { data, cords, rig } = this, { N, count, rad } = cords, B = rig.bones;
    for (let i = 0, o = 0, q = 0; i < count; i++) for (let k = 0; k < NODES; k++, o += 6, q += 4) { data[q] = N[o]; data[q + 1] = N[o + 1]; data[q + 2] = N[o + 2]; data[q + 3] = rad[i]; }
    for (let b = 0, q = count * NODES * 4; b < BONES; b++) for (let a = 0; a < 4; a++, q += 4) { data[q] = B[b * 12 + a * 3]; data[q + 1] = B[b * 12 + a * 3 + 1]; data[q + 2] = B[b * 12 + a * 3 + 2]; }
    this.state.reverse(); gl.activeTexture(gl.TEXTURE0);
    for (const t of first ? this.state : [this.state[0]]) { gl.bindTexture(gl.TEXTURE_2D, t.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, NODES, this.rows, gl.RGBA, gl.FLOAT, data); }
    this.moved = true;
  }

  drawMoving(g, view) {
    if (!this.visible || this.shown === false || view.kind === 'probe' || view.kind === 'shadow' && view.cascade > 1) return;
    const { gpu } = g, gl = gpu.gl, o = view.origin, p = this.pos, at = [p[0] - o[0], p[1] - o[1], p[2] - o[2]], main = view.kind === 'main', fade = main ? this.fade : 0;
    if (fade > 0.99) return;
    if (!boxVisible(view.planes, at[0] - REACH, at[1] - REACH, at[2] - REACH, at[0] + REACH, at[1] + REACH, at[2] + REACH)) return;
    // in a shadow map he is seen along the light: the depth row of its matrix
    const v = view.vp, l = Math.hypot(v[2], v[6], v[10]), eye = main ? [0, 0, 0, 1] : [-v[2] / l, -v[6] / l, -v[10] / l, 0], w = this.moved ? this.posWas : p;
    gpu.bind(0, this.state[0]); gpu.bind(1, this.state[this.moved ? 1 : 0]);
    const street = main && this.street(g); if (main) gpu.bind(2, street ? g.city.skyVis : this.open);
    const set = (kind) => {
      const u = gpu.use(main ? this.prog[kind].full : this.prog[kind].depth);
      gl.uniform3f(u.uAt, ...at); if (u.uAtWas) gl.uniform3f(u.uAtWas, w[0] - o[0], w[1] - o[1], w[2] - o[2]);
      if (u.uEye) gl.uniform4f(u.uEye, ...eye); if (u.uBones) gl.uniform1i(u.uBones, this.cords.count);
      if (main) { gl.uniform2f(u.uLine, 0.0016, 0.00135 * Math.tan(g.cam.fov / 2) / 0.6); gl.uniform4f(u.uKey, ...(this.key ?? [0, 1, 0, 0])); gl.uniform4f(u.uMood, fade, g.air.wet, g.night, this.paint); gl.uniform3f(u.uStreet, ...(street || [0, 0, 0])); }
      return u;
    };
    set('cords'); gl.bindVertexArray(this.cordVao); gpu.arrays(gl.TRIANGLE_STRIP, 0, main ? S.CORD_CORNERS : S.CORD_SHADOW_CORNERS, this.drawn);
    const c = set('cloth'); gl.uniform1i(c.uCloth, this.drawn); gl.bindVertexArray(gpu.emptyVao); if (main) gl.disable(gl.CULL_FACE); gpu.arrays(gl.TRIANGLE_STRIP, 0, main ? S.CLOTH_CORNERS : 2 * S.CLOTH_ROWS, 2); if (main) gl.enable(gl.CULL_FACE);
    const u = set('body'); gl.bindVertexArray(this.bodyVao); gpu.elements(this.corners, gl.UNSIGNED_SHORT);
    if (main) { gl.uniform1f(u.uHull, 1); gl.cullFace(gl.FRONT); gpu.elements(this.corners, gl.UNSIGNED_SHORT); gl.cullFace(gl.BACK); gl.uniform1f(u.uHull, 0); }
    gl.bindVertexArray(null);
  }

  // The share of the sky that is open above him: which layer of the city's map, and where in it
  street(g) {
    const [x, , z] = this.pos, r = g.city?.regions.get(Math.floor(x / 1024) + ',' + Math.floor(-z / 1024));
    return r?.state === 'ready' ? [(x - r.center[0]) / 1024 + 0.5, (z - r.center[1]) / 1024 + 0.5, r.layer] : null;
  }
}
