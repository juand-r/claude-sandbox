// Sun shadows: four maps around the camera, each larger and coarser, and one map of the whole city around it.
// The near maps are drawn every frame, the far ones only now and then, so the cost stays small.
import { UNIT } from '../core/gl.js';
import { CASCADES } from '../core/glsl.js';
import { mul, translation, orthographic, viewRotation, cross, norm, dot, frustumPlanes, transform, hyp } from '../core/math.js';

const FAR = [24, 90, 320, 1300];                                   // where each cascade ends, metres from the camera
const EVERY = [1, 2, 6, 30];                                       // drawn anew every so many frames
const REACH = 700;                                                 // casters this far towards the sun are kept (tall towers, hills)
const CITY_HALF = 6000;                                            // half the width of the city map
export const BOXES_FROM = 3;                                       // from this cascade on the houses and the ground come from world/far.js: a texel there is 1.8 m wide, more than its boxes are wrong

export class Shadows {
  constructor(gpu, size, citySize) {
    this.gpu = gpu; this.size = size; this.citySize = citySize; this.frame = 0; this.make();
  }

  make() {                                                         // the maps, empty: at the start, and after free() when the world is drawn again
    const { gpu, size } = this, gl = gpu.gl;
    this.map = gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format: gl.DEPTH_COMPONENT16, w: size, h: size, d: CASCADES, compare: true });
    this.city = null; this.cityMemory(1);                          // one texel until somebody asks for the map (33 MB at tier high)
    this.fb = Array.from({ length: CASCADES }, (_, layer) => gpu.target([], { tex: this.map, layer }));
    this.casc = Array.from({ length: CASCADES }, () => ({ m: null, texel: 1, center: [0, 0, 0], age: 1e9, sun: null }));
    this.cityMap = { m: null, center: null, sun: null };
  }

  cityMemory(size) {
    const { gpu } = this, gl = gpu.gl; if (this.city) { gpu.free(this.city); gl.deleteFramebuffer(this.cityFb); }
    this.city = gpu.texture({ format: gl.DEPTH_COMPONENT16, w: size, h: size, compare: true }); this.cityFb = gpu.target([], this.city);
  }

  // Light space: x, y across, z towards the sun.
  basis(sunDir) {
    const back = norm(sunDir), right = norm(cross(Math.abs(back[1]) > 0.99 ? [1, 0, 0] : [0, 1, 0], back)), up = cross(back, right);
    return { right, up, back, rot: viewRotation(right, up, back) };
  }

  // Matrix from a position relative to `center` to the clip space of the light.
  lightMatrix(b, half, depth) { return mul(orthographic(half, half, -depth, depth, this.gpu.reversed), b.rot); }

  // clip -> 0..1, for a position relative to the camera
  toUv(m, center, cam) {
    const z = this.gpu.reversed, bias = new Float64Array([0.5, 0, 0, 0, 0, 0.5, 0, 0, 0, 0, z ? 1 : 0.5, 0, 0.5, 0.5, z ? 0 : 0.5, 1]);
    return mul(bias, mul(m, translation([cam[0] - center[0], cam[1] - center[1], cam[2] - center[2]])));
  }

  snap(c, b, step) {                                               // move in whole texels, otherwise the edges crawl
    const x = Math.round(dot(c, b.right) / step) * step, y = Math.round(dot(c, b.up) / step) * step, z = dot(c, b.back);
    return [0, 1, 2].map((i) => b.right[i] * x + b.up[i] * y + b.back[i] * z);
  }

  // drawCasters(view) draws everything that throws a shadow into the bound map.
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
    const m = this.cityMap, far = m.center && hyp(cam.pos[0] - m.center[0], cam.pos[2] - m.center[2]) > CITY_HALF * 0.25;
    if (drawCity && (force || !m.center || far || 1 - dot(m.sun, sunDir) > 2e-6 && this.frame % 20 === 0 || this.cityDirty)) {
      m.center = [Math.round(cam.pos[0] / 500) * 500, 120, Math.round(cam.pos[2] / 500) * 500]; m.sun = [...sunDir];
      m.vp = this.lightMatrix(b, CITY_HALF, CITY_HALF * 1.2);
      if (this.city.w !== this.citySize) this.cityMemory(this.citySize);
      gpu.bindTarget(this.cityFb, this.citySize, this.citySize);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.polygonOffset(1, 1);
      drawCity({ kind: 'shadow', cascade: 4, vp: m.vp, origin: m.center, planes: frustumPlanes(m.vp, false), eye: cam.pos, reach: CITY_HALF });
      this.cityDirty = false;
    }
    gl.disable(gl.POLYGON_OFFSET_FILL); gl.enable(gl.CULL_FACE);
  }

  write(frame, at, cam) {                                          // into the frame's uniform block
    this.casc.forEach((c, i) => {
      if (c.vp) frame.set(this.toUv(c.vp, c.center, cam.pos), at.uShadowM + 16 * i);
      frame[at.uShadowFar + i] = FAR[i]; frame[at.uShadowTexel + i] = c.texel;
    });
    if (this.cityMap.vp) frame.set(this.toUv(this.cityMap.vp, this.cityMap.center, cam.pos), at.uShadowCityM);
  }

  free() { for (const f of [...this.fb, this.cityFb]) this.gpu.gl.deleteFramebuffer(f); this.gpu.free(this.map); this.gpu.free(this.city); this.map = this.city = null; }

  bind() { this.gpu.bind(UNIT.shadow, this.map); this.gpu.bind(UNIT.shadowCity, this.city); }
}
