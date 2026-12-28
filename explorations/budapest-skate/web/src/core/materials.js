// Surfaces of streets, walls and roofs (made by pipeline/materials.py, see docs/sources/materials.md): two texture arrays with one layer for each surface.
//   tMatA: colour, darkened a little in the hollows | height.   tMatB: slope to the right, slope upwards.
// The layers arrive one after the other while the game already runs, from the moment on when the title can be left.  Until then a surface has its mean colour.
import { FULLSCREEN_VS, UNIT } from './gl.js';
import { Compressor } from './compress.js';
import { getFile } from './net.js';

const MOST = 64;                                                   // size of the uniform block
const CAVITY = 0.6;                                                // share of the shade in hollows that goes into the colour (as in pipeline/materials.py)
const FIRST = ['asphalt_worn', 'plaster_smooth', 'plaster_weathered', 'paving_slabs', 'asphalt_smooth', 'plaster_rough', 'roof_beaver', 'sett_small', 'grass_short', 'limestone_ashlar', 'brick_red'];

const PUT_FS = `
uniform highp sampler2D tA, tB; uniform float uSide, uN;           // side of the layer, of the maps in the pictures
layout(location = 0) out vec4 a; layout(location = 1) out vec4 b;
float map(vec2 uv, ivec2 at, int side) {                           // one of the six maps in the grey picture; wraps at its own border
  vec2 q = uv * float(side) - 0.5, f = fract(q); ivec2 i = ivec2(floor(q)); float v[4];
  for (int c = 0; c < 4; c++) v[c] = texelFetch(tB, at + (i + ivec2(c & 1, c >> 1) + side) % side, 0).g;
  return mix(mix(v[0], v[1], f.x), mix(v[2], v[3], f.x), f.y);
}
void main() {
  vec2 uv = gl_FragCoord.xy / uSide; int n = int(uN), h = n / 2;
  a = vec4(texture(tA, uv).rgb * mix(1.0, map(uv, ivec2(h, n), h), ${CAVITY}), map(uv, ivec2(2 * h, n), h));
  b = vec4(map(uv, ivec2(0, 0), n), map(uv, ivec2(n, 0), n), map(uv, ivec2(0, n), h), 1.0);
}`;

export class Materials {
  constructor(g) { this.g = g; this.done = false; this.queue = []; this.waiting = []; this.active = 0; }

  async init() {
    const { gpu, tool, renderer } = this.g, gl = gpu.gl;
    this.dir = './data/tex/';
    this.layers = (await getFile(this.dir + 'materials.json', (r) => r.json())).layers; const n = this.layers.length;
    if (n > MOST) throw new Error(`${n} materials, only ${MOST} fit`);
    this.number = Object.fromEntries(this.layers.map((l, i) => [l.name, i]));
    this.compressed = Compressor.wanted(this.g);
    const side = this.side = this.compressed ? renderer.q.materials : Math.min(256, renderer.q.materials), levels = 1 + Math.log2(side);
    const array = (format, bytes) => gpu.texture({ target: gl.TEXTURE_2D_ARRAY, format, w: side, h: side, d: n, levels, filter: gl.LINEAR_MIPMAP_LINEAR, wrap: gl.REPEAT, aniso: renderer.q.aniso, bytes });
    if (this.compressed) this.pack = new Compressor(gpu, side);
    this.a = this.compressed ? array(this.pack.formats.bc7, 1) : array(gl.SRGB8_ALPHA8, 4); this.b = this.compressed ? array(this.pack.formats.bc5, 1) : array(gl.RG8, 2);
    const temp = (format) => gpu.texture({ format, w: side, h: side, levels, filter: gl.LINEAR_MIPMAP_LINEAR });
    this.temp = [temp(gl.SRGB8_ALPHA8), temp(gl.RG8)]; this.fb = gpu.target(this.temp);
    this.one = this.temp.map((tex) => Array.from({ length: levels }, (_, level) => (this.compressed ? null : gpu.target([{ tex, level }]))));
    this.prog = gpu.program('putMaterial', FULLSCREEN_VS, PUT_FS);
    this.u = gpu.uniformBuffer(MOST * 8, 2);
    this.layers.forEach((l, i) => { this.u.data.set([...(l.mean ?? l.albedo), -l.size], i * 4); this.u.data.set([l.normal, l.height, l.rough, l.metal], (MOST + i) * 4); });
    gpu.upload(this.u);
    this.glsl = this.code();
    this.waiting = [...new Set([...FIRST.map((x) => this.number[x]), ...this.layers.keys()])].filter((k) => k !== undefined);
    if (tool && this.g.options.materials === false) { this.waiting = []; }
  }

  // For the shaders of the surfaces.  p: metres to the right and upwards on the surface; dx, dy: its derivatives.
  code() {
    return `
layout(std140) uniform Materials { vec4 uMat[${MOST}], uMatN[${MOST}]; };   // mean colour, metres of one repeat (negative: not loaded yet) | range of slope and height (m), roughness, metal
uniform mediump sampler2DArray tMatA, tMatB;
${this.layers.map((l, i) => `#define MAT_${l.name.toUpperCase()} ${i}`).join('\n')}
struct Material { vec3 colour; float height; vec2 slope; float rough; };   // colour relative to the mean of the layer, height in metres above the mean, slope of the normal to the right and upwards
Material materialFlat(int k, vec2 p, vec2 dx, vec2 dy) {                  // without the slope: one read instead of two, for places so far away that the light on single grains is not seen
  vec4 m = uMat[k], n = uMatN[k]; if (m.w < 0.0) return Material(vec3(1.0), 0.0, vec2(0.0), n.z);
  vec2 s = vec2(1.0, -1.0) / m.w; vec4 a = textureGrad(tMatA, vec3(p * s, float(k)), dx * s, dy * s);
  return Material(a.rgb / m.rgb, (a.a - 0.5) * n.y, vec2(0.0), n.z);
}
Material material(int k, vec2 p, vec2 dx, vec2 dy) {
  Material r = materialFlat(k, p, dx, dy); float size = uMat[k].w; if (size < 0.0) return r;
  vec2 s = vec2(1.0, -1.0) / size; r.slope = (textureGrad(tMatB, vec3(p * s, float(k)), dx * s, dy * s).rg * 2.0 - 1.0) * uMatN[k].x; return r;
}
// The same without a visible repeat, for surfaces without a pattern (asphalt, grass, gravel): two places of the layer, mixed by a slow noise.
Material materialFree(int k, vec2 p, vec2 dx, vec2 dy) {
  float l = vnoise(p * 0.45) * 8.0, i = floor(l), f = l - i; vec2 o0 = sin(vec2(3.0, 7.0) * i) * 13.0, o1 = sin(vec2(3.0, 7.0) * (i + 1.0)) * 13.0;
  if (f < 0.25) return material(k, p + o0, dx, dy); if (f > 0.75) return material(k, p + o1, dx, dy);        // half of the area needs one place only
  Material a = material(k, p + o0, dx, dy), b = material(k, p + o1, dx, dy); float w = smoothstep(0.0, 1.0, saturate(2.0 * f - 0.5 - 0.5 * (1.0 - abs(4.0 * f - 2.0)) * dot(a.colour - b.colour, vec3(1.0))));
  return Material(mix(a.colour, b.colour, w), mix(a.height, b.height, w), mix(a.slope, b.slope, w), a.rough);
}
vec3 bump(vec3 n, vec3 right, vec3 up, vec2 slope) { return normalize(right * slope.x + up * slope.y + n * sqrt(max(0.01, 1.0 - dot(slope, slope)))); }
`;
  }

  bind() { const { gpu } = this.g; gpu.bind(UNIT.matA, this.a); gpu.bind(UNIT.matB, this.b); }

  // One layer in each frame, so that nobody feels it.
  update() {
    if (this.g.early) return;                                      // behind the title the city is a drawing
    while (this.active < 4 && this.waiting.length) this.fetch(this.waiting.shift());
    if (this.queue.length) { do this.put(this.queue.shift()); while (this.g.tool && this.queue.length); }
    else if (!this.active && !this.waiting.length && !this.done) this.finish();
  }

  async fetch(k) {
    this.active++; const name = this.layers[k].name;
    const [a, b] = await Promise.all(['a', 'b'].map((x) => getFile(`${this.dir}${name}_${x}.webp`, async (r) => createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))));
    this.active--; this.queue.push([k, a, b]);
  }

  put([k, a, b]) {
    const { gpu } = this.g, gl = gpu.gl, n = b.width / 2, side = this.side;       // n: side of the maps in the grey picture, which can be smaller than the colours
    if (b.height !== n * 1.5) throw new Error(`${this.layers[k].name}_b.webp has ${b.width} x ${b.height} pixels`);
    const src = [[a, gl.SRGB8_ALPHA8], [b, gl.RGBA8]].map(([pic, format]) => { const small = pic === a && pic.width > 2 * side, t = gpu.texture({ format, w: pic.width, h: pic.height, wrap: gl.REPEAT, ...(small && { levels: 1 + Math.log2(pic.width), filter: gl.LINEAR_MIPMAP_LINEAR }) });
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, pic); if (small) gl.generateMipmap(gl.TEXTURE_2D); pic.close(); return t; });            // small: one read of the picture is not enough for a texel of the layer
    gl.disable(gl.BLEND); gpu.depthTest(false, false); gpu.bindTarget(this.fb, side, side);
    const u = gpu.use(this.prog); src.forEach((t, i) => { gpu.bind(i, t); gl.uniform1i(u['t' + 'AB'[i]], i); }); gl.uniform1f(u.uSide, side); gl.uniform1f(u.uN, n); gpu.fullscreen();
    src.forEach((t) => gpu.free(t)); gl.activeTexture(gl.TEXTURE0);
    this.temp.forEach((t, i) => {
      const dst = i ? this.b : this.a; gl.bindTexture(gl.TEXTURE_2D, t.t); gl.generateMipmap(gl.TEXTURE_2D);
      if (this.compressed) this.pack.layer(i ? 'bc5' : 'bc7', t, dst, k);
      else for (let l = 0; l < dst.levels; l++) { gl.bindFramebuffer(gl.FRAMEBUFFER, this.one[i][l]); gl.bindTexture(dst.target, dst.t); gl.copyTexSubImage3D(dst.target, l, 0, 0, k, 0, 0, side >> l, side >> l); }
    });
    this.u.data[k * 4 + 3] = this.layers[k].size; gpu.upload(this.u);
  }

  finish() {
    const { gpu } = this.g, gl = gpu.gl; this.done = true;
    this.temp.forEach((t) => gpu.free(t)); gl.deleteFramebuffer(this.fb); this.one.flat().forEach((f) => f && gl.deleteFramebuffer(f)); this.pack?.free();
  }
}
