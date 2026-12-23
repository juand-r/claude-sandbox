// Lists the textures of the running game by size.   node tools/textures.mjs [--at x,y,z --look yaw,pitch] [--tier high] [--size 1920x1080] [--query ...]
// It counts what is made when the page starts (window sizes of the tool, no compression in the software renderer) and says where each texture is made.
import { args, open } from './shot.mjs';

const a = args(process.argv.slice(2)), g = await open({ size: a.size ?? '1920x1080', tier: a.tier, query: a.query, quiet: true, before: () => {
  const list = window.madeTextures = [], P = WebGL2RenderingContext.prototype;
  for (const name of ['texStorage2D', 'texStorage3D']) {
    const old = P[name];
    P[name] = function (target, levels, format, w, h, d = 1) {
      const line = new Error().stack.split('\n').slice(2).map((l) => /src\/(\S+?):(\d+):\d+/.exec(l)).filter((m) => m && m[1] !== 'core/gl.js')[0];
      list.push({ where: line ? `${line[1]}:${line[2]}` : '?', levels, format, w, h, d: target === this.TEXTURE_CUBE_MAP ? 6 : d }); return old.call(this, target, levels, format, w, h, ...(name === 'texStorage3D' ? [d] : []));
    };
  }
} });
try {
  const { list, stats } = await g.page.evaluate(async ({ at, look }) => {
    if (at) await window.game.pose({ at, look, frames: 2 });
    const gl = window.game.gpu.gl, name = (f) => { for (const k in gl) if (gl[k] === f && /^(R|RG|RGB|RGBA|SRGB|DEPTH|COMPRESSED)/.test(k)) return k; return String(f); };
    return { list: window.madeTextures.map((t) => ({ ...t, format: name(t.format) })), stats: window.game.gpu.stats };
  }, a);
  const BYTES = (f) => (/DEPTH.*16/.test(f) ? 2 : /DEPTH/.test(f) ? 4 : /11F/.test(f) ? 4 : (/^RGBA|^SRGB/.test(f) ? 4 : /^RGB/.test(f) ? 3 : /^RG/.test(f) ? 2 : 1) * (/32/.test(f) ? 4 : /16/.test(f) ? 2 : 1) / (/10_A2/.test(f) ? 1 : 1));
  const rows = new Map(); let sum = 0;
  for (const t of list) {
    const mb = t.w * t.h * t.d * BYTES(t.format) * (t.levels > 1 ? 4 / 3 : 1) / 1e6, k = `${t.where}  ${t.format} ${t.w}x${t.h}${t.d > 1 ? 'x' + t.d : ''}`, r = rows.get(k) ?? [0, 0]; rows.set(k, [r[0] + 1, r[1] + mb]); sum += mb;
  }
  console.log(`made since the start ${sum.toFixed(0)} MB (some of it is given back); now in use according to the game ${stats.textures ?? '?'}`);
  for (const [k, [n, mb]] of [...rows].sort((x, y) => y[1][1] - x[1][1]).slice(0, 40)) console.log(mb.toFixed(1).padStart(7), 'MB', String(n).padStart(4), 'x', k);
} finally { await g.close(); }
