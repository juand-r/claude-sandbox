// People, dogs on the leash, pigeons, crows and gulls.  docs/PEOPLE.md tells how it works.
//
//   people_moves.js    how they move: formulas, computed once into a table
//   people_wear.js     who they are and what they wear in which weather
//   people_actor.js, people_draw.js, people_shaders.js     the picture: one call for each view
//   people_walks.js    the net of walking lines, and how full it is at which hour
//   people_crowd.js    where they are and what they do
//   birds.js           the birds
//
//   g.people.around(x, z, r, f)     f({ x, y, z, yaw, who }) for everybody within r metres
//   message `crowd` { kind: 'cheer' | 'startled', pos, count }
import { Drawing } from './people_draw.js';
import { Walks } from './people_walks.js';
import { Crowd } from './people_crowd.js';
import { Birds } from './birds.js';

export class People {
  name = 'people'; late = true;

  constructor(g) { this.g = g; this.drawing = new Drawing(g); this.walks = new Walks(); this.crowd = new Crowd(g, this.drawing, this.walks); this.birds = new Birds(g, this.drawing, this.walks); this.cost = 0; this.all = []; }

  async init(g) { await this.drawing.init(g); g.nearby.on(this.walks); }
  around(x, z, r, f) { this.crowd.around(x, z, r, f); }

  update(g, dt) { const t = performance.now(); this.crowd.update(g, dt); this.birds.update(g, dt); this.time = performance.now() - t; }
  prepare(g) {
    const t = performance.now(), { all } = this; all.length = 0; for (const a of this.crowd.actors) all.push(a); for (const b of this.birds.actors) all.push(b);
    this.drawing.fill(g, all, this.crowd.ties); this.cost += (this.time + performance.now() - t - this.cost) * 0.05;
  }
  drawMoving(g, view) { this.drawing.draw(g, view); }
}
