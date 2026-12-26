// The bodies of what one races against: trams, the small underground, the cogwheel railway, the Sikló, and the racing car of 1936.
// Simple figures made by code, each part on its own two points of the line, so that a train bends in curves and over humps.
import { SHAPE } from './mission_shapes.js';
import { damp } from '../core/math.js';

// Metres.  parts: lengths from the front; gap between them; kind: which windows and bands, see body() in mission_shapes.js; up: floor over the rail
const VEHICLES = {
  tram: { kind: 0, parts: [9.6, 7.6, 9.6], gap: 0.35, w: 2.3, h: 3.15, up: 0.12, colour: [0.85, 0.53, 0.02] },         // line 2
  long: { kind: 0, parts: [9.4, 8.2, 8.2, 8.2, 8.2, 9.4], gap: 0.35, w: 2.4, h: 3.3, up: 0.12, colour: [0.85, 0.53, 0.02] },         // lines 4 and 6
  metro: { kind: 1, parts: [10.6, 8.0, 10.6], gap: 0.4, w: 2.2, h: 2.55, up: 0.08, colour: [0.80, 0.42, 0.03] },
  cog: { kind: 2, parts: [16.5, 16.5], gap: 0.6, w: 2.55, h: 3.3, up: 0.12, colour: [0.50, 0.025, 0.02] },
  funicular: { kind: 3, parts: [2.2, 2.2, 2.2], gap: 0, w: 2.2, h: 2.7, up: 0.35, colour: [0.24, 0.10, 0.035], level: true },
  car: { racer: true, parts: [2.5], gap: 0, w: 1, h: 1, up: 0, colour: [0.25, 0.012, 0.015] },
};
const BOGIE = 0.36;                                                // the wheels of a part stand so far from its middle, as share of its length
const SOFT = 9;                                                    // 1/s: how fast a part takes a new height of the street
const CLOSED = 1, FRONT = 2, BACK = 3;                             // which end of a part has a driver's cab

export const vehicle = (name) => { const v = VEHICLES[name]; if (!v) throw new Error('No vehicle is called ' + name); return v; };
const P = [0, 0, 0], Q = [0, 0, 0], HEAD = [0, 0, 0];

// Place s metres along a line; the line goes straight on before its start.
export function along(line, s, out) {
  line.at(Math.max(0, s), out); if (s < 0) { out[0] += Math.sin(out.yaw) * s; out[2] -= Math.cos(out.yaw) * s; } return out;
}

export class Rival {
  constructor(rival) { this.rival = rival; this.v = vehicle(rival.vehicle); this.parts = this.v.parts.map((l) => ({ l, y: null, was: null })); }

  // Draws all parts with marks.put(...).  floor(x, y, z) is the height of the street there, or undefined.
  draw(marks, dt) {
    const { v, rival: { line, s } } = this; let front = s; const n = this.parts.length;
    this.parts.forEach((part, i) => {
      const mid = front - part.l / 2; front -= part.l + v.gap;
      const a = this.wheels(marks, line, mid + BOGIE * part.l, part, 'a', dt, P), b = this.wheels(marks, line, mid - BOGIE * part.l, part, 'b', dt, Q);
      const dx = a[0] - b[0], dy = a[1] - b[1], dz = a[2] - b[2], pos = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + v.up, (a[2] + b[2]) / 2];
      const cab = n > 1 && i === 0 ? FRONT : n > 1 && i === n - 1 ? BACK : CLOSED;
      marks.put(v.racer ? SHAPE.racer : SHAPE.car, pos, Math.atan2(dx, -dz), v.w, v.h, part.l, v.level ? 0 : Math.atan2(dy, Math.hypot(dx, dz)), v.colour, cab, v.kind ?? 0, part.was ?? pos);
      part.was = pos;
    });
  }

  wheels(marks, line, s, part, end, dt, out) {
    along(line, s, out); const at = s < 0 ? along(line, 0, HEAD) : out, y = marks.floor(at[0], at[1], at[2]);         // behind the start nobody knows the track: line 2 comes from below the head of the Chain Bridge there, and its deck lifted the tram
    const soft = part[end]; part[end] = y === undefined ? (soft === undefined ? 0 : damp(soft, 0, 1, dt)) : soft === undefined ? y - out[1] : damp(soft, y - out[1], SOFT, dt);          // only the difference to the map is smoothed
    out[1] += part[end]; return out;
  }
}
