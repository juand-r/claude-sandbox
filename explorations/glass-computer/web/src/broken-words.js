// The words about a chip with one broken gate beside a sound one: the question, the moments that have a name, and
// what the fault has done. All of it comes from the two chips and from the program. As in world-words.js.
import { duration as span } from "../../why/words.mjs";
import { CLOCK, TICK } from "./engine.js";
import { brief } from "./growth.js";
import { capital, count, hex } from "./words.js";
import { laterMoments, listed, nameOf, statement, wiresDiffer } from "./world-words.js";

const LONG_WAIT = 16;                                  // cycles before the first wrong value that are worth a word
const STILL = 2 * CLOCK;                               // a picture that has not changed for so long, while the other one did, stands still

/** What the two chips are called in a sentence, and beside a picture. */
export const CHIPS = { names: ["on the sound chip", "on the broken chip"], labels: ["sound chip", "broken chip"] };

/** gate: the thing of the inspector: { title, where }. now: the present cycle. first: the first cycle of the record. */
export function brokenQuestion({ value, from, pin }, { title, where }, now, first) {
  const output = pin ? `output ${pin}` : "output";
  const since = from === first ? "since the power went on" : now - from < TICK ? `for the last ${brief(now - from)}` : `for the last ${span(now - from)}`;
  return { what: `${title}. Part of: ${where}.`, if: `What if its ${output} had been stuck at ${value} ${since}?`, short: `What if the ${output} of this gate had been stuck at ${value} ${since}?` };
}

/** Why the broken chip has stopped, after "it": see reasonOf in broken.js. */
const REASONS = {
  program: ({ value }) => `went to address ${hex(value)}, where there is no program`,
  instruction: ({ value }) => `met ${hex(value, 8)}, which is no instruction`,
  address: ({ value }) => `wanted to use the memory at address ${hex(value)}, where that is not possible`,
  jump: ({ value }) => `wanted to go on at address ${hex(value)}, between two instructions`,
  end: () => "met an instruction that ends the program",
  nothing: ({ fault }) => (fault ? "took a good instruction for a mistake" : "stopped without a reason in the program"),
};
const CLASH = "two rows of the memory open at once, or one bit is pulled both ways. What a chip does then depends on its currents, and this simulation knows none";

/** As momentsOf in world-words.js. found: { firsts, variable }, from past.breakGate and decisive(). cell: name of the gate. */
export function brokenMoments({ program, change: { value, cell, from }, wireCount }, { firsts, variable }) {
  if (!firsts) return [];
  const { wire, instruction, stop, clash, variables, pixel } = firsts, out = [], place = { cell }, wait = wire.cycle - from;
  if (wire.cycle !== null) {
    out.push({
      id: "gate", lane: "wires", cycle: wire.cycle, title: "One gate", place, code: null,
      text: `${wait > LONG_WAIT ? `For ${brief(wait)} its output had to be ${value} in any case. ` : ""}Here it should be ${1 - value} and stays at ${value}. On the whole chip ${wiresDiffer(wire.wires, wireCount)}.`,
      short: `Here it should be ${1 - value}. ${capital(wiresDiffer(wire.wires, wireCount))}.`,
    });
  }
  // If one of them has stopped, that is a moment of its own.
  const parted = instruction && instruction.a !== null && instruction.b !== null ? instruction : null;
  out.push(...laterMoments({ program, names: CHIPS.names, alone: CHIPS.names, each: "chip" }, { instruction: parted, variable, variables, pixel }));
  if (stop) {
    const here = statement(program, stop.at), why = REASONS[stop.why](stop);
    out.push({ id: "stop", lane: "wires", cycle: stop.cycle + 1, title: "The broken chip stops", place: { pad: "halted" }, code: here && { line: here.line, text: here.text }, text: `It ${why}.`, short: `The broken chip stops: it ${why}.` });
  }
  if (clash) out.push({ id: "clash", lane: "wires", cycle: clash.cycle, title: "The simulation ends", place, code: null, text: `In this clock cycle ${CLASH}.`, short: "Here the simulation of the broken chip ends." });
  return out.sort((x, y) => x.cycle - y.cycle);
}

/** Which of the possible ends it is: { kind, title, text, short }.
 *  counts: what differs at `until`, see amounts() in bits.js. */
export function brokenEnd({ change: { value, from }, totals }, { firsts, until, counts }) {
  const { wire, read, stop, clash, tone, pixel, variables, moved } = firsts, after = (cycle) => `${brief(cycle - from)} after the gate broke`, end = (kind, title, text, short) => ({ kind, title, text, short });
  const now = `${count(counts.pixels)} pixels of ${count(totals.pixels)} and ${count(counts.memory)} bits of memory of ${count(totals.memory)} differ now.`;
  /** What was looked at, and how often. */
  const same = (what) => `Both chips were compared ${count(CLOCK / TICK)} times a second, ${count(Math.ceil((until - from) / TICK))} times in all, and ${what} always the same.`;
  if (clash) return end("clash", "What comes then, this page does not know", `${after(clash.cycle)}, ${CLASH}.`, "What comes then depends on currents, and this simulation knows none.");
  if (stop) return end("stop", "The broken chip has stopped", `${after(stop.cycle)} it ${REASONS[stop.why](stop)}. ${now}`, `The broken chip stopped after ${brief(stop.cycle - from)}. The sound one plays on.`);
  if (pixel) {
    const last = moved.b ?? from;
    if (moved.a - last > STILL) return end("still", "The picture stands still", `The program on the broken chip runs on, but its picture has not changed for ${span(until - last)}. ${now}`, "The program runs on, but the picture on the broken chip stands still.");
    return end("picture", "The game goes on, with another picture", `The first wrong pixel came ${after(pixel.cycle)}. ${now}`, `${brief(until - from)} later ${count(counts.pixels)} pixels differ.`);
  }
  if (variables.length) {
    return end("memory", "Only numbers in the memory", `${capital(listed(variables.map((v) => `\`${nameOf(v)}\``)))} began to differ ${after(variables[0].cycle)}. ${same("the picture was")} ${count(counts.memory)} bits of memory differ now.`, `${brief(until - from)} later ${count(counts.memory)} bits of memory differ, but no pixel does.`);
  }
  if (tone) return end("sound", "Only the sound", `The speaker gets another signal, for the first time ${after(tone.cycle)}. ${same("the picture was")}`, "Only the sound differs. The picture is the same.");
  if (read) return end("state", "Nothing that the game notices", `Some registers or flip-flops differ, for the first time ${after(read.cycle)}. ${same("the picture was")}`, "Some registers or flip-flops differ. The game does not notice.");
  if (wire.cycle !== null) return end("wires", "Only wires", `Now and then some wires differ, for the first time ${after(wire.cycle)}. ${same("registers and memory were")} The game does not notice.`, "Now and then some wires differ. The game does not notice.");
  if (wire.always) return end("nothing", "Nothing at all", `The output had to be ${value} in every one of these ${count(until - from)} clock cycles, so it made no difference that it was stuck.`, `The output had to be ${value} in every one of these ${count(until - from)} clock cycles. Nothing differs.`);
  return end("nothing", "Nothing that the game notices", `${same("registers and memory were")} Whether a wire differed for a moment while the program slept has not been worked out.`, "The game does not notice.");
}
