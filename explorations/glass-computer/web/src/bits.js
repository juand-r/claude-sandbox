// What differs between two states of the machine, bit by bit. Used by the page and by its worker.
import { SCREEN_BYTES } from "../../emu/machine.mjs";

/** The words of g_state in engine G, with the names of engine E. */
export const FLIPFLOPS = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"];
const REGISTERS = 16;
const PIXEL_BITS = 0x55555555;                         // the lower one of the two bits of every pixel

/** Number of ones in a word. */
export function ones(x) {
  x -= (x >>> 1) & 0x55555555;
  x = (x & 0x33333333) + ((x >>> 2) & 0x33333333);
  return Math.imul((x + (x >>> 4)) & 0x0F0F0F0F, 0x01010101) >>> 24;
}

/** How many bits of the registers and of the memory, and how many pixels, are different in two states. */
export function amounts(a, b, ramA = a.ram, ramB = b.ram) {
  const found = { registers: 0, memory: 0, pixels: 0 };
  for (let r = 1; r < REGISTERS; r++) found.registers += ones(a.regs[r] ^ b.regs[r]);
  for (let w = 0; w < ramA.length; w++) {
    const x = ramA[w] ^ ramB[w];
    if (!x) continue;
    found.memory += ones(x);
    if (4 * w < SCREEN_BYTES) found.pixels += ones((x | (x >>> 1)) & PIXEL_BITS);
  }
  return found;
}
