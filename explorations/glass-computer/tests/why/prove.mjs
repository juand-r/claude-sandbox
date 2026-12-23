// Checks an answer of why/gates.mjs with nothing but the rule of the transistors.
import assert from "node:assert/strict";
import { GND, VDD } from "../../why/wires.mjs";

/** A net of an answer does not follow from those before it. */
export class NotForced extends Error {}

/** Shows for every net of an answer, from the ends on, that it must have its value because
 *  of the nets before it, whatever the values of all nets that are not in the answer. Nets
 *  with `missing` set are treated as not in it. */
export function prove(wires, { nets }) {
  const { circuit } = wires, { touchFrom, touch, gate, source, drain, isP, strength } = circuit;
  const known = new Map();                                    // "net" or "net'" (after the edge) -> { value, strength }
  const key = (net, late) => late && wires.moves(net) ? `${net}'` : `${net}`;
  nets.forEach(({ net, late, value, depth, needs, missing }, i) => {
    if (missing) return;
    const name = `${circuit.name(net)}${late ? " after the edge" : ""}`;
    if (needs.length === 0) {
      if (!circuit.bitAt(net)) throw new NotForced(`${name} is an end, but holds no bit of the state`);
      known.set(key(net, late), { value, strength: 3 });
      return;
    }
    assert.ok(needs.every(n => n < i && nets[n].depth < depth), `${name} needs something that comes later`);
    // Is a transistor on? null if that is not known.
    const isOn = t => {
      const v = gate[t] <= VDD ? gate[t] : known.get(key(gate[t], late))?.value;
      return v === undefined ? null : v !== isP[t];
    };
    // The hardest pull towards a supply: isSure counts only transistors that are on for
    // certain, otherwise all that could be on. A line that is known hides what is behind it.
    const pull = (at, side, isSure, path) => {
      let best = 0;
      for (let k = touchFrom[at]; k < touchFrom[at + 1]; k++) {
        const t = touch[k], on = isOn(t), other = source[t] === at ? drain[t] : source[t];
        if (on === false || on === null && isSure || path.includes(other)) continue;
        const line = known.get(key(other, late));
        const there = other === GND || other === VDD ? (other === side ? 3 : 0) : line ? (line.value === side ? line.strength : 0) : pull(other, side, isSure, [...path, other]);
        best = Math.max(best, Math.min(strength[t], there));
      }
      return best;
    };
    const sure = pull(net, value, true, [net]), against = pull(net, 1 - value, false, [net]);
    if (sure <= against) throw new NotForced(`cycle ${wires.cycle}: ${name} = ${value} does not follow: pulled ${sure}, against it up to ${against}`);
    known.set(key(net, late), { value, strength: sure });
  });
}
