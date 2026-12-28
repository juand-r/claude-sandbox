// Loads the files with the things that are seen only near the camera: marks on the ground (marks.js), street furniture (props.js), fences, rails, steps (lines.js).
// Whoever wants them registers with nearby.on({ add(key, region, meta, arrays), remove(key) }), and gets what is here already as well.
import { DATA } from './city.js';

const KEEP = 1.4, AT_ONCE = 3;                                     // a region goes when it is this many times farther away than q.things, the distance at which it comes; files on their way

export class Nearby {
  name = 'nearby'; late = 1; done = false;

  constructor(g) { this.g = g; this.state = new Map(); this.users = []; this.flying = 0; this.queue = []; this.here = new Map(); }           // here: the files for those who register late, until the game is whole

  init() {
    this.worker = new Worker(new URL('./near_worker.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = ({ data }) => { this.flying--; if (data.error) { this.state.set(data.key, 'lost'); throw new Error(`Near things of region ${data.key}: ${data.error}`); } this.queue.push(data); };        // a lost file must not hold a place in the queue; it is asked for again when one comes back
    this.worker.onerror = (e) => { throw new Error('Worker for near things: ' + e.message); };
  }

  on(user) { this.users.push(user); for (const args of this.here.values()) user.add(...args); }

  update(g) {
    const want = [], reach = g.renderer.q.things, drop = reach * KEEP; let missing = 0;
    for (const r of g.city.index.regions) {
      const key = r.rx + ',' + r.rn, d = g.city.distance(r, g.cam.pos), have = this.state.get(key);
      if (d < reach && have !== 'ready' && have !== 'lost') { missing++; if (!have) want.push([d, r, key]); }
      if (d > drop && have === 'lost') this.state.delete(key);
      if (d > drop && have === 'ready') { this.state.delete(key); this.here.delete(key); for (const u of this.users) u.remove(key); }
    }
    want.sort((a, b) => a[0] - b[0]);
    for (const [, r, key] of want) {
      if (this.flying >= AT_ONCE) break;
      this.flying++; this.state.set(key, 'loading'); this.worker.postMessage({ key, url: new URL(DATA + `city/n_${r.rx}_${r.rn}.bin`, document.baseURI).href });
    }
    const x = this.queue.shift();                                  // one region per frame
    if (x) {
      const [rx, rn] = x.key.split(',').map(Number), args = [x.key, { rx, rn, cx: (rx + 0.5) * 1024, cz: -(rn + 0.5) * 1024 }, x.meta, x.arrays]; this.state.set(x.key, 'ready'); for (const u of this.users) u.add(...args); missing--;
      if (!g.whole) this.here.set(x.key, args);
    }
    if (g.whole && this.here.size) this.here.clear();
    this.done = missing <= 0;
  }
}
