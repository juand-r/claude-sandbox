// The past of the machine, as the page sees it. The work is done in past-worker.js.
//
//   const past = Past.start({ program, netlist, gates, fets, wasm });
//   past.follow(engine)                      after every frame that went on: the worker follows and compares
//   past.presses                             every key press of this run, known without asking
//   const story = await past.story(cycle, { x, y });
//   const check = await past.check(story, story.steps[1]);
//
// Every question returns a promise with a method cancel(). A cancelled question is
// rejected with Cancelled, so whoever waits for it can stop. Cycles are counted from
// power-up; the state "in cycle n" is the state before cycle n.
import { FIRST_CYCLE, presses } from "../../why/history.mjs";

/** The answer to a question that was taken back. */
export class Cancelled extends Error {
  constructor() { super("This question was taken back"); this.name = "Cancelled"; }
}
/** For the end of a chain of promises: a question taken back is no mistake. */
export const unlessCancelled = (error) => { if (!(error instanceof Cancelled)) throw error; };

/** Starts a worker: "past" or "alone". The published page is one file: there the text of the worker stands in the
 *  page, with everything it imports. It is no module then, because a page opened from a file cannot start one. */
export function startWorker(name) {
  const text = globalThis.GLASS_WORKERS?.[name];
  return text ? new Worker(URL.createObjectURL(new Blob([text], { type: "text/javascript" }))) : new Worker(new URL(`./${name}-worker.js`, import.meta.url), { type: "module" });
}

export class Past {
  /** program: the compiled program; netlist, gates, fets, wasm: build/netlist.json, gates.json,
   *  fets.json and the bytes of gates.wasm. */
  static start({ program, netlist, gates, fets, wasm }, worker = startWorker("past")) {
    const past = new Past(worker);
    past.ask("begin", { program, parts: { netlist, gates, fets, wasm } });
    past.powerUp();
    return past;
  }

  constructor(worker) {
    Object.assign(this, { worker, count: 0, open: new Map(), compared: { cycles: 0, times: 0, differences: 0, first: null } });
    worker.onmessage = ({ data }) => this.receive(data);
    worker.onerror = (event) => this.fail(new Error(`The worker for the past has stopped: ${event.message ?? "it could not be loaded"}`));
  }

  receive({ id, result, error, progress, cancelled }) {
    const question = this.open.get(id);
    if (!question) return;                        // taken back meanwhile
    if (progress) return question.onProgress(progress);
    this.open.delete(id);
    if (cancelled) question.reject(new Cancelled());
    else if (error) question.reject(Object.assign(new Error(error.message), { stack: error.stack }));
    else question.resolve(result);
  }
  fail(error) { for (const { reject } of this.open.values()) reject(error); this.open.clear(); }

  /** One question to the worker. */
  ask(kind, args = {}, { onProgress = () => {}, transfer = [] } = {}) {
    const id = ++this.count;
    const promise = new Promise((resolve, reject) => { this.open.set(id, { resolve, reject, onProgress }); });
    this.worker.postMessage({ ...args, id, kind }, transfer);
    promise.cancel = () => {
      if (!this.open.has(id)) return;
      this.open.get(id).reject(new Cancelled());
      this.open.delete(id);
      this.worker.postMessage({ id, kind: "cancel" });
    };
    return promise;
  }

  // ---- the record. It is kept on the page too, so that nothing has to wait for it

  /** Power on: a new run begins. player: who has the keys, "you" or a name. program: if it is
   *  another one than before. */
  powerUp(player = "you", program = null) {
    this.keyEvents = [];                         // [[cycle, bits], ...], as in why/history.mjs
    this.players = [[0, player]];                // [[cycle, name], ...]: who has the keys from this cycle on
    this.now = FIRST_CYCLE;                      // the cycle that runs next in the present
    this.sent = 0;                               // so many of the key events are known to the worker
    this.newPlayers = false;
    this.known = null;
    this.ask("powerUp", { player, program });
  }
  /** The pads have changed before this cycle. */
  keys(cycle, bits) {
    const { keyEvents } = this;
    if (bits === (keyEvents.at(-1)?.[1] ?? 0)) return;
    if (keyEvents.at(-1)?.[0] === cycle) { keyEvents.pop(); this.sent = Math.min(this.sent, keyEvents.length); }
    keyEvents.push([cycle, bits]);
    this.known = null;
  }
  /** Somebody else has the keys from now on. */
  hand(player) {
    if (this.players.at(-1)[1] === player) return;
    this.players.push([this.now, player]);
    this.newPlayers = true;
  }
  /** The first cycle of the record, and the pads in any cycle since. */
  get first() { return FIRST_CYCLE; }
  keysAt(cycle) { return this.keyEvents.findLast(([at]) => at <= cycle)?.[1] ?? 0; }
  playerOf(press) { return this.players.findLast(([cycle]) => cycle <= press.down)?.[1] ?? "you"; }
  /** Every press of a single key, oldest first: { index, key, down, up }, see why/history.mjs. */
  get presses() { return (this.known ??= presses(this)); }

  /** The engine has gone on: the worker follows, and compares. While the page shows an earlier
   *  moment, there is nothing new. */
  follow(engine) {
    if (engine.cycle < this.now || (engine.cycle === this.now && this.sent === this.keyEvents.length)) return;
    this.now = engine.cycle;
    const state = engine.take();
    this.ask("follow", { keys: this.keyEvents.slice(this.sent), cycle: this.now, state, players: this.newPlayers ? this.players : null }, { transfer: [state.buffer] }).then((compared) => { this.compared = compared; });
    this.sent = this.keyEvents.length;
    this.newPlayers = false;
  }
  /** What came after this cycle is forgotten. */
  cut(cycle) {
    this.now = cycle;
    this.keyEvents = this.keyEvents.filter(([at]) => at < cycle);
    this.players = this.players.filter(([at], i) => i === 0 || at < cycle);
    this.sent = this.keyEvents.length;
    this.known = null;
    return this.ask("cut", { cycle });
  }

  // ---- questions

  /** The state in a cycle, for engine.put(). */
  state(cycle) { return this.ask("state", { cycle }); }
  /** The last cycle before this one in which an instruction was carried out: { cycle, state }, or
   *  null at the beginning. While the machine sleeps, it carries out none. */
  before(cycle) { return this.ask("before", { cycle }); }
  /** Why does a pixel or a variable look as it does in a cycle? subject: { x, y } or
   *  { name, index }. A story as in why/README.md. */
  story(cycle, subject) { return this.ask("story", { cycle, subject }); }
  /** What would be without this step of a story? See checkStep in why/check.mjs. */
  check(story, step) {
    const branch = [story, ...story.branches].findIndex(({ steps }) => steps.includes(step));
    if (branch < 0) throw new Error("This step is not part of the story");
    return this.ask("check", { story: story.id, at: [branch - 1, [story, ...story.branches][branch].steps.indexOf(step)] });
  }
  /** The way of the key press through the gates, see why/chain.mjs. Takes about a second.
   *  branch: the number of a side line of the story; -1 is the main line. */
  chain(story, branch = -1) { return this.ask("chain", { story: story.id, branch }); }
  /** Which press is each pixel due to? See why/causemap.mjs. onProgress({ done, total, owner }) */
  causes(cycle, onProgress) { return this.ask("causes", { cycle }, { onProgress }); }
  /** Two worlds: this run, and the same with a press taken out or with another key in its place. */
  async split(press, instead = null) { return new Split(this, await this.ask("split", { change: { press, instead } })); }
  /** Two chips: the one of this run, and one on which the output of a gate is held at a value from a cycle on, see broken.js.
   *  net: a number of build/netlist.json. forced: { wasm, table }, see forcedFiles() in broken-engine.js. */
  async breakGate({ net, value, from }, { wasm, table }) {
    if (!this.hasForced) { this.hasForced = true; this.ask("forced", { wasm, table }); }
    return new Split(this, await this.ask("split", { change: { net, value, from } }));
  }
}

/** Two worlds, see why/worlds.mjs and broken.js. World a is what happened. */
class Split {
  constructor(past, { id, from, until, change }) { Object.assign(this, { past, id, from, until, change }); }
  ask(kind, args) { return this.past.ask(kind, { ...args, split: this.id }); }
  firsts() { return this.ask("firsts"); }
  curve(origin) { return this.ask("curve", { origin }); }
  reunion() { return this.ask("reunion"); }
  tick(cycle) { return this.ask("tick", { cycle }); }
  /** Both worlds in a cycle: { a, b, keys, screens }. a and b are states for engine.put(). */
  both(cycle) { return this.ask("both", { cycle }); }
  /** Makes world b the run of the page, up to a cycle. Returns its state for engine.put(). */
  async adopt(cycle) {
    const { state, keyEvents } = await this.ask("adopt", { cycle }), { past } = this;
    Object.assign(past, { keyEvents, now: cycle, sent: keyEvents.length, known: null });
    past.players = past.players.filter(([at], i) => i === 0 || at < cycle);
    return state;
  }
  forget() { this.ask("forget"); }
}
