// Which gates and transistors make a bit what it is (docs/WHY.md, section 6).
//
//   wires.load(history.stateAt(cycle));
//   const found = reasons(wires, [{ ram: 0x20000, bit: 5 }]);
//
// A net is high or low because a chain of conducting transistors connects it to one of
// the supplies, and because every chain that would pull as hard the other way is cut by a
// transistor that is off. The transistors are on or off because of the nets at their
// gates. These nets are the reasons. They have reasons of their own, and so on back to the
// ends: the state of the machine before this cycle, and the pads.
//
// The nets that are found are enough. With these ends the target comes out the same,
// whatever stands in the rest of the memory and the registers and whatever the other
// gates do. tests/why/gates.test.mjs proves this for every answer it asks for. They are
// few, but it is not proven that they are the fewest.
//
// Most of them would only distract a viewer, so three things are said about every net:
//
// quiet   A shared line, like a read line of the registers or a column of a memory, is high
//         because nobody pulls it low. That has one good reason, the bit that was chosen,
//         and many dull ones: all the others are not chosen. The dull ones, and what only
//         they need, are quiet.
// role    A bit that is written has a "value", which came over the data lines, and a "place":
//         that it went into this cell and no other, and that anything was written at all.
//         For a bit of a pixel about 970 nets decide the place, and about 70 the value. Most
//         of these 70 do both (tests/why/measure.mjs).
// fixed   It rests only on the program counter, reset, halted and the clock. So it is the
//         same every time when this instruction runs. The others depend on data.

import { VDD } from "./wires.mjs";

/** Finds the reasons for some bits in the cycle that `wires` holds. A target is one of
 *    { net }                    a net by number or name; with late: true just after the clock edge
 *    { ram: address, bit }      a bit of the RAM as the cycle leaves it, bit 0 to 31 from there on
 *    { register, bit }          a bit of a register as the cycle leaves it
 *    { flipflop, bit }          the same for "pc", "time", "toneP", "toneC", "spk", "k1", "k2",
 *                               "halted", "fault"
 *  A bit of the RAM or of a register that the cycle does not write is its own reason. Why
 *  it was not written is another question.
 *
 *  Returns
 *    nets    everything found, from the ends to the targets:
 *            { net, late, value, depth, quiet, role, fixed, needs, on, off, idle }
 *            late: the value just after the clock edge that ends the cycle, not before it
 *            depth: 0 for an end, else one more than the deepest net that this one needs
 *            role: "value", "place" or "both"; all is "value" if the target is not a cell that is written
 *            needs: its own reasons, as places in this list, the quiet ones last
 *            on: the transistors that conduct and hold it, as numbers in the circuit
 *            off: those that would pull the other way and are off
 *            idle: those that are off for a quiet reason
 *    ends    the bits of the state it all rests on: what circuit.bitAt says about them, with
 *            holds, the value of the bit, and places, where its nets are in the list: a bit
 *            has two, one the opposite of the other, and both may be needed
 *    cells   the logic cells that take part: { cell, on, off, depth, quiet, role, fixed },
 *            with the transistors by their place in the cell, in the order of hw/cells.py
 *    gaps    bits of the program or the tables that are zero, so that there is no
 *            transistor to pull: { block, row, col }
 *    targets where the targets are in the list of nets, in the order in which they were asked for
 */
export function reasons(wires, targets) {
  const search = new Search(wires);
  return search.answer(targets.map(t => search.target(t)));
}

const END = { on: [], off: [], idle: [], needs: [], quiet: [] };
const ROLES = ["", "value", "place", "both"], VALUE = 1, PLACE = 2;
const FIXED = ["clk", "reset", "pc", "halted"];               // ends that are the same whenever an instruction runs
const FIXED_PRICE = 2 ** -20;                                 // so small that even the whole chip costs less than one net with data

// A net has two values in a cycle, before and after the clock edge. So the search works
// with nodes: node n is net n with the clock low, node n + circuit.nets the same net just
// after the edge.
class Search {
  constructor(wires) {
    Object.assign(this, { wires, circuit: wires.circuit, late: wires.circuit.nets });
    this.ways = new Map();                 // node -> all ways to explain it
    this.prices = new Map();
  }

  value(node) {
    return node < this.late ? this.wires.values[node] : this.wires.edge()[node - this.late];
  }

  nameOf(node) {
    return node < this.late ? this.circuit.name(node) : `${this.circuit.name(node - this.late)} after the edge`;
  }

  /** The node of a net as a transistor sees it just after the edge: what the edge cannot
   *  move is as it was before. */
  seen(net, isLate) {
    return isLate && this.wires.moves(net) ? net + this.late : net;
  }

  target({ net, late = false, ram, register, flipflop, bit = 0 }) {
    const { circuit } = this;
    if (net !== undefined) return this.seen(typeof net === "string" ? circuit.net(net) : net, late);
    if (ram !== undefined) return circuit.ramNet(ram, bit);
    if (flipflop !== undefined) {
      const found = circuit.states.find(s => s.name === flipflop && s.bit === bit);
      if (!found) throw new RangeError(`there is no flip-flop for bit ${bit} of ${flipflop}`);
      return found.q + this.late;
    }
    const found = circuit.registers.find(r => r.register === register && r.bit === bit);
    if (!found) throw new RangeError(`there is no bit ${bit} in register ${register}`);
    return this.seen(found.q, true);
  }

  /** Does the search stop at this node? It holds a bit of the state, and the cycle does not
   *  write it: a cell of the RAM that is written is joined with its bit lines. */
  isEnd(node) {
    const { circuit, wires, late } = this;
    if (node >= late) return node - late === circuit.netlist.ports.clk;
    return circuit.isState[node] === 1 && wires.joined(node) === null;
  }

  // ---------------------------------------------------------------- one net

  /** All ways to explain a node: [{ on, off, idle, needs, quiet, gap }]. None of them goes
   *  round in a circle. */
  waysOf(node) {
    if (!this.ways.has(node)) {
      const circle = this.circle(node);
      if (this.isEnd(node)) this.ways.set(node, [END]);
      else if (circle) this.unwind(circle);
      else this.ways.set(node, this.explain(node, () => true));
      if (!this.ways.get(node)?.length) throw new Error(`cycle ${this.wires.cycle}: found no reason for ${this.nameOf(node)}`);
    }
    return this.ways.get(node);
  }

  /** The nodes that can hold each other, like the two sides of a latch, or null. */
  circle(node) {
    const { circuit, wires, late } = this;
    if (node >= late) return circuit.holders.get(node - late)?.map(n => this.seen(n, true)).filter(n => n >= late) ?? null;
    return wires.joined(node) ?? circuit.holders.get(node)?.filter(n => !circuit.isState[n]) ?? null;
  }

  /** Finds out in which order the nodes of a circle get their values from outside. Each may
   *  then have only earlier ones among its reasons. */
  unwind(circle) {
    for (const left = [...circle]; left.length > 0;) {
      let ways = [];
      const next = left.findIndex(node => (ways = this.explain(node, n => !left.includes(n))).length > 0);
      if (next < 0) throw new Error(`cycle ${this.wires.cycle}: nothing from outside holds ${left.map(n => this.nameOf(n)).join(", ")}`);
      this.ways.set(left[next], ways);
      left.splice(next, 1);
    }
  }

  /** All ways to explain a node by nodes that are known. */
  explain(node, known) {
    const isLate = node >= this.late, net = isLate ? node - this.late : node, value = this.value(node), found = [];
    for (const chain of this.chains(net, isLate, value, known)) {
      const cut = this.cut(net, isLate, value, known, chain);
      if (cut) found.push({ ...cut, on: chain.on, needs: [...chain.needs, ...cut.needs] });
    }
    return found;
  }

  /** The chains of conducting transistors from a net to its supply, or to another line that
   *  is known to have the same value. Chains with the same reasons count as one: a large
   *  gate has several equal transistors side by side. */
  chains(net, isLate, value, known) {
    const { touchFrom, touch, gate, source, drain, isP, strength, inStack } = this.circuit;
    const found = new Map(), on = [], needs = [], path = [];
    const add = pull => {
      const all = [...new Set(needs)].filter(n => n > VDD), key = all.toSorted((a, b) => a - b).join();
      if (!found.has(key)) found.set(key, { needs: all, on: [], strength: 0 });
      const chain = found.get(key);
      chain.on = [...new Set([...chain.on, ...on])];
      chain.strength = Math.max(chain.strength, pull);
    };
    const walk = (at, pull) => {
      path.push(at);
      for (let k = touchFrom[at]; k < touchFrom[at + 1]; k++) {
        const t = touch[k], other = source[t] === at ? drain[t] : source[t], g = this.seen(gate[t], isLate), neighbour = this.seen(other, isLate);
        if (this.value(g) === isP[t] || !known(g) || other === VDD - value || path.includes(other)) continue;
        const weakest = Math.min(pull, strength[t]);
        on.push(t);
        needs.push(g);
        if (other === value) {
          add(weakest);
        } else if (inStack[other]) {
          walk(other, weakest);
        } else if (this.value(neighbour) === value && known(neighbour)) {
          needs.push(neighbour);
          add(Math.min(weakest, this.held(other, isLate)));
          needs.pop();
        }
        on.pop();
        needs.pop();
      }
      path.pop();
    };
    walk(net, Infinity);
    return found.values();
  }

  /** How hard a net is held at its value. */
  held(net, isLate) {
    const values = isLate ? this.wires.edge() : this.wires.values;
    return this.wires.pull(net, values[net], values);
  }

  /** Finds transistors that are off and cut all ways from a net to the opposite supply that
   *  pull as hard as the chain. Returns { off, idle, needs, quiet, gap } with the reasons
   *  that come on top of those of the chain, or null if one of the ways cannot be cut with
   *  what is known. */
  cut(net, isLate, value, known, chain) {
    const { circuit: { touchFrom, touch, gate, source, drain, isP, strength, inStack } } = this;
    const has = n => n <= VDD || chain.needs.includes(n), path = [];

    const cutBehind = at => {
      const neighbour = this.seen(at, isLate);
      if (at <= VDD) return null;                                 // here is the opposite supply
      if (!inStack[at] && known(neighbour) && this.value(neighbour) === value) return { off: [], idle: [], needs: has(neighbour) ? [] : [neighbour], quiet: [] };
      return cutAll(at);
    };
    const cutAll = at => {
      const found = { off: [], idle: [], needs: [], quiet: [] }, beside = [];
      let connected = path.length > 0;                            // is somebody connected with this line?
      path.push(at);
      for (let k = touchFrom[at]; k < touchFrom[at + 1]; k++) {
        const t = touch[k], other = source[t] === at ? drain[t] : source[t], g = this.seen(gate[t], isLate);
        if (strength[t] < chain.strength || other === value || path.includes(other)) continue;
        const isOff = known(g) && this.value(g) === isP[t];
        if (isOff && has(g)) {
          found.off.push(t);
          continue;
        }
        const behind = cutBehind(other), isFree = behind !== null && behind.needs.length + behind.quiet.length === 0;
        if (isOff && !isFree) {                                   // the cut next to the line is the one that says "not chosen"
          beside.push([t, g]);
        } else if (behind === null) {
          path.pop();
          return null;
        } else {
          for (const list of ["off", "idle", "needs", "quiet"]) found[list].push(...behind[list]);
          connected ||= !isOff;
        }
      }
      path.pop();
      const gap = this.gapAt(at);
      if (gap) {
        found.gap = gap.place;
        if (!has(gap.line)) found.needs.push(gap.line);
      }
      const isQuiet = !inStack[at] && (connected || gap !== null);
      found[isQuiet ? "idle" : "off"].push(...beside.map(([t]) => t));
      found[isQuiet ? "quiet" : "needs"].push(...beside.map(([, g]) => g));
      return found;
    };

    const found = cutAll(net);
    if (found === null) return null;
    const needs = [...new Set(found.needs)];
    return { ...found, needs, quiet: [...new Set(found.quiet)].filter(n => !needs.includes(n)) };
  }

  /** In a program or table memory, a column that has no transistor in the open row:
   *  { line, place }, the line of this row and the place of the gap. Else null. */
  gapAt(net) {
    const { circuit, wires } = this, place = circuit.inBlock(net);
    if (!place?.block.words || place.base !== "bl") return null;
    const { block, col } = place, row = wires.openRowOf(block);
    return row < 0 || block.words[row] >>> col & 1 ? null : { line: block.first.r + row, place: { block: circuit.blocks.indexOf(block), row, col } };
  }

  // ---------------------------------------------------------------- all nets

  /** Chooses a way for every node that is needed: with as few nets as possible that depend
   *  on data, and then with few nets in all. So a chooser is explained by where it is
   *  switched to, and not by the chance that its other input had the same value. First come
   *  the good reasons, then the quiet ones, which use what is there already for free. In the
   *  end no good reason can be left out: the others would no longer decide the target,
   *  unless a quiet one became a good one in its place. */
  choose(targets) {
    const picked = new Map(), users = new Map();       // node -> its way, and how many chosen nodes need it
    this.pick(targets, way => way.needs, picked, users);
    const loud = new Set(users.keys());
    const quiet = [...loud].flatMap(node => picked.get(node).quiet);
    this.pick(quiet, way => way.needs.concat(way.quiet), picked, users);
    return { picked: new Map([...users.keys()].map(node => [node, picked.get(node)])), loud };
  }

  pick(targets, needsOf, picked, users) {
    const add = nodes => {                              // returns the price of what comes in
      let price = 0;
      for (const node of nodes) {
        const n = users.get(node) ?? 0;
        users.set(node, n + 1);
        if (n === 0) price += this.price(node) + add(needsOf(picked.get(node)));
      }
      return price;
    };
    const drop = nodes => {                             // and of what goes
      let price = 0;
      for (const node of nodes) {
        const n = users.get(node);
        if (n > 1) users.set(node, n - 1); else users.delete(node);
        if (n === 1) price += this.price(node) + drop(needsOf(picked.get(node)));
      }
      return price;
    };
    /** Gives these nodes the cheapest ways that are allowed. Returns false, and leaves all as
     *  it was, if that does not make the whole set cheaper. */
    const change = (nodes, isAllowed) => {
      const before = [];
      let gain = 0;
      for (const node of nodes) {
        if (!users.has(node)) continue;                 // it went together with another one
        const old = picked.get(node);
        gain += drop(needsOf(old));
        let best, least = Infinity;
        for (const way of this.waysOf(node).filter(isAllowed)) {
          const price = add(needsOf(way));
          drop(needsOf(way));
          if (price < least) [best, least] = [way, price];
        }
        picked.set(node, best);
        gain -= add(needsOf(best));
        before.push([node, old]);
      }
      if (gain > 0) return true;
      for (const [node, old] of before.reverse()) {
        drop(needsOf(picked.get(node)));
        picked.set(node, old);
        add(needsOf(old));
      }
      return false;
    };
    const order = this.firstGuess(targets, needsOf, picked, users), fixed = new Set(targets);
    add(targets);
    const open = order.filter(node => this.waysOf(node).length > 1);
    for (let better = true; better;) {
      better = false;
      for (const node of open) if (change([node], () => true)) better = true;
      // Two nodes may both hold on to a third one that neither needs. They have to let go together.
      const usersOf = new Map(order.map(node => [node, []]));
      for (const node of order) if (users.has(node)) for (const n of needsOf(picked.get(node))) usersOf.get(n)?.push(node);
      for (const [node, list] of usersOf) {
        const without = way => !needsOf(way).includes(node);
        if (list.length > 1 && !fixed.has(node) && list.every(user => this.waysOf(user).some(without)) && change(list, without)) better = true;
      }
    }
  }

  /** What a node costs: more if it can only be explained with data. */
  price(node) {
    if (!this.prices.has(node)) {
      const isFixed = this.isEnd(node) ? FIXED.includes(this.circuit.bitAt(node % this.late).name) : this.waysOf(node).some(({ needs }) => needs.every(n => this.price(n) === FIXED_PRICE));
      this.prices.set(node, isFixed ? FIXED_PRICE : 1 + FIXED_PRICE);
    }
    return this.prices.get(node);
  }

  /** Picks a way for every node that could be needed, and returns these nodes, each after
   *  all that it could need. The price of a node is shared by all that could use it. */
  firstGuess(targets, needsOf, picked, users) {
    const order = [], uses = new Map();
    const visit = node => {
      uses.set(node, (uses.get(node) ?? 0) + 1);
      if (uses.get(node) > 1 || users.has(node)) return;
      for (const n of new Set(this.waysOf(node).flatMap(needsOf))) visit(n);
      order.push(node);
    };
    targets.forEach(visit);
    const shares = new Map();
    for (const node of order) {
      let least = Infinity;
      for (const way of this.waysOf(node)) {
        const price = needsOf(way).reduce((sum, n) => sum + (shares.get(n) ?? 0), this.price(node));
        if (price < least) {
          least = price;
          picked.set(node, way);
        }
      }
      shares.set(node, least / uses.get(node));
    }
    return order;
  }

  answer(targets) {
    const { circuit, late } = this, { picked, loud } = this.choose(targets), depths = new Map();
    const depth = node => {
      if (!depths.has(node)) {
        const { needs, quiet } = picked.get(node);
        depths.set(node, Math.max(-1, ...needs.map(depth), ...quiet.map(depth)) + 1);
      }
      return depths.get(node);
    };
    const nodes = [...picked.keys()].sort((a, b) => depth(a) - depth(b)), place = new Map(nodes.map((node, i) => [node, i]));
    const needs = nodes.map(node => [...picked.get(node).needs, ...picked.get(node).quiet].map(n => place.get(n)));

    const bits = nodes.map((node, i) => needs[i].length === 0 ? circuit.bitAt(node % late) : null), fixed = [];
    needs.forEach((list, i) => { fixed[i] = bits[i] ? FIXED.includes(bits[i].name) : list.every(n => fixed[n]); });
    const roles = this.roles(nodes, needs, targets.map(t => place.get(t)));

    const nets = nodes.map((node, i) => {
      const { on, off, idle } = picked.get(node);
      return { net: node % late, late: node >= late, value: this.value(node), depth: depth(node), quiet: !loud.has(node), role: ROLES[roles[i]], fixed: fixed[i], needs: needs[i], on, off, idle };
    });
    const ends = new Map();
    bits.forEach((bit, i) => {
      if (bit === null) return;
      const { inverted, ...which } = bit, key = Object.values(which).join();
      if (!ends.has(key)) ends.set(key, { ...which, holds: inverted ? 1 - nets[i].value : nets[i].value, places: [] });
      ends.get(key).places.push(i);
    });
    return { nets, ends: [...ends.values()], cells: this.cells(nets, roles), gaps: [...picked.values()].filter(way => way.gap).map(way => way.gap), targets: targets.map(t => place.get(t)) };
  }

  /** What every net is needed for, seen from the targets. */
  roles(nodes, needs, targets) {
    const { circuit, late, wires } = this, roles = new Uint8Array(nodes.length);
    // The bits that are written, with the bit lines of the RAM: there the two roles part.
    const isWritten = nodes.map(node => node >= late ? circuit.openedBy.has(node - late) : wires.joined(node) !== null && circuit.inBlock(node)?.block === circuit.ram);
    for (const t of targets) roles[t] = isWritten[t] ? VALUE | PLACE : VALUE;
    for (let i = nodes.length - 1; i >= 0; i--) {
      for (const n of needs[i]) roles[n] |= !isWritten[i] || isWritten[n] ? roles[i] : circuit.dataIn.has(nodes[n] % late) ? VALUE : PLACE;
    }
    return roles;
  }

  /** The transistors of the nets, sorted by the logic cells they are in. */
  cells(nets, roles) {
    const cells = new Map();
    nets.forEach(({ on, off, idle, depth, quiet, fixed }, i) => {
      for (const [list, fets, isQuiet] of [["on", on, quiet], ["off", off, quiet], ["off", idle, true]]) {
        for (const fet of fets) {
          const { cell, n } = this.circuit.whereIs(fet);
          if (cell === undefined) continue;                       // it is in a memory block
          if (!cells.has(cell)) cells.set(cell, { cell, on: [], off: [], depth: 0, quiet: true, role: 0, fixed: true });
          const found = cells.get(cell);
          if (!found[list].includes(n)) found[list].push(n);
          found.depth = Math.max(found.depth, depth);
          found.quiet &&= isQuiet;
          found.role |= roles[i];
          found.fixed &&= fixed;
        }
      }
    });
    return [...cells.values()].map(c => ({ ...c, role: ROLES[c.role] }));
  }
}
