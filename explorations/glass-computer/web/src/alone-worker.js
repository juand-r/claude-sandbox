// The whole chip on engine T alone, in a worker: every transistor in every clock cycle, one cycle after
// the other, as fast as it goes. Page side: alone.js.
//
// Between two pieces of work the worker stands at the end of a clock cycle. `cycle` is the one that runs
// next. What it reports is read from the wires: the picture and the working memory, and all signals of the
// last cycle. The registers and flip-flops take their new values at the next clock edge, so they are read
// after one more cycle. If the page wants the machine to stand here, this cycle is then taken back, because
// the keys may change before it.
import { Switches } from "./engine.js";

const REGISTERS = 16, RAM_WORDS = 1536;
const LOOK = 16;                                 // cycles between two looks at the clock. Awake it is about 2 ms
const SLICE = 15;                                // milliseconds of work before the page gets a report
const LONGEST_DEBT = 0.05;                       // seconds; at a slow pace the machine does not catch up more than this
const REST = 4;                                  // milliseconds without work when the pace leaves nothing to do

let switches = null, nets = null, wordCount = 0;
let run = null;                                  // what the page wants, see `start` and `more`
let isWorking = false;

const gate = new MessageChannel(), waiting = [];
gate.port1.onmessage = () => waiting.shift()();
/** Lets messages in that have come meanwhile. */
const breathe = () => new Promise((go) => { waiting.push(go); gate.port2.postMessage(0); });
const rest = () => new Promise((go) => { setTimeout(go, REST); });

/** What is on the wires at the end of a cycle. */
const look = () => switches.read({ words: new Uint32Array(wordCount), regs: new Uint32Array(REGISTERS) });

const isAwake = () => !switches.e.t_value(nets.stall);
const step = (n) => { switches.run(n); run.cycle += n; };

/** One piece of work, and a report to the page. */
function work() {
  const began = performance.now();
  let found = false;
  if (run.toNext) do { step(1); found = isAwake(); } while (!found && run.cycle < run.until);
  else {
    do {
      const cost = isAwake() ? 1 : run.nap, n = Math.min(LOOK, run.until - run.cycle, Math.max(1, Math.ceil(run.owed / cost)));
      step(n);
      run.owed -= n * cost;
    } while (run.cycle < run.until && run.owed > 0 && performance.now() - began < SLICE);
    if (run.cycle === run.until - 1) step(1);      // else the cycle after the report would be the last
  }
  const isStop = found || run.cycle === run.until, { id, cycle, keys } = run, { words, regs: before } = look(), { ram } = switches.read({ ram: new Uint32Array(RAM_WORDS) }), kept = isStop && switches.values.slice();
  switches.run(1);
  const next = look(), flipflops = nets.flipflops.map((w) => next.words[w]);
  if (isStop) { switches.put(kept); run.until = cycle; } else run.cycle++;
  run.keys = [];
  postMessage({ id, cycle, words, before, ram, regs: next.regs, flipflops, keys, found }, [words, before, ram, next.regs, flipflops].map((a) => a.buffer));
}

async function go() {
  if (isWorking) return;
  isWorking = true;
  while (run && run.cycle < run.until) {
    const now = performance.now();
    run.owed = Math.min(run.owed + ((now - run.last) / 1000) * run.rate, Math.max(1, LONGEST_DEBT * run.rate));
    run.last = now;
    if (run.owed > 0) work();
    await (run.owed > 0 ? breathe() : rest());
  }
  isWorking = false;
}

const receive = {
  /** wasm, file, nets: see Switches in engine.js. */
  async begin(parts) {
    ({ nets } = parts);
    wordCount = 1 + nets.out.words.reduce((most, w, i) => (i % 3 === 1 ? Math.max(most, w) : most), 0);
    switches = await Switches.start(parts.wasm, parts.file, nets);
    postMessage({ ready: true });
  },
  /** The machine goes on from here. id: goes back with every report; cycle: the one that runs next; words,
   *  before, ram: the end of the one before, as inject() needs it; keys: on the pads from now on; until: the
   *  cycle before which it stops; rate and nap: cycles per second, and how much of a cycle one asleep counts;
   *  toNext: it stops after the next cycle that carries out an instruction. */
  start({ words, before, ram, keys, ...rest }) {
    switches.inject(words, before, ram);
    switches.setKeys(keys);
    run = { ...rest, keys: [], owed: 1, last: performance.now() };
    go();
  },
  more(change) { Object.assign(run, change); go(); },
  /** The pads change now. isNews: the page wants to know in which cycle that was. */
  keys({ bits, isNews }) { switches.setKeys(bits); if (isNews) run.keys.push([run.cycle, bits]); },
  stop() { run = null; },
};

onmessage = async ({ data }) => {
  const { kind, ...what } = data;
  try { await receive[kind](what); } catch (error) { postMessage({ error: { message: error.message, stack: error.stack } }); }
};
