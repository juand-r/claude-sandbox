// Two worlds in slow motion. World a is played by the engine T of the page (sim.js), wave by wave.
// Here a second engine T plays the same clock cycle of world b, on the same time line, so that one
// can watch the difference spread from gate to gate inside one cycle.
import { LINES, LINES_W, SHOWN, SHOWN_SHIFT } from "./data.js";
import { ONLY_A, ONLY_B, SAME } from "./twin.js";

const INDEX = 2 ** SHOWN_SHIFT - 1;
const UNKNOWN = 2;                                     // value of a net in engine T that is neither 0 nor 1

export class TwinWaves {
  /** waves: a second WaveEngine. */
  constructor(twin, waves) {
    const { goal, lineGoal, bitGoal } = twin.machine;
    Object.assign(this, { twin, waves, standsAt: null, wave: null, playing: null, next: 0 });
    // What every net, line and memory cell of world b has now, as `goal`, `lineGoal` and `bitGoal` of the machine for world a.
    this.values = { nets: new Uint8Array(goal.length), lines: new Uint8Array(lineGoal.length), bits: new Uint8Array(bitGoal.length) };
    this.lists = { [SHOWN.net]: this.values.nets, [SHOWN.line]: this.values.lines, [SHOWN.bit]: this.values.bits };
  }

  /** Once per picture, after the machine. Returns whether a wave is being played. */
  frame() {
    const { machine } = this.twin, { wave } = machine;
    if (!wave) { this.playing = null; return false; }
    if (wave !== this.playing) this.begin(wave);
    const { count, time, what, value } = this.wave;
    while (this.next < count && time[this.next] <= machine.wavePs) this.set(what[this.next], value[this.next++]);
    return true;
  }

  /** World a has begun to play a cycle. World b has gone through it too, but only on engine G. */
  begin(wave) {
    const { twin: { other, kept, keysOfB }, waves } = this;
    if (!kept || kept.shown !== other.shown - 1) throw new Error(`Nothing is known about world b before cycle ${other.shown}`);
    if (this.standsAt !== kept.shown) {
      waves.inject(kept.words, kept.before, kept.ram);
      waves.eachValue((what, value) => this.set(what, value));
    }
    waves.setKeys(keysOfB(other.shown));
    this.wave = waves.cycle();
    const different = waves.differences(other.words);
    if (different.length) throw new Error(`The two simulators of the other world disagree in cycle ${other.shown} about ${different.join(", ")}`);
    this.standsAt = other.shown;
    // The clock falls when the longer one of the two waves is over, in both worlds at the same time.
    const fall = Math.max(wave.fall, this.wave.fall);
    for (const w of [wave, this.wave]) {
      const later = fall - w.fall;
      for (let i = 0; later && i < w.count; i++) if (w.time[i] >= w.fall) w.time[i] += later;
      w.fall = fall;
    }
    wave.end = Math.max(wave.end, ...[wave, this.wave].map(({ count, time }) => (count ? time[count - 1] : 0)));
    this.playing = wave;
    this.next = 0;
  }
  set(what, value) { const list = this.lists[what >>> SHOWN_SHIFT]; if (list) list[what & INDEX] = value; }

  /** What differs at this moment of the wave, into the arrays of twin.differ. */
  collect() {
    const { machine, differ, touched } = this.twin, { values } = this;
    const compare = (goal, own, out) => { for (let i = 0; i < out.length; i++) out[i] = goal[i] === own[i] || own[i] === UNKNOWN || goal[i] === 0.5 ? SAME : goal[i] > own[i] ? ONLY_A : ONLY_B; };
    compare(machine.goal, values.nets, differ.nets);
    compare(machine.lineGoal, values.lines, differ.lines);
    compare(machine.bitGoal, values.bits, differ.bits);
    // Inside the memories only the rows are marked, as at speed. If one world uses the RAM and the other does not,
    // all its 512 column lines differ, and nothing else could be seen beside them.
    machine.chip.macros.forEach((_, r) => differ.lines.fill(SAME, r * LINES_W + LINES.colA, (r + 1) * LINES_W));
    for (const [net, at] of machine.chip.macroPins) differ.lines[at] = differ.nets[net];
    touched.fill(1);                                   // twin.collect() looks at every word again
  }
  /** How many of the wires between the gates differ at this moment. */
  get wires() { const { machine: { netId }, differ: { nets } } = this.twin; let n = 0; for (const net of netId) if (nets[net] !== SAME) n++; return n; }
}
