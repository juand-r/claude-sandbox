// Thin layer over WebGL2: context, programs, textures, framebuffers, uniform buffers.
// Nothing here knows about the city or the game.

export const UNIT = {            // texture units with a fixed meaning in every program
  matA: 8, matB: 9,              // surface materials: albedo+height, normal+roughness+occlusion
  facA: 10, facB: 11,            // facade modules: normal+height+occlusion, masks
  buildings: 12,                 // one row of parameters for each building
  shadow: 13, shadowCity: 14,    // cascades, whole-city sun map
  noise: 15,
  facN: 14,                      // facade modules: normals, where they are a texture of their own.  The same unit as shadowCity: no program needs both
};
export const BLOCK = { Frame: 0, View: 1, Materials: 2 };

// null while the browser gives none.  Asked again, a canvas returns the context that it has
export const contextOf = (canvas) => canvas.getContext('webgl2', {
  antialias: false, alpha: false, depth: false, stencil: false,
  powerPreference: 'high-performance', preserveDrawingBuffer: false,
});

export class Gpu {
  constructor(canvas) {
    const gl = contextOf(canvas);
    if (!gl) throw new Error('WebGL2 is not available in this browser.');
    this.gl = gl;
    this.canvas = canvas;
    const e = (n) => gl.getExtension(n);
    this.ext = {
      floatTargets: e('EXT_color_buffer_float'), halfTargets: e('EXT_color_buffer_half_float'),
      floatLinear: e('OES_texture_float_linear'), aniso: e('EXT_texture_filter_anisotropic'),
      clip: e('EXT_clip_control'), parallel: e('KHR_parallel_shader_compile'),
      multi: e('WEBGL_multi_draw'), timer: e('EXT_disjoint_timer_query_webgl2'),
      s3tc: e('WEBGL_compressed_texture_s3tc'), s3tcSrgb: e('WEBGL_compressed_texture_s3tc_srgb'),
      bptc: e('EXT_texture_compression_bptc'), rgtc: e('EXT_texture_compression_rgtc'),
      astc: e('WEBGL_compressed_texture_astc'), etc: e('WEBGL_compressed_texture_etc'),
    };
    if (!this.ext.floatTargets && !this.ext.halfTargets) throw new Error('This graphics driver cannot render to HDR targets.');
    // What does not change over a triangle (flat) comes from its last corner in WebGL, and from its first one on Apple's chips.  Unless it is told to use the first, the browser there writes a new list of corners for
    // every draw of every frame, which costs an iPad time and memory.  buffer() turns the triangles, so that it is the same corner as before.
    const provoking = e('WEBGL_provoking_vertex'); this.firstCorner = !!provoking; provoking?.provokingVertexWEBGL(provoking.FIRST_VERTEX_CONVENTION_WEBGL);
    const info = e('WEBGL_debug_renderer_info');
    this.renderer = info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : 'unknown';
    this.software = /SwiftShader|llvmpipe|Basic Render/i.test(this.renderer);
    // Graphics cards filter along the street almost for free; for a software renderer it is two thirds of the cost of the ground (?aniso=8 in the address for the best pictures).
    const wish = +(new URLSearchParams(globalThis.location?.search).get('aniso') ?? (this.software ? 2 : 16));
    this.maxAniso = this.ext.aniso ? Math.min(wish, gl.getParameter(this.ext.aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)) : 1;
    // Reversed depth keeps millimetres near and metres at 20 km.  Without clip control the usual depth is used.
    this.reversed = !!this.ext.clip;
    if (this.reversed) this.ext.clip.clipControlEXT(this.ext.clip.LOWER_LEFT_EXT, this.ext.clip.ZERO_TO_ONE_EXT);
    this.hdrFormat = this.ext.floatTargets ? gl.R11F_G11F_B10F : gl.RGBA16F;
    this.programs = new Map();
    this.stats = { draws: 0, tris: 0, textures: 0, buffers: 0 };
    this.emptyVao = gl.createVertexArray();
    gl.enable(gl.CULL_FACE);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.hint(gl.FRAGMENT_SHADER_DERIVATIVE_HINT, gl.NICEST);
  }

  // ---- time of the graphics chip ----------------------------------------------------------------------------------
  // Known a few frames later as this.ms.  Browsers without the extension leave it undefined; then the time between frames has to do.
  timeStart() {
    const { gl } = this, x = this.ext.timer; if (!x) return;
    if (this.query && !this.measuring && gl.getQueryParameter(this.query, gl.QUERY_RESULT_AVAILABLE)) {
      if (!gl.getParameter(x.GPU_DISJOINT_EXT)) this.ms = gl.getQueryParameter(this.query, gl.QUERY_RESULT) / 1e6;
      gl.deleteQuery(this.query); this.query = null;
    }
    if (!this.query) { this.query = gl.createQuery(); gl.beginQuery(x.TIME_ELAPSED_EXT, this.query); this.measuring = true; }
  }
  timeEnd() { if (this.measuring) { this.gl.endQuery(this.ext.timer.TIME_ELAPSED_EXT); this.measuring = false; } }

  // ---- programs ---------------------------------------------------------------------------------------------------
  // Compilation starts at once and runs in parallel where the browser can; ready() tells when it may be used.
  program(name, vs, fs, { defines = {}, attribs = {}, samplers = {} } = {}) {
    const gl = this.gl;
    const head = 'precision highp float;\nprecision highp int;\nprecision highp sampler2DArray;\nprecision highp sampler2DShadow;\nprecision highp sampler2DArrayShadow;\nprecision highp sampler3D;\nprecision highp usampler2D;\nprecision highp samplerCube;\n'
      + `#define REVERSED_Z ${this.reversed ? 1 : 0}\n`
      + Object.entries(defines).map(([k, v]) => `#define ${k} ${v}\n`).join('');
    const whole = (src) => {                                        // lines "#extension ..." of a shader have to stand before everything else
      const ext = src.match(/^#extension .*$/gm) ?? [];
      return `#version 300 es\n${ext.join('\n')}${ext.length ? '\n' : ''}${head}${src.replace(/^#extension .*$/gm, '')}`;
    };
    const make = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, whole(src)); gl.compileShader(s); return s; };
    const p = gl.createProgram();
    const v = make(gl.VERTEX_SHADER, vs), f = make(gl.FRAGMENT_SHADER, fs);
    gl.attachShader(p, v); gl.attachShader(p, f);
    for (const [k, loc] of Object.entries(attribs)) gl.bindAttribLocation(p, loc, k);
    gl.linkProgram(p);
    const prog = { name, p, v, f, vsrc: whole(vs), fsrc: whole(fs), samplers, u: null };
    this.programs.set(name, prog);
    return prog;
  }

  // now: wait for the program instead of answering "not yet"
  ready(prog, now = false) {
    if (prog.u) return true;
    const gl = this.gl, par = this.ext.parallel;
    if (par && !now && !gl.getProgramParameter(prog.p, par.COMPLETION_STATUS_KHR)) return false;
    if (!gl.getProgramParameter(prog.p, gl.LINK_STATUS)) {
      const log = [gl.getShaderInfoLog(prog.v), gl.getShaderInfoLog(prog.f), gl.getProgramInfoLog(prog.p)].filter(Boolean).join('\n');
      const line = +(/ERROR: \d+:(\d+)/.exec(log)?.[1] ?? 0);
      const src = (gl.getShaderInfoLog(prog.v) ? prog.vsrc : prog.fsrc).split('\n');
      const around = line ? src.slice(Math.max(0, line - 4), line + 2).map((s, i) => `${Math.max(0, line - 4) + i + 1}: ${s}`).join('\n') : '';
      throw new Error(`Shader "${prog.name}" failed:\n${log}\n${around}`);
    }
    prog.u = {};
    const n = gl.getProgramParameter(prog.p, gl.ACTIVE_UNIFORMS);
    gl.useProgram(prog.p);
    for (let i = 0; i < n; i++) {
      const a = gl.getActiveUniform(prog.p, i), key = a.name.replace(/\[0\]$/, '');
      const loc = gl.getUniformLocation(prog.p, a.name);
      if (loc === null) continue;                                   // lives in a uniform block
      prog.u[key] = loc;
      if (key in prog.samplers) gl.uniform1i(loc, prog.samplers[key]);
      else if (key in UNIT_BY_SAMPLER) gl.uniform1i(loc, UNIT_BY_SAMPLER[key]);
    }
    for (const [b, point] of Object.entries(BLOCK)) {
      const idx = gl.getUniformBlockIndex(prog.p, b);
      if (idx !== gl.INVALID_INDEX) gl.uniformBlockBinding(prog.p, idx, point);
    }
    gl.deleteShader(prog.v); gl.deleteShader(prog.f);
    return true;
  }

  async allReady(onProgress) {
    for (;;) {
      let done = 0;
      for (const p of this.programs.values()) done += this.ready(p) ? 1 : 0;
      onProgress?.(done, this.programs.size);
      if (done === this.programs.size) return;
      await new Promise((r) => setTimeout(r, 15));
    }
  }

  use(prog) {
    if (!prog.u) this.ready(prog, true);                            // a real chip needs a moment after program(), a software renderer does not: without waiting, the start of version 5.1 failed on real chips
    this.gl.useProgram(prog.p);
    return prog.u;
  }

  // ---- textures ---------------------------------------------------------------------------------------------------
  texture({ target, format, w, h, d = 0, levels = 1, filter, wrap, mag, compare = false, aniso = 0, bytes = BYTES[format] ?? 4 }) {   // bytes: for each texel, to count the memory
    const gl = this.gl;
    target ??= gl.TEXTURE_2D;
    const t = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(target, t);
    if (target === gl.TEXTURE_2D_ARRAY || target === gl.TEXTURE_3D) gl.texStorage3D(target, levels, format, w, h, d);
    else gl.texStorage2D(target, levels, format, w, h);
    filter ??= gl.LINEAR;
    mag ??= filter === gl.NEAREST || filter === gl.NEAREST_MIPMAP_NEAREST ? gl.NEAREST : gl.LINEAR;
    wrap ??= gl.CLAMP_TO_EDGE;
    gl.texParameteri(target, gl.TEXTURE_MIN_FILTER, filter);
    gl.texParameteri(target, gl.TEXTURE_MAG_FILTER, mag);
    gl.texParameteri(target, gl.TEXTURE_WRAP_S, wrap);
    gl.texParameteri(target, gl.TEXTURE_WRAP_T, wrap);
    if (target === gl.TEXTURE_3D) gl.texParameteri(target, gl.TEXTURE_WRAP_R, wrap);
    if (compare) {
      gl.texParameteri(target, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
      gl.texParameteri(target, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
    }
    if (aniso > 1 && this.ext.aniso) gl.texParameterf(target, this.ext.aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(aniso, this.maxAniso));
    const size = w * h * Math.max(1, d) * bytes * (target === gl.TEXTURE_CUBE_MAP ? 6 : 1) * (levels > 1 ? 4 / 3 : 1);
    this.stats.textures += size;
    return { t, target, format, w, h, d, levels, size };
  }

  bind(unit, tex) {
    this.gl.activeTexture(this.gl.TEXTURE0 + unit);
    this.gl.bindTexture(tex.target, tex.t);
  }

  free(tex) { this.gl.deleteTexture(tex.t); this.stats.textures -= tex.size; }

  // ---- framebuffers -----------------------------------------------------------------------------------------------
  // color: list of textures or {tex, level, layer, face}; depth: the same
  target(color, depth) {
    const gl = this.gl, fb = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    const put = (where, a) => {
      const { tex, level = 0, layer, face } = a.tex ? a : { tex: a };
      if (layer !== undefined) gl.framebufferTextureLayer(gl.FRAMEBUFFER, where, tex.t, level, layer);
      else gl.framebufferTexture2D(gl.FRAMEBUFFER, where, face ?? gl.TEXTURE_2D, tex.t, level);
    };
    color.forEach((c, i) => put(gl.COLOR_ATTACHMENT0 + i, c));
    if (depth) put(gl.DEPTH_ATTACHMENT, depth);
    if (color.length) gl.drawBuffers(color.map((_, i) => gl.COLOR_ATTACHMENT0 + i));
    else { gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); }
    const s = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
    if (s !== gl.FRAMEBUFFER_COMPLETE) throw new Error(`Framebuffer incomplete: 0x${s.toString(16)}`);
    return fb;
  }

  bindTarget(fb, w, h) {
    const gl = this.gl;
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.viewport(0, 0, w, h);
  }

  // ---- buffers ----------------------------------------------------------------------------------------------------
  buffer(data, target, usage) {
    const gl = this.gl;
    target ??= gl.ARRAY_BUFFER;
    if (this.firstCorner && target === gl.ELEMENT_ARRAY_BUFFER) data = lastFirst(data);
    const b = gl.createBuffer();
    gl.bindBuffer(target, b);
    gl.bufferData(target, data, usage ?? gl.STATIC_DRAW);
    const size = typeof data === 'number' ? data : data.byteLength;
    this.stats.buffers += size;
    return { b, target, size };
  }

  // A list of corners, in 16 bits where its numbers fit (65535 begins a new shape): the buffer, with `type` and `bytes` of a number for the draws.
  corners(list) {
    if (list instanceof Uint32Array) { let most = 0; for (let i = 0; i < list.length; i++) if (list[i] > most) most = list[i]; if (most < 65535) list = Uint16Array.from(list); }
    return Object.assign(this.buffer(list, this.gl.ELEMENT_ARRAY_BUFFER), { type: list instanceof Uint32Array ? this.gl.UNSIGNED_INT : this.gl.UNSIGNED_SHORT, bytes: list.BYTES_PER_ELEMENT });
  }

  freeBuffer(b) { this.gl.deleteBuffer(b.b); this.stats.buffers -= b.size; }

  uniformBuffer(floats, point) {
    const gl = this.gl;
    const u = this.buffer(floats * 4, gl.UNIFORM_BUFFER, gl.DYNAMIC_DRAW);
    u.data = new Float32Array(floats);
    u.point = point;
    gl.bindBufferBase(gl.UNIFORM_BUFFER, point, u.b);
    return u;
  }

  upload(u) {
    const gl = this.gl;
    gl.bindBufferBase(gl.UNIFORM_BUFFER, u.point, u.b);
    gl.bufferSubData(gl.UNIFORM_BUFFER, 0, u.data);
  }

  // attribs: [{loc, size, type, stride, offset, normalized, integer, divisor, buffer}]
  vao(attribs, index) {
    const gl = this.gl, v = gl.createVertexArray();
    gl.bindVertexArray(v);
    for (const a of attribs) {
      gl.bindBuffer(gl.ARRAY_BUFFER, a.buffer.b);
      gl.enableVertexAttribArray(a.loc);
      if (a.integer) gl.vertexAttribIPointer(a.loc, a.size, a.type, a.stride ?? 0, a.offset ?? 0);
      else gl.vertexAttribPointer(a.loc, a.size, a.type, a.normalized ?? false, a.stride ?? 0, a.offset ?? 0);
      if (a.divisor) gl.vertexAttribDivisor(a.loc, a.divisor);
    }
    if (index) gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, index.b);
    gl.bindVertexArray(null);
    return v;
  }

  // ---- drawing ----------------------------------------------------------------------------------------------------
  fullscreen() {                                                   // one triangle; the vertex shader makes it from gl_VertexID
    const gl = this.gl;
    gl.bindVertexArray(this.emptyVao);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    this.stats.draws++; this.stats.tris++;
  }

  elements(count, type, offset = 0, instances = 0) {
    const gl = this.gl;
    if (instances) gl.drawElementsInstanced(gl.TRIANGLES, count, type, offset, instances);
    else gl.drawElements(gl.TRIANGLES, count, type, offset);
    this.stats.draws++; this.stats.tris += (count / 3) * Math.max(1, instances);
  }

  arrays(mode, first, count, instances = 0) {
    const gl = this.gl;
    if (instances) gl.drawArraysInstanced(mode, first, count, instances);
    else gl.drawArrays(mode, first, count);
    this.stats.draws++;
    this.stats.tris += (mode === gl.TRIANGLES ? count / 3 : count - 2) * Math.max(1, instances);
  }

  depthTest(on, write = true) {
    const gl = this.gl;
    if (on) { gl.enable(gl.DEPTH_TEST); gl.depthFunc(this.reversed ? gl.GEQUAL : gl.LEQUAL); } else gl.disable(gl.DEPTH_TEST);
    gl.depthMask(write);
  }

  clearDepth() { this.gl.clearDepth(this.reversed ? 0 : 1); this.gl.clear(this.gl.DEPTH_BUFFER_BIT); }
}

const UNIT_BY_SAMPLER = {
  tMatA: UNIT.matA, tMatB: UNIT.matB, tFacA: UNIT.facA, tFacB: UNIT.facB, tFacN: UNIT.facN, tBuildings: UNIT.buildings,
  tShadow: UNIT.shadow, tShadowCity: UNIT.shadowCity, tNoise: UNIT.noise,
};

// The same triangles, each beginning with what was its last corner.
export function lastFirst(index) {
  const out = new index.constructor(index.length);
  for (let i = 0; i < index.length; i += 3) { out[i] = index[i + 2]; out[i + 1] = index[i]; out[i + 2] = index[i + 1]; }
  return out;
}

const G = WebGL2RenderingContext;
const BYTES = {
  [G.RGBA8]: 4, [G.SRGB8_ALPHA8]: 4, [G.RGB10_A2]: 4, [G.R11F_G11F_B10F]: 4, [G.RGBA16F]: 8, [G.RGBA32F]: 16, [G.RG16F]: 4, [G.R16F]: 2,
  [G.R32F]: 4, [G.RG8]: 2, [G.R8]: 1, [G.DEPTH_COMPONENT16]: 2, [G.DEPTH_COMPONENT24]: 4, [G.DEPTH_COMPONENT32F]: 4,
  [G.RGBA8UI]: 4, [G.RGBA16UI]: 8, [G.RGBA32UI]: 16, [G.R16UI]: 2, [G.R32UI]: 4,
};

export const FULLSCREEN_VS = `
out vec2 vUv;
void main() {
  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
  vUv = p;
  gl_Position = vec4(p * 2.0 - 1.0, 0.5, 1.0);
}`;
