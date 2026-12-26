// Line number and destination on the displays of the vehicles: letters of light-emitting diodes.
//
// Each text is written once with the system font on a small canvas, one pixel for each diode, and kept in a place of an atlas.  Displays are rectangles of the models
// (`display` and `shows` in data/vehicles/library.bin); they are drawn a few millimetres in front of the dark panel, all with one call.
import { COMMON, GBUFFER_OUT } from '../core/glsl.js';
import { QUAT } from './models.js';
import { INST } from './transit_draw.js';
import { EMPTY } from './transit_run.js';

const ROWS = 32, COLS = 256, ACROSS = 8, DOWN = 32, W = COLS * ACROSS, H = ROWS * DOWN, LEVELS = 4;
const SHOWN = 170, MOST = 600, FLOATS = 12, WRITES = 2;             // metres at a field of view of 62 degrees; displays in one picture; new texts in one frame
const UNITS = { atlas: 0, inst: 2 };
const FONT = '"Liberation Sans Narrow", "Arial Narrow", "Roboto Condensed", Arial, sans-serif';        // whatever the machine has; nothing is loaded
const AMBER = 0, LIME = 1;                                         // colours: the Combinos have yellow-green displays, all others amber ones

const VS = `${COMMON}${QUAT}${INST}
uniform vec3 uOrigin; in vec4 iA, iB, iC; out vec2 vDot; flat out vec3 vN, vT; flat out vec3 vSign; out vec4 vNow, vWas;
void main() {
  int k = int(iA.w); vec4 a = inst(k, 0), q = inst(k, 1), b = inst(k, 2), r = inst(k, 3); vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1); vec3 n = normalize(cross(iB.xyz, iC.xyz)), at = iA.xyz + iB.xyz * c.x + iC.xyz * c.y + n * 0.012;
  vec3 p = turn(q, at) + a.xyz + uOrigin; gl_Position = vVP * vec4(p, 1.0); vec4 fore = vVP * vec4(p * (1.0 - min(0.5, 0.45 / length(p))), 1.0); gl_Position.z = fore.z / fore.w * gl_Position.w;            // some stand behind the windscreen: their depth is that of a point nearer to the eye
  vNow = uVPNow * vec4(p, 1.0); vWas = uVPPrev * vec4(turn(r, at) + b.xyz + uOrigin, 1.0);
  vDot = vec2(c.x * floor(iC.w / 4.0), (1.0 - c.y) * ${ROWS}.0); vN = turn(q, n); vT = turn(q, normalize(iB.xyz)); vSign = vec3(mod(iB.w, ${ACROSS}.0) * ${COLS}.0, floor(iB.w / ${ACROSS}.0) * ${ROWS}.0, mod(iC.w, 4.0));
}`;
const FS = `${COMMON}${GBUFFER_OUT}
uniform sampler2D tAtlas; in vec2 vDot; flat in vec3 vN, vT; flat in vec3 vSign; in vec4 vNow, vWas; layout(location = 4) out vec2 g4;
void main() {
  Surface s = surface(); s.normal = vN; s.albedo = vec3(0.012); s.rough = 0.25; s.sky = 0.6;
  vec2 size = vec2(${W}.0, ${H}.0), dx = dFdx(vDot), dy = dFdy(vDot); float px = max(length(dx), length(dy));
  vec2 hold = clamp(vDot, vec2(0.5), vec2(${COLS - 1}.5, ${ROWS - 1}.5)); float far = textureGrad(tAtlas, (vSign.xy + hold) / size, dx / size, dy / size).r;
  float near = texelFetch(tAtlas, ivec2(vSign.xy + floor(hold)), 0).r * smoothstep(0.62, 0.30, length(fract(hold) - 0.5)) * 1.9, on = mix(near, far, smoothstep(0.25, 0.6, px));
  vec3 led = vSign.z < 0.5 ? vec3(1.0, 0.42, 0.045) : vec3(0.62, 0.95, 0.06); s.albedo += led * on * 0.5;                              // the pencil sees only this
  s.glow = led * on * uNight.z * mix(60.0, 9.0, uNight.x);
  s.moving = 1.0; g4 = (vNow.xy / vNow.w - vWas.xy / vWas.w) * 0.5; writeSurface(s);
}`;

export class Signs {
  constructor(g) { this.g = g; this.done = true; this.count = 0; this.places = new Map(); this.data = new Float32Array(MOST * FLOATS); }

  init() {
    const { gpu } = this.g, gl = gpu.gl; this.prog = gpu.program('transitSigns', VS, FS, { attribs: { iA: 0, iB: 1, iC: 2 } });
    this.tex = gpu.texture({ format: gl.R8, w: W, h: H, levels: LEVELS, filter: gl.LINEAR_MIPMAP_LINEAR, mag: gl.LINEAR });
    this.canvas = new OffscreenCanvas(COLS, ROWS); this.pen = this.canvas.getContext('2d', { willReadFrequently: true });
    this.vao = gl.createVertexArray(); this.vb = gl.createBuffer(); gl.bindVertexArray(this.vao); gl.bindBuffer(gl.ARRAY_BUFFER, this.vb); gl.bufferData(gl.ARRAY_BUFFER, this.data.byteLength, gl.DYNAMIC_DRAW);
    for (let i = 0; i < 3; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, FLOATS * 4, i * 16); gl.vertexAttribDivisor(i, 1); }
    gl.bindVertexArray(null);
  }

  // Writes s into the box, one line or two, letters pressed together if they must.
  write(s, x, width, big, small, left) {
    const c = this.pen, set = (t, size, y) => { c.font = `700 ${size}px ${FONT}`; const w = c.measureText(t).width, k = Math.min(1, width / w); c.save(); c.translate(x + (left ? 0 : (width - w * k) / 2), y); c.scale(k, 1); c.fillText(t, 0, 0); c.restore(); };
    c.font = `700 ${big}px ${FONT}`; c.textBaseline = 'alphabetic'; const wide = c.measureText(s).width, middle = (size) => ROWS / 2 + size * 0.36;
    const cuts = [...s.matchAll(/ /g)].map((m) => m.index); if (wide <= width * 1.25 || !small || !cuts.length) return set(s, big, middle(big));
    const cut = cuts.reduce((a, b) => (Math.abs(b - s.length / 2) < Math.abs(a - s.length / 2) ? b : a)); set(s.slice(0, cut), small, ROWS / 2 - 3); set(s.slice(cut + 1), small, ROWS - 4);
  }

  place(shows, dots, line, head) {                                 // number of the atlas place with this text
    const key = [shows, dots, shows === 'destination' ? '' : line, shows === 'line' ? '' : head].join('|'); let n = this.places.get(key); if (n !== undefined) return n; if (this.written >= WRITES) { this.done = false; return -1; } this.written++;
    if (this.places.size === ACROSS * DOWN) this.places.clear();   // full: begin again; the texts in use come back at once
    n = this.places.size; this.places.set(key, n); const c = this.pen; c.fillStyle = '#000'; c.fillRect(0, 0, COLS, ROWS); c.fillStyle = '#fff';
    if (shows === 'line') this.write(line, 2, dots - 4, 30, 0, false);
    else if (shows === 'destination') this.write(head, 2, dots - 4, 25, 16, false);
    else { c.font = `700 32px ${FONT}`; const w = Math.min(c.measureText(line).width, dots * 0.34); this.write(line, 2, w, 32, 0, true); this.write(head, w + 7, dots - w - 9, 23, 16, false); }
    const p = c.getImageData(0, 0, COLS, ROWS).data, out = new Uint8Array(COLS * ROWS); for (let i = 0; i < out.length; i++) out[i] = p[i * 4];
    const { gl } = this.g.gpu; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, n % ACROSS * COLS, Math.floor(n / ACROSS) * ROWS, COLS, ROWS, gl.RED, gl.UNSIGNED_BYTE, out); this.fresh = true;
    return n;
  }

  fill(list, transit, g) {
    const D = this.data, far = SHOWN * (1.082 / g.cam.fov); let n = 0; this.done = true; this.written = 0;
    for (const v of list) {
      if (v.dist > far || !v.shown) continue; const l = v.leg, l2 = l.flags & EMPTY && v.legs[1] ? v.legs[1] : l, line = transit.lines[l2.line]?.ref, head = transit.heads[l2.head]; if (!line || !head) continue;     // a movement at a terminus shows the next trip
      for (const b of v.bodies) {
        if (b.hidden || b.dist > far || b.copy === undefined) continue; const m = b.look;
        m.display.forEach((q, i) => {
          if (n === MOST) return; const [o, r, , t] = q, w = Math.hypot(r[0] - o[0], r[1] - o[1], r[2] - o[2]), h = Math.hypot(t[0] - o[0], t[1] - o[1], t[2] - o[2]), dots = Math.min(COLS, Math.round(ROWS * w / h)), place = this.place(m.shows[i], dots, line, head); if (place < 0) return; const k = n++ * FLOATS;
          D[k] = o[0]; D[k + 1] = o[2]; D[k + 2] = -o[1]; D[k + 3] = b.copy; D[k + 4] = r[0] - o[0]; D[k + 5] = r[2] - o[2]; D[k + 6] = o[1] - r[1]; D[k + 7] = place;
          D[k + 8] = t[0] - o[0]; D[k + 9] = t[2] - o[2]; D[k + 10] = o[1] - t[1]; D[k + 11] = dots * 4 + (m.name.startsWith('combino') ? LIME : AMBER);
        });
      }
    }
    this.count = n; if (!n) return; const { gl } = g.gpu;
    if (this.fresh) { gl.bindTexture(gl.TEXTURE_2D, this.tex.t); gl.generateMipmap(gl.TEXTURE_2D); this.fresh = false; }
    gl.bindBuffer(gl.ARRAY_BUFFER, this.vb); gl.bufferSubData(gl.ARRAY_BUFFER, 0, D, 0, n * FLOATS); gl.bindBuffer(gl.ARRAY_BUFFER, null);
  }

  draw(view, fleet) {
    if (!this.count) return; const { gpu } = this.g, gl = gpu.gl, u = gpu.use(this.prog);
    gpu.bind(UNITS.atlas, this.tex); gl.uniform1i(u.tAtlas, UNITS.atlas); gpu.bind(UNITS.inst, fleet.tex); gl.uniform1i(u.tInst, UNITS.inst); gl.uniform3f(u.uOrigin, fleet.origin[0] - view.origin[0], -view.origin[1], fleet.origin[2] - view.origin[2]);
    gl.bindVertexArray(this.vao); gpu.arrays(gl.TRIANGLE_STRIP, 0, 4, this.count); gl.bindVertexArray(null);
  }
}
