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

const LEFT = 1, RIGHT = 2, DOWN = 4, TURN = 8, DROP = 16, START = 32, SIDEWAYS = LEFT | RIGHT;
const FIRST_REPEAT = 11, NEXT_REPEAT = 3;          // ticks
const HURRY = 3, REST = 20;                        // ticks
/** Where a piece goes when it is turned: [squares to the right, rows down], the first place with room counts. */
const STEPS = [[0, 0], [1, 0], [-1, 0], [2, 0], [-2, 0], [0, -1], [0, -2]];
const WHITE = 14, PER_PAIR = 2;                    // ticks: full rows are white, then two columns at a time come down
export const FLASH = WHITE + PER_PAIR * COLS / 2;
const SHINE = 8;                                   // the look of a square in a full row
const TICKS_PER_ROW = [48, 41, 35, 30, 25, 21, 18, 15, 12, 10, 8, 7, 6, 5, 4];      // level 1, 2, 3 ...
const POINTS = [0, 10, 30, 60, 100], MOST_POINTS = 99999, ROWS_PER_LEVEL = 8;

// The sounds, the least important one first: [hertz, ticks] of every note.
const C4 = 262, D4 = 294, E4 = 330, G4 = 392, C5 = 523, E5 = 659, G5 = 784;
const [MOVE_SOUND, TURN_SOUND, LAND_SOUND, ROW_SOUND, FOUR_SOUND, LEVEL_SOUND, END_SOUND] = [1, 2, 3, 4, 5, 6, 7];
export const SOUNDS = [
  [],                                              // silence
  [[181, 2]],
  [[C4, 2], [E4, 2]],
  [[116, 2], [87, 2]],
  [[C4, 4], [E4, 4], [G4, 4], [C5, 8]],
  [[C4, 3], [E4, 3], [G4, 3], [C5, 3], [E5, 9]],
  [[G4, 5], [C5, 5], [E5, 5], [G5, 9]],
  [[G4, 8], [E4, 8], [D4, 8], [C4, 16]],
];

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
  flash = 0;                                       // ticks until the full rows are gone from the screen
  rows = Array.from({ length: ROWS }, emptyRow);   // the board
  before = null;                                   // the board with the full rows, while they are on the screen
  mustPause = false;                               // start was pressed during a flash
  events = [];                                     // what happened in the last round, for the tests
  hertz = 0;                                       // the tone that is heard now, 0 is silence
  playing = 0; notes = [];                         // the number of the present sound, and its tones in the ticks to come

  isStarting = false;                              // start was pressed, but the first piece is not there yet
  keys = 0;                                        // in the round before
  side = 0;                                        // left or right: the one that acts again and again
  held = 0;                                        // rounds since it went down

  get board() { return this.rows.flat(); }

  /** What the screen shows of the board. Full rows first shine, then the columns come down, the two in
   *  the middle first and the two at the sides last. */
  get shown() {
    if (this.flash === 0) return this.rows;
    const since = FLASH - this.flash, down = since < WHITE ? 0 : 1 + Math.floor((since - WHITE) / PER_PAIR);
    const isDown = x => Math.abs(x - (COLS - 1) / 2) < down;
    return this.before.map((row, y) => row.map((pane, x) => isDown(x) ? this.rows[y][x] : isFull(row) ? SHINE : pane));
  }

  withoutFullRows() {
    const rest = this.rows.filter(row => !isFull(row));
    return [...Array.from({ length: ROWS - rest.length }, emptyRow), ...rest];
  }

  round(keys, seed) {
    this.events = [];
    if (this.isStarting) { this.begin(); return; }     // there is so much to paint that the keys are not looked at
    this.listen();
    const pressed = this.look(keys), isStart = (pressed & START) !== 0;
    if (this.mode === TITLE || this.mode === ENDED) {
      if (isStart) this.prepare(seed);
    } else if (this.mode === PAUSED) {             // from the next tick on
      if (isStart) { this.mode = PLAYING; this.events.push("go on"); }
    } else if (this.flash > 0) {
      if (isStart) { this.mustPause = true; this.events.push("start in a flash"); }
      this.shineOn();
    } else if (isStart || this.mustPause) {
      this.mode = PAUSED;
      this.mustPause = false;
      this.events.push("pause");
    } else {
      this.goOn(pressed);
    }
  }

  /** The keys that act now: those that went down, and left or right again and again while it is
   *  held. Of the two the one that was pressed last counts. When it is let go, it is the other's turn. */
  look(keys) {
    let pressed = 0;
    for (const key of [LEFT, RIGHT, DOWN, TURN, DROP, START]) if (keys & key && !(this.keys & key)) pressed |= key;
    this.keys = keys;
    if (pressed & SIDEWAYS) {
      this.side = pressed & SIDEWAYS;
      this.held = 0;
    } else if (keys & this.side) {
      this.held += 1;
      const since = this.held - FIRST_REPEAT;
      if (since >= 0 && since % NEXT_REPEAT === 0) { pressed |= keys & this.side; this.events.push("repeat"); }
    } else {
      this.side = keys & SIDEWAYS;
      if (this.side) this.events.push("the other key's turn");
    }
    return pressed;
  }

  /** The next tick of the present sound. */
  listen() {
    if (this.notes.length === 0) this.playing = 0;
    this.hertz = this.notes.shift() ?? 0;
  }

  /** A new sound is heard from the next tick on, unless one that is as important is playing. */
  sound(number) {
    if (number <= this.playing) return;
    this.playing = number;
    this.notes = SOUNDS[number].flatMap(([hertz, ticks]) => Array(ticks).fill(hertz));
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

  shineOn() {
    this.flash -= 1;
    if (this.flash > 0) return;
    this.count();
    this.nextPiece();
  }

  goOn(pressed) {
    this.waited += 1;
    if (pressed & DOWN) this.hurry = 1;
    if (!(this.keys & DOWN)) this.hurry = 0;
    if (pressed & LEFT && this.move(-1, 0)) this.sound(MOVE_SOUND);
    if (pressed & RIGHT && this.move(1, 0)) this.sound(MOVE_SOUND);
    if (pressed & TURN) {
      const step = STEPS.find(([dx, dy]) => this.move(dx, dy, 1));
      this.events.push(step ? `turn ${step}` : "no turn");
      if (step) this.sound(TURN_SOUND);
    }
    if (pressed & DROP) {
      while (this.move(0, 1));
      this.settle();
      return;
    }
    if (this.waited < (this.hurry ? Math.min(HURRY, this.ticksPerRow) : this.ticksPerRow)) return;
    if (this.move(0, 1)) this.waited = 0;
    else if (this.waited >= REST) this.settle();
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
    this.sound(LAND_SOUND);
    if (this.rows.some(isFull)) {
      this.before = this.rows;
      this.rows = this.withoutFullRows();
      this.flash = FLASH;
      this.events.push("rows light up");
      this.sound(this.before.filter(isFull).length === 4 ? FOUR_SOUND : ROW_SOUND);
    } else {
      this.nextPiece();
    }
  }

  /** The points for the full rows. */
  count() {
    const count = this.before.filter(isFull).length, { level } = this;
    this.score = Math.min(MOST_POINTS, this.score + POINTS[count] * this.level);
    this.best = Math.max(this.best, this.score);
    this.lines += count;
    this.level = Math.min(TICKS_PER_ROW.length, 1 + Math.floor(this.lines / ROWS_PER_LEVEL));
    if (this.level > level) this.sound(LEVEL_SOUND);
    this.events.push(`${count} rows`);
  }

  nextPiece() {
    Object.assign(this, { kind: this.next_kind, turns: 0, column: 3, row: 0, waited: 0, hurry: 0 });
    if (this.fits()) {
      this.next_kind = this.bag.draw();
      return;
    }
    this.mode = ENDED;
    this.mustPause = false;
    this.sound(END_SOUND);
    this.events.push("end");
  }
}

const isFull = row => row.every(pane => pane > 0);
