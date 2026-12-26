// Lists the textures of the running game by size.   node tools/textures.mjs [--at x,y,z --look yaw,pitch] [--tier high] [--size 1920x1080] [--query ...]
// It counts what is in use after the pose, with the window size of the tool, and says where each texture was made.  The software renderer does not compress; --query compress=1 shows what a
// graphics card with BC7 and BC5 holds.
import { args, open } from './shot.mjs';

const a = args(process.argv.slice(2)), g = await open({ size: a.size ?? '1920x1080', tier: a.tier, query: a.query, quiet: true, before: () => {
  const list = window.madeTextures = [], P = WebGL2RenderingContext.prototype, bound = new Map(), { bindTexture, deleteTexture } = P;
  P.bindTexture = function (target, t) { bound.set(target, t); return bindTexture.call(this, target, t); };
  P.deleteTexture = function (t) { for (const x of list) if (x.t === t) x.gone = true; return deleteTexture.call(this, t); };
  for (const name of ['texStorage2D', 'texStorage3D']) {
    const old = P[name];
    P[name] = function (target, levels, format, w, h, d = 1) {
      const line = new Error().stack.split('\n').slice(2).map((l) => /src\/(\S+?):(\d+):\d+/.exec(l)).filter((m) => m && m[1] !== 'core/gl.js')[0];
      list.push({ t: bound.get(target), where: line ? `${line[1]}:${line[2]}` : '?', levels, format, w, h, d: target === this.TEXTURE_CUBE_MAP ? 6 : d }); return old.call(this, target, levels, format, w, h, ...(name === 'texStorage3D' ? [d] : []));
    };
  }
} });
try {
  const { list, stats } = await g.page.evaluate(async ({ at, look }) => {
    if (at) await window.game.pose({ at, look, frames: 2 });
    const gl = window.game.gpu.gl, name = (f) => { for (const k in gl) if (gl[k] === f && /^(R|RG|RGB|RGBA|SRGB|DEPTH|COMPRESSED)/.test(k)) return k; for (const e of ['EXT_texture_compression_bptc', 'EXT_texture_compression_rgtc', 'EXT_texture_filter_anisotropic']) { const x = gl.getExtension(e); for (const k in x) if (x[k] === f) return k; } return String(f); };
    return { list: window.madeTextures.filter((t) => !t.gone).map((t) => ({ ...t, t: 0, format: name(t.format) })), stats: window.game.gpu.stats };
  }, a);
  const BYTES = (f) => {                                           // for each texel
    if (/COMPRESSED/.test(f)) return 1;                            // BC7 and BC5: blocks of 4 x 4 texels in 16 bytes
    if (/DEPTH/.test(f)) return /16/.test(f) ? 2 : 4;
    if (/565|RGB5_A1|RGBA4/.test(f)) return 2; if (/11F|10_A2/.test(f)) return 4;
    return (/^RGBA|^SRGB/.test(f) ? 4 : /^RGB/.test(f) ? 3 : /^RG/.test(f) ? 2 : 1) * (/32/.test(f) ? 4 : /16/.test(f) ? 2 : 1);
  };
  const rows = new Map(); let sum = 0;
  for (const t of list) {
    const mb = t.w * t.h * t.d * BYTES(t.format) * (t.levels > 1 ? 4 / 3 : 1) / 1e6, k = `${t.where}  ${t.format} ${t.w}x${t.h}${t.d > 1 ? 'x' + t.d : ''}`, r = rows.get(k) ?? [0, 0]; rows.set(k, [r[0] + 1, r[1] + mb]); sum += mb;
  }
  console.log(`in use ${sum.toFixed(0)} MB; according to the game ${(stats.textures / 1e6).toFixed(0)} MB, buffers ${(stats.buffers / 1e6).toFixed(0)} MB`);
  for (const [k, [n, mb]] of [...rows].sort((x, y) => y[1][1] - x[1][1]).slice(0, 40)) console.log(mb.toFixed(1).padStart(7), 'MB', String(n).padStart(4), 'x', k);
} finally { await g.close(); }
