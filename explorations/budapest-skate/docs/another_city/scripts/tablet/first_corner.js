// Emulates in a test browser what only Apple's browsers do: they offer WEBGL_provoking_vertex, and the game then takes flat values from the FIRST corner of a triangle (src/core/gl.js, new in version 5.1).
// The test browser takes them from the last corner.  Here every triangle that the game hands over is turned, so that its first corner comes last: then the picture is the one that an iPad would draw.
// Lists of corners are turned when they are uploaded; draws without a list get one.  gl_VertexID stays the same, because in a draw with a list it is the number in the list.
(() => {
  const P = WebGL2RenderingContext.prototype, LIST = 0x8893, TRIANGLES = 4, STRIP = 5, FAN = 6, FIRST = 0x8E4D, UINT = 0x1405, SIZE = { 0x1401: 1, 0x1403: 2, 0x1405: 4 }, own = Symbol('own');
  const real = Object.fromEntries(['getExtension', 'bufferData', 'bufferSubData', 'drawArrays', 'drawArraysInstanced', 'drawElements', 'drawElementsInstanced', 'drawRangeElements', 'bindBuffer', 'createBuffer', 'getParameter'].map((k) => [k, P[k]]));
  const count = window.firstCorner = { asked: 0, lists: 0, draws: 0, arrays: 0, strips: 0, multi: 0, wrong: [] }, bad = (t) => { if (count.wrong.length < 20) count.wrong.push(t); console.error('first corner: ' + t); };
  const turned = (d) => { if (d.length % 3) bad(`a list of ${d.length} corners`); const o = new d.constructor(d.length); for (let i = 0; i + 2 < d.length; i += 3) { o[i] = d[i + 1]; o[i + 1] = d[i + 2]; o[i + 2] = d[i]; } return o; };
  P.bufferData = function (t, d, ...r) { if (this[own]?.on && t === LIST && typeof d !== 'number') { count.lists++; d = turned(d); } return real.bufferData.call(this, t, d, ...r); };
  P.bufferSubData = function (t, ...r) { if (this[own]?.on && t === LIST) bad('a part of a list is uploaded'); return real.bufferSubData.call(this, t, ...r); };
  // A list for a draw without one, kept for each kind: triangles from corner 0 on, strips by their first corner and length.
  const lists = (gl) => gl[own].lists ??= new Map(), make = (gl, data) => { const b = real.createBuffer.call(gl), was = real.getParameter.call(gl, 0x8895); real.bindBuffer.call(gl, LIST, b); real.bufferData.call(gl, LIST, data, 0x88E4); real.bindBuffer.call(gl, LIST, was); return b; };
  const triangles = (gl, n) => { const m = lists(gl); let t = m.get('t'); if (!t || t.n < n) { const most = Math.ceil(Math.max(n, 60000) * 1.5 / 3) * 3, d = new Uint32Array(most); for (let i = 0; i < most; i += 3) { d[i] = i + 1; d[i + 1] = i + 2; d[i + 2] = i; } t = { n: most, b: make(gl, d) }; m.set('t', t); } return t.b; };
  const strip = (gl, first, n) => { const m = lists(gl), k = first + ' ' + n; let b = m.get(k); if (!b) { const d = new Uint32Array(Math.max(0, n - 2) * 3); for (let i = 0; i < n - 2; i++) d.set(i % 2 ? [first + i + 2, first + i + 1, first + i] : [first + i + 1, first + i + 2, first + i], i * 3); m.set(k, b = make(gl, d)); } return b; };
  const withList = (gl, b, draw) => { const was = real.getParameter.call(gl, 0x8895); real.bindBuffer.call(gl, LIST, b); draw(); real.bindBuffer.call(gl, LIST, was); };
  const arrays = (gl, mode, first, n, copies) => {
    count.arrays++; const go = (c, at) => (copies === undefined ? real.drawElements.call(gl, TRIANGLES, c, UINT, at) : real.drawElementsInstanced.call(gl, TRIANGLES, c, UINT, at, copies));
    if (mode === STRIP) { count.strips++; withList(gl, strip(gl, first, n), () => go((n - 2) * 3, 0)); return; }
    if (mode === FAN) bad('a fan'); if (first % 3 || n % 3) bad(`triangles from ${first}, ${n} corners`);
    withList(gl, triangles(gl, first + n), () => go(n, first * 4));
  };
  P.drawArrays = function (mode, first, n) { if (this[own]?.on && mode >= TRIANGLES && n) arrays(this, mode, first, n); else real.drawArrays.call(this, mode, first, n); };
  P.drawArraysInstanced = function (mode, first, n, copies) { if (this[own]?.on && mode >= TRIANGLES && n) arrays(this, mode, first, n, copies); else real.drawArraysInstanced.call(this, mode, first, n, copies); };
  const whole = (mode, n, type, at) => { count.draws++; if (mode !== TRIANGLES) bad('a list of mode ' + mode); if (n % 3 || at % (3 * SIZE[type])) bad(`${n} corners from byte ${at}, ${SIZE[type]} bytes each: not whole triangles`); };
  P.drawElements = function (mode, n, type, at) { if (this[own]?.on) whole(mode, n, type, at); real.drawElements.call(this, mode, n, type, at); };
  P.drawElementsInstanced = function (mode, n, type, at, c) { if (this[own]?.on) whole(mode, n, type, at); real.drawElementsInstanced.call(this, mode, n, type, at, c); };
  P.drawRangeElements = function (mode, a, b, n, type, at) { if (this[own]?.on) whole(mode, n, type, at); real.drawRangeElements.call(this, mode, a, b, n, type, at); };
  P.getExtension = function (name) {
    const gl = this, o = gl[own] ??= { on: false };
    if (name === 'WEBGL_provoking_vertex') { count.asked++; return { FIRST_VERTEX_CONVENTION_WEBGL: FIRST, LAST_VERTEX_CONVENTION_WEBGL: 0x8E4E, PROVOKING_VERTEX_WEBGL: 0x8E4F, provokingVertexWEBGL(m) { o.on = m === FIRST; } }; }
    const x = real.getExtension.call(gl, name); if (name !== 'WEBGL_multi_draw' || !x) return x;
    return o.multi ??= {
      multiDrawArraysWEBGL(mode, f, fo, c, co, n) {
        if (!o.on || mode < TRIANGLES) return x.multiDrawArraysWEBGL(mode, f, fo, c, co, n); if (mode !== TRIANGLES) bad('many strips'); count.multi++; let most = 0; const at = new Int32Array(n), num = new Int32Array(n);
        for (let i = 0; i < n; i++) { const a = f[fo + i], b = c[co + i]; if (a % 3 || b % 3) bad(`triangles from ${a}, ${b} corners`); at[i] = a * 4; num[i] = b; most = Math.max(most, a + b); }
        if (n) withList(gl, triangles(gl, most), () => x.multiDrawElementsWEBGL(TRIANGLES, num, 0, UINT, at, 0, n));
      },
      multiDrawArraysInstancedWEBGL() { bad('many copies without a list'); x.multiDrawArraysInstancedWEBGL(...arguments); },
      multiDrawElementsWEBGL(mode, c, co, type, at, ao, n) { if (o.on) for (let i = 0; i < n; i++) whole(mode, c[co + i], type, at[ao + i]); x.multiDrawElementsWEBGL(mode, c, co, type, at, ao, n); },
      multiDrawElementsInstancedWEBGL(mode, c, co, type, at, ao, k, ko, n) { if (o.on) for (let i = 0; i < n; i++) whole(mode, c[co + i], type, at[ao + i]); x.multiDrawElementsInstancedWEBGL(mode, c, co, type, at, ao, k, ko, n); },
    };
  };
  // Does the emulation itself do what it says?  A canvas of its own: a flat value that is the number of the corner, drawn in every way; expected is the first corner of the triangle that covers the pixel.
  window.checkFirstCorner = (on) => {
    const gl = document.createElement('canvas').getContext('webgl2'), sh = (t, s) => { const h = gl.createShader(t); gl.shaderSource(h, '#version 300 es\nprecision highp float; precision highp int;\n' + s); gl.compileShader(h); return h; }, p = gl.createProgram();
    if (on) gl.getExtension('WEBGL_provoking_vertex').provokingVertexWEBGL(FIRST); else gl.getExtension('WEBGL_multi_draw');
    const multi = gl.getExtension('WEBGL_multi_draw'); gl.attachShader(p, sh(gl.VERTEX_SHADER, 'flat out int v; const vec2 Q[4] = vec2[](vec2(-1., -1.), vec2(1., -1.), vec2(-1., 1.), vec2(1., 1.)); uniform int uStrip; void main() { v = gl_VertexID; int c = uStrip == 1 ? gl_VertexID : int[6](0, 1, 2, 2, 1, 3)[gl_VertexID % 6]; gl_Position = vec4(Q[c], 0., 1.); }'));
    gl.attachShader(p, sh(gl.FRAGMENT_SHADER, 'flat in int v; out vec4 o; void main() { o = vec4(float(v) / 255., 0., 0., 1.); }')); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); gl.useProgram(p); gl.bindVertexArray(gl.createVertexArray());
    const px = (x, y) => { const b = new Uint8Array(4); gl.readPixels(x, y, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, b); return b[0]; }, W = gl.canvas.width, H = gl.canvas.height, both = () => [px(2, 2), px(W - 3, H - 3)], out = {}; gl.viewport(0, 0, W, H); const u = gl.getUniformLocation(p, 'uStrip');
    gl.uniform1i(u, 0); gl.drawArrays(gl.TRIANGLES, 6, 6); out.arrays = both(); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, 2); out.copies = both(); if (multi) { multi.multiDrawArraysWEBGL(gl.TRIANGLES, [12], 0, [6], 0, 1); out.many = both(); }
    const b = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, b); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array([0, 1, 2, 3, 4, 5]), gl.STATIC_DRAW); gl.drawElements(gl.TRIANGLES, 6, gl.UNSIGNED_SHORT, 0); out.list = both();
    gl.uniform1i(u, 1); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); out.strip = both(); out.error = gl.getError(); return out;
  };
})();
