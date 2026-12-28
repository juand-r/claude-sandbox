// All rooms behind shop windows side by side, drawn by the shader of the walls without the city: one front of two window axes for each room of world/facade/outfits.js.
//   node tools/rooms.mjs out.png [--trade cafe,old_bar] [--hour 14,21.5] [--away 4] [--side 0] [--seed 1] [--wide 2] [--tier low] [--columns 5] [--cell 430] [--mean yes]
// away: metres between the eye and the glass; side: metres that the eye stands to the right of the middle; seed: other shops of the same kind; cell: width of one picture in pixels.
// mean: also prints for each room how much light comes through its glass (green, linear, exposed) and how much shopMean() says, which is drawn from far away; the two should agree within a fifth or so.
// The game's own picture behind them has the size that it has on a large tablet: from it follows how fine the things are drawn.  Light: sky of that hour on a front in the shade and what the street throws back, no sun; the glass mirrors an even sky above and houses below.  The eye is adapted as in pictures of streets at that hour (EXPOSURE).
import fs from 'node:fs';
import { args, open } from './shot.mjs';

const EXPOSURE = [[0, 7300], [5, 7300], [7, 60], [9, 20], [14, 16], [18, 25], [19.5, 67], [20.6, 390], [21.3, 7300], [24, 7300]];          // hour (in June), exposure that the game had there
const FRONT = { axis: 3.0, high: 5.0, hole: [0.4, 0.36, 2.2, 2.59], view: [0.15, 3.35] };             // metres, like the piece shop_rect
const a = args(process.argv.slice(2)), out = a._[0]; if (!out) { console.error('usage: node tools/rooms.mjs out.png [--trade cafe,old_bar] [--hour 14,21.5] ...'); process.exit(2); }
const g = await open({ size: '1366x1024', tier: a.tier ?? 'low', quiet: true, query: 'parts=City,RoomSheet' });
try {
  for (const hour of String(a.hour ?? 14).split(',').map(Number)) {
    const k = EXPOSURE.findIndex(([h]) => h >= hour), [h0, e0] = EXPOSURE[Math.max(k - 1, 0)], [h1, e1] = EXPOSURE[k], exposure = e0 * (e1 / e0) ** (h1 > h0 ? (hour - h0) / (h1 - h0) : 0);
    const { url, table } = await g.page.evaluate(async ({ F, o }) => {
      const G = window.game, { gpu } = G, gl = gpu.gl, at = (m) => import(new URL(m, document.baseURI).href);
      const [{ FULLSCREEN_VS }, { COMMON, GBUFFER_OUT, TONE }, { surfaces }, { PANE }, { TRADE }, { OUTFITS }, { setSamplers }] = await Promise.all(['src/core/gl.js', 'src/core/glsl.js', 'src/world/facade/surfaces.js', 'src/world/facade/rooms.js', 'src/world/facade/trades.js', 'src/world/facade/outfits.js', 'src/world/facade/layout.js'].map(at));
      G.sky.expose = () => o.exposure; await G.pose({ at: [2e5, 100, 2e5], look: [0, 0], hour: o.hour, day: 172, frames: 2 });
      const all = Object.keys(TRADE).flatMap((t) => ['now', 'old'].flatMap((age) => (OUTFITS[t][age] ?? []).map((_, i) => ({ name: (age === 'old' ? 'old_' : '') + t, trade: TRADE[t], old: age === 'old', i }))));
      const show = o.trades ? all.filter((r) => o.trades.includes(r.name)) : all; if (!show.length) throw new Error(`No rooms for ${o.trades}`);
      const vw = F.axis * o.wide, cw = o.cell, ch = Math.round(cw * F.view[1] / vw), rows = Math.ceil(show.length / o.columns), W = cw * o.columns, H = ch * rows;
      const prog = gpu.programs.get('showRooms') ?? gpu.program('showRooms', FULLSCREEN_VS, `${COMMON}${GBUFFER_OUT}${surfaces(G.city.index, G.materials)}${PANE}${TONE}
        uniform ivec4 uShow; uniform vec4 uEye, uFront; uniform vec2 uHole, uCellAt, uHow;           // trade, old, number of the room, seed | eye, metres of a pixel | axis, height, left and lower edge of the hole | its size | corner of the cell in pixels | what to write (0 the picture, 1 the light of the room, 2 its mean from afar), depth of the shadows
        void main() {
          vec2 q = (gl_FragCoord.xy - uCellAt) * uEye.w; q.y += ${F.view[0].toFixed(2)}; int nth = int(q.x / uFront.x); vec2 at_ = vec2(q.x - float(nth) * uFront.x, q.y), in_ = (at_ - uFront.zw) / uHole; vec3 sky = uSH[0].rgb + uSunCol.rgb * max(uSunDir.y, 0.0) * 0.12, c;
          House h = house(uvec4(0u), uvec4(0u), uvec4(0u), uvec4(0u)); h.style = STYLE_ECLECTIC; h.seed = 7u; h.trade = uShow.x; h.old = uShow.y > 0; h.wide = ${o.wide}; h.nth = nth;
          vec4 n = PLAN(4 + h.trade, 0); for (uint k = 0u; k < 200u; k++) { h.tenant = pcg(uint(uShow.w) * 7919u + uint(uShow.x) * 131u + k) | 1u; if (outfit(h) == int(h.old ? n.z : n.x) + uShow.z && !shutterDown(h)) break; }
          vec3 d = normalize(vec3(q, 0.0) - uEye.xyz * vec3(1.0, 1.0, -1.0)), way = vec3(d.xy, d.z);
          bool bar = abs(in_.x - 0.62) < 0.018 || abs(in_.y - 0.8) < 0.012;
          if (all(greaterThan(in_, vec2(0.0))) && all(lessThan(in_, vec2(1.0))) && !bar) {
            Surface s = surface(); s.normal = vec3(0.0, 0.0, -1.0); pane(s, h, Pane(at_, uFront.xy, in_, uHole, way, uHow.x > 1.5 ? 1.0 : uEye.w / d.z, 5u, P_SHOP), vec3(1.0, 0.0, 0.0));
            if (uHow.x > 0.5) { g0 = vec4(s.albedo * sky * 0.75 + s.glow, 1.0); return; } float f = s.model == MODEL_GLASS ? 0.05 + 0.95 * pow(1.0 - d.z, 5.0) : 0.0; c = s.albedo * sky * 0.75 + s.glow; c = mix(c, sky * (d.y > 0.12 ? vec3(0.95, 1.05, 1.2) : vec3(0.42, 0.40, 0.37)), f);
          } else if (uHow.x > 0.5) { g0 = vec4(0.0); return; } else c = (bar && in_.y > 0.0 && in_.y < 1.0 && in_.x > 0.0 && in_.x < 1.0 ? vec3(0.03) : q.y < 0.0 ? vec3(0.16) : vec3(0.42, 0.40, 0.36)) * sky * 0.75;
          g0 = vec4(toneMap(c, 1.2, uHow.y), 1.0);
        }`);
      await gpu.allReady(); const u = gpu.use(prog), corner = (i) => [(i % o.columns) * cw, H - ch * (1 + Math.floor(i / o.columns))];
      const draw = (how) => {
        const fb = gpu.target([gpu.texture({ format: how ? gl.RGBA16F : gl.RGBA8, w: W, h: H, filter: gl.NEAREST })]); gpu.bindTarget(fb, W, H); gl.disable(gl.BLEND); gpu.depthTest(false, false); gl.clearColor(0, 0, 0, how ? 0 : 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.SCISSOR_TEST);
        setSamplers(gl, u); G.city.rooms.bind(); gl.uniform2f(u.uHow, how, G.renderer.deep); show.forEach((r, i) => {
        const [x, y] = corner(i); gl.scissor(x, y, cw - 3, ch - 3); gl.uniform4i(u.uShow, r.trade, r.old, r.i, o.seed); gl.uniform4f(u.uEye, vw / 2 + o.side, 1.65, o.away, vw / cw);
        gl.uniform4f(u.uFront, F.axis, F.high, F.hole[0], F.hole[1]); gl.uniform2f(u.uHole, F.hole[2], F.hole[3]); gl.uniform2f(u.uCellAt, x, y); gpu.fullscreen();
        });
        gl.disable(gl.SCISSOR_TEST); const px = how ? new Float32Array(W * H * 4) : new Uint8Array(W * H * 4); gl.readPixels(0, 0, W, H, gl.RGBA, how ? gl.FLOAT : gl.UNSIGNED_BYTE, px); return px;
      };
      const mean = (px, i) => { const [x, y] = corner(i), s = [0, 0, 0, 0]; for (let r = y; r < y + ch - 3; r++) for (let k = (r * W + x) * 4; k < (r * W + x + cw - 3) * 4; k++) s[k & 3] += px[k]; return s.map((v) => v / s[3]); };
      const near = o.mean ? draw(1) : null, far = o.mean ? draw(2) : null, table = o.mean ? show.map((r, i) => ({ name: `${r.name} ${r.i}`, near: mean(near, i), far: mean(far, i) })) : null, px = draw(0);
      const e = document.createElement('canvas'); e.width = W; e.height = H; const x = e.getContext('2d'), im = x.createImageData(W, H); for (let r = 0; r < H; r++) im.data.set(px.subarray((H - 1 - r) * W * 4, (H - r) * W * 4), r * W * 4); x.putImageData(im, 0, 0);
      x.font = '13px sans-serif'; show.forEach((r, i) => { const l = `${r.name} ${r.i}`, p = [(i % o.columns) * cw + 6, Math.floor(i / o.columns) * ch + 15]; x.fillStyle = '#000'; x.fillText(l, p[0] + 1, p[1] + 1); x.fillStyle = '#fff'; x.fillText(l, ...p); });
      return { url: e.toDataURL('image/png'), table };
    }, { F: FRONT, o: { hour, exposure, trades: a.trade?.split(','), away: +(a.away ?? 4), side: +(a.side ?? 0), seed: +(a.seed ?? 1), wide: +(a.wide ?? 2), columns: +(a.columns ?? 5), cell: +(a.cell ?? 430), mean: !!a.mean } });
    const file = String(a.hour ?? '').includes(',') ? out.replace(/(\.\w+)$/, `_${hour}$1`) : out; fs.writeFileSync(file, Buffer.from(url.split(',')[1], 'base64')); console.log(file);
    for (const { name, near, far } of table ?? []) console.log(`${name.padEnd(18)} near ${near.slice(0, 3).map((v) => v.toFixed(3)).join(' ')}   from afar ${far.slice(0, 3).map((v) => v.toFixed(3)).join(' ')}   ratio ${(far[1] / near[1]).toFixed(2)}`);
  }
} finally { await g.close(); }
if (g.errors.length) { console.error(`${g.errors.length} error(s) in the page: ${g.errors[0].slice(0, 2000)}`); process.exitCode = 1; }
