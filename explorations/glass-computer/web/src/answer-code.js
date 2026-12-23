// A line of the program in the machine: which instructions carried it out, in which clock cycles,
// and which numbers were on the wires. So the numbers under a source line can be seen on the chip.
import { decode, number, REGISTER, Words } from "./words.js";

const BACK = 48;                                 // cycles; so far back we look for the first instruction of a line
const MOST = 8;                                  // instructions that are shown, the last ones

/** What an instruction does with its numbers: [the unit that works, the bus with the result, words]. */
function work(words, word, functions) {
  const d = decode(word("ir")), at = word("pc") >>> 2, to = (n) => functions.find(({ start }) => start === n)?.name;
  const target = at + d.imm / 4;
  switch (d.kind) {
    case "load": return ["loadalign", "loaded", `${number(word("loaded"))} from ${words.address(word("sum"))}`];
    case "store": return ["storealign", "storedata", `${number(d.f3 === 2 ? word("rs2") : word("rs2") & (d.f3 ? 0xFFFF : 0xFF))} into ${words.address(word("sum"))}`];
    case "branch": return ["compare", "taken", words.unit("compare")];
    case "jal": return ["target", "target", d.rd ? `calls ${to(target)}` : `goes to instruction ${target}`];
    case "jalr": return ["pc", "pc", "goes back"];
    case "system": return ["decode", "ir", words.unit("decode")];
    case "opimm": case "op":
      if (d.kind === "opimm" && d.f3 === 0 && (d.rs1 === 0 || d.imm === 0)) return ["result", "result", `${REGISTER[d.rd]} becomes ${number(word("result"))}`];
      if (d.f3 === 0) return ["adder", "sum", words.unit("adder")];
      if ((d.f3 & 3) === 1) return ["shifter", "result", words.unit("shifter")];
      if (d.f3 >= 4) return ["logic", "result", words.unit("logic")];
  }
  return ["result", "result", words.unit("result")];
}

/** The instructions of a step: [{ cycle, asm, text, unit, bus }, ...], the last one is the one that did it.
 *  Runs the engine of the page from a moment before, and puts everything back. */
export async function instructionsOf({ past, machine, places, program }, { kind, cycle, seen, stmt, pc }) {
  const { engine } = machine, { debug, asm } = program, end = kind === "key" ? seen : cycle, whose = kind === "key" ? null : stmt;
  if (pc === null) return [];
  const start = await past.state(Math.max(past.first, end - BACK)), saved = engine.save(), found = [];
  const word = (name) => engine.words[engine.busWord[name]], words = new Words({ word, engine, asleep: false }, places);
  engine.put(start);
  while (engine.cycle <= end) {
    engine.setKeys(past.keysAt(engine.cycle));
    engine.run(1);
    const at = word("pc") >>> 2, [unit, bus, text] = word("stall") & 1 ? [] : work(words, word, debug.functions);
    if (!unit || (found.length && debug.stmt[at] !== found.at(-1).stmt)) found.length = 0;
    if (unit) found.push({ cycle: engine.shown, asm: asm[at], text, unit, bus, stmt: debug.stmt[at] });
  }
  engine.restore(saved);
  if (whose !== null && found.at(-1)?.stmt !== whose) throw new Error(`In cycle ${end} the machine did not carry out the line of this step`);
  return found.slice(-MOST);
}
