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

const LEFT = 1, RIGHT = 2, DOWN = 4, TURN = 8, DROP = 16, START = 32;       // docs/ARCHITECTURE.md, section 2
const RAM_BASE = 0x20000, TABLE_BASE = 0x10000;
const PLAYING = 1, MODES = 4;                      // mode: 0 title, 1 playing, 2 paused, 3 game over
const COLS = 10, ROWS = 18, KINDS = 7, TURNS = 4;
const FIELD = 4;                                   // a piece lies in a field of 4 x 4 squares
const FULL = 2 ** COLS - 1;                        // a full row of the board, one bit per square

/** What the player is like. Times are in ticks (64 in a second), from the shortest to the
 *  longest. Chances lie between 0 and 1. game/record.mjs makes other players from this one. */
export const HABITS = {
  look: [13, 32],        // looks at a new piece before the first key
  apart: [-5, 5],        // the hands do not begin in the same instant. Below 0 the left one is first
  press: [4, 7],         // a short press, 62 to 109 milliseconds
  pause: [4, 10],        // between two presses of the same hand
  check: [5, 22],        // before a piece that is above its place is sent down
  patience: [40, 100],   // watches a piece fall by itself, then helps after all
  letGo: [2, 8],         // lets go of a key that it holds after the piece has settled
  start: [112, 144],     // looks at the title or at the end of a game, about two seconds
  hold: 0.6,             // holds left or right if the piece has to go three squares or more
  late: 0.25,            // lets go of a held key one square too late, and goes back
  slip: 0.03,            // presses left or right once too often, and goes back
  astray: 0,             // begins in the wrong direction
  overturn: 0.04,        // turns the piece once too often, and goes on turning
  doubt: 0.1,            // begins with its second choice, and thinks better of it
  watch: 0.25,           // lets a piece fall by itself, at first
  drop: 0.6,             // sends a piece down at once, or else pushes it softly
  ahead: true,           // also thinks of the next piece
  bold: true,            // builds high for many lines at once. If not, it takes every line it can get
  mood: 0.6,             // how much chance there is in the choice of a place
  nerves: [10, 4],       // ticks per row. When the pieces fall as fast as the first number it begins to
};                       // lose its head, and from the second on it hardly thinks any more. So every game ends

/** What the player likes about a board. It could clear every line at once and keep the board
 *  nearly empty, which is safe but dull. So as long as all is well it dislikes a board with few
 *  squares, and lines that are cleared one at a time. BOLD is for these times and CAREFUL for
 *  a high stack or fast pieces. In between it is a mixture. */
const BOLD = {
  lines: [0, -8, 2, 8, 30],       // for clearing so many lines at once
  enough: 66,                     // it misses every square below this number, about a third of the board
  deep: 6,                        // a column at a wall may be so many rows lower than its neighbour, because
};                                // the long piece will go there. A column inside, a third of that
const CAREFUL = { lines: [0, 1, 4, 9, 20], enough: 0, deep: 3 };
/** What it dislikes at all times, and how much. */
const DISLIKES = {
  few: 1,                         // a square that is missing
  hole: 8,                        // an empty square with something above it
  rowEdge: 1.2, columnEdge: 1.5,  // a change between filled and empty along a row, along a column
  gap: 1,                         // a column lower than its neighbours, for 1 + 2 + 3 ... rows
  tooDeep: 2,                     // a row by which the lowest one is deeper than it may be
  tall: 0.02,                     // the height of every column, squared. Two low heaps are better than one tower
  high: 0.6,                      // the number of rows above the tenth, squared
  key: 0.1,                       // a key press on the way
};
const HIGH = 10, VERY_HIGH = 13;  // rows. From the first it gets careful, from the second it is
const FAST = 70;                  // ticks. The same if pieces land sooner than that
const PANIC = 16;                 // what losing its head adds to the mood
const LOST = -1e6;                // the piece does not fit under the upper edge of the board

const HOLD_FROM = 3;              // squares
const LONGEST_HOLD = 128;         // ticks
const PRESS_AND_PAUSE = 12;       // ticks, roughly
const FIRST_GUESS = 48;           // ticks that a piece needs for one row, before the player has seen one fall
const HURRY = 160;                // ticks. If a piece can land sooner than that, everything goes faster,
const QUICKEST = 0.3;             // but not faster than that
const NEARLY_AS_GOOD = 6;         // a second choice may be worse by so much

// ----------------------------------------------------------------- the board
//
// A board is a list of ROWS numbers with one bit per square, the upper row first. A pose is a
// piece in one of its turns and in one column: the bits of its rows, and how many empty rows
// its field has above them.

/** Is there room for the piece with its first row in row y? Above the board there always is. */
function fits(rows, { bits }, y) {
  if (y + bits.length > ROWS) return false;
  for (let r = 0; r < bits.length; r++) if (y + r >= 0 && rows[y + r] & bits[r]) return false;
  return true;
}

/** The row in which it comes to rest when it goes straight down from row y. */
function landing(rows, pose, y) {
  while (fits(rows, pose, y + 1)) y++;
  return y;
}

/** The first row with a square in it. */
function surface(rows) {
  let y = 0;
  while (y < ROWS && !rows[y]) y++;
  return y;
}

/** Leaves the piece in row y and takes out the full lines. The new board is written to `after`.
 *  Returns the number of lines, or -1 if a part of the piece is above the board. */
function settle(rows, { bits }, y, after) {
  if (y < 0) return -1;
  let to = ROWS - 1;
  for (let from = ROWS - 1; from >= 0; from--) {
    const row = rows[from] | (from >= y && from < y + bits.length ? bits[from - y] : 0);
    if (row !== FULL) after[to--] = row;
  }
  after.fill(0, 0, to + 1);
  return to + 1;
}

// For every possible row: the number of its squares, and how often it changes between filled
// and empty from wall to wall.
const SQUARES = new Uint8Array(FULL + 1), EDGES = new Uint8Array(FULL + 1);
for (let row = 0; row <= FULL; row++) {
  SQUARES[row] = SQUARES[row >> 1] + (row & 1);
  const walled = row << 1 | 1 | 1 << COLS + 1;
  for (let c = 0; c <= COLS; c++) EDGES[row] += (walled >> c ^ walled >> c + 1) & 1;
}
const heights = new Uint8Array(COLS + 2);          // of the columns, with a wall on both sides

/** How much does the player like this board? taste: BOLD, CAREFUL or a mixture. */
function judge(rows, taste) {
  const top = surface(rows);
  let covered = 0, above = 0, squares = 0, dislike = 0;
  heights.fill(0);
  heights[0] = heights[COLS + 1] = ROWS;
  for (let y = top; y < ROWS; y++) {
    const row = rows[y];
    for (let first = row & ~covered; first; first &= first - 1) heights[32 - Math.clz32(first & -first)] = ROWS - y;
    covered |= row;
    squares += SQUARES[row];
    dislike += DISLIKES.hole * SQUARES[covered & ~row] + DISLIKES.rowEdge * EDGES[row] + DISLIKES.columnEdge * SQUARES[row ^ above];
    above = row;
  }
  dislike += DISLIKES.columnEdge * SQUARES[above ^ FULL];
  let deepest = 0, atWall = false, gaps = 0;
  for (let c = 1; c <= COLS; c++) {
    const depth = Math.max(0, Math.min(heights[c - 1], heights[c + 1]) - heights[c]), less = Math.min(depth, deepest), wall = c === 1 || c === COLS;
    dislike += DISLIKES.tall * heights[c] ** 2;
    gaps += less * (less + 1) / 2;
    if (depth > deepest || (depth === deepest && wall)) [deepest, atWall] = [depth, wall];
  }
  dislike += DISLIKES.gap * gaps + DISLIKES.tooDeep * Math.max(0, deepest - (atWall ? taste.deep : taste.deep / 3));
  dislike += DISLIKES.few * Math.max(0, taste.enough - squares) + DISLIKES.high * Math.max(0, ROWS - top - HIGH) ** 2;
  return -dislike;
}

/** The taste of a player who is bold to this degree, from 0 to 1. */
function mix(bold) {
  const share = Math.min(1, Math.max(0, bold)), between = (a, b) => b + share * (a - b);
  return {
    lines: BOLD.lines.map((worth, n) => between(worth, CAREFUL.lines[n])),
    enough: between(BOLD.enough, CAREFUL.enough),
    deep: between(BOLD.deep, CAREFUL.deep),
  };
}

/** All poses of a piece: poses[turns][column + FIELD], undefined where it would stick out at the side. */
function posesOf(shapes) {
  return shapes.map(shape => {
    const lines = Array.from({ length: FIELD }, (_, r) => shape >>> FIELD * r & 0xF);
    const empty = lines.findIndex(line => line), last = lines.findLastIndex(line => line);
    return Array.from({ length: FIELD + COLS }, (_, i) => {
      const bits = lines.slice(empty, last + 1).map(line => line << i);           // FIELD columns too far to the right
      return bits.every(b => (b >>> FIELD) << FIELD === b && b >>> FIELD <= FULL) ? { bits: bits.map(b => b >>> FIELD), empty } : undefined;
    });
  });
}

/** All ways in which a piece can stand on the board. Two poses with the same squares are one
 *  place with two spots: a bar, for example, looks the same after half a turn. */
function placesOf(poses) {
  const places = new Map();
  poses.forEach((columns, turns) => columns.forEach((pose, i) => {
    if (!pose) return;
    const key = pose.bits.join();
    if (!places.has(key)) places.set(key, { bits: pose.bits, spots: [] });
    places.get(key).spots.push({ turns, column: i - FIELD, empty: pose.empty });
  }));
  return [...places.values()];
}

// ------------------------------------------------------------------ the eyes

/** Finds the variables of the game in the memory of the machine, and the shapes in its tables. */
class Eyes {
  constructor({ debug, tables }) {
    const find = (list, name, count) => {
      const found = debug[list].find(entry => entry.name === name && entry.count === count);
      if (!found) throw new Error(`the demo player needs ${name}${count > 1 ? ` with ${count} elements` : ""} among the ${list} of the program`);
      return found;
    };
    for (const [name, value] of Object.entries({ COLS, ROWS })) {
      if (find("constants", name).value !== value) throw new Error(`the demo player can only play if ${name} is ${value}`);
    }
    const word = name => find("globals", name, 1).addr - RAM_BASE >>> 2;
    this.at = { mode: word("mode"), kind: word("kind"), turns: word("turns"), column: word("column"), row: word("row"), next: word("next_kind"), flash: word("flash") };
    this.board = find("globals", "board", COLS * ROWS).addr - RAM_BASE;
    const first = find("tables", "shapes", KINDS * TURNS).addr - TABLE_BASE >>> 1;
    const shape = i => tables[i >>> 1] >>> 16 * (i & 1) & 0xFFFF;
    this.poses = Array.from({ length: KINDS }, (_, kind) => posesOf(Array.from({ length: TURNS }, (_, turns) => shape(first + kind * TURNS + turns))));
  }

  /** What there is to see: the mode, and during a game the board, the piece and the next kind.
   *  falling: false while full lines are taken out. Then the settled piece is still in `kind`. */
  look(ram) {
    const { at, board, poses } = this, mode = ram[at.mode];
    if (mode !== PLAYING) return { mode, falling: false };
    const rows = new Uint16Array(ROWS), read = place => ram[place] | 0;
    let squares = 0;
    for (let i = 0; i < COLS * ROWS; i++) {
      const byte = board + i;
      if ((ram[byte >>> 2] >>> 8 * (byte & 3) & 0xFF) === 0) continue;
      rows[Math.floor(i / COLS)] |= 1 << i % COLS;
      squares++;
    }
    const kind = read(at.kind), turns = read(at.turns), column = read(at.column), row = read(at.row);
    const pose = poses[kind]?.[turns]?.[column + FIELD], y = row + pose?.empty;
    return { mode, rows, squares, kind, turns, column, row, next: read(at.next), pose, y, falling: read(at.flash) === 0 && pose !== undefined && fits(rows, pose, y) };
  }
}

// ----------------------------------------------------------------- the hands

/** One hand on the keys. It has a key down or it rests, until a certain tick. */
class Hand {
  key = 0;
  until = 0;
  from = 0;                                        // it does nothing for this piece before this tick
  holding = false;                                 // not a short press, but until it is enough

  press(key, until, holding = false) { Object.assign(this, { key, until, holding }); }
  rest(until) { this.press(0, until); }
  ready(tick) { return this.key === 0 && tick >= this.until && tick >= this.from; }
}

// ---------------------------------------------------------------- the player

export class Autopilot {
  constructor(image, { seed = 1, habits = {} } = {}) {
    for (const name of Object.keys(habits)) if (!(name in HABITS)) throw new Error(`a player has no habit called ${name}`);
    this.habits = { ...HABITS, ...habits };
    this.eyes = new Eyes(image);
    this.places = this.eyes.poses.map(placesOf);
    this.dice = Math.imul(seed, 2654435761) || 1;  // state of the random numbers, never 0
    this.tick = 0;
    this.left = new Hand();
    this.right = new Hand();
    this.seen = { mode: -1, falling: false, keys: 0 };
    this.fall = FIRST_GUESS;                       // ticks per row
    this.calm = 1;                                 // less than 1 when it has to hurry
    this.strain = 0;                               // more than 0 when it loses its head, at most 1
  }

  /** The keys for the next tick. ram: the 1536 words of the memory. */
  keys(ram) {
    const { left, right } = this, before = this.seen, seen = this.seen = this.eyes.look(ram), tick = ++this.tick;
    for (const hand of [left, right]) if (hand.key && tick >= hand.until) hand.rest(tick + this.pause());
    // A piece that settles always changes the number of squares: by 4, less 10 for every line.
    // The program can lift a piece by two rows when it is turned.
    const same = before.falling && seen.falling && seen.squares === before.squares && seen.kind === before.kind && seen.row >= before.row - 2;
    if (before.falling && !same && left.holding) left.press(left.key, tick + this.soon(this.habits.letGo));
    if (seen.mode !== PLAYING) {
      this.wait(seen, before);
    } else if (seen.falling) {
      if (same) this.learn(seen, before); else this.meet(seen);
      this.play(seen);
    }
    seen.keys = left.key | right.key;
    return seen.keys;
  }

  // ---- chance

  random() {                                       // xorshift32: a number from 0 to just below 1
    let x = this.dice;
    x ^= x << 13; x ^= x >>> 17; x ^= x << 5;
    this.dice = x;
    return (x >>> 0) / 2 ** 32;
  }
  chance(share) { return this.random() < share; }
  between([least, most]) { return least + Math.floor(this.random() * (most - least + 1)); }
  /** The same for a time that gets shorter in a hurry. */
  soon(times) { return Math.max(2, Math.round(this.between(times) * this.calm)); }
  pause() { return this.soon(this.habits.pause); }

  // ---- title, pause, end of a game

  /** Looks at the picture for a while, then presses start. */
  wait({ mode }, before) {
    const { tick, right, habits } = this;
    if (mode !== before.mode) {
      this.startAt = tick + this.between(habits.start);
      this.fall = FIRST_GUESS;
      this.calm = 1;
    }
    // Before the program has cleared the memory, mode can be any number.
    if (mode >= MODES || tick < this.startAt || !right.ready(tick)) return;
    right.press(START, tick + this.between(habits.press));
    this.startAt = tick + this.between(habits.start);        // tries again if nothing happens
  }

  // ---- one tick of a game

  play(seen) {
    const { tick, left, right, habits } = this;
    if (tick < left.from && tick < right.from) return;

    const plan = this.plan ??= this.decide(seen);
    if (plan.column === seen.column) plan.column = null;     // here the wrong way ends
    if (plan.turns === seen.turns) plan.turns = null;
    const idle = left.ready(tick) && right.ready(tick), spot = this.nearest(seen, plan.place, 0);
    if (!spot || (idle && plan.presses >= plan.doubtAfter)) { this.reconsider(); return; }
    const column = plan.column ?? spot.column, side = Math.sign(column - seen.column), turning = (plan.turns ?? spot.turns) !== seen.turns;
    if (left.holding && left.key !== DOWN && left.key !== keyFor(side)) left.rest(tick + this.pause());     // it is there
    if (side === 0 && !turning) { this.send(seen, plan); return; }

    const canTurn = turning && this.room(seen, seen.turns + 1, seen.column), canMove = side !== 0 && this.room(seen, seen.turns, seen.column + side);
    if (canTurn && right.ready(tick)) {
      right.press(TURN, tick + this.between(habits.press));
      plan.presses++;
    }
    if (canMove && left.ready(tick)) {
      left.press(keyFor(side), tick + (plan.hold ? LONGEST_HOLD : this.between(habits.press)), plan.hold);
      plan.hold = false;
      plan.presses++;
    }
    if (idle && !canTurn && !canMove) plan.column = plan.turns = null;       // the wrong way is not open
  }

  /** A new piece. */
  meet(seen) {
    const { tick, left, right, habits } = this;
    this.plan = null;
    this.changed = false;
    const top = surface(seen.rows), time = (top - seen.y) * this.fall;       // until it lands if nobody moves it
    this.calm = Math.min(1, Math.max(QUICKEST, time / HURRY));
    this.taste = mix(habits.bold ? Math.min(time / FAST, (VERY_HIGH - (ROWS - top)) / (VERY_HIGH - HIGH)) : 0);
    const [slow, fast] = habits.nerves;
    this.strain = Math.min(1, Math.max(0, (slow + 1 - this.fall) / (slow + 1 - fast)));
    const first = tick + this.soon(habits.look), apart = this.between(habits.apart);
    left.from = first + Math.max(0, apart);
    right.from = first + Math.max(0, -apart);
    this.sinceFall = 0;
    this.pushed = false;
  }

  /** Learns how fast the pieces fall by themselves. */
  learn(seen, before) {
    this.sinceFall++;
    if (before.keys & DOWN) this.pushed = true;
    if (seen.row > before.row) {
      if (!this.pushed) this.fall = this.sinceFall;
      this.sinceFall = 0;
      this.pushed = false;
    }
  }

  /** The piece is above its place. Drops it, pushes it down, or watches it fall for a while. */
  send(seen, plan) {
    const { tick, left, right, habits } = this;
    plan.sendAt ??= tick + this.soon(this.chance(habits.watch) ? habits.patience : habits.check);
    if (tick < plan.sendAt || !left.ready(tick) || !right.ready(tick) || !fits(seen.rows, seen.pose, seen.y + 1)) return;
    if (this.chance(habits.drop)) right.press(DROP, tick + this.between(habits.press));
    else left.press(DOWN, tick + LONGEST_HOLD, true);
    plan.sendAt = tick + LONGEST_HOLD;                       // tries again if it is still there then
  }

  // ---- thinking

  /** Makes up its mind where the piece shall go, and how carefully it will play. */
  decide(seen) {
    const { habits } = this, plan = { place: null, presses: 0, doubtAfter: Infinity, hold: false, column: null, turns: null, sendAt: null };
    const [best, ...others] = this.compare(seen), relaxed = this.calm === 1 && !this.changed;
    const second = relaxed && this.chance(habits.doubt) ? others.find(o => o.spot.column !== best.spot.column && o.value > best.value - NEARLY_AS_GOOD) : null;
    if (second) return { ...plan, place: second.place, doubtAfter: this.between([1, 2]) };

    const { place, spot } = best, way = spot.column - seen.column, side = Math.sign(way) || (this.chance(0.5) ? 1 : -1);
    plan.place = place;
    plan.hold = this.calm < 1 ? Math.abs(way) > 1 : Math.abs(way) >= HOLD_FROM && this.chance(habits.hold);
    if (!relaxed) return plan;
    if (this.chance(plan.hold ? habits.late : habits.slip)) plan.column = spot.column + side;
    else if (this.chance(habits.astray)) plan.column = seen.column - side;
    if (plan.column !== null && !this.eyes.poses[seen.kind][spot.turns][plan.column + FIELD]) plan.column = null;
    if (spot.turns !== seen.turns && this.chance(habits.overturn)) plan.turns = spot.turns + 1 & 3;
    return plan;
  }

  /** Stops and thinks again: it had a doubt, or somebody else has moved the piece. */
  reconsider() {
    this.plan = null;
    this.changed = true;
    this.left.from = this.right.from = this.tick + this.soon(this.habits.check);
  }

  /** The places that the piece can reach, the best first. There is always one: straight down. */
  compare(seen) {
    const { habits } = this, after = new Uint16Array(ROWS), found = [], ahead = habits.ahead && !this.chance(this.strain);
    const drift = PRESS_AND_PAUSE * this.calm / this.fall;             // the rows that it falls during one key press
    for (const place of this.places[seen.kind]) {
      const spot = this.nearest(seen, place, drift);
      if (!spot) continue;
      const lines = settle(seen.rows, place, landing(seen.rows, place, seen.row + spot.empty), after);
      const luck = -Math.log(-Math.log(this.random() || 0.5));         // Gumbel distribution: a soft choice of the largest
      const value = lines < 0 ? LOST : this.taste.lines[lines] + this.worth(after, ahead ? seen.next : null);
      found.push({ place, spot, value: value - DISLIKES.key * effort(seen, spot) + (habits.mood + PANIC * this.strain) * luck });
    }
    return found.sort((a, b) => b.value - a.value);
  }

  /** How good is a board? If the player thinks of the next piece, after that has found its best place on it. */
  worth(rows, next) {
    const { taste } = this;
    if (next === null) return judge(rows, taste);
    const after = new Uint16Array(ROWS), top = surface(rows);
    let best = LOST;
    for (const place of this.places[next]) {
      const lines = settle(rows, place, landing(rows, place, top - place.bits.length), after);
      if (lines >= 0) best = Math.max(best, taste.lines[lines] + judge(after, taste));
    }
    return best;
  }

  /** The spot of a place that takes the fewest keys, or null if none can be reached. */
  nearest(seen, { spots }, drift) {
    let best = null;
    for (const spot of spots) {
      if (best && effort(seen, spot) >= effort(seen, best)) continue;
      if (this.reaches(seen, spot, drift)) best = spot;
    }
    return best;
  }

  /** Can the piece get to this spot, turning and moving in any order, if it falls by `drift`
   *  rows with every key press? */
  reaches(seen, spot, drift) {
    const quarters = spot.turns - seen.turns & 3, way = spot.column - seen.column, steps = Math.abs(way);
    const free = (i, j) => {                       // after i turns and j steps
      const last = Math.ceil((i + j) * drift);
      for (let rows = Math.floor(Math.max(0, i + j - 1) * drift); rows <= last; rows++) {
        if (!this.room(seen, seen.turns + i, seen.column + j * Math.sign(way), rows)) return false;
      }
      return true;
    };
    const open = [];                               // open[j]: it can get there with i turns and j steps
    for (let i = 0; i <= quarters; i++) {
      for (let j = 0; j <= steps; j++) open[j] = (i + j === 0 || open[j] || open[j - 1]) && free(i, j);
    }
    return open[steps];
  }

  /** Is there room for the falling piece, so turned, in this column, some rows deeper than now? */
  room({ kind, rows, row }, turns, column, deeper = 0) {
    const pose = this.eyes.poses[kind][turns & 3][column + FIELD];
    return pose !== undefined && fits(rows, pose, row + deeper + pose.empty);
  }
}

/** The key for a step to this side: -1 left, 1 right, 0 no key. */
const keyFor = side => side < 0 ? LEFT : side > 0 ? RIGHT : 0;

/** So many key presses lead from the present pose to this spot. */
const effort = (seen, spot) => (spot.turns - seen.turns & 3) + Math.abs(spot.column - seen.column);
