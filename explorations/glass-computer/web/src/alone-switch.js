// The switch "Compute every transistor", with the speed that is really reached. It stands in the panel "What is
// real here" (real.js). As long as it is on, a way back stands beside the clock. The work is done in alone.js.
import { Alone } from "./alone.js";
import { CLOCK } from "./engine.js";
import { el } from "./ui.js";
import { count, duration } from "./words.js";

const SAY = 0.5;                                 // seconds between two looks at the speed, so that it can be read

export function installAlone({ machine, ui }) {
  const alone = machine.alone = new Alone(machine), clock = document.getElementById("clock");
  const leave = el("button", { type: "button", id: "gates", textContent: "Back to full speed", hidden: true, onclick: () => turn(false) });
  let button = null, says = null, wait = 0, reached = null;
  clock.append(" ", leave);
  function turn(on) {
    alone.turn(on);
    leave.hidden = !on;
    ui.settle();
    wait = 0;
    button?.setAttribute("aria-checked", on);
  }
  const words = () => {
    const all = machine.waves ? `all ${count(machine.waves.transistors)} transistors` : "all transistors", speed = reached && `${count(Number(reached.toPrecision(2)))} clock cycles per second`;
    if (!alone.isOn) return `Then the page works out ${all} in every clock cycle and no gates, as fast as it can. The game becomes slow.${speed ? ` Here it reached ${speed}.` : ""}`;
    if (!alone.isReady) return "The transistors are being loaded.";
    if (machine.slow || machine.paused || !speed) return `The page works out ${all} in every clock cycle and no gates.`;
    return `${speed}, ${all} in each.${machine.rate < CLOCK ? "" : ` The chip would do ${count(CLOCK)}. One second of the game takes ${duration(CLOCK / reached)}.`}`;
  };
  return {
    get isOn() { return alone.isOn; },
    turn,
    /** The switch with its words. */
    control() {
      button = el("button", { type: "button", className: "switch", onclick: () => turn(!alone.isOn) }, el("i"), "Compute every transistor");
      button.setAttribute("role", "switch");
      button.setAttribute("aria-checked", alone.isOn);
      says = el("p", { className: "speed" });
      wait = 0;
      return el("div", { className: "alone" }, button, says);
    },
    frame(dt) {
      if (alone.isOn && !alone.begun && machine.waves) alone.begin();
      if ((wait -= dt) > 0) return;
      wait = SAY;
      if (alone.isRunning) reached = alone.speed ?? reached;
      if (says?.isConnected && says.textContent !== words()) says.textContent = words();
    },
  };
}
