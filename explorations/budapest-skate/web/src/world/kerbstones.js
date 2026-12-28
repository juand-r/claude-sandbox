// The stones on top of the kerbs, for the maps of what lies flat on the ground (marks.js): between carriageway and pavement runs a pale strip as wide as a hand is long.  Without it asphalt and
// pavement can hardly be told apart from a few metres on, because the step between them is seen from the carriageway only.
// No data of their own: the faces of the kerbs are in the mesh of the ground (city_worker.js tells where).  Their lower corners stay on the edge, the upper ones move back from the carriageway by the width of a stone.
import { COMMON } from '../core/glsl.js';
import { GROUND_ATTRIBS } from './ground.js';

const REGION = 1024, TILE = 256, TILES = 4;
const WIDE = 0.16, LEAST = 4;                                      // metres; cm: a lower step is no kerb

const VS = `${COMMON}
in vec2 aPos; in vec2 aN; in uvec2 aK; in uint aQ;
uniform uint uKerb; uniform vec4 uTo; uniform vec2 uCentre;        // class of the kerbs; corner of the region in the map (0..1), 1 / side of the map in metres; middle of the region in the world
out float vAlong; flat out float vBridge;
void main() {
  bool stone = (aK.y & 3u) == 1u && aK.x == uKerb; vec2 p = aPos * 0.02, n = normalize(aN + vec2(1e-4, 0.0));
  vAlong = dot(p + uCentre, vec2(n.y, -n.x)); vBridge = float((aK.y >> 2u) & 1u);
  vec2 q = (p - n * (aQ >= ${LEAST}u ? ${WIDE} : 0.0)) * uTo.z + uTo.xy;
  gl_Position = stone ? vec4(q * 2.0 - 1.0, 0.0, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);        // everything else falls out of the picture in one point
}`;

const FS = `${COMMON}
in float vAlong; flat in float vBridge; layout(location = 0) out vec4 oA; layout(location = 1) out vec4 oB;
uniform vec3 uColour; uniform float uTexel;                        // of the kerbs (ground_look.py); metres
void main() {
  float x = 0.5 - abs(fract(vAlong) - 0.5), joint = saturate((0.006 + 0.5 * uTexel - x) / uTexel) * min(0.012 / uTexel, 1.0);        // a joint of 12 mm every metre, as on the face below
  oA = vec4(uColour * (0.82 + 0.16 * hash12(vec2(floor(vAlong), 5.0))) * (1.0 - 0.6 * joint), 1.0); oB = vec4(0.8, 0.5 * vBridge, 0.0, 1.0);
}`;

export class Kerbstones {
  constructor(g) { this.g = g; this.prog = g.gpu.program('kerbstones', VS, FS, { attribs: GROUND_ATTRIBS }); }

  // Into the target that is bound: a square of `wide` metres with the corner (x0, z0), a texel is `texel` metres wide.
  draw(x0, z0, wide, texel) {
    const { gpu, city } = this.g, { gl } = gpu; if (!city?.index) return;
    let u = null;
    for (const r of city.regions.values()) {
      const m = r.state === 'ready' && r.mesh.ground; if (!m) continue;
      const west = r.center[0] - REGION / 2, south = r.center[1] + REGION / 2; let bound = null;
      for (let t = 0; t < TILES * TILES; t++) {
        const x = west + (t % TILES) * TILE, z = south - (Math.floor(t / TILES) + 1) * TILE;
        if (x > x0 + wide || x + TILE < x0 || z > z0 + wide || z + TILE < z0) continue;
        const [from, n] = m.kerbs[t], [first, , base] = m.tiles[t]; if (!n) continue;
        if (!u) { u = gpu.use(this.prog); gl.uniform1ui(u.uKerb, city.index.ground.kerb); gl.uniform3fv(u.uColour, city.index.looks.find((l) => l.name === 'kerb').colour); gl.uniform1f(u.uTexel, texel); }
        if (!bound) { gl.uniform4f(u.uTo, (r.center[0] - x0) / wide, (r.center[1] - z0) / wide, 1 / wide, 0); gl.uniform2f(u.uCentre, ...r.center); }
        const vao = m.vao.get(base); if (bound !== vao) { bound = vao; gl.bindVertexArray(vao); }
        gpu.elements(n, gl.UNSIGNED_SHORT, (first + from) * 2);
      }
    }
  }
}
