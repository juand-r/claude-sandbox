// A demo player for the stand-in game: plays with engine E and writes down which
// keys it pressed and when, as a recorded run (section 7.6). It looks at the
// variables of the game and tries every place where the piece could land.
import { Machine, TICK_CYCLES, RAM_BASE } from "../../emu/machine.mjs";
import { record } from "../../emu/runs.mjs";

const COLS = 10, ROWS = 18, LEFT = 1, RIGHT = 2, DOWN = 4, TURN = 8, DROP = 16;

export function recordDemo(program, seconds) {
  const machine = new Machine(program), keys = [];
  const at = Object.fromEntries(program.debug.globals.map((g) => [g.name, g.addr - RAM_BASE]));
  const read = (name) => machine.ramS32[at[name] / 4];
  const shapes = program.debug.tables.find((t) => t.name === "shapes");
  const shapeBits = (k) => (program.tables[(shapes.addr - 0x10000 >> 2) + (k >> 1)] >>> (16 * (k & 1))) & 0xFFFF;

  const part = (shape, x, y, turn) => (shapeBits(shape) >> (15 - [y * 4 + x, (3 - x) * 4 + y, 15 - y * 4 - x, x * 4 + 3 - y][turn])) & 1;
  const cells = (shape, turn) => { const out = []; for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) if (part(shape, x, y, turn)) out.push([x, y]); return out; };
  const best = (shape) => {
    const board = machine.ram8.slice(at.board, at.board + COLS * ROWS);
    let choice = null;
    for (let turn = 0; turn < 4; turn++) {
      const own = cells(shape, turn);
      const free = (left, top) => own.every(([x, y]) => left + x >= 0 && left + x < COLS && top + y < ROWS && (top + y < 0 || !board[(top + y) * COLS + left + x]));
      for (let left = -2; left < COLS; left++) {
        if (!free(left, -1)) continue;
        let top = -1;
        while (free(left, top + 1)) top++;
        const after = board.slice();
        for (const [x, y] of own) if (top + y >= 0) after[(top + y) * COLS + left + x] = 1;
        let full = 0, holes = 0, heights = [];
        for (let y = 0; y < ROWS; y++) if (after.subarray(y * COLS, y * COLS + COLS).every((v) => v)) full++;
        for (let x = 0; x < COLS; x++) {
          let y = 0;
          while (y < ROWS && !after[y * COLS + x]) y++;
          heights.push(ROWS - y);
          for (; y < ROWS; y++) if (!after[y * COLS + x]) holes++;
        }
        const rough = heights.slice(1).reduce((n, h, i) => n + Math.abs(h - heights[i]), 0);
        // Weights of a well-known hand-tuned player are not needed: any sensible ones keep the board low.
        const cost = 5 * holes + 0.5 * heights.reduce((a, b) => a + b, 0) / COLS * 4 + 0.6 * rough - 4 * full + 0.02 * Math.abs(left - 3);
        if (!choice || cost < choice.cost) choice = { cost, turn, left };
      }
    }
    return choice;
  };

  machine.powerUp(); machine.setReset(1); machine.run(2); machine.setReset(0);
  let plan = null, last = -9, rest = 0, bits = 0, piece = 0;
  const press = (b) => { if (b !== bits) { bits = b; machine.setKeys(b); keys.push([machine.cycle, b]); } };
  for (let tick = 0; tick < seconds * 64; tick++) {
    machine.run(TICK_CYCLES);
    const line = read("line");
    if (line < last || !plan) { plan = best(read("shape")); rest = 14; piece++; }
    last = line;
    if (rest-- > 0) { if (rest === 5) press(0); continue; }
    const turn = read("turned"), column = read("column");
    if (turn !== plan.turn) press(TURN);
    else if (column > plan.left) press(LEFT);
    else if (column < plan.left) press(RIGHT);
    else if (line > 1) { press(piece % 3 === 0 ? DROP : DOWN); if (bits === DOWN) { rest = 0; continue; } }
    rest = 9;
  }
  const run = { program: program.name, cycles: machine.cycle, keys };
  return { score: read("score"), pieces: piece, run: record(new Machine(program), run) };
}
