// Lamps that stand in the wet street: each street lamp in the picture leaves a long narrow streak of light on a road under a film of water.
// The map of the lamps' light (lampmap.js) knows how much light arrives but not from where, and the heads of the lamps are too small for the marched reflections.  So the light pass gets the MOST lamps
// that matter as places and adds one highlight for each on wet level ground.  The streak needs no trick: it is what a rough mirror does with a small light at a flat angle.
// A lamp behind a house must not shine through it.  The streak lies in the upright plane through eye and lamp, so it is enough to ask whether the eye sees the lamp: a ray through the solid world.
import { hyp } from '../core/math.js';

export const MOST = 12;                                            // streaks at once
const REACH = 190, CHOICE = 40, STEP = 8;                          // metres; lamps that are looked at; way after which they are collected again (metres)
const RAYS = 3;                                                    // rays in one frame: with CHOICE lamps each is asked about 4 times a second
const HEAD = 1.2;                                                  // metres before the lamp where a ray ends, so that its own post does not hide it
const FADE = 3;                                                    // a lamp that comes out behind a house takes 1 / FADE seconds
const LEAST = 0.02;                                                // wetness below which nothing shines

// rough: of the film, WET_ROUGH in passes.js.  uStreak: place relative to the camera, candela * 4 + tint (as from Lamps.around).
export const STREAK_GLSL = `
uniform vec4 uStreak[${MOST}]; uniform int uStreaks;
#define STREAK_LEAST 0.022                                         // smallest a (roughness squared): a lamp is half a metre wide, and a still puddle must not turn it into single bright pixels
#define STREAK_NARROW 0.65                                         // the film lies in the hollows between the stones and is smoother than they are
#define STREAK_MOST 9.0                                            // a streak is never brighter than this (white is about 1): the film of the camera is full
vec3 streaks(vec3 rel, vec3 n, vec3 v, float rough) {
  vec3 c = vec3(0.0); float a = max(STREAK_NARROW * rough * rough, STREAK_LEAST), nv = max(dot(n, v), 0.02);
  for (int i = 0; i < uStreaks; i++) {
    vec3 l = uStreak[i].xyz - rel; float d2 = dot(l, l); l /= sqrt(d2); float nl = dot(n, l); if (nl <= 0.0) continue;
    vec3 h = normalize(l + v); float cd = floor(uStreak[i].w * 0.25) * mix(0.3, 1.0, smoothstep(0.06, 0.35, l.y));          // lamps send less light out to the sides, to far places
    c += lampColor((uStreak[i].w - 4.0 * floor(uStreak[i].w * 0.25)) * 0.5) * min(cd / d2 * F_Schlick(vec3(0.02), saturate(dot(v, h))).x * D_GGX(a, saturate(dot(n, h))) * V_SmithFast(a, nv, nl) * nl * PI, STREAK_MOST / max(uLux, 1e-6));
  }
  return c;
}
`;

export class Streaks {
  constructor(lamps) { this.lamps = lamps; this.list = []; this.at = null; this.next = 0; this.data = new Float32Array(MOST * 4); this.count = 0; this.o = [0, 0, 0]; this.d = [0, 0, 0]; this.hit = { n: [0, 1, 0], p: [0, 0, 0] }; }

  // Once per frame: which lamps are seen, and the nearest of them for the light pass.
  update(g) {
    const p = g.cam.pos; this.count = 0;
    if (g.night <= 0 || g.air.wet < LEAST) { this.at = null; this.list = []; return; }
    const moved = this.at ? hyp(p[0] - this.at[0], 0, p[2] - this.at[2]) : Infinity, jump = g.renderer.reset || moved > 5 * STEP;
    if (moved > STEP) this.collect(p, jump);
    const n = this.list.length; if (!n) return;
    for (let i = 0, rays = jump || g.tool ? n : Math.min(RAYS, n); i < rays; i++) { const l = this.list[this.next = (this.next + 1) % n]; l.seen = this.sees(g, p, l); }
    const step = jump || g.tool ? 1 : FADE * g.dt, f = g.cam.forward, D = this.data;
    for (const l of this.list) {
      l.k = l.seen ? Math.min(1, l.k + step) : Math.max(0, l.k - step); if (!l.k || this.count >= MOST) continue;
      const x = l.x - p[0], z = l.z - p[2]; if (x * f[0] + z * f[2] < 0) continue;                      // behind the eye: its streak is behind it too
      const o = this.count++ * 4; D[o] = x; D[o + 1] = l.y - p[1]; D[o + 2] = z; D[o + 3] = Math.floor(l.cd * l.k) * 4 + l.tint;
    }
  }

  collect(p, fresh) {                                              // nearest first; a lamp that was here keeps what is known about it
    const old = new Map(fresh ? [] : this.list.map((l) => [l.x + ',' + l.z, l])), v = this.lamps.around(p[0], p[2], REACH, CHOICE); this.list = []; this.at = [...p];
    for (let i = 0; i < v.length; i += 4) this.list.push(old.get(v[i] + ',' + v[i + 2]) ?? { x: v[i], y: v[i + 1], z: v[i + 2], cd: Math.floor(v[i + 3] / 4), tint: v[i + 3] % 4, k: 0, seen: false });
  }

  sees(g, p, l) {
    const { o, d } = this, x = l.x - p[0], y = l.y - p[1], z = l.z - p[2], r = hyp(x, y, z); if (r < 2 * HEAD) return true;
    for (let i = 0; i < 3; i++) o[i] = p[i]; d[0] = x / r; d[1] = y / r; d[2] = z / r;
    return !g.solid?.world.ray(o, d, r - HEAD, this.hit);          // without the solid world (tools that load only some parts) every lamp is seen
  }

  bind(gl, u) { gl.uniform1i(u.uStreaks, this.count); if (this.count) gl.uniform4fv(u.uStreak, this.data); }
}
