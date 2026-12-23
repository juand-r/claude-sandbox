// One model on a flat square, for looking at it in the real light of the game (tools/model.mjs).  Page: studio.html?model=landmarks/basilica
import { Clouds } from './render/clouds.js';
import { Game } from './core/loop.js';
import { Models } from './world/models.js';
import { COMMON, GBUFFER_OUT } from './core/glsl.js';

const VS = `${COMMON}
uniform vec3 uOrigin; in vec2 aP; out vec2 vP;
void main() { vP = aP; gl_Position = vVP * vec4(vec3(aP.x, 0.0, aP.y) + uOrigin, 1.0); }`;
const FS = `${COMMON}${GBUFFER_OUT}
in vec2 vP;
void main() {
  Surface s = surface(); float px = max(length(dFdx(vP)), length(dFdy(vP)));
  vec2 a = abs(fract(vP + 0.5) - 0.5), b = abs(fract(vP / 10.0 + 0.5) - 0.5) * 10.0; float one = smoothstep(px, 0.0, min(a.x, a.y) - 0.01) * saturate(1.0 - px * 8.0), ten = smoothstep(px, 0.0, min(b.x, b.y) - 0.03);
  s.albedo = vec3(0.20) * (1.0 - 0.25 * one - 0.35 * ten); s.rough = 0.9; s.normal = vec3(0, 1, 0); s.sky = 1.0; writeSurface(s);
}`;

class Floor {
  name = 'floor'; done = true;
  init(g) {
    const { gpu } = g, gl = gpu.gl, r = 4000;
    this.prog = gpu.program('floor', VS, FS, { attribs: { aP: 0 } });
    this.vb = gpu.buffer(new Float32Array([-r, -r, -r, r, r, -r, r, r])); this.vao = gpu.vao([{ loc: 0, size: 2, type: gl.FLOAT, stride: 8, buffer: this.vb }]);
  }
  heightAt() { return 0; }
  draw(g, view) {
    if (view.kind === 'shadow') return;
    const gl = g.gpu.gl, u = g.gpu.use(this.prog), o = view.origin;
    gl.uniform3f(u.uOrigin, -o[0], -o[1], -o[2]); gl.bindVertexArray(this.vao); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.bindVertexArray(null);
  }
}

const q = new URLSearchParams(location.search), note = document.getElementById('progress');
try {
  const g = window.game = new Game(document.getElementById('view'), { tool: true, tier: q.get('tier') ?? 'high', features: [Clouds, Models, Floor] });
  const ready = g.init(); g.isReady = false;
  await ready; g.isReady = false;
  const m = await g.models.load(q.get('model')), one = g.models.one(m, { pos: [0, 0, 0] });
  g.studio = { model: m, one, only(level) { m.levels = [m.all[level]]; } }; m.all = [...m.levels];
  // eye and target in the frame of the kit (x right, y away from the viewer, z up)
  g.studio.view = (eye, at, fov, hour, level) => {
    m.levels = level === undefined || level === null ? [...m.all] : [m.all[level], m.all[level], m.all[level]];
    const d = [at[0] - eye[0], at[1] - eye[1], at[2] - eye[2]], yaw = Math.atan2(d[0], d[1]) * 180 / Math.PI, pitch = Math.atan2(d[2], Math.hypot(d[0], d[1])) * 180 / Math.PI;
    return g.pose({ at: [eye[0], eye[2], -eye[1]], look: [yaw, pitch], fov, hour, frames: 10 });
  };
  note.remove(); g.isReady = true;
} catch (e) { window.gameError = e.stack ?? String(e); note.textContent = e.message; throw e; }
