// Plays the game with scripted keys and puts pictures of its screen on a sheet.
//
//   node tests/game/play.mjs OUT.png WORD...
//
// The words are carried out from left to right:
//   left right down turn drop start     press a key for 2 ticks, let go for 2
//   left*20                             hold it for 20 ticks
//   left+down*5                         two keys at once
//   40                                  wait 40 ticks
//   shot                                put the screen on the sheet
// For example: node tests/game/play.mjs /tmp/a.png shot start 5 left left turn drop shot
//
// The class Player is also what the tests use.

import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { crc32 as checksum, deflateSync } from "node:zlib";
import { decode, Machine, RAM_BASE, TICK_CYCLES } from "../../emu/machine.mjs";
import { compile } from "../../lang/pane.mjs";

export const GAME = join(import.meta.dirname, "..", "..", "game", "blocks.pane");
export const KEY = { left: 1, right: 2, down: 4, turn: 8, drop: 16, start: 32 };
export const WIDTH = 128, HEIGHT = 144;
const TOO_LONG = 64 * TICK_CYCLES;                 // cycles. A program that works for a second never sleeps again

export function compileGame(options = {}, file = GAME) {
  return compile(readFileSync(file, "utf8"), { name: "blocks", ...options });
}

/** The machine with the game in it. Time goes on in rounds: the program wakes up at a
 *  tick, does its work and sleeps again. Between two calls it always sleeps. */
export class Player {
  constructor(image) {
    this.image = image;
    this.machine = new Machine(image);
    this.sleeps = image.rom.map(word => decode(word)?.name === "wfi");
    this.places = new Map(image.debug.globals.map(g => [g.name, g]));
    this.reset();
  }

  /** Power on, and on to the first sleep. */
  reset() {
    const { machine } = this;
    machine.powerUp();
    machine.setReset(1);
    machine.run(2);
    machine.setReset(0);
    this.work();
  }

  /** Runs until the program stands at sleep(). Returns the cycles that took. */
  work() {
    const { machine } = this, from = machine.time;
    while (!this.sleeps[machine.pc >>> 2]) {
      machine.run(1);
      if (machine.halted) {
        const line = this.image.debug.line[machine.pc >>> 2];
        throw new Error(`the machine stopped in line ${line}: ${this.image.debug.source.split("\n")[line - 1]}`);
      }
      if (machine.time - from >>> 0 > TOO_LONG) throw new Error("the program has not gone to sleep for a second");
    }
    return machine.time - from >>> 0;
  }

  /** One round with these keys down. Returns the cycles of work. */
  round(keys = 0) {
    const { machine } = this;
    machine.setKeys(keys);
    machine.run(TICK_CYCLES - machine.time % TICK_CYCLES);         // up to and with the tick
    return this.work();
  }

  rounds(n, keys = 0) {
    for (let i = 0; i < n; i++) this.round(keys);
  }

  /** A variable of the program, or an array as a list of numbers. */
  get(name) {
    const place = this.places.get(name);
    if (!place) throw new Error(`the program has no variable ${name}`);
    const { machine } = this, offset = place.addr - RAM_BASE;
    const view = { 1: machine.ram8, 2: machine.ram16, 4: machine.ramS32 }[place.elem].subarray(offset / place.elem, offset / place.elem + place.count);
    return place.array ? Array.from(view) : view[0];
  }

  /** Puts a value into a variable or an array element, for tests that need a special moment. */
  set(name, value, index = 0) {
    const { addr, elem } = this.places.get(name), { machine } = this;
    ({ 1: machine.ram8, 2: machine.ram16, 4: machine.ramS32 })[elem][(addr - RAM_BASE) / elem + index] = value;
  }

  /** The picture: one number per pixel, 0 dark, 1 teal, 2 amber, 3 both. */
  screen() {
    const pixels = new Uint8Array(WIDTH * HEIGHT), { ram } = this.machine;
    for (let i = 0; i < pixels.length; i++) pixels[i] = ram[i >> 4] >>> 2 * (i & 15) & 3;
    return pixels;
  }
}

// ------------------------------------------------------------------- pictures

const COLOURS = [[18, 20, 24], [70, 200, 190], [240, 160, 60], [250, 240, 215]];      // dark, teal, amber, white
const PAPER = [52, 54, 60];            // between the screens
const MARGIN = 6;                      // pixels of the screen, around every screen

/** Several screens side by side as a PNG file, every pixel of a screen `zoom` pixels wide. */
export function sheet(screens, { columns = screens.length, zoom = 4 } = {}) {
  const across = Math.min(columns, screens.length), down = Math.ceil(screens.length / columns);
  const w = across * (WIDTH + MARGIN) + MARGIN, h = down * (HEIGHT + MARGIN) + MARGIN;
  const colourAt = (x, y) => {
    const column = Math.floor((x - MARGIN) / (WIDTH + MARGIN)), row = Math.floor((y - MARGIN) / (HEIGHT + MARGIN));
    const px = x - MARGIN - column * (WIDTH + MARGIN), py = y - MARGIN - row * (HEIGHT + MARGIN);
    const screen = x < MARGIN || y < MARGIN || px >= WIDTH || py >= HEIGHT ? undefined : screens[row * columns + column];
    return screen ? COLOURS[screen[py * WIDTH + px]] : PAPER;
  };
  return png(w * zoom, h * zoom, (x, y) => colourAt(Math.floor(x / zoom), Math.floor(y / zoom)));
}

/** A PNG file (W3C, Portable Network Graphics, third edition): 8 bit RGB, no filters. */
export function png(width, height, colourAt) {
  const rows = Buffer.alloc(height * (1 + 3 * width));
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) rows.set(colourAt(x, y), y * (1 + 3 * width) + 1 + 3 * x);
  }
  const chunk = (type, data) => {
    const body = Buffer.concat([Buffer.from(type, "latin1"), data]), length = Buffer.alloc(4), sum = Buffer.alloc(4);
    length.writeUInt32BE(data.length);
    sum.writeUInt32BE(checksum(body));
    return Buffer.concat([length, body, sum]);
  };
  const header = Buffer.alloc(13);
  header.writeUInt32BE(width, 0);
  header.writeUInt32BE(height, 4);
  header.set([8, 2, 0, 0, 0], 8);                                  // 8 bits, RGB, the only methods there are, not interlaced
  return Buffer.concat([Buffer.from("\x89PNG\r\n\x1a\n", "latin1"), chunk("IHDR", header), chunk("IDAT", deflateSync(rows)), chunk("IEND", Buffer.alloc(0))]);
}

/** Carries out the words of the command line and returns the screens. */
export function script(player, words) {
  const shots = [];
  for (const word of words) {
    if (word === "shot") {
      shots.push(player.screen());
    } else if (/^\d+$/.test(word)) {
      player.rounds(Number(word));
    } else {
      const [names, ticks = "2"] = word.split("*");
      const keys = names.split("+").reduce((sum, name) => {
        if (!(name in KEY)) throw new Error(`"${word}" is not a key, a number or "shot"`);
        return sum | KEY[name];
      }, 0);
      player.rounds(Number(ticks), keys);
      player.rounds(2);
    }
  }
  return shots;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [out, ...words] = process.argv.slice(2);
  if (!out || words.length === 0) throw new Error("usage: node tests/game/play.mjs OUT.png WORD...");
  const shots = script(new Player(compileGame()), words);
  writeFileSync(out, sheet(shots));
  console.log(`${out}: ${shots.length} pictures`);
}
