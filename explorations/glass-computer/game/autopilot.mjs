// The demo player: it plays the game by pressing keys, like a person who plays well.
//
//   const player = new Autopilot(image, { seed: 7 });      image: build/blocks.json
//   machine.setKeys(player.keys(machine.ram));             once per tick, before the tick
//
// It sees what a person sees, but it reads it from the memory of the machine: the mode, the
// board, the falling piece and the next one. It never changes anything there. It has two
// hands. The left one moves the piece and pushes it down, the right one turns it, drops it
// and presses start. The same seed and the same machine always give the same keys. No
// dependencies, for node and the browser.

// ------------------------------------------------------------------ the game

const LEFT = 1, RIGHT = 2, DOWN = 4, TURN = 8, DROP = 16, START = 32;       // docs/ARCHITECTURE.md, section 2
const RAM_BASE = 0x20000, TABLE_BASE = 0x10000;
const COLS = 10, ROWS = 18, KINDS = 7, TURNS = 4, FIELD = 4;                // a piece lies in a field of 4 x 4 squares
const FULL = 2 ** COLS - 1;                                                 // a row of the board, one bit per square
const TITLE = 0, PLAYING = 1, PAUSED = 2, OVER = 3;                         // values of mode

// ---------------------------------------------------------------- the player

/** What the player is like. Times are in ticks (64 in a second), from the shortest to the
 *  longest. Chances lie between 0 and 1. game/record.mjs makes other players from this one. */
export const HABITS = {
  look: [13, 32],        // looks at a new piece before it presses a key
  press: [4, 7],         // a short press, 62 to 109 milliseconds
  pause: [4, 9],         // between two presses of the same hand
  check: [3, 14],        // before a piece that is above its place is sent down
  patience: [40, 110],   // watches a piece fall by itself, then helps after all
  start: [112, 144],     // looks at the title or at the end of a game, about two seconds
  hold: 0.6,             // holds left or right when the piece has to go three squares or more
  late: 0.25,            // lets go of a held key one square too late, and goes back
  slip: 0.03,            // presses a key once too often, and goes back
  astray: 0,             // begins in the wrong direction
  overturn: 0.04,        // turns the piece once too often, and goes on turning
  doubt: 0.1,            // begins with its second choice, and thinks better of it
  drop: 0.5,             // sends a piece down at once,
  push: 0.3,             // or pushes it softly; if neither, it watches it fall
  ahead: true,           // also thinks of the next piece
  mood: 0.6,             // how much chance there is in the choice of a place
};

/** What the player likes and dislikes about a board. It could clear every line at once and
 *  keep the board nearly empty. That is safe but dull. So it dislikes a board with few
 *  squares, and lines cleared one at a time. */
const TASTE = {
  lines: [0, -8, 2, 8, 30],       // clearing so many lines at once
  few: 1, enough: 56,             // for every square that is missing to 56, about a third of the board
  hole: 8,                        // an empty square with something above it
  rowEdge: 1.2, columnEdge: 1.5,  // a change between filled and empty, along the rows and the columns
  gap: 1,                         // columns lower than both neighbours; the deepest one may be
  deep: 6,                        // so many rows deep for nothing: it waits for the long piece
  high: 0.6, safe: 10,            // the square of the rows above row 10
};
const LOST = -1e6;                // the piece does not fit under the edge of the board

const HOLD_FROM = 3;              // squares
const LONGEST_HOLD = 128;         // ticks. Nobody holds a key for longer than two seconds
const SLOWEST_FALL = 48;          // ticks for one row, until it has seen a piece fall
const HURRY = 160;                // a piece that lands in less than so many ticks makes it work faster
const QUICKEST = { look: 6, pause: 3 };

// ------------------------------------------------------------------ the eyes

/** Finds the variables of the game in the memory of the machine. */
class Eyes {
  constructor({ debug, tables }) {
    const find = (kind, name, count) => {
      const found = debug[kind].find(entry => entry.name === name);
      if (!found || (count && found.count !== count)) throw new Error(`the demo player needs ${name}${count ? ` with ${count} elements` : ""} among the ${kind} of the program`);
      return found;
    };
    for (const [name, value] of Object.entries({ COLS, ROWS })) {
      if (find("constants", name).value !== value) throw new Error(`the demo player knows only a game in which ${name} is ${value}`);
    }
    const word = name => (find("globals", name, 1).addr - RAM_BASE) >>> 2;
    this.at = { mode: word("mode"), kind: word("kind"), turns: word("turns"), column: word("column"), row: word("row"), next: word("next_kind") };
    this.board = find("globals", "board", COLS * ROWS).addr - RAM_BASE;
    const shapes = (find("tables", "shapes", KINDS * TURNS).addr - TABLE_BASE) >>> 1;
    this.shapes = Array.from({ length: KINDS * TURNS }, (_, i) => tables[shapes + i >>> 1] >>> 16 * (shapes + i & 1) & 0xFFFF);
  }

  /** What is on the screen now. rows: the board, from the top, one bit per square. */
  look(ram) {
    const { at } = this, seen = { mode: ram[at.mode] };
    if (seen.mode !== PLAYING) return seen;
    for (const name of ["kind", "turns", "column", "row", "next"]) seen[name] = ram[at[name]] | 0;
    seen.rows = new Uint16Array(ROWS);
    seen.squares = 0;
    for (let i = 0; i < COLS * ROWS; i++) {
      const b = this.board + i;
      if (!(ram[b >>> 2] >>> 8 * (b & 3) & 0xFF)) continue;
      seen.rows[Math.floor(i / COLS)] |= 1 << i % COLS;
      seen.squares++;
    }
    return seen;
  }
}
