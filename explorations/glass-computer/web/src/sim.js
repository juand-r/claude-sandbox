// Runs the machine at the chosen speed and turns its state into brightness.
//
// Fast: engine G runs many cycles per frame and is stopped at some points inside
// the frame. Every net shows its average over these samples. They are taken mostly
// while the machine is awake; the time asleep, when nothing moves, would only dim
// the picture. Averages stand still, but the machine does not. So one clock cycle of
// every frame, chosen at random, is looked at closely, and some of the nets that
// switched in it flash up. That is the glitter: a small sample of real changes.
//
// Slow (below SLOW cycles per second): engine T works out every single cycle as a
// list of timed events, and they are played one after the other. The time after
// the wave, when the chip only waits for the next clock edge, is left out.
import { CLOCK, TICK } from "./engine.js";
import { LINES, LINES_W, NO_NET, SHOWN, SHOWN_SHIFT } from "./data.js";

export const SLOW = 30;                   // cycles per second below which single cycles are played
const SLEEP_PACE = 4 * TICK;              // cycles per second at which the machine sleeps at least: four ticks
const WAVE_ONLY = 6;                      // cycles per second below which the waiting time is left out completely
const WAVE_SHARE = 0.82;                  // part of a cycle's playing time that the wave takes
const SAMPLES = 32;                       // most points inside a frame at which the nets are read
const FIRST_STRIDE = 5, STRIDE_GROWTH = 1.32;   // cycles between two samples while awake
const SETTLE = 0.045;                     // seconds; brightness follows the average with this delay
const SWITCH = 0.035;                     // the same in slow motion
const GLINT = 0.09, SLOW_GLINT = 0.45;    // seconds; how long a glint lasts
const GLITTER = 0.22;                     // share of the nets switching in the chosen cycle that flash up
const PHOSPHOR = 0.035;                   // seconds; a stripe goes out this slowly
const ROW_GLOW = 0.12;                    // seconds; how long a row of memory stays lit after it was read
const HOLD = 0.3;                         // seconds that labels keep a value while the machine runs fast
const SUPPLY = 0.35;                      // the supply is always high; shown half lit so that it does not drown the signals
const KINDS = SHOWN_SHIFT, INDEX = 2 ** SHOWN_SHIFT - 1;
const UNKNOWN = 2;                        // value of a net in engine T that is neither 0 nor 1

export class Machine {
  constructor(chip, engine, program) {
    Object.assign(this, { chip, engine, program, rate: CLOCK, paused: false, debt: 0, waves: null, wave: null, stepping: false, scale: 1, byHand: false });      // byHand: somebody else runs the engine (worlds.js), so the page shows what is on its wires and plays nothing
    const n = chip.nets.length, lines = LINES_W * chip.macros.length, bits = 32 * engine.ram.length;
    this.level = new Float32Array(n);           // brightness 0..1 of every net of the page
    this.spark = new Float32Array(n);           // glint 0..1
    this.goal = new Float32Array(n);            // slow motion: value the net has now
    this.lineLevel = new Float32Array(lines); this.lineSpark = new Float32Array(lines); this.lineGoal = new Float32Array(lines);
    this.bit = new Float32Array(bits); this.bitSpark = new Float32Array(bits); this.bitGoal = new Float32Array(bits);
    this.bytes = { nets: new Uint8Array(512 * Math.ceil(n / 256)), ram: new Uint8Array(2 * bits), lines: new Uint8Array(2 * lines) };
    // Nets whose value engine G knows, and where it keeps them.
    const known = chip.netG.flatMap((g, i) => (g ? [[i, g[0], g[1]]] : []));
    this.netId = Uint32Array.from(known, (k) => k[0]);
    this.netWord = Uint32Array.from(known, (k) => k[1]);
    this.netBit = Uint8Array.from(known, (k) => k[2]);
    this.ones = new Uint16Array(known.length);
    this.before = engine.words.slice();         // the words before the cycle that is looked at closely
    this.switched = new Uint32Array(engine.words.length);     // which bits changed in it
    this.calm = false;                          // true: no glitter
    this.held = engine.words.slice();           // the words that labels show
    this.heldFor = HOLD;                        // seconds since the labels got new values
    this.lineSum = new Uint16Array(lines);
    this.macroRow = Object.fromEntries(chip.macros.map((m, i) => [m.name, i]));
    this.irNets = new Set(chip.buses.get("ir").nets);
    this.keys = 0;
    this.waveLength = 25000;                    // picoseconds, follows the waves that are played
    this.level[1] = SUPPLY;
    this.goal[1] = 1;
  }

  // -- what the labels ask -------------------------------------------------------

  /** Is every cycle played as a wave? Not once the machine has halted: then there are no cycles any more. */
  get slow() { return this.rate < SLOW && !!this.waves && !this.engine.state.halted && !this.byHand; }
  /** Settled value of a bus in the cycle that is shown. */
  word(name) {
    const at = this.engine.busWord[name];
    if (at === undefined) throw new Error(`There is no bus "${name}"`);
    return this.held[at];
  }
  /** Value of a bus at this moment; in slow motion that may be halfway through a change. */
  wordNow(name) {
    if (!this.wave) return this.word(name);
    return this.chip.buses.get(name).nets.reduce((v, net, k) => (net !== NO_NET && this.goal[net] > 0.5 ? (v | (1 << k)) >>> 0 : v), 0);
  }
  /** Will the wave that is being played change one of these nets again? */
  settling(nets) {
    const { wave } = this;
    if (wave) for (let i = this.nextEvent; i < wave.count; i++) if (wave.what[i] >>> KINDS === SHOWN.net && nets.includes(wave.what[i] & INDEX)) return true;
    return false;
  }
  get asleep() { return (this.word("stall") & 1) !== 0; }
  /** Number of the instruction shown. */
  get instruction() { return this.word("pc") >>> 2; }
  netValue(net) { return this.slow ? this.goal[net] : this.level[net]; }

  // -- controls ------------------------------------------------------------------

  setKeys(bits) {
    this.keys = bits;
    this.past?.keys(this.engine.cycle, bits);
    this.engine.setKeys(bits);
    this.waves?.setKeys(bits);
  }
  /** Shows another moment: a state from engine.snapshot() or from the past (past.js). */
  show(state) {
    this.engine.put(state);
    this.keys = state.keys;
    this.waves?.setKeys(state.keys);
    this.held.set(this.engine.words);
    this.wave = null;
    this.synced = false;
    this.debt = 0;
  }
  step() { this.paused = false; this.stepping = true; }
  /** Runs up to n cycles and returns how many: not past the next key change of the
   *  recorded run that is being played (`recorded`, see demo.js). */
  run(n) {
    const step = Math.min(n, this.recorded?.room() ?? n);
    if (step) this.engine.run(step);
    this.recorded?.proceed();
    return step;
  }
  /** Goes on, without showing it, so far that the next cycle played in slow motion is one
   *  that passes `test`. test gets a function that gives the value of a bus. Looks at most
   *  `limit` cycles ahead, and not past the next recorded key. Returns whether there is one. */
  seek(test, limit) {
    const { engine } = this, saved = engine.save(), most = Math.min(limit, this.recorded?.room() ?? limit), word = (name) => engine.words[engine.busWord[name]];
    let found = 0;
    for (let n = 1; n <= most && !found && engine.run(1); n++) if (n > 2 && !(word("stall") & 1) && test(word)) found = n;
    engine.restore(saved);
    if (!found) return false;
    this.run(found - 2);                        // synchronise() runs one cycle, and then the next one is shown
    this.wave = null;
    this.synced = false;
    return true;
  }
  /** Another program, or the same one from the start. player: who has the keys, see past.js. */
  restart(program = this.program, player = "you") {
    this.past?.powerUp(player, program === this.program ? null : program);
    this.program = program;
    this.engine.load(program);
    this.setKeys(this.keys);
    this.wave = null;
    this.synced = false;
    this.heldFor = HOLD;
  }

  /** Run dt seconds of the viewer's time. */
  advance(dt) {
    if (!this.paused) this.byHand = false;
    if (this.slow) this.play(dt);
    else {
      this.wave = null;
      this.synced = false;
      this.runFast(dt);
    }
    this.pack();
  }

  // -- fast ------------------------------------------------------------------------

  runFast(dt) {
    const { engine, ones, netWord, netBit, lineSum, before, switched } = this, words = engine.words, stall = engine.busWord.stall;
    let left = 0;                               // clock cycles that may still run in this frame
    if (this.stepping) {
      this.wakeUp();
      left = 1;
      this.stepping = false; this.paused = true; this.heldFor = HOLD;
    } else if (!this.paused) left = this.debt + dt * this.rate;
    this.scale = this.rate / CLOCK;
    // Below real time nobody wants to wait for a chip that sleeps: its cycles pass faster.
    const nap = Math.min(1, this.rate / SLEEP_PACE);
    ones.fill(0); lineSum.fill(0); switched.fill(0);
    let points = 0, awake = 0, stride = FIRST_STRIDE, cost = 1;
    do {
      const asleep = words[stall] & 1;
      cost = asleep ? nap : 1;
      const most = Math.floor(left / cost), run = asleep ? TICK - (engine.state.time % TICK) : points < SAMPLES ? Math.ceil(stride) : most;
      left -= cost * this.run(Math.min(most, run));
      if (!asleep) stride *= STRIDE_GROWTH;
      // Each waking sample gets the same chance to be the one that is looked at closely.
      if (left >= 1 && !(words[stall] & 1) && Math.random() * ++awake < 1) {
        before.set(words);
        left -= this.run(1);
        for (let w = 0; w < words.length; w++) switched[w] = words[w] ^ before[w];
      }
      if (points++ < SAMPLES) {
        for (let i = 0; i < netWord.length; i++) ones[i] += (words[netWord[i]] >>> netBit[i]) & 1;
        this.countLines();
      }
      // Not the first sample: that is always the instruction that slept.
      if (!(words[stall] & 1) && this.heldFor >= HOLD && points % 5 === 4) { this.held.set(words); this.heldFor = 0; }
      cost = words[stall] & 1 ? nap : 1;
    } while (left >= cost && !engine.state.halted);
    this.debt = this.paused || engine.state.halted ? 0 : left;
    points = Math.min(points, SAMPLES);
    this.heldFor += dt;
    if (this.heldFor > 2 * HOLD || this.paused) this.held.set(words);        // asleep for long
    const follow = 1 - Math.exp(-dt / SETTLE), fade = Math.exp(-dt / GLINT), { level, spark, netId } = this;
    for (let i = 0; i < netId.length; i++) {
      const id = netId[i];
      level[id] += (ones[i] / points - level[id]) * follow;
      spark[id] = (switched[netWord[i]] >>> netBit[i]) & 1 && !this.calm && Math.random() < GLITTER ? 1 : spark[id] * fade;
    }
    this.followMemory(dt, points);
  }

  /** On to the next cycle in which the machine is awake. Only the counters move while it sleeps. */
  wakeUp() {
    const { engine } = this, { words } = engine, { stall } = engine.busWord;
    while (words[stall] & 1 && !engine.state.halted) for (let left = TICK - (engine.state.time % TICK); left > 0;) left -= this.run(left);
  }

  /** Row and column lines of the memory that is read in this cycle. */
  countLines() {
    const { engine, lineSum, macroRow } = this, w = engine.words, bus = engine.busWord, pc = (w[bus.pc] >>> 2) & 4095;
    const read = (name, row, word) => {
      const base = macroRow[name] * LINES_W;
      lineSum[base + row]++;
      for (let c = 0; c < 32; c++) lineSum[base + LINES.colA + c] += (word >>> c) & 1;
    };
    read(`rom${pc >> 8}`, pc & 255, engine.rom[pc]);
    if (!((w[bus.memread] | w[bus.memwrite]) & 1)) return;
    const a = w[bus.sum], area = a >>> 16;
    if (area === 1) read(`tab${(a >>> 10) & 1}`, (a >>> 2) & 255, engine.tables[(a >>> 2) & 511]);
    if (area !== 2) return;
    const base = macroRow.ram * LINES_W, row = (a >>> 5) & 255;
    lineSum[base + row]++;
    for (let c = 0; c < 256; c++) lineSum[base + ((engine.ram[row * 8 + (c >> 5)] >>> (c & 31)) & 1 ? LINES.colB : LINES.colA) + c]++;
  }

  followMemory(dt, points) {
    const { ram } = this.engine, { bit, bitSpark, lineLevel, lineSpark, lineSum, chip } = this;
    const off = 1 - Math.exp(-dt / PHOSPHOR), fade = Math.exp(-dt / GLINT), rowFade = Math.exp(-dt / ROW_GLOW), follow = 1 - Math.exp(-dt / SETTLE);
    for (let w = 0, i = 0; w < ram.length; w++) for (let k = 0, v = ram[w]; k < 32; k++, i++, v >>>= 1) {
      const on = v & 1;
      bitSpark[i] = Math.abs(on - bit[i]) > 0.9 ? 1 : bitSpark[i] * fade;
      bit[i] += (on - bit[i]) * (on ? 1 : off);
    }
    chip.macros.forEach((m, r) => {
      const base = r * LINES_W;
      for (let j = 0; j < 256; j++) lineLevel[base + j] = Math.max(lineLevel[base + j] * rowFade, Math.min(1, (lineSum[base + j] / points) * 6));
      // Column lines rest high. The one row that is on pulls some of them low.
      for (let c = LINES.colA; c < LINES.at; c++) lineLevel[base + c] += (1 - lineSum[base + c] / points - lineLevel[base + c]) * follow;
    });
    lineSpark.fill(0);
    for (const [net, at] of chip.macroPins) { lineLevel[at] = this.level[net]; lineSpark[at] = this.spark[net]; }
  }

  // -- slow motion --------------------------------------------------------------------

  play(dt) {
    if (!this.synced) this.synchronise();
    const period = 1 / this.rate;
    if (!this.wave && !this.paused) this.nextWave();
    const { wave } = this;
    if (wave && !this.paused) {
      // Close to SLOW the wave passes as fast as it really would at this rate; further
      // down it is stretched until it fills most of the cycle's playing time.
      const real = this.rate * 1e12 / CLOCK, filled = this.waveLength * this.rate / WAVE_SHARE;
      const t = Math.min(1, Math.max(0, Math.log(SLOW / this.rate) / Math.log(SLOW / WAVE_ONLY)));
      const speed = Math.exp(Math.log(real) * (1 - t) + Math.log(filled) * t);    // picoseconds per second
      this.scale = speed * 1e-12;
      this.wavePs += speed * dt;
      this.waveFor += dt;
      while (this.nextEvent < wave.count && wave.time[this.nextEvent] <= this.wavePs) this.apply(this.nextEvent++);
      if (this.wavePs >= wave.irSettled) this.held.set(this.engine.words);
      if (this.wavePs >= wave.end && this.waveFor >= period) {
        this.wave = null;
        if (this.stepping) { this.stepping = false; this.paused = true; }
      }
    }
    const follow = 1 - Math.exp(-dt / SWITCH), fade = Math.exp(-dt / SLOW_GLINT);
    const approach = (level, spark, goal) => { for (let i = 0; i < level.length; i++) { level[i] += (goal[i] - level[i]) * follow; spark[i] *= fade; } };
    approach(this.level, this.spark, this.goal);
    approach(this.lineLevel, this.lineSpark, this.lineGoal);
    approach(this.bit, this.bitSpark, this.bitGoal);
    this.level[1] = SUPPLY;
    for (const [net, at] of this.chip.macroPins) { this.lineLevel[at] = this.level[net]; this.lineSpark[at] = this.spark[net]; }
  }

  /** Let engine T take over the present state, on a cycle in which the machine is awake. */
  synchronise() {
    const { engine, waves } = this;
    let regs;
    do {
      // Only the counters move while the machine sleeps, so nothing is missed by going on to the tick.
      if (engine.words[engine.busWord.stall] & 1) for (let left = TICK - 1 - (engine.state.time % TICK); left > 0;) left -= this.run(left);
      regs = engine.regs.slice();
      this.run(1);
    } while (engine.words[engine.busWord.stall] & 1);
    waves.inject(engine.words, regs, engine.ram);
    waves.setKeys(this.keys);
    waves.eachValue((what, value) => this.put(what, value === UNKNOWN ? 0.5 : value, false));
    this.held.set(engine.words);
    this.synced = true;
  }

  nextWave() {
    const { engine, waves } = this;
    if (engine.words[engine.busWord.stall] & 1) this.synchronise();
    this.run(1);
    const wave = this.wave = waves.cycle(), different = waves.differences(engine.words);
    if (different.length) throw new Error(`The two simulators disagree in cycle ${engine.state.time + 1} about ${different.join(", ")}`);
    wave.irSettled = 0;
    for (let i = 0; i < wave.count; i++) if (wave.what[i] >>> KINDS === SHOWN.net && this.irNets.has(wave.what[i] & INDEX)) wave.irSettled = wave.time[i];
    this.waveLength = Math.max(this.waveLength * 0.97, wave.end);
    this.nextEvent = 0;
    this.wavePs = this.waveFor = 0;
  }

  apply(i) { this.put(this.wave.what[i], this.wave.value[i] === UNKNOWN ? 0.5 : this.wave.value[i], true); }

  put(what, value, glint) {
    const kind = what >>> KINDS, at = what & INDEX;
    const [goal, spark] = kind === SHOWN.net ? [this.goal, this.spark] : kind === SHOWN.line ? [this.lineGoal, this.lineSpark] : kind === SHOWN.bit ? [this.bitGoal, this.bitSpark] : [null];
    if (!goal) return;
    if (glint && goal[at] !== value) spark[at] = 1;
    goal[at] = value;
  }

  // -- to the graphics card ---------------------------------------------------------------

  pack() {
    const put = (bytes, level, spark) => { for (let i = 0; i < level.length; i++) { bytes[2 * i] = 255 * level[i]; bytes[2 * i + 1] = 255 * spark[i]; } };
    put(this.bytes.nets, this.level, this.spark);
    put(this.bytes.ram, this.bit, this.bitSpark);
    put(this.bytes.lines, this.lineLevel, this.lineSpark);
  }
}
