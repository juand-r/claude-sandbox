// A chip with one broken gate, on the page: engine G in the variant of hw/forced.mjs, behind the interface of
// engine.js. The world with the broken gate lives here. The worker has its own, see broken.js.
import { BrokenChip } from "../../hw/forced.mjs";
import { loadForced } from "./data.js";
import { GateEngine } from "./engine.js";
import { standOn } from "./stopped.js";

/** build/gates_forced.wasm, compiled, and build/gates_forced.json. They are loaded when the first gate breaks. */
let files = null;
export const forcedFiles = () => (files ??= loadForced().then(({ wasm, gates }) => ({ wasm, module: new WebAssembly.Module(wasm), table: gates })));

export class BrokenEngine extends GateEngine {
  constructor({ module, table }, program) {
    const chip = new BrokenChip(module, table);
    super(chip.exports, table, program);
    Object.assign(this, { chip, isBroken: true, byGates: false, clashed: false });
  }
  /** Holds the output of a gate at a value from now on, and repairs all others. net: a number of build/netlist.json */
  hold(net, value) {
    const { chip } = this;
    chip.free();
    chip.hold(net, value);
    this.byGates = chip.counting.has(net);
  }
  put(state) { super.put(state); this.clashed = false; }
  /** Runs n cycles, also when the program has stopped. Fewer only if the gates get into a clash (hw/README.md). Then
   *  `clashed` is true, and the engine stands before the cycle in which that happens. */
  run(n) {
    const { chip, exports, cycle } = this;
    exports.g_no_clash();                              // settling may have seen the clash of a cycle that is not over
    let did = n > 0 ? exports.g_run(n) : 0;
    this.clashed = chip.clash;
    if (this.clashed) did--;
    this.cycle = cycle + did;
    if (did < n && !this.clashed) { standOn(this, n - did, this.byGates); did = n; }
    if (this.clashed) this.shown = this.cycle; else if (n > 0) this.shown = this.cycle - 1;
    return did;
  }
}
