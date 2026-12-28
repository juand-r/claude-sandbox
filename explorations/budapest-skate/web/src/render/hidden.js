// What stands completely behind houses is not drawn.
//
// After the surfaces of a frame are there, the depth picture is reduced to blocks of 16 x 16 pixels, each with the farthest distance in it.  This small picture is
// read back a frame or two later, without waiting for the graphics chip, and kept together with the camera it was made with.  A box is hidden when it is farther
// away than everything in the blocks it touches, seen from that camera.  A thing that comes into view is therefore drawn one to three frames late, which one
// does not notice with boxes of 32 to 1000 m.  When the camera has jumped, nothing is hidden until the next small picture arrives.
//
//   view.hidden?.(x0, y0, z0, x1, y1, z1)     game coordinates; only in the main picture
//   seen(view, box)                            box [x0, y0, z0, x1, y1, z1]: is it inside the view and not hidden?  In every view; for lists of boxes, since it makes no garbage
import { FULLSCREEN_VS } from '../core/gl.js';
import { COMMON } from '../core/glsl.js';
import { hyp, boxVisible } from '../core/math.js';

const BLOCK = 16, STEPS = 14, SKY = 255;                           // pixels; steps of the stored distance per octave; the code for an open sky
const JUMP = 4, TURN = Math.cos(0.3 * Math.PI / 180);              // metres; a camera that turned less than this has seen everything inside its picture

const REDUCE_FS = `${COMMON}
uniform highp sampler2D tDepth; uniform ivec2 uSize; out vec4 oFar;
void main() {
  ivec2 at = ivec2(gl_FragCoord.xy) * ${BLOCK}; float z = 0.0;
  for (int y = 0; y < ${BLOCK}; y++) for (int x = 0; x < ${BLOCK}; x++) z = max(z, viewZ(texelFetch(tDepth, min(at + ivec2(x, y), uSize - 1), 0).r));
  float code = ceil(log2(max(z, NEAR_PLANE) / NEAR_PLANE) * ${STEPS}.0);                                  // rounded up, so that nothing is hidden too early
  oFar = vec4(min(code, ${SKY}.0) / 255.0, 0.0, 0.0, 1.0);
}`;
const METRES = Float32Array.from({ length: 256 }, (_, k) => (k === SKY ? Infinity : 0.12 * 2 ** (k / STEPS)));

export class Hidden {
  constructor(g) { this.g = g; this.map = null; this.sync = null; this.count = 0; this.box = new Float64Array(6); }

  build() { this.prog = this.g.gpu.program('reduceDepth', FULLSCREEN_VS, REDUCE_FS); }

  resize(w, h) {                                                   // pixels of the inner picture at its largest
    const { gpu } = this.g, gl = gpu.gl; this.giveBack();
    this.w = Math.ceil(w / BLOCK); this.h = Math.ceil(h / BLOCK); this.tex = gpu.texture({ format: gl.RGBA8, w: this.w, h: this.h }); this.fb = gpu.target([this.tex]);
    this.pbo = gpu.buffer(this.w * this.h * 4, gl.PIXEL_PACK_BUFFER, gl.STREAM_READ); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); this.forget();
  }

  giveBack() { const { gpu } = this.g; if (this.tex) { gpu.free(this.tex); gpu.gl.deleteFramebuffer(this.fb); gpu.freeBuffer(this.pbo); this.tex = null; } this.forget(); }

  forget() { if (this.sync) this.g.gpu.gl.deleteSync(this.sync); this.sync = null; this.map = null; }

  // After the surfaces.  now: matrix of the camera without jitter; w, h: size of the inner picture in this frame
  make(renderer, now, cam) {
    if (this.sync) return;                                         // the last one is still on its way
    const { gpu } = this.g, gl = gpu.gl, w = Math.ceil(renderer.w / BLOCK), h = Math.ceil(renderer.h / BLOCK), { full, tex } = renderer.helpers;
    full(this.fb, w, h, this.prog, (u) => { tex(u, 'tDepth', 0, renderer.t.depth); gl.uniform2i(u.uSize, renderer.w, renderer.h); });
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo.b); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    this.sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush();
    this.next = { w, h, m: Float64Array.from(now), pos: [...cam.pos], forward: [...cam.forward], width: renderer.w / BLOCK, height: renderer.h / BLOCK };
  }

  // Before the surfaces: the test for this frame, or undefined when nothing is known.
  test(cam) {
    const { gpu, tool } = this.g, gl = gpu.gl; this.count = 0;
    if (this.sync && (tool || gl.clientWaitSync(this.sync, 0, 0) !== gl.TIMEOUT_EXPIRED)) {                // the pictures of the tools wait for it
      gl.deleteSync(this.sync); this.sync = null; const n = this.next, b = new Uint8Array(n.w * n.h * 4), far = n.far = new Float32Array(n.w * n.h);
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo.b); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, b); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
      for (let i = 0; i < far.length; i++) far[i] = METRES[b[i * 4]];
      this.map = n;
    }
    const m = this.map; if (!m || hyp(m.pos[0] - cam.pos[0], m.pos[1] - cam.pos[1], m.pos[2] - cam.pos[2]) > JUMP) return undefined;
    const turned = m.forward[0] * cam.forward[0] + m.forward[1] * cam.forward[1] + m.forward[2] * cam.forward[2] < TURN;
    const box = (b) => { const yes = behind(m, turned, b); if (yes) this.count++; return yes; }, B = this.box;
    const hidden = (x0, y0, z0, x1, y1, z1) => { B[0] = x0; B[1] = y0; B[2] = z0; B[3] = x1; B[4] = y1; B[5] = z1; return box(B); }; hidden.box = box; return hidden;
  }
}

export const seen = ({ planes, origin: o, hidden }, b) => boxVisible(planes, b[0] - o[0], b[1] - o[1], b[2] - o[2], b[3] - o[0], b[4] - o[1], b[5] - o[2]) && !hidden?.box(b);

// m: {m: matrix, pos, far: distances of the blocks, w, h: blocks, width, height: size of the picture in blocks}
export function behind({ m, pos, far, w, h, width, height }, turned, box) {
  const x0 = box[0], y0 = box[1], z0 = box[2], x1 = box[3], y1 = box[4], z1 = box[5];
  let near = Infinity, l = Infinity, r = -Infinity, b = Infinity, t = -Infinity;
  for (let i = 0; i < 8; i++) {
    const x = (i & 1 ? x1 : x0) - pos[0], y = (i & 2 ? y1 : y0) - pos[1], z = (i & 4 ? z1 : z0) - pos[2], k = m[3] * x + m[7] * y + m[11] * z + m[15];
    if (k < 1) return false;                                       // the camera is inside or close to it
    const px = (m[0] * x + m[4] * y + m[8] * z + m[12]) / k, py = (m[1] * x + m[5] * y + m[9] * z + m[13]) / k;
    if (k < near) near = k; if (px < l) l = px; if (px > r) r = px; if (py < b) b = py; if (py > t) t = py;
  }
  if (turned && (l < -1 || r > 1 || b < -1 || t > 1)) return false;                                          // nobody has looked there yet
  const E = 0.1, i0 = Math.max(0, Math.floor((l * 0.5 + 0.5) * width - E)), i1 = Math.min(w - 1, Math.floor((r * 0.5 + 0.5) * width + E));
  const j0 = Math.max(0, Math.floor((b * 0.5 + 0.5) * height - E)), j1 = Math.min(h - 1, Math.floor((t * 0.5 + 0.5) * height + E));
  if (i0 > i1 || j0 > j1) return false;                            // outside that picture
  for (let j = j1; j >= j0; j--) for (let i = i0; i <= i1; i++) if (far[j * w + i] >= near) return false;     // from the top: there the sky is
  return true;
}
