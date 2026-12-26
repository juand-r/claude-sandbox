// Lights that move or that are few: headlights, trams, lamps of special places.  Each is drawn as a box over the lit picture and adds its light to the surfaces inside.
//   const l = g.lights.add({pos: [x, y, z], color: [r, g, b], lumen: 1500, reach: 25});            a lamp that shines to all sides
//   const l = g.lights.add({pos, dir: [x, y, z], cone: 20, color, lumen: 1200, reach: 40});        a beam; cone = half angle in degrees
//   even: 12     metres in which a beam hardly gets weaker, with a soft edge and half as high as wide: a headlight is made to light the road evenly and not as one bright spot in front of the wheels
//   l.pos = ...; l.on = true / false;    g.lights.remove(l);
// Only the nearest MAX are drawn, and only when it is dark enough for them to be seen.
import { COMMON, GBUFFER_IN } from '../core/glsl.js';
import { boxVisible } from '../core/math.js';

const MAX = 48, FLOATS = 12, FAR = 220;

const VS = `${COMMON}
in vec3 aCorner; in vec4 aPos; in vec4 aDir; in vec4 aColor;       // centre and reach; direction and cosine of the cone (-1: all sides); light, square of even
flat out vec4 vPos, vDir; flat out vec4 vColor;
void main() { gl_Position = uVP * vec4(aPos.xyz + aCorner * aPos.w, 1.0); vPos = aPos; vDir = aDir; vColor = aColor; }`;
const FS = `${COMMON}${GBUFFER_IN}
flat in vec4 vPos, vDir; flat in vec4 vColor; layout(location = 0) out vec4 o;
void main() {
  ivec2 px = ivec2(gl_FragCoord.xy); float d = texelFetch(tDepth, px, 0).r; if (d == SKY_DEPTH) discard;
  vec3 p = relPos(gl_FragCoord.xy * uRes.zw, d), l = vPos.xyz - p; float r2 = dot(l, l), k = 1.0 - r2 / sq(vPos.w); if (k <= 0.0) discard;
  float r = sqrt(r2); l /= max(r, 1e-3); float beam = 1.0; if (vDir.w > -0.5) { vec3 flat_ = vColor.a > 0.0 ? vec3(1.0, 2.0, 1.0) : vec3(1.0); float c = dot(normalize(-l * flat_), normalize(vDir.xyz * flat_)); beam = smoothstep(vDir.w, mix(vDir.w, 1.0, vColor.a > 0.0 ? 1.0 : 0.55), c); } if (beam <= 0.0) discard;
  Surface s = readSurface(px); if (s.model == MODEL_UNLIT) discard;
  vec3 v = normalize(-p), h = normalize(l + v); float nl = s.model == MODEL_FOLIAGE ? 0.6 : saturate(dot(s.normal, l)), a = max(s.rough * s.rough, 0.01), nh = saturate(dot(s.normal, h)), a2 = a * a, q = (nh * a2 - nh) * nh + 1.0;
  float spec = min(a2 / (q * q) * 0.25 / max(sq(dot(l, h)) * (s.rough + 0.5), 0.05), 40.0);
  o = vec4(vColor.rgb * beam * k * k / (r2 + 0.05 + vColor.a) * nl * (s.albedo * (1.0 - s.metal) + spec * mix(vec3(0.04), s.albedo, s.metal)), 0.0);
}`;

export class Lights {
  name = 'lights';

  constructor(g) { this.g = g; this.list = new Set(); this.data = new Float32Array(MAX * FLOATS); this.near = []; }

  init(g) {
    const { gpu } = g, gl = gpu.gl, box = [], F = [[0, 1, 2], [1, 2, 0], [2, 0, 1]];
    for (const [a, b, c] of F) for (const s of [-1, 1]) for (const [u, v] of s > 0 ? [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]] : [[-1, -1], [1, 1], [1, -1], [-1, -1], [-1, 1], [1, 1]]) { const p = [0, 0, 0]; p[c] = s; p[a] = u; p[b] = v; box.push(...p); }
    this.inst = gpu.buffer(this.data.byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW);
    const i = (loc, size, offset) => ({ loc, size, type: gl.FLOAT, stride: FLOATS * 4, offset, divisor: 1, buffer: this.inst });
    this.vao = gpu.vao([{ loc: 0, size: 3, type: gl.FLOAT, buffer: gpu.buffer(new Float32Array(box)) }, i(1, 4, 0), i(2, 4, 16), i(3, 4, 32)]);
    this.prog = gpu.program('lights', VS, FS, { attribs: { aCorner: 0, aPos: 1, aDir: 2, aColor: 3 } });
  }

  add(l) { const x = { pos: [0, 0, 0], dir: null, cone: 180, even: 0, color: [1, 0.85, 0.65], lumen: 1000, reach: 20, on: true, ...l }; this.list.add(x); return x; }
  remove(l) { this.list.delete(l); }

  // Called by the renderer after the light pass, blending is additive.
  shine(r) {
    const { g } = this, { gpu } = g, gl = gpu.gl, o = g.cam.pos, v = r.view, near = this.near; near.length = 0;
    if (g.sky.exposure < 60) return;                 // in daylight nobody sees a headlight on the street
    for (const l of this.list) {
      if (!l.on) continue; const x = l.pos[0] - o[0], y = l.pos[1] - o[1], z = l.pos[2] - o[2], R = l.reach; l.d = Math.hypot(x, y, z);
      if (l.d < FAR + R && boxVisible(v.planes, x - R, y - R, z - R, x + R, y + R, z + R)) near.push(l);
    }
    if (!near.length) return;
    near.sort((a, b) => a.d - b.d); const n = Math.min(MAX, near.length), D = this.data;
    for (let i = 0; i < n; i++) {
      const l = near[i], beam = l.dir ? Math.cos(l.cone * Math.PI / 180) : -1, cd = l.lumen / (2 * Math.PI * (1 - beam)) * (1 - l.d / (FAR + l.reach)), k = cd / 133000 / Math.PI * g.sky.exposure * 2.5;
      const m = l.dir ? Math.hypot(...l.dir) || 1 : 1; D.set([l.pos[0] - o[0], l.pos[1] - o[1], l.pos[2] - o[2], l.reach, ...(l.dir ? l.dir.map((c) => c / m) : [0, 0, 0]), l.dir ? beam : -1, l.color[0] * k, l.color[1] * k, l.color[2] * k, l.even ** 2], i * FLOATS);
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, this.inst.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, D, 0, n * FLOATS);
    const u = gpu.use(this.prog); r.surfaces(u); gl.bindVertexArray(this.vao);
    gl.enable(gl.CULL_FACE); gl.cullFace(gl.FRONT); gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, n); gl.cullFace(gl.BACK); gl.bindVertexArray(null);       // the far sides, so that a light around the camera works too
    gpu.stats.draws++;
  }
}
