// Do the wires survive the temporal filter while the camera moves?  The same picture from a standing and from a moving camera, with and without wires.
//   node tests/wires_motion.mjs outdir [--at x,y,z] [--look yaw,pitch] [--hour 11] [--size 960x540]
// What the wires change in the picture is summed up; the moving camera must keep most of it.  Writes still.png and moving.png.
import fs from 'fs';
import { open, args } from '../tools/shot.mjs';

const FRAMES = 12, SPEED = 8, TURN = 40;                           // pictures of the ride, metres and degrees a second
const a = args(process.argv.slice(2)), dir = a._[0], g = await open({ size: a.size ?? '960x540', quiet: true });
fs.mkdirSync(dir, { recursive: true });
try {
  await g.page.evaluate((v) => window.game.pose(v), { at: a.at ?? '1128,+1.7,-1000', look: a.look ?? '330,22', hour: +(a.hour ?? 11), frames: 9 });
  const r = await g.page.evaluate(({ FRAMES, SPEED, TURN }) => {
    const G = window.game, w = G.wires, end = [...G.cam.pos], yaw = G.cam.yaw, dt = 1 / 60, way = [Math.sin(yaw), -Math.cos(yaw)];
    const own = { draw: w.draw, drawAfter: w.drawAfter }, show = (on) => Object.assign(w, on ? own : { draw() {}, drawAfter() {} });
    const place = (back) => { G.cam.pos = [end[0] - way[0] * back * SPEED * dt, end[1], end[2] - way[1] * back * SPEED * dt]; G.cam.yaw = yaw - back * TURN * dt * Math.PI / 180; G.basis(); };
    const pixels = (moving) => {
      G.renderer.reset = true; for (let i = FRAMES; i >= 0; i--) { place(moving ? i : 0); G.frame(dt); }
      const { gl, canvas: { width: W, height: H } } = G.gpu, p = new Uint8Array(W * H * 4); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, p); return [p, G.gpu.canvas.toDataURL('image/png')];
    };
    const sum = (p, q) => { let s = 0; for (let i = 0; i < p.length; i++) s += Math.abs(p[i] - q[i]); return s / (p.length / 4 * 3); };
    show(true); const [s1, still] = pixels(false), [m1, moving] = pixels(true); show(false); const [s0] = pixels(false), [m0] = pixels(true); show(true);
    return { still, moving, change: { still: sum(s1, s0), moving: sum(m1, m0) } };
  }, { FRAMES, SPEED, TURN });
  for (const k of ['still', 'moving']) fs.writeFileSync(`${dir}/${k}.png`, Buffer.from(r[k].split(',')[1], 'base64'));
  const share = r.change.moving / r.change.still; console.log(`mean change by the wires: standing ${r.change.still.toFixed(3)}, moving ${r.change.moving.toFixed(3)} of 255: ${(share * 100).toFixed(0)} % kept`);
  if (!(share > 0.7)) { console.error('The wires fade while the camera moves'); process.exitCode = 1; }
} finally { await g.close(); }
