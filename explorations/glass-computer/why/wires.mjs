// Every net of the chip in one clock cycle, down to the nodes between two transistors.
//
//   const circuit = new Circuit({ netlist, gates, fets }, image);     the chip, transistor by transistor
//   const wires = new Wires(circuit, module);                         module: build/gates.wasm, compiled
//   wires.load(history.stateAt(cycle));
//   wires.value("adder.carry[5]")                                     0, 1 or FLOATING
//
// Engine G gives the value of every net between the gates. What lies inside the gates
// and inside the memory blocks is worked out here from the transistors, with one rule
// for all of them: a net has the value of the supply that pulls it harder. Which
// transistors there are stands in build/fets.json, which why/fets.py makes from
// hw/cells.py and hw/macros.py.
//
// All values are settled values: the clock is low, just before the rising edge that
// ends the cycle (docs/ARCHITECTURE.md, section 3). A memory cell that the cycle writes
// has its new value then. Registers and flip-flops still have their old one; `edge()`
// gives the values just after the rising edge.
//
// Runs in node and in a web worker.

import { RAM_BASE } from "../emu/machine.mjs";

export const GND = 0, VDD = 1;             // the first two nets; their numbers are also their values
export const FLOATING = 2;                 // a node inside a gate that is cut off and keeps an old charge
const ORDINARY = 3;                        // the greatest strength of a transistor

// The words of g_state, with the names of engine E and those of the flip-flops.
const STATE = [["pc", "pc"], ["time", "time"], ["toneP", "tone_p"], ["toneC", "tone_c"], ["spk", "spk"], ["k1", "k1"], ["k2", "k2"], ["halted", "halted"], ["fault", "fault"]];

// What a flip-flop and a latch still know just after the rising edge from the time before
// it (hw/cells.py). In the flip-flop n1 is the input D as it was, and n4 its opposite.
const REMEMBER = { dff: ["n1", "n4"], latch: ["Q", "QN"], regbit: [] };

/** "ram.q[3][17]" -> ["ram.q", 3, 17] */
const split = name => name.split("[").map((part, i) => i === 0 ? part : parseInt(part));

// ---------------------------------------------------------------- the transistors

/** The chip as a list of nets and transistors. The nets of build/netlist.json keep their
 *  numbers, the nets inside gates and memory blocks follow. It is the same for all cycles
 *  and worlds of one program: the program itself is made of transistors. */
export class Circuit {
  constructor({ netlist, gates, fets }, image) {
    Object.assign(this, { netlist, gates, types: fets.cells, image });
    const { cells, macros } = netlist;

    // Numbers of the nets. cellNet[k] is the first net inside cell k.
    let nets = netlist.nets.length, transistors = 0;
    this.cellNet = new Uint32Array(cells.length + 1);
    this.cellFet = new Uint32Array(cells.length + 1);
    cells.forEach(([name, type], k) => {
      if (!this.types[type]) throw new Error(`${name}: fets.json does not know the cell ${type}`);
      nets += this.types[type].nodes.length;
      transistors += this.types[type].fets.length;
      this.cellNet[k + 1] = nets;
      this.cellFet[k + 1] = transistors;
    });
    this.cellNet[0] = netlist.nets.length;

    // A block has lines for its rows and columns, and nets where they cross. first[base]
    // is the number of the net base[0]. Inside a block the transistors stand in the
    // order rows, columns, crossings.
    this.blocks = macros.map(({ name, kind, pins }) => {
      const { rows, cols, row, col, bit } = fets.blocks[kind], block = { name, kind, pins, rows, cols, row, col, bit, net: nets, fet: transistors, first: {} };
      for (const [part, count] of [[row, rows], [col, cols], [bit, rows * cols]]) {
        for (const base of part.nodes) {
          block.first[base] = nets;
          nets += count;
        }
      }
      block.words = kind === "rom" ? this.contents(name, rows) : null;
      block.colFet = block.fet + rows * row.fets.length;
      block.bitFet = block.colFet + cols * col.fets.length;
      const bits = block.words ? block.words.reduce((n, w) => n + ones(w), 0) : rows * cols;
      transistors = block.bitFet + bits * bit.fets.length;
      return block;
    });
    this.nets = nets;
    this.transistors = transistors;
    this.ram = this.blocks.find(b => b.kind === "ram");

    this.isP = new Uint8Array(transistors);
    this.strength = new Uint8Array(transistors);
    this.gate = new Uint32Array(transistors);
    this.source = new Uint32Array(transistors);
    this.drain = new Uint32Array(transistors);
    cells.forEach(([, type, pins], k) => {
      const part = this.types[type];
      this.place(this.cellFet[k], part, [GND, VDD, ...pins, ...part.nodes.map((_, i) => this.cellNet[k] + i)]);
    });
    this.blocks.forEach(block => this.placeBlock(block));
    this.findTouching();
    this.findStacks();
    this.findState();
    this.findClocked();
  }

  /** The words that a bank of the program memory or the table memory holds. */
  contents(name, rows) {
    const [, kind, bank] = /^(rom|tab)(\d+)$/.exec(name), words = kind === "rom" ? this.image.rom : this.image.tables;
    return Array.from({ length: rows }, (_, r) => words[bank * rows + r] ?? 0);
  }

  /** Puts down the transistors of a part; nets: for the numbers in the part, the nets of the chip. */
  place(at, { fets }, nets) {
    for (const [p, strength, gate, source, drain] of fets) {
      this.isP[at] = p;
      this.strength[at] = strength;
      this.gate[at] = nets[gate];
      this.source[at] = nets[source];
      this.drain[at] = nets[drain];
      at++;
    }
    return at;
  }

  placeBlock(block) {
    const { rows, cols, row, col, bit, pins, first, words } = block;
    const pin = name => {
      if (!(name in pins)) throw new Error(`${block.name} has no pin ${name}`);
      return pins[name];
    };
    let at = block.fet;
    for (let r = 0; r < rows; r++) at = this.place(at, row, [GND, VDD, ...row.at[r].map(pin), ...row.nodes.map(n => first[n] + r)]);
    for (let c = 0; c < cols; c++) at = this.place(at, col, [GND, VDD, ...col.at[c].map(pin), ...col.nodes.map(n => first[n] + c)]);
    const lines = bit.pins.map(n => [first[n], row.nodes.includes(n)]);       // the pins of a crossing are lines of its row and column
    const nets = [GND, VDD, ...bit.pins, ...bit.nodes];
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        if (words && (words[r] >>> c & 1) === 0) continue;                    // a zero is a gap
        lines.forEach(([line, ofRow], i) => { nets[2 + i] = line + (ofRow ? r : c); });
        bit.nodes.forEach((n, i) => { nets[2 + lines.length + i] = first[n] + r * cols + c; });
        at = this.place(at, bit, nets);
      }
    }
  }

  /** touch[touchFrom[n]] up to touchFrom[n + 1]: the transistors with source or drain on net n. */
  findTouching() {
    const { source, drain, nets, transistors } = this, from = new Uint32Array(nets + 1);
    for (let t = 0; t < transistors; t++) {
      from[source[t]]++;
      from[drain[t]]++;
    }
    from[GND] = from[VDD] = 0;                                                // nobody asks for these
    for (let n = 0, sum = 0; n <= nets; n++) [from[n], sum] = [sum, sum + from[n]];
    const next = from.slice(), touch = new Uint32Array(from[nets]);
    for (let t = 0; t < transistors; t++) {
      if (source[t] > VDD) touch[next[source[t]]++] = t;
      if (drain[t] > VDD) touch[next[drain[t]]++] = t;
    }
    Object.assign(this, { touchFrom: from, touch });
  }

  /** inStack[n] is 1 for the nodes between two transistors of a gate. They work no gate
   *  themselves, and only transistors of one kind touch them. */
  findStacks() {
    const { gate, isP, touchFrom, touch, nets, transistors } = this;
    this.inStack = new Uint8Array(nets).fill(1);
    for (let t = 0; t < transistors; t++) this.inStack[gate[t]] = 0;
    for (let n = 0; n < nets; n++) {
      for (let k = touchFrom[n]; k < touchFrom[n + 1]; k++) if (isP[touch[k]] !== isP[touch[touchFrom[n]]]) this.inStack[n] = 0;
    }
  }

  /** clocked: the nets that can change at the rising edge while everything else still
   *  stands still. These are the clock and its copies, and all that lies inside flip-flops,
   *  latches and register bits, with their outputs.
   *  canMove[n] is 1 for those of them that do not remember the time before the edge. */
  findClocked() {
    const { cells, ports } = this.netlist, copies = new Set([ports.clk]), done = new Set(), found = [ports.clk], remember = [];
    for (let size = 0; size !== copies.size;) {
      size = copies.size;
      cells.forEach(([, type, pins], k) => {
        const { inputs, outputs, seq } = this.types[type], out = pins.slice(inputs, inputs + outputs);
        if (done.has(k) || !pins.slice(0, inputs).some(n => copies.has(n))) return;
        done.add(k);
        for (let n = this.cellNet[k]; n < this.cellNet[k + 1]; n++) found.push(n);
        found.push(...out);
        if (seq === "") out.forEach(n => copies.add(n));
        else remember.push(...REMEMBER[seq].map(name => this.inCell(k, name)));
      });
    }
    this.clocked = Uint32Array.from(found);
    this.canMove = new Uint8Array(this.nets);
    for (const n of found) this.canMove[n] = 1;
    for (const n of remember) this.canMove[n] = 0;
  }

  /** A pin or a node of a cell: the number of the net. */
  inCell(cell, name) {
    const [cellName, type, nets] = this.netlist.cells[cell], { pins, nodes } = this.types[type];
    if (pins.includes(name)) return nets[pins.indexOf(name)];
    if (nodes.includes(name)) return this.cellNet[cell] + nodes.indexOf(name);
    throw new Error(`the ${type} ${cellName} has no ${name}`);
  }

  /** The nets that hold the state of the machine between two cycles.
   *    states      for every flip-flop { name, bit, q, qn }, named as in engine E
   *    registers   for every register bit { register, bit, q, qb, line }; line opens it for writing
   *    pads        for every input pad { name, net }
   *    holders     net -> the nets of its cell that hold each other in a circle
   *    openedBy    net of a register bit -> the line that opens it for writing
   *    dataIn      the nets that bring the value to a bit that is written: the bit lines of
   *                the registers and the data inputs of the RAM */
  findState() {
    this.states = [];
    this.registers = [];
    this.pads = Object.entries(this.netlist.ports).filter(([name]) => /^(clk|reset|key\[\d\])$/.test(name)).map(([name, net]) => ({ name, net }));
    this.holders = new Map();
    this.openedBy = new Map();
    this.dataIn = new Set(Object.entries(this.ram.pins).filter(([name]) => /^dn?\[/.test(name)).map(([, net]) => net));
    this.netlist.cells.forEach(([name, type, pins], cell) => {
      const { seq, nodes, inputs, outputs } = this.types[type], net = n => this.inCell(cell, n);
      if (seq === "") return;
      const circle = nodes.map(net).filter(n => !this.inStack[n]).concat(pins.slice(inputs, inputs + outputs));
      circle.forEach(n => this.holders.set(n, circle));
      if (seq === "dff") {
        const q = net("Q"), [bus, bit = 0] = split(this.netlist.nets[q]), state = STATE.find(([, n]) => n === bus);
        if (!state) throw new Error(`the flip-flop ${name} is not part of the state of the machine`);
        this.states.push({ name: state[0], bit, q, qn: net("QN") });
      } else if (seq === "regbit") {
        const [, register, bit] = /^regs\.x(\d+)\[(\d+)\]$/.exec(name);
        this.registers.push({ register: Number(register), bit: Number(bit), q: net("q"), qb: net("qb"), line: net("WL") });
        circle.forEach(n => this.openedBy.set(n, net("WL")));
        for (const line of ["W", "WN"]) this.dataIn.add(net(line));
      }
    });
    // The columns that share a line: net of the line -> [{ block, col }].
    this.columnsBehind = new Map();
    for (const block of this.blocks.filter(b => b.words)) {
      for (let col = 0; col < block.cols; col++) {
        const line = block.pins[`gbl[${col}]`];
        if (!this.columnsBehind.has(line)) this.columnsBehind.set(line, []);
        this.columnsBehind.get(line).push({ block, col });
      }
    }

    this.stateBits = new Map();
    for (const { name, net } of this.pads) this.stateBits.set(net, { kind: "pad", name });
    for (const { name, bit, q, qn } of this.states) [q, qn].forEach((net, i) => this.stateBits.set(net, { kind: "flipflop", name, bit, inverted: i === 1 }));
    for (const { register, bit, q, qb } of this.registers) [q, qb].forEach((net, i) => this.stateBits.set(net, { kind: "register", register, bit, inverted: i === 1 }));
    this.isState = new Uint8Array(this.nets);
    for (const net of this.stateBits.keys()) this.isState[net] = 1;
    for (const base of ["q", "qb"]) this.isState.fill(1, this.ram.first[base], this.ram.first[base] + this.ram.rows * this.ram.cols);
  }

  // ---------------------------------------------------------------- names and places

  /** Which bit of the state of the machine a net holds, or null if it holds none:
   *    { kind: "register", register, bit, inverted }
   *    { kind: "ram", address, bit, inverted }         bit 0 to 7 of the byte at the address
   *    { kind: "flipflop", name, bit, inverted }       name as in engine E: "pc", "k2", ...
   *    { kind: "pad", name }                           "clk", "reset", "key[3]"
   *  inverted: the net is the opposite of the bit. */
  bitAt(net) {
    if (this.stateBits.has(net)) return this.stateBits.get(net);
    const place = this.inBlock(net);
    if (place?.block !== this.ram || !["q", "qb"].includes(place.base)) return null;
    const at = place.row * this.ram.cols + place.col;
    return { kind: "ram", address: RAM_BASE + (at >>> 3), bit: at & 7, inverted: place.base === "qb" };
  }

  /** A net inside a memory block: { block, base, row, col } for block.base[row][col], with
   *  null for the number that it does not have. null for all other nets. */
  inBlock(net) {
    if (net < this.blocks[0].net) return null;
    const block = this.blocks.findLast(b => b.net <= net);
    const base = Object.keys(block.first).findLast(name => block.first[name] <= net), i = net - block.first[base];
    if (block.row.nodes.includes(base)) return { block, base, row: i, col: null };
    if (block.col.nodes.includes(base)) return { block, base, row: null, col: i };
    return { block, base, row: Math.floor(i / block.cols), col: i % block.cols };
  }

  /** The name of a net, as in docs/ARCHITECTURE.md, section 7.2. */
  name(net) {
    if (net < this.netlist.nets.length) return this.netlist.nets[net];
    const place = this.inBlock(net);
    if (place) return `${place.block.name}.${place.base}${[place.row, place.col].filter(i => i !== null).map(i => `[${i}]`).join("")}`;
    const cell = lastAtMost(this.cellNet, net), [name, type] = this.netlist.cells[cell];
    return `${name}.${this.types[type].nodes[net - this.cellNet[cell]]}`;
  }

  /** The number of a net. */
  net(name) {
    this.netNumber ??= new Map(this.netlist.nets.map((n, i) => [n, i]));
    this.cellNumber ??= new Map(this.netlist.cells.map(([n], i) => [n, i]));
    if (this.netNumber.has(name)) return this.netNumber.get(name);
    const [start, i, j] = split(name), dot = start.lastIndexOf("."), block = this.blocks.find(b => b.name === start.slice(0, dot));
    const first = block?.first[start.slice(dot + 1)];
    if (first !== undefined) return first + (j === undefined ? i : i * block.cols + j);
    // A cell name may contain dots and so may a node: "imm.sign11_n.Y.n1".
    for (let at = name.indexOf("."); at >= 0; at = name.indexOf(".", at + 1)) {
      const cell = this.cellNumber.get(name.slice(0, at));
      const node = cell === undefined ? -1 : this.types[this.netlist.cells[cell][1]].nodes.indexOf(name.slice(at + 1));
      if (node >= 0) return this.cellNet[cell] + node;
    }
    throw new Error(`there is no net ${name}`);
  }

  /** Where a transistor is: { cell, n }, the n-th transistor of a cell in the order of
   *  hw/cells.py, or { block, part, row, col, n } with part "row", "col" or "bit". */
  whereIs(fet) {
    if (fet < this.cellFet.at(-1)) {
      const cell = lastAtMost(this.cellFet, fet);
      return { cell, n: fet - this.cellFet[cell] };
    }
    const b = this.blocks.findLastIndex(x => x.fet <= fet), block = this.blocks[b];
    if (fet < block.colFet) return { block: b, part: "row", row: Math.floor((fet - block.fet) / block.row.fets.length), n: (fet - block.fet) % block.row.fets.length };
    if (fet < block.bitFet) return { block: b, part: "col", col: Math.floor((fet - block.colFet) / block.col.fets.length), n: (fet - block.colFet) % block.col.fets.length };
    if (block.words) return { block: b, part: "bit", row: this.gate[fet] - block.first.r, col: Math.max(this.source[fet], this.drain[fet]) - block.first.bl, n: 0 };
    const i = Math.floor((fet - block.bitFet) / block.bit.fets.length);
    return { block: b, part: "bit", row: Math.floor(i / block.cols), col: i % block.cols, n: (fet - block.bitFet) % block.bit.fets.length };
  }

  /** The storage node of a bit of the RAM. The bit counts from the lowest one of the byte
   *  at this address and may go on into the next ones: 0 to 31 is a word. */
  ramNet(address, bit) {
    const at = 8 * (address - RAM_BASE) + bit;
    if (!(at >= 0 && at < this.ram.rows * this.ram.cols)) throw new RangeError(`${address} is not an address in the RAM`);
    return this.ram.first.q + at;
  }
}

const ones = word => {
  let n = 0;
  for (; word; word &= word - 1) n++;
  return n;
};

/** Index of the last entry of a rising list that is not above x. */
function lastAtMost(list, x) {
  let low = 0, high = list.length;
  while (high - low > 1) {
    const middle = low + high >>> 1;
    if (list[middle] <= x) low = middle; else high = middle;
  }
  return low;
}

// ---------------------------------------------------------------- the values

/** The values of all nets in one cycle, with an engine G of its own to work them out. */
export class Wires {
  constructor(circuit, module) {
    this.circuit = circuit;
    const g = this.g = new WebAssembly.Instance(module, {}).exports;
    const words = (address, n) => new Uint32Array(g.memory.buffer, address, n);
    this.words = words(g.g_words(), circuit.gates.words);
    this.state = words(g.g_state(), STATE.length);
    this.regs = words(g.g_regs(), 16);
    this.ram = words(g.g_ram(), circuit.ram.rows * circuit.ram.cols / 32);
    words(g.g_rom(), 4096).set(circuit.image.rom);
    words(g.g_tables(), 512).set(circuit.image.tables);
    this.netWord = Uint32Array.from(circuit.gates.netWord);
    this.netBit = Uint8Array.from(circuit.gates.netBit);

    this.values = new Uint8Array(circuit.nets);          // the settled value of every net
    this.path = [];                                      // for pull()
    this.plan();
  }

  /** Which nets have to be worked out, in an order in which each comes after the gates
   *  that decide it. Only flip-flops and latches have loops inside: `loops` is gone
   *  through again until nothing changes. */
  plan() {
    const { circuit } = this, { cells } = circuit.netlist, inside = [], loops = [];
    const isState = new Set(circuit.registers.flatMap(({ q, qb }) => [q, qb]));
    cells.forEach(([, type], k) => {
      const list = ["dff", "latch"].includes(circuit.types[type].seq) ? loops : inside;
      for (let n = circuit.cellNet[k]; n < circuit.cellNet[k + 1]; n++) if (!isState.has(n)) list.push(n);
    });
    this.inside = Uint32Array.from(inside);
    this.loops = Uint32Array.from(loops);

    const { col } = circuit.ram, enable = col.at.map(pins => pins.find(p => p.startsWith("we")));
    this.writeEnable = enable.map(pin => circuit.ram.pins[pin]);         // of every column of the RAM
  }

  /** Takes the state of an engine E that is about to run a cycle, with its key pads and
   *  reset, and works out every net at the end of that cycle. */
  load(machine) {
    this.loadOutside(machine);
    this.settle();
    return this;
  }

  /** The same for the nets between the gates only, which engine G knows by itself. That
   *  takes a microsecond. They stand in `words`, and `values` does not change: net n of
   *  build/netlist.json is bit netBit[n] of word netWord[n]. */
  loadOutside(machine) {
    const { g } = this;
    this.cycle = machine.cycle;
    STATE.forEach(([name], i) => { this.state[i] = machine[name]; });
    this.regs.set(machine.regs);
    this.ram.set(machine.ram);
    g.g_set_reset(machine.reset);
    g.g_set_keys(machine.keys);
    g.g_settle();
  }

  /** The same for the state that stands in `state`, `regs` and `ram`. */
  settle() {
    const { circuit, values, words, netWord, netBit, ram } = this;
    this.g.g_settle();
    this.after = null;
    values[VDD] = 1;
    for (let n = VDD + 1; n < netWord.length; n++) values[n] = words[netWord[n]] >>> netBit[n] & 1;
    for (const { register, bit, q, qb } of circuit.registers) values[qb] = 1 - (values[q] = this.regs[register] >>> bit & 1);
    const { q, qb } = circuit.ram.first;
    for (let w = 0, i = 0; w < ram.length; w++) for (let k = 0, word = ram[w]; k < 32; k++, i++, word >>>= 1) values[qb + i] = 1 - (values[q + i] = word & 1);

    for (const n of this.inside) values[n] = this.solve(n);
    this.relax(this.loops);
    for (const block of circuit.blocks) {
      for (const base of block.row.nodes) for (let r = 0; r < block.rows; r++) values[block.first[base] + r] = this.solve(block.first[base] + r);
      if (block === circuit.ram) this.writeCells();
      for (const base of block.col.nodes) for (let c = 0; c < block.cols; c++) values[block.first[base] + c] = this.solve(block.first[base] + c);
    }
  }

  /** The RAM takes new bits while the clock is low: in the open row, the bit lines
   *  overpower the cells of the bytes that are written. */
  writeCells() {
    const { circuit: { ram: { first, rows, cols } }, values } = this;
    this.openRow = this.openRowOf(this.circuit.ram);
    if (this.openRow < 0) return;
    for (let c = 0; c < cols; c++) {
      const cell = this.openRow * cols + c;
      if (this.writes(c)) this.relax([first.blb + c, first.bl + c, first.qb + cell, first.q + cell]);
    }
  }

  /** The row of a memory block whose select line is high, or -1. */
  openRowOf({ kind, rows, first }) {
    const line = kind === "ram" ? first.wl : first.r;
    return this.values.subarray(line, line + rows).indexOf(1);
  }

  /** Does this cycle write the cells of this column of the RAM, in the open row? */
  writes(col) {
    return this.openRow >= 0 && this.values[this.writeEnable[col]] === 1;
  }

  /** Lines that a transistor joins in this cycle, so that each seems to hold the other. The
   *  one that comes earlier on the way of the signal stands first. null if this net is not
   *  one of them.
   *    [blb, bl, qb, q]     in a column of the RAM that is written: the bit lines and the cell
   *    [bl, gbl]            in a program or table memory that is read: a column, and the
   *                         line behind it that all banks share */
  joined(net) {
    const { circuit, openRow, values } = this, { ram } = circuit, place = circuit.inBlock(net);
    if (place?.block === ram) {
      const { base, row, col } = place, { first, cols } = ram;
      if (!(["bl", "blb"].includes(base) || ["q", "qb"].includes(base) && row === openRow) || !this.writes(col)) return null;
      const cell = openRow * cols + col;
      return [first.blb + col, first.bl + col, first.qb + cell, first.q + cell];
    }
    const columns = place === null ? circuit.columnsBehind.get(net) ?? [] : place.base === "bl" ? [place] : [];
    const open = columns.find(({ block }) => values[block.pins.en] === 1);
    return open ? [open.block.first.bl + open.col, open.block.pins[`gbl[${open.col}]`]] : null;
  }

  /** The values just after the rising edge that ends the cycle: the clock has risen, the
   *  flip-flops and the register that is written have taken their new values, and nothing
   *  else has moved yet. */
  edge() {
    if (this.after) return this.after;
    this.after = this.values.slice();
    const { netlist: { ports: { clk } }, clocked } = this.circuit;
    this.after[clk] = 1;
    this.relax(clocked.subarray(1), this.after);         // the first one is the clock itself
    return this.after;
  }

  /** Does the edge give this net a value of its own, so that it can differ from the one
   *  before? A register bit keeps the old one unless its line opens. */
  moves(net) {
    const line = this.circuit.openedBy.get(net);
    return this.circuit.canMove[net] === 1 && (line === undefined || this.edge()[line] === 1);
  }

  /** Works out these nets again and again until nothing changes. */
  relax(nets, values = this.values) {
    for (let changed = true; changed;) {
      changed = false;
      for (const n of nets) {
        const v = this.solve(n, values);
        if (v !== values[n]) {
          values[n] = v;
          changed = true;
        }
      }
    }
  }

  /** The value of a net by the rule of the transistors: the supply that pulls harder wins. */
  solve(net, values = this.values) {
    const low = this.pull(net, GND, values), high = this.pull(net, VDD, values);
    if (low !== high) return low > high ? 0 : 1;
    if (low === 0) return FLOATING;
    throw new Error(`cycle ${this.cycle}: gnd and vdd pull equally hard at ${this.circuit.name(net)}`);
  }

  /** How hard a supply pulls at a net: the strength of the best path of conducting
   *  transistors, which is that of its weakest transistor. 0 if there is no path. */
  pull(net, supply, values) {
    const { touchFrom, touch, gate, isP, strength, source, drain } = this.circuit, { path } = this;
    let best = 0;
    path.push(net);
    for (let k = touchFrom[net], end = touchFrom[net + 1]; k < end && best < ORDINARY; k++) {
      const t = touch[k];
      if (values[gate[t]] === isP[t] || strength[t] <= best) continue;       // off, or no help
      const other = source[t] === net ? drain[t] : source[t];
      const there = other === supply ? ORDINARY : other <= VDD || path.includes(other) ? 0 : this.pull(other, supply, values);
      best = Math.max(best, Math.min(strength[t], there));
    }
    path.pop();
    return best;
  }

  value(name) {
    return this.values[this.circuit.net(name)];
  }
}
