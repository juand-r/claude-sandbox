// "Compute every transistor": the whole chip on engine T alone. The switch for it is in alone-switch.js.
//
// Usually engine G, made of gates, runs the chip at speed, and engine T, made of switches, plays the slow
// motion. When this is switched on, engine T runs the chip at every speed, in a worker of its own
// (alone-worker.js). Engine G then computes nothing: its memory only holds what the worker has read from the
// wires, for the picture and the labels. Engine E goes on comparing (past.js).
//
// The page is always a little behind the worker, and what the page shows is the truth. When the machine stops or
// goes to another moment, everything that the worker has done since is forgotten. It begins again from there.
import { readingOfT } from "./engine.js";
import { startWorker } from "./past.js";

const WATCHED = 3;                               // seconds over which the speed is measured: several ticks

export class Alone {
  /** worker: for the tests. */
  constructor(machine, worker = null) {
    Object.assign(this, { machine, worker, isOn: false, isReady: false, isRunning: false, number: 0, reports: [], wish: {}, ways: [], unsaid: null });
  }
  /** Does engine T run the chip now? Not beside a second world: both worlds are computed by the same engine. */
  get rules() { return this.isOn && this.isReady && !this.machine.recorded?.isTwin && !this.machine.engine.state.halted; }

  /** The switch. */
  turn(on) {
    this.isOn = on;
    if (!on) this.stop(); else if (!this.begun && this.machine.waves) this.begin();
  }
  /** Loads the transistors in the worker. The engine for slow motion has them already. */
  begin() {
    const { machine: { waves, chip, engine } } = this;
    this.begun = true;
    this.worker ??= startWorker("alone");
    this.worker.onmessage = ({ data }) => this.receive(data);
    this.worker.onerror = (event) => { throw new Error(`The worker with engine T has stopped: ${event.message ?? "it could not be loaded"}`); };
    const file = waves.file, nets = { ...waves.nets, ...readingOfT(waves.nets, chip, engine.busWord) };
    this.worker.postMessage({ kind: "begin", wasm: waves.wasm, file, nets }, [file]);
  }
  receive({ ready, error, ...report }) {
    if (error) throw Object.assign(new Error(error.message), { stack: error.stack });
    if (ready) this.isReady = true; else if (this.isRunning && report.id === this.number) this.reports.push(report);
  }

  // -- what the machine asks (sim.js) ----------------------------------------------------

  /** The machine shall run on, as far as `until`. Can be called for every picture. */
  goOn({ until, rate, nap, toNext }) {
    const { machine, wish } = this, { engine } = machine;
    if (this.isRunning) {
      if (until === wish.until && rate === wish.rate) return;
      this.wish = { until, rate };
      this.worker.postMessage({ kind: "more", until, rate, nap });
      return;
    }
    Object.assign(this, { isRunning: true, wish: { until, rate }, reports: [], ways: [] });
    this.number++;
    this.worker.postMessage({ kind: "start", id: this.number, cycle: engine.cycle, words: engine.words, before: engine.before, ram: engine.ram, keys: machine.keys, until, rate, nap, toNext });
  }
  /** What has come since the last picture, oldest first. */
  take() {
    const { reports, ways } = this, now = performance.now();
    this.reports = [];
    if (reports.some(({ keys }) => keys.at(-1)?.[1] === this.unsaid)) this.unsaid = null;
    if (reports.length) ways.push([now, reports.at(-1).cycle]);
    while (ways.length > 2 && now - ways[1][0] > 1000 * WATCHED) ways.shift();
    return reports;
  }
  /** Changes the pads. isNews: the change belongs into the record. In which cycle it was comes with the next report. */
  keys(bits, isNews) {
    if (isNews) this.unsaid = bits;
    this.worker.postMessage({ kind: "keys", bits, isNews });
  }
  /** The machine stands, where the page is. */
  stop() {
    if (!this.isRunning) return;
    const { machine, unsaid } = this;
    Object.assign(this, { isRunning: false, reports: [], unsaid: null });
    this.worker.postMessage({ kind: "stop" });
    if (unsaid !== null) machine.past?.keys(machine.engine.cycle, unsaid);
  }
  /** Clock cycles per second in the last seconds, or null. */
  get speed() {
    const { ways } = this, [from, to] = [ways[0], ways.at(-1)];
    return ways.length > 1 && to[0] - from[0] > 300 ? (1000 * (to[1] - from[1])) / (to[0] - from[0]) : null;
  }
}
