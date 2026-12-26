// Somebody who is drawn, man or bird: place, clothes and the movement that is played.
const HAT = /beanie|bobble|cap|hat/, THIN = /tee|tank|shirt|rolled|dress/;
const TURN = 0.35;                                                 // seconds from one movement to the next

export class Actor {
  constructor(looks, table) {
    Object.assign(this, { x: 0, y: 0, z: 0, yaw: 0, look: 0, nod: 0, sky: 1, there: 1, seed: Math.random(), fresh: true }, looks); this.clips = table.clips[this.who]; this.stride = table.stride[this.who] * this.size;
    this.a = { clip: null, t: 0 }; this.b = { clip: null, t: 0 }; this.k = 0; this.was = new Float64Array(8);
    this.mark();
  }
  // What the shader has to know about the clothes (people_shaders.js: "A record")
  mark() { const all = (this.parts ?? []).join(); this.code = this.pattern + 16 * this.beard + 64 * this.lips + 256 * HAT.test(all) + 512 * THIN.test(all); }
  // Starts a movement.  at: where in it, 0..1; rate: rounds a second (undefined: the movement of walking, which goes on with the way)
  play(name, rate, at = Math.random(), turn = TURN) {
    if (this.a.name === name) { this.a.rate = rate; return; }
    const clip = this.clips[name]; if (!clip) throw new Error(`people: ${this.who} has no movement ${name}`);
    if (this.a.clip) { const old = this.b; this.b = this.a; this.a = old; this.k = 1; } Object.assign(this.a, { name, clip, t: at, rate, turn });
  }
  get over() { return this.a.clip.once && this.a.t >= 1; }
  // way: metres walked since the last picture
  animate(dt, way) {
    for (const s of [this.a, this.b]) if (s.clip) { s.t += s.rate === undefined ? way / this.stride : dt * s.rate; if (s.clip.once) s.t = Math.min(s.t, 1); else s.t -= Math.floor(s.t); }
    if (this.k > 0) this.k = Math.max(0, this.k - dt / this.a.turn);
  }
}
