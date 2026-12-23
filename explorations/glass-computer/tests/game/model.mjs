// The rules of the game once more, in JavaScript. This is written after the rules in
// game/README.md and in another way than game/blocks.pane, so that a mistake in one of the
// two shows up as a difference: pieces are pictures that are really turned, the board is a
// list of rows, full rows are filtered out, and there is one countdown instead of waiting.
//
//   const model = new Model();
//   model.round(keys, seed);          one tick. seed: used if this tick begins a game
//   model.mode, model.board ...       the same names and meanings as in the program

export const TITLE = 0, PLAYING = 1, PAUSED = 2, ENDED = 3;
export const COLS = 10, ROWS = 18, KINDS = 7;

const LEFT = 1, RIGHT = 2, DOWN = 4, TURN = 8, DROP = 16, START = 32;
const FIRST_REPEAT = 11, NEXT_REPEAT = 3;          // ticks
const HURRY = 3, REST = 20, FLASH = 24;            // ticks
const TICKS_PER_ROW = [48, 41, 35, 30, 25, 21, 18, 15, 12, 10, 8, 7, 6, 5, 4];      // level 1, 2, 3 ...
const POINTS = [0, 10, 30, 60, 100], MOST_POINTS = 99999, ROWS_PER_LEVEL = 8;

const PICTURES = [
  ["....", "XXXX", "....", "...."],                // bar
  [".XX.", ".XX.", "....", "...."],                // block
  [".X.", "XXX", "..."],                           // T
  [".XX", "XX.", "..."],                           // S
  ["XX.", ".XX", "..."],                           // Z
  ["X..", "XXX", "..."],                           // J
  ["..X", "XXX", "..."],                           // L
];
const BLOCK = 1;                                   // looks the same after every turn and stays in its place

/** A picture after a quarter turn to the right: its columns, read from below, become the rows. */
const turned = picture => picture.map((_, y) => picture.map((_, x) => picture[picture.length - 1 - x][y]).join(""));

/** The squares of a piece in its field: [[x, y], ...]. */
export function squaresOf(kind, turns) {
  let picture = PICTURES[kind];
  if (kind !== BLOCK) for (let i = 0; i < turns; i++) picture = turned(picture);
  return picture.flatMap((line, y) => [...line].flatMap((sign, x) => sign === "X" ? [[x, y]] : []));
}

/** The pieces that follow a start, one after the other. */
export class Bag {
  constructor(seed) {
    this.seed = seed;
    this.pieces = [];
  }
  draw() {
    if (this.pieces.length === 0) this.pieces = Array.from({ length: KINDS }, (_, kind) => kind);
    this.seed = Number(BigInt.asUintN(32, BigInt(this.seed) * 69069n + 1n));
    const upper = Math.floor(this.seed / 65536), at = Math.floor(upper * this.pieces.length / 65536), drawn = this.pieces[at], last = this.pieces.pop();
    if (at < this.pieces.length) this.pieces[at] = last;
    return drawn;
  }
}

const emptyRow = () => Array(COLS).fill(0);

export class Model {
  mode = TITLE; score = 0; best = 0; lines = 0; level = 0;
  kind = 0; turns = 0; column = 0; row = 0; next_kind = 0; waited = 0; hurry = 0;
  flash = 0;                                       // ticks until the full rows are gone
  rows = Array.from({ length: ROWS }, emptyRow);
  events = [];                                     // what happened in the last round, for the tests

  isStarting = false;                              // start was pressed, but the first piece is not there yet
  keys = 0;                                        // in the round before
  held = 0;                                        // rounds since left or right went down

  get board() { return this.rows.flat(); }

  round(keys, seed) {
    this.events = [];
    if (this.isStarting) { this.begin(); return; }     // there is so much to paint that the keys are not looked at
    const pressed = this.look(keys), isStart = (pressed & START) !== 0;
    if (this.mode === TITLE || this.mode === ENDED) {
      if (isStart) this.prepare(seed);
    } else if (this.mode === PLAYING && isStart) {
      this.mode = PAUSED;
      this.events.push(this.flash > 0 ? "pause in a flash" : "pause");
    } else if (this.mode === PLAYING) {
      this.goOn(pressed);
    } else if (isStart) {                          // the tick in which the game was stopped is finished now
      this.mode = PLAYING;
      this.events.push("go on");
      this.goOn(pressed);
    }
  }

  /** The keys that act now: those that went down, and left and right again and again while they are held. */
  look(keys) {
    let pressed = 0;
    for (const key of [LEFT, RIGHT, DOWN, TURN, DROP, START]) if (keys & key && !(this.keys & key)) pressed |= key;
    this.keys = keys;
    const sideways = keys & (LEFT | RIGHT);
    this.held = pressed & (LEFT | RIGHT) ? 0 : this.held + (sideways ? 1 : 0);
    const since = this.held - FIRST_REPEAT;
    if (sideways && since >= 0 && since % NEXT_REPEAT === 0) { pressed |= sideways; this.events.push("repeat"); }
    return pressed;
  }

  prepare(seed) {
    Object.assign(this, { isStarting: true, score: 0, lines: 0, level: 1, bag: new Bag(seed >>> 0) });
    this.rows = Array.from({ length: ROWS }, emptyRow);
  }

  begin() {
    this.isStarting = false;
    this.mode = PLAYING;
    this.next_kind = this.bag.draw();
    this.nextPiece();
    this.events.push("start");
  }

  goOn(pressed) {
    if (this.flash > 0) {
      this.flash -= 1;
      if (this.flash === 0) {
        this.removeRows();
        this.nextPiece();
      }
      return;
    }
    this.waited += 1;
    if (pressed & DOWN) this.hurry = 1;
    if (!(this.keys & DOWN)) this.hurry = 0;
    if (pressed & LEFT) this.move(-1, 0);
    if (pressed & RIGHT) this.move(1, 0);
    if (pressed & TURN) {
      const aside = [0, 1, -1].find(aside => this.move(aside, 0, 1));
      this.events.push(aside === undefined ? "no turn" : `turn ${aside}`);
    }
    if (pressed & DROP) {
      while (this.move(0, 1));
      this.settle();
      return;
    }
    if (this.waited < (this.hurry ? Math.min(HURRY, this.ticksPerRow) : this.ticksPerRow)) return;
    if (this.move(0, 1)) this.waited = 0;
    else if (this.hurry || this.waited >= REST) this.settle();
  }

  get ticksPerRow() { return TICKS_PER_ROW[this.level - 1]; }

  /** The squares of the falling piece on the board, or of one that is moved and turned. */
  squares(dx = 0, dy = 0, more = 0) {
    return squaresOf(this.kind, (this.turns + more) % 4).map(([x, y]) => [this.column + dx + x, this.row + dy + y]);
  }

  fits(...change) {
    return this.squares(...change).every(([x, y]) => this.rows[y]?.[x] === 0);
  }

  /** Moves and turns the piece if there is room. Returns whether there was. */
  move(dx, dy, more = 0) {
    if (!this.fits(dx, dy, more)) return false;
    this.column += dx;
    this.row += dy;
    this.turns = (this.turns + more) % 4;
    return true;
  }

  settle() {
    for (const [x, y] of this.squares()) this.rows[y][x] = this.kind + 1;
    this.events.push("settle");
    if (this.rows.some(isFull)) this.flash = FLASH;
    else this.nextPiece();
  }

  removeRows() {
    const rest = this.rows.filter(row => !isFull(row)), count = ROWS - rest.length;
    this.rows = [...Array.from({ length: count }, emptyRow), ...rest];
    this.score = Math.min(MOST_POINTS, this.score + POINTS[count] * this.level);
    this.lines += count;
    this.level = Math.min(TICKS_PER_ROW.length, 1 + Math.floor(this.lines / ROWS_PER_LEVEL));
    this.events.push(`${count} rows`);
  }

  nextPiece() {
    Object.assign(this, { kind: this.next_kind, turns: 0, column: 3, row: 0, waited: 0, hurry: 0 });
    this.next_kind = this.bag.draw();
    if (this.fits()) return;
    this.mode = ENDED;
    this.best = Math.max(this.best, this.score);
    this.events.push("end");
  }
}

const isFull = row => row.every(pane => pane > 0);
