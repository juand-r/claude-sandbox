// What stands behind the title: a slow flight along the Danube over the drawn city.  Its first picture is the last part of the loading, so it
// also counts what is still missing.
import { DEG, clamp } from '../core/math.js';
import { regionsNear } from './travel.js';
import { there } from '../core/visit.js';

// From the Chain Bridge up the river on the side of Buda.  The Parliament stays beside the text of the page.
const FROM = [235, 171, 60], TO = [95, 138, -650], LOOK = [430, 140, -1015];           // x, metres above the sea, z; the river lies at 97, the towers of the bridge end at 145
const PACE = 5, BEST = 0.72;                                       // m/s; the point of the way where the picture rests when less motion is wanted
const RIGHT = 0.4, UP = 0.2;                                       // where the Parliament stands: share of half the width to the right on a wide page, of half the height upwards on a tall one
const LATE = 60;                                                   // seconds after which nobody waits any longer for the bridge that he stood on: its file may never come
const LIGHT = 15.5;                                                // the hour of the title: it is a drawing on light paper, also when somebody comes back from the night
const WAY = Math.hypot(TO[0] - FROM[0], TO[2] - FROM[2]);

// Place and direction of the camera after `time` seconds.  aspect: width of the page by its height, fov: radians from the lower to the upper edge
export function titlePose(time, aspect, fov) {
  const s = time === null ? BEST : 0.5 - 0.5 * Math.cos(Math.PI * time * PACE / WAY), pos = FROM.map((v, i) => v + (TO[i] - v) * s);
  const dx = LOOK[0] - pos[0], dy = LOOK[1] - pos[1], dz = LOOK[2] - pos[2], half = Math.tan(fov / 2), wide = aspect > 1.05;
  return { pos, yaw: Math.atan2(dx, -dz) - (wide ? Math.atan(RIGHT * half * aspect) : 0), pitch: Math.atan2(dy, Math.hypot(dx, dz)) - (wide ? 0 : Math.atan(UP * half)) };
}

export class TitleView {
  // back: a place of core/visit.js.  The title only covers the way back to it, and the camera is there already
  constructor(g, page, back = null) { this.g = g; this.page = page; this.time = 0; this.on = true; this.back = back; this.ready = null; this.follow(!!back); this.move(); }

  // The page counts the houses near the camera and near the place where the skating begins; farther ones arrive later.
  wait(from) { this.from = from; return new Promise((ready) => { this.ready = ready; }); }

  update(dt) {
    if (this.on) { this.time += dt; this.move(); if (!this.drawn && this.g.isReady) { this.drawn = true; document.documentElement.classList.add('drawn'); } }
    if (!this.ready) return;
    const { g, page } = this, start = g.player?.pos, [here, all] = regionsNear(g, start ? [g.cam.pos, start] : [g.cam.pos]); page.progress(this.from + (1 - this.from) * clamp(here / Math.max(1, all), 0, 0.99), 'view');
    if (here === all && !g.skate?.waiting && (!this.back || there(g, this.back) || this.time > LATE)) { const done = this.ready; this.ready = null; done(); }
  }

  move() { if (this.back) return; const { cam, gpu, settings } = this.g, c = gpu.canvas; Object.assign(cam, titlePose(settings.calm ? null : this.time, c.clientWidth / Math.max(1, c.clientHeight), settings.fov), { roll: 0, fov: settings.fov }); }
  follow(on) { if (this.g.chase) this.g.chase.enabled = on; }      // the camera of the skating follows Pamacs, also while he waits

  leave() { this.on = false; this.back = null; if (this.hour !== undefined) { this.g.clock.hour = this.hour; this.hour = undefined; } this.follow(true); this.page.root.classList.add('away'); }
  enter() { this.on = true; this.hour = this.g.clock.hour; this.g.clock.hour = LIGHT; this.page.known(this.g.missions?.count ?? 0, this.g.missions?.list.length); this.follow(false); this.page.again(); this.page.root.classList.remove('away'); }
}
