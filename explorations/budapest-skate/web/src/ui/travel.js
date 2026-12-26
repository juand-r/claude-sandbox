// Bringing the player or the walker to another place.  The change is covered by the map or by a sheet of paper until the streets there are loaded.
import { h, flag, text, hide } from './dom.js';
import { note } from './trouble.js';
import { DEG, wrapAngle } from '../core/math.js';

const FADE = 0.38, FRAMES = 14, SLOW = 1.6, LONG = 25;             // seconds of the paper; frames before it goes; after so many seconds a line explains the wait, then a note
const NEAR = 330, EXTRA = 3;                                       // metres around a place where the houses must be there; seconds that things of other parts (trees, lamps) are waited for after that
const HIGH = 95, BACK = 170;                                       // where a flying visitor looks at a place from: metres above the ground and away from it

// [how many regions of the city are there, how many are needed] around some places; what lies farther away is drawn as a simple shape until it arrives
export function regionsNear({ city }, places, r = NEAR) {
  let here = 0, all = 0; for (const x of city.index.regions) if (places.some((p) => city.distance(x, p) < r)) { all++; if (city.regions.get(x.rx + ',' + x.rn)?.state === 'ready') here++; }
  return [here, all];
}

export class Travel {
  constructor(g, ui) { this.g = g; this.ui = ui; this.busy = false; this.job = null; this.next = null; }           // next: a page that was asked for on the way
  init() { this.el = h('div', { id: 'cover', hidden: true, role: 'status' }, this.name = h('b'), this.line = h('span')); this.ui.root.append(this.el); }

  // to: {x, z} and, if known, yaw (radians), y, pitch, name; task: the id of a task, its own start is used while skating; fly: true / false for the free walk; with y and pitch the camera stands exactly there
  go(to) {
    const { g, ui } = this; if (this.busy) return;
    const cover = ui.screen === 'map' ? ui.map : null;             // the map itself hides the change
    this.run({ name: to.name ?? '', cover, put: () => { if (g.mode === 'play') this.skate(to); else this.visit(to); }, here: () => (g.mode === 'play' ? !g.skate?.waiting : this.land(to)) });
  }

  // From the title into the game.  The free walk begins in the air where the title looked from, so nothing has to be hidden.
  start(mode, then) { if (mode === 'explore') { then(); return; } this.run({ name: '', cover: null, put: then, here: () => !this.g.skate?.waiting }); }

  run(job) {
    this.busy = true; this.job = { ...job, t: 0, frames: 0, step: 'cover' };
    if (job.cover) { job.cover.follow?.(true); return; }
    text(this.name, job.name); text(this.line, ''); hide(this.el, false); void this.el.offsetWidth; flag(this.el, 'on', true);
  }

  update(dt) {
    const j = this.job, { g, ui } = this; if (!j) return; j.t += dt;
    if (j.step === 'cover' && (j.cover || j.t > FADE)) { j.step = 'wait'; j.t = 0; g.pause(false); g.skate?.hold?.(true); j.put(); return; }
    if (j.step === 'wait') {
      j.frames++; if (j.t > SLOW) text(this.line, 'The streets are being drawn'); if (j.t > LONG && !j.told) { j.told = true; note('This takes long. The connection may be slow.', { key: 'slow', time: 10 }); }
      const [here, all] = regionsNear(g, [g.player?.pos ?? g.cam.pos]); if (j.frames < 3 || here < all || !j.here()) { j.ready = j.frames; j.there = j.t; return; }
      if (j.t - j.there < EXTRA && (!g.whole || g.features.some((f) => f !== g.city && f !== g.solid && f.done === false))) { j.ready = j.frames; return; }
      if (j.frames - j.ready < FRAMES) return;                     // a few frames for sharp edges
      j.step = 'show'; j.t = 0; g.skate?.hold?.(false); if (j.cover) ui.close(); flag(this.el, 'on', false);
    }
    if (j.step === 'show' && j.t > FADE) { hide(this.el, true); this.job = null; this.busy = false; const n = this.next; this.next = null; if (n) ui.open(n); }
  }

  // ---- skating ----
  skate(to) { const { g } = this; if (to.task) { g.missions.travel(to.task); return; } g.missions?.cancel?.(); const s = this.street(to); g.skate.place(s.x, s.z, s.yaw, to.y); }

  // ---- walking and flying ----
  visit(to) {
    const { g } = this; this.fly = to.fly ?? g.explore.flying; if (to.look) { g.explore.flying = true; g.cam.pos = [to.x, to.y, to.z]; g.cam.yaw = to.look[0] * DEG; g.cam.pitch = to.look[1] * DEG; return; }
    g.explore.flying = true; g.cam.pos = [to.x, Math.max(260, g.cam.pos[1]), to.z];                // high up until the ground there is known
  }
  land(to) {
    const { g } = this, ground = g.solid?.heightAt ? g.solid.heightAt(to.x, to.z) : g.groundHeight(to.x, to.z); if (ground === undefined) return false; if (this.job.landed) return true; this.job.landed = true;
    if (to.look) { g.explore.flying = this.fly; if (!this.fly) { g.explore.place(to.x, to.z, to.look[0] * DEG); g.cam.pitch = to.look[1] * DEG; } return true; }
    const s = this.street(to);
    if (this.fly) { const yaw = g.cam.yaw; g.cam.pos = [to.x - Math.sin(yaw) * BACK, ground + HIGH, to.z + Math.cos(yaw) * BACK]; g.cam.pitch = -Math.atan2(HIGH, BACK) * 0.8; } else g.explore.place(s.x, s.z, s.yaw);
    return true;
  }

  // A place on the nearest street, looking at the thing one wanted to see, or along the street in the direction one looks already.
  street(to) {
    const { g } = this, s = this.ui.streets.ready ? this.ui.streets.near(to.x, to.z, 160, 5, false) : null, now = g.player?.heading ?? g.cam.yaw; if (!s) return { x: to.x, z: to.z, yaw: to.yaw ?? now };
    const yaw = to.yaw ?? (s.d > 12 ? Math.atan2(to.x - s.x, s.z - to.z) : Math.abs(wrapAngle(s.yaw - now)) < Math.PI / 2 ? s.yaw : wrapAngle(s.yaw + Math.PI));
    return { x: s.x, z: s.z, yaw };
  }
}
