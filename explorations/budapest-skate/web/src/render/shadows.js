// Sun shadows: four maps around the camera, each larger and coarser, and one map of the city around it for everything beyond them.
// The near maps are drawn every frame, the far ones only now and then, so the cost stays small.  The map of the city is there only while somebody looks over the roofs (renderer.js).
import { UNIT } from '../core/gl.js';
import { CASCADES } from '../core/glsl.js';
import { mul, translation, orthographic, viewRotation, cross, norm, dot, frustumPlanes, transform, hyp } from '../core/math.js';

const FAR = [24, 90, 320, 1300];                                   // where each cascade ends, metres from the camera
const EVERY = [1, 2, 6, 30];                                       // drawn anew every so many frames
const REACH = 700;                                                 // casters this far towards the sun are kept (tall towers, hills)
// The map of the city.  half: metres to each side that it covers; low, high: metres above the sea of what it can shade (the Danube, the top of Gellert hill); sunward: metres towards the sun from which a hill still throws
// its shadow into it; follow: metres after which it is drawn anew; turn: frames between two drawings while the sun moves; wait: the same when trees or landmarks have come; keep: frames after which its memory is given back when nobody asks for it.
// On flat ground it has to reach only as high as the ground looks from the sun: in the evening that is little, so its texels along the long shadows are then much finer than across them.
const CITY = { half: 4500, low: 92, high: 300, sunward: 9000, follow: 1100, turn: 20, wait: 120, keep: 600 };
const LIFT = 1.7;                                                  // metres by which the far ground can be wrong against the near one (SINK in world/far.js)
const SMALL = 2.5;                                                 // texels: smaller boxes are left out of the map of the city
export const LAST = FAR[CASCADES - 1];                             // metres from the camera to the end of the four maps
export const BOXES_FROM = 3;                                       // from this cascade on the houses and the ground come from world/far.js: a texel there is 1.8 m wide, more than its boxes are wrong

export class Shadows {
  constructor(gpu, size, citySize) {
    this.gpu = gpu; this.size = size; this.citySize = citySize; this.frame = 0; this.make();
  }

  make() {                                                         // the maps, empty: at the start, and after free() when the world is drawn again
    const { gpu, size } = this, gl = gpu.gl;
    this.map = gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format: gl.DEPTH_COMPONENT16, w: size, h: size, d: CASCADES, compare: true });
    this.city = null; this.cityMemory(1);                          // one texel until somebody asks for the map
    this.fb = Array.from({ length: CASCADES }, (_, layer) => gpu.target([], { tex: this.map, layer }));
    this.casc = Array.from({ length: CASCADES }, () => ({ m: null, texel: 1, center: [0, 0, 0], age: 1e9, sun: null }));
    this.cityMap = { vp: null, center: null, sun: null, texel: [1, 1], frame: 0 }; this.unasked = 0;
  }

  cityMemory(size) {
    const { gpu } = this, gl = gpu.gl; if (this.city) { gpu.free(this.city); gl.deleteFramebuffer(this.cityFb); }
    this.city = gpu.texture({ format: gl.DEPTH_COMPONENT16, w: size, h: size, compare: true }); this.cityFb = gpu.target([], this.city);
  }

  // Bytes that the map of the city still has to take when somebody looks over the roofs: the size of the picture is chosen so that they are free (Renderer.room).
  get owed() { return 2 * this.citySize ** 2 - this.city.size; }

  // Light space: x, y across, z towards the sun.
  basis(sunDir) {
    const back = norm(sunDir), right = norm(cross(Math.abs(back[1]) > 0.99 ? [1, 0, 0] : [0, 1, 0], back)), up = cross(back, right);
    return { right, up, back, rot: viewRotation(right, up, back) };
  }

  // Matrix from a position relative to `center` to the clip space of the light.
  lightMatrix(b, half, depth, tall = half) { return mul(orthographic(half, tall, -depth, depth, this.gpu.reversed), b.rot); }

  // clip -> 0..1, for a position relative to the camera
  toUv(m, center, cam) {
    const z = this.gpu.reversed, bias = new Float64Array([0.5, 0, 0, 0, 0, 0.5, 0, 0, 0, 0, z ? 1 : 0.5, 0, 0.5, 0.5, z ? 0 : 0.5, 1]);
    return mul(bias, mul(m, translation([cam[0] - center[0], cam[1] - center[1], cam[2] - center[2]])));
  }

  snap(c, b, step, tall = step) {                                  // move in whole texels, otherwise the edges crawl
    const x = Math.round(dot(c, b.right) / step) * step, y = Math.round(dot(c, b.up) / tall) * tall, z = dot(c, b.back);
    return [0, 1, 2].map((i) => b.right[i] * x + b.up[i] * y + b.back[i] * z);
  }

  // drawCasters(view) draws everything that throws a shadow into the bound map; drawCity the same for the map of the city, or null while nobody needs that one.
  update(cam, sunDir, drawCasters, drawCity, force) {
    const gpu = this.gpu, gl = gpu.gl, b = this.basis(sunDir), jobs = []; let late = false;                    // late: one of the two far maps is drawn in this frame, the other waits for the next one
    this.frame++;
    for (let i = 0; i < CASCADES; i++) {
      const near = i ? FAR[i - 1] * 0.85 : 0, far = FAR[i], c = this.casc[i];
      const t = Math.tan(cam.fov / 2), k = 1 + t * t * (1 + cam.aspect * cam.aspect);   // smallest sphere around this slice of the view
      const mid = Math.min(far, (near + far) * 0.5 * k), radius = Math.max(hyp(far - mid, far * Math.sqrt(k - 1)), hyp(mid - near, near * Math.sqrt(k - 1)));
      const moved = c.sun ? 1 - dot(c.sun, sunDir) : 1, want = [0, 1, 2].map((a) => cam.pos[a] + cam.forward[a] * mid);
      const off = hyp(want[0] - c.center[0], want[1] - c.center[1], want[2] - c.center[2]);
      c.age++;
      const slack = i < 2 ? 0 : i === 2 ? 0.12 : 0.15;             // the far maps are drawn a little larger and followed late
      if (force || !(late && i >= 2) && (c.age >= EVERY[i] && (i < 2 || off > 0.5 * slack * radius || moved > 1e-7) || off > slack * radius && i >= 2)) {
        late ||= i >= 2;
        c.half = Math.ceil(radius * (1 + slack)); c.texel = 2 * c.half / this.size;
        c.center = this.snap(want, b, c.texel); c.vp = this.lightMatrix(b, c.half, c.half + REACH); c.age = 0; c.sun = [...sunDir];
        jobs.push(i);
      }
    }
    gl.enable(gl.POLYGON_OFFSET_FILL);
    gpu.gl.clearDepth(1); gl.depthFunc(gl.LEQUAL); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.CULL_FACE);
    if (gpu.ext.clampDepth) gl.enable(gpu.ext.clampDepth.DEPTH_CLAMP_EXT);
    for (const i of jobs) {
      const c = this.casc[i];
      gpu.bindTarget(this.fb[i], this.size, this.size);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.polygonOffset(1.5, 2);
      drawCasters({ kind: 'shadow', cascade: i, vp: c.vp, origin: c.center, planes: frustumPlanes(c.vp, false), eye: cam.pos, reach: c.half });
    }
    this.updateCity(cam, sunDir, b, drawCity, force, jobs.some((i) => i >= 2));
    gl.disable(gl.POLYGON_OFFSET_FILL); gl.enable(gl.CULL_FACE);
  }

  updateCity(cam, sunDir, b, draw, force, busy) {                  // busy: another far map has been drawn in this frame
    const { gpu } = this, { gl } = gpu, m = this.cityMap;
    if (!draw) { if (m.vp && ++this.unasked > CITY.keep) { this.cityMemory(1); m.vp = null; } return; }
    this.unasked = 0; const moved = !m.vp || hyp(cam.pos[0] - m.at[0], cam.pos[2] - m.at[2]) > CITY.follow, turned = m.vp && 1 - dot(m.sun, sunDir) > 2e-6 && this.frame - m.frame >= CITY.turn, old = this.cityDirty && this.frame - m.frame > CITY.wait;
    if (!force && (busy || !moved && !turned && !old)) return;
    const flat = Math.hypot(sunDir[0], sunDir[2]), tall = CITY.half * sunDir[1] + (CITY.high - CITY.low) / 2 * flat;          // half the height of the map: the ground as the sun sees it, and what stands on it
    m.texel = [2 * CITY.half / this.citySize, 2 * tall / this.citySize]; m.sun = [...sunDir]; m.at = [...cam.pos]; m.frame = this.frame;
    m.center = this.snap([cam.pos[0], (CITY.low + CITY.high) / 2, cam.pos[2]], b, ...m.texel); m.vp = this.lightMatrix(b, CITY.half, CITY.sunward, tall);
    if (this.city.w !== this.citySize) this.cityMemory(this.citySize);
    gpu.bindTarget(this.cityFb, this.citySize, this.citySize); gl.clear(gl.DEPTH_BUFFER_BIT); gl.polygonOffset(1, 2);
    draw({ kind: 'shadow', cascade: CASCADES, vp: m.vp, origin: m.center, planes: frustumPlanes(m.vp, false), eye: cam.pos, reach: CITY.half, least: SMALL * m.texel[0] });
    this.cityDirty = false;
  }

  write(frame, at, cam) {                                          // into the frame's uniform block
    this.casc.forEach((c, i) => {
      if (c.vp) frame.set(this.toUv(c.vp, c.center, cam.pos), at.uShadowM + 16 * i);
      frame[at.uShadowFar + i] = FAR[i]; frame[at.uShadowTexel + i] = c.texel;
    });
    const m = this.cityMap; frame[at.uShadowCity + 3] = m.vp ? 1 : 0; if (!m.vp) return;
    frame.set(this.toUv(m.vp, m.center, cam.pos), at.uShadowCityM); m.texel.forEach((t, i) => { frame[at.uShadowCity + i] = t * t * this.citySize; }); frame[at.uShadowCity + 2] = LIFT;
  }

  free() { for (const f of [...this.fb, this.cityFb]) this.gpu.gl.deleteFramebuffer(f); this.gpu.free(this.map); this.gpu.free(this.city); this.map = this.city = null; }

  bind() { this.gpu.bind(UNIT.shadow, this.map); this.gpu.bind(UNIT.shadowCity, this.city); }
}
