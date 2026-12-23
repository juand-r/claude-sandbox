// What the screen should look like at every moment, worked out from the model of the rules
// (model.mjs) alone. Only the small pictures of squares and letters are taken from the program.
//
//   const pictureOf = painter(image);
//   pictureOf(model)          2304 numbers of 16 bits, 8 pixels each, like the screen of the machine

import { COLS, ENDED, PAUSED, ROWS, squaresOf, TITLE } from "./model.mjs";

const LINE = 16, SIDE = 8, TALL = 7;               // numbers in a line of the screen, lines per square, lines of a picture
const TEAL = 0x5555, AMBER = 0xAAAA, WHITE = 0xFFFF;
const EDGE = 0x0004;                               // one teal pixel right of the board
const PANEL = 11, LAST = 15;                       // the columns beside the frame
const IN_THE_MIDDLE = 3;                           // the column where words in the frame begin
const SIGNS = "0123456789ABCEGILMNPRSTUVX";        // the order of the pictures. O looks like 0

const NAME = [
  "### ### #  # ### ###",
  "# # # # ## # #   #  ",
  "### ### #### ##  ###",
  "#   # # # ## #     #",
  "#   # # #  # ### ###",
];
const NAME_LEFT = 4, NAME_TOP = 32, SMALL = 6;     // pixels
const isAmber = x => x >= 4 && x < 7 || x >= 13 && x < 16;           // the letters A and E

export function painter(image) {
  const tables = new Uint16Array(new Uint32Array(image.tables).buffer);
  const table = name => {
    const { addr, count } = image.debug.tables.find(t => t.name === name), first = (addr - 0x10000) / 2;
    return tables.subarray(first, first + count);
  };
  const looks = table("looks"), letters = table("letters"), small = table("small");
  const bytes = new Uint8Array(tables.buffer), heapAt = image.debug.tables.find(t => t.name === "heap");
  const heap = bytes.subarray(heapAt.addr - 0x10000, heapAt.addr - 0x10000 + heapAt.count);

  return model => {
    const screen = new Uint16Array(LINE * SIDE * ROWS);
    const put = (x, y, pictures, number, colour = WHITE) => {
      for (let i = 0; i < TALL; i++) screen[(y * SIDE + i) * LINE + x] = pictures[number * TALL + i] & colour;
    };
    const word = (x, y, text, colour) => [...text].forEach((sign, i) => put(x + i, y, letters, SIGNS.indexOf(sign.replace("O", "0")), colour));
    const entry = (y, text, value) => {
      word(PANEL, y, text, TEAL);
      [...String(value)].reverse().forEach((digit, i) => put(LAST - i, y + 1, letters, Number(digit)));
    };
    /** Empties so many rows of the frame and draws a line at the top and the bottom. */
    const plate = (first, last) => {
      for (let y = first * SIDE; y < (last + 1) * SIDE; y++) {
        const isLine = y === first * SIDE || y === (last + 1) * SIDE - 2;
        for (let x = 0; x < COLS; x++) screen[y * LINE + x] = isLine ? TEAL : 0;
      }
    };

    if (model.isStarting) return screen;           // everything is dark for one tick
    if (model.mode === TITLE) {
      const pixels = new Uint8Array(LINE * SIDE * NAME.length * SMALL);
      NAME.forEach((line, row) => [...line].forEach((sign, x) => {
        if (sign !== "#") return;
        for (let i = 0; i < SMALL - 1; i++) {
          for (let k = 0; k < SMALL - 1; k++) {
            pixels[(row * SMALL + i) * LINE * SIDE + NAME_LEFT + x * SMALL + k] = small[(isAmber(x) ? SMALL - 1 : 0) + i] >> 2 * k & 3;
          }
        }
      }));
      pixels.forEach((value, i) => { screen[NAME_TOP * LINE + (i >> 3)] |= value << 2 * (i & 7); });
      word(3, 10, "PRESS", WHITE);
      word(9, 10, "START", AMBER);
      for (let i = 0; i < heap.length; i += 3) {
        const kind = heap[i + 2] >> 2;
        for (const [x, y] of squaresOf(kind, heap[i + 2] & 3)) put(heap[i] + x, heap[i + 1] + y, looks, kind + 1);
      }
      return screen;
    }

    model.shown.forEach((row, y) => row.forEach((pane, x) => put(x, y, looks, pane)));
    if (model.flash === 0 && model.mode !== ENDED) for (const [x, y] of model.squares()) put(x, y, looks, model.kind + 1);
    for (let i = 0; i < SIDE * ROWS; i++) screen[i * LINE + COLS] = EDGE;
    word(PANEL, 1, "NEXT", TEAL);
    for (const [x, y] of squaresOf(model.next_kind, 0)) put(PANEL + x, 2 + y, looks, model.next_kind + 1);
    entry(6, "SCORE", model.score);
    entry(9, "LINES", model.lines);
    entry(12, "LEVEL", model.level);
    if (model.best > 0 || model.mode === ENDED) entry(15, "BEST", model.best);
    if (model.mode === PAUSED) {
      plate(7, 9);
      word(IN_THE_MIDDLE, 8, "PAUSE", AMBER);
    }
    if (model.mode === ENDED) {
      plate(5, 11);
      word(IN_THE_MIDDLE, 6, "GAME", WHITE);
      word(IN_THE_MIDDLE, 7, "OVER", WHITE);
      word(IN_THE_MIDDLE, 9, "PRESS", TEAL);
      word(IN_THE_MIDDLE, 10, "START", AMBER);
    }
    return screen;
  };
}
