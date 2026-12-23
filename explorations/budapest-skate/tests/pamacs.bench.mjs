// Processor time of Pamacs per frame: node tests/pamacs.bench.mjs
// Counts the time this process really got, so that other programs on the machine disturb it less; the best batch is the one to compare.
import { Rig } from '../web/src/game/pamacs_rig.js';
import { Cords } from '../web/src/game/pamacs_cords.js';

const BATCHES = 40, FRAMES = 100, WARM = 5, cpu = () => { const c = process.cpuUsage(); return (c.user + c.system) / 1000; };
const player = (o) => ({ pos: [0, 0, 0], vel: [0, 0, -7], heading: 0, facing: 0, up: [0, 1, 0], lean: 0, crouch: 0, state: 'ride', stride: { phase: 0, strength: 0.6 }, spin: 0, flip: 0, trick: null, grind: null, surf: 0, airTime: 0, height: 0, ...o });
for (const [name, fps, o] of [['stride', 60, {}], ['stride', 144, {}], ['stride', 30, {}], ['spin in the air', 60, { state: 'air', height: 3 }]]) {
  const rig = new Rig(), cords = new Cords(), p = player(o), turn = new Float64Array(cords.count), dt = 1 / fps, times = [[], []];
  for (let b = 0; b < BATCHES; b++) {
    const sum = [0, 0];
    for (let i = 0; i < FRAMES; i++) {
      p.pos[2] += p.vel[2] * dt; p.stride.phase = (p.stride.phase + dt * 1.2) % 1; if (p.state === 'air') p.spin += 8 * dt;
      const t0 = cpu(); rig.update(p, dt, {}); const t1 = cpu(); cords.update(dt, rig.bones, { move: [0, 0, p.vel[2] * dt], wind: [1, 0, 0], wet: 0, floor: [0, 1, 0, p.height], turn, tongue: 0.6 }); const t2 = cpu();
      sum[0] += t1 - t0; sum[1] += t2 - t1;
    }
    if (b >= WARM) sum.forEach((v, k) => times[k].push(v / FRAMES));
  }
  const show = (a) => { a.sort((x, y) => x - y); return `best ${a[0].toFixed(3)}, median ${a[a.length >> 1].toFixed(3)}`; };
  console.log(`${name}, ${fps} frames per second, ${cords.count} chains: skeleton ${show(times[0])} ms, coat ${show(times[1])} ms`);
}
