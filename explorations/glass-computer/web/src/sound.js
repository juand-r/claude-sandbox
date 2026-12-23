// The speaker: a square wave with the frequency that the tone generator of the chip
// has now. It is silent until the viewer switches it on.
import { CLOCK } from "./engine.js";

const VOLUME = 0.05, SOFT = 0.004;              // SOFT: seconds of fading, against clicks
const LOWEST = 30, HIGHEST = 9000;              // Hz that are worth playing

export class Speaker {
  constructor() { this.on = false; this.context = null; }

  /** On or off. Call this from a click or key press, or the browser keeps it silent. Returns whether it is on. */
  toggle() { this.on = !this.on; this.wake(); return this.on; }
  wake() {
    if (!this.on) return;
    if (!this.context) {
      const context = this.context = new AudioContext();
      this.wave = new OscillatorNode(context, { type: "square", frequency: 440 });
      this.gain = new GainNode(context, { gain: 0 });
      const filter = new BiquadFilterNode(context, { type: "lowpass", frequency: 5200 });    // a small speaker, not a bare edge
      this.wave.connect(this.gain).connect(filter).connect(context.destination);
      this.wave.start();
    }
    if (this.context.state === "suspended") this.context.resume();
  }

  /** tone: the TONE register (half period in cycles, minus one). rate: cycles per second now. */
  follow(tone, rate) {
    if (!this.context) return;
    const pitch = rate / 2 / (tone + 1), on = tone > 0 && this.on && rate > CLOCK / 8 && pitch > LOWEST && pitch < HIGHEST;
    const now = this.context.currentTime;
    if (on) this.wave.frequency.setValueAtTime(pitch, now);
    this.gain.gain.setTargetAtTime(on ? VOLUME : 0, now, SOFT);
  }
}
