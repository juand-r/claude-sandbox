// What shiny surfaces show.  Three sources, best first:
//   1. the last picture: a ray is marched through the depth buffer (river, wet streets, windows seen at a flat angle)
//   2. the probe: a small cube picture of the surroundings of the camera, one side renewed in each frame
//   3. a rough guess: sky above a skyline whose height follows from the share of sky that the surface sees
import { FULLSCREEN_VS } from '../core/gl.js';
import { mul, invert, perspective, viewRotation, frustumPlanes, cross } from '../core/math.js';
import { lightFs } from './passes.js';

const NEAR = 0.12, UNIT_PROBE = 8, UNIT_LAST = 9;                  // the units hold arrays for other programs; cube and flat pictures have their own places there
// sides in the order of the cube faces: direction, up
const SIDES = [[[1, 0, 0], [0, -1, 0]], [[-1, 0, 0], [0, -1, 0]], [[0, 1, 0], [0, 0, 1]], [[0, -1, 0], [0, 0, -1]], [[0, 0, 1], [0, -1, 0]], [[0, 0, -1], [0, -1, 0]]];
const REACH = 350;                                                 // metres within which the probe draws the detailed city; its picture has only 64 to 256 pixels for 90 degrees


export class Probe {
  name = 'probe';

  constructor(g) {
    this.g = g; const { gpu, renderer } = g, gl = gpu.gl, n = this.n = renderer.q.probe, near = { filter: gl.NEAREST };
    this.cube = gpu.texture({ target: gl.TEXTURE_CUBE_MAP, format: gl.RGBA16F, w: n, h: n, levels: Math.log2(n) >> 0, filter: gl.LINEAR_MIPMAP_LINEAR });
    this.levels = Math.log2(n) >> 0;
    const t = (format) => gpu.texture({ format, w: n, h: n, ...near });
    this.t = [t(gl.RGBA8), t(gl.RGB10_A2), t(gl.RGBA8), t(gpu.hdrFormat)]; this.depth = t(gl.DEPTH_COMPONENT32F);
    this.fb = gpu.target(this.t, this.depth); this.sides = SIDES.map((_, i) => gpu.target([{ tex: this.cube, face: gl.TEXTURE_CUBE_MAP_POSITIVE_X + i }]));
    this.side = 0; this.fresh = true; this.steps = { low: 0, medium: 14, high: 20, ultra: 28 }[renderer.tier] ?? 20;
    renderer.hooks.light.reflect = this;
  }

  // Called by the renderer when it builds the light pass, which the probe uses too.
  build() { this.prog = this.g.gpu.program('probeLight', FULLSCREEN_VS, lightFs({ ...this.g.renderer.hooks.light, reflect: null }), { defines: { PROBE: `${this.n}.0`, SHADOW_TAPS: 2 } }); }

  prepare(g, r) {
    const all = r.reset || this.fresh; this.fresh = false;
    for (let i = all ? 0 : this.side; i < (all ? 6 : this.side + 1); i++) this.render(g, r, i);
    this.side = (this.side + 1) % 6;
    const gl = g.gpu.gl; gl.activeTexture(gl.TEXTURE0 + UNIT_PROBE); gl.bindTexture(gl.TEXTURE_CUBE_MAP, this.cube.t); gl.generateMipmap(gl.TEXTURE_CUBE_MAP);
  }

  render(g, r, i) {
    const { gpu } = g, gl = gpu.gl, n = this.n, [f, up] = SIDES[i], right = cross(f, up), vp = mul(perspective(Math.PI / 2, 1, NEAR, gpu.reversed), viewRotation(right, up, [-f[0], -f[1], -f[2]]));
    gl.disable(gl.BLEND); gpu.depthTest(true); gpu.bindTarget(this.fb, n, n);
    for (let k = 0; k < 4; k++) gl.clearBufferfv(gl.COLOR, k, [0, 0, 0, 0]);
    gpu.clearDepth();
    const view = { kind: 'probe', vp, origin: g.cam.pos, planes: frustumPlanes(vp), eye: g.cam.pos, reach: REACH };
    r.setView(view); g.materials.bind();
    for (const x of g.features) x.draw?.(g, view);
    gpu.depthTest(false, false); gl.bindVertexArray(null);
    r.shadows.bind();
    r.helpers.full(this.sides[i], n, n, this.prog, (u) => {
      const T = this.t; ['tG0', 'tG1', 'tG2', 'tG3'].forEach((name, k) => r.helpers.tex(u, name, 1 + k, T[k])); r.helpers.tex(u, 'tDepth', 0, this.depth); r.lightInputs(u);
      gl.uniformMatrix4fv(u.uProbeInv, false, new Float32Array(invert(vp)));
    });
  }

  bind(u, r) {                                                     // for the light pass of the main picture
    const { gpu } = this.g, gl = gpu.gl; if (!u.tProbe) return;
    gpu.bind(UNIT_PROBE, this.cube); gl.uniform1i(u.tProbe, UNIT_PROBE);
    gpu.bind(UNIT_LAST, r.t.hist[(r.index & 1) ^ 1]); gl.uniform1i(u.tLast, UNIT_LAST);
    gl.uniform4f(u.uReflect, this.steps ? 1 : 0, this.steps, r.reset ? 0 : 1, this.levels - 1);
  }
}
