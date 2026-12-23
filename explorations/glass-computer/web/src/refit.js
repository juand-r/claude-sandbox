// Puts another program into the transistors of engine T, for a visitor who changes the program.
//
// In the program and table memories a one is a transistor and a zero is a gap: gate on the row
// line, one end on ground, the other on the column line (rom_bank() in hw/macros.py). So another
// program is another list of transistors (docs/ARCHITECTURE.md, section 7.4). Everything else
// stays as it was taken from the drawing.
//
// Every transistor also makes its two lines a little heavier. How much is read off the
// netlist itself: over all lines, capacitance against number of transistors is a straight
// line, and its slope is the share of one transistor.

const HEADER = 16, ROWS = 256, BITS = 32, GND = 0;
const N_TYPE = 0;

/** Views of the arrays of a .tnet file. */
export function open(file) {
  const [, , nets, count] = new Uint32Array(file.buffer.slice(file.byteOffset, file.byteOffset + HEADER));
  const out = { nets, count }, data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength);
  let at = HEADER;
  for (const [name, Type, length] of [["type", Uint8Array, count], ["strength", Uint8Array, count], ["gate", Int32Array, count], ["source", Int32Array, count],
    ["drain", Int32Array, count], ["width", Uint16Array, count], ["length", Uint16Array, count], ["cap", Float32Array, nets]]) {
    at += -at & (Type.BYTES_PER_ELEMENT - 1);
    out[name] = new Type(data, at, length);
    at += out[name].byteLength;
  }
  if (at !== data.byteLength) throw new Error("The transistor netlist has another length than its header says");
  return out;
}

/** Slope of the straight line that fits the points best. */
function slope(points) {
  const n = points.length, mx = points.reduce((s, [x]) => s + x, 0) / n, my = points.reduce((s, [, y]) => s + y, 0) / n;
  const across = points.reduce((s, [x]) => s + (x - mx) ** 2, 0);
  return across ? points.reduce((s, [x, y]) => s + (x - mx) * (y - my), 0) / across : 0;
}

/** file: a .tnet file as Uint8Array. banks: one { rows, columns, words } for every memory, with the numbers
 *  of the 256 row lines and 32 column lines in this file, and the 256 words that it shall hold.
 *  Returns the new file. */
export function refit(file, banks) {
  const old = open(file), rowOf = new Map(), columnOf = new Map();
  banks.forEach(({ rows, columns }, b) => { rows.forEach((net, r) => rowOf.set(net, [b, r])); columns.forEach((net, k) => columnOf.set(net, [b, k])); });

  // The transistors that are bits, and what one of them is like.
  const isBit = new Uint8Array(old.count), onLine = new Map([...rowOf.keys(), ...columnOf.keys()].map((net) => [net, 0]));
  let model = -1, stay = 0;
  for (let i = 0; i < old.count; i++) {
    if (!rowOf.has(old.gate[i])) { stay++; continue; }
    const line = old.source[i] === GND ? old.drain[i] : old.source[i];
    if (old.type[i] !== N_TYPE || !columnOf.has(line)) throw new Error(`Transistor ${i} hangs on a row line but is not a bit`);
    isBit[i] = 1;
    model = i;
    onLine.set(old.gate[i], onLine.get(old.gate[i]) + 1);
    onLine.set(line, onLine.get(line) + 1);
  }
  if (model < 0) throw new Error("The memories are empty, so there is no transistor to copy");
  const weigh = (lines) => slope([...lines.keys()].map((net) => [onLine.get(net), old.cap[net]])), perRow = weigh(rowOf), perColumn = weigh(columnOf);

  const bits = [];                                   // [row line, column line]
  for (const { rows, columns, words } of banks) for (let r = 0; r < ROWS; r++) for (let k = 0; k < BITS; k++) if ((words[r] >>> k) & 1) bits.push([rows[r], columns[k]]);

  const count = stay + bits.length, padded = HEADER + 2 * count + (-(2 * count) & 3), cap = old.cap.slice();
  const out = new Uint8Array(padded + 3 * 4 * count + 2 * 2 * count + 4 * old.nets), head = new Uint32Array(out.buffer, 0, 4);
  head.set(new Uint32Array(file.buffer.slice(file.byteOffset, file.byteOffset + HEADER)));
  head[3] = count;
  const now = open(out);
  let j = 0;
  for (let i = 0; i < old.count; i++) if (!isBit[i]) {
    for (const name of ["type", "strength", "gate", "source", "drain", "width", "length"]) now[name][j] = old[name][i];
    j++;
  }
  for (const [row, column] of bits) {
    for (const name of ["type", "strength", "width", "length"]) now[name][j] = old[name][model];
    now.gate[j] = row; now.source[j] = GND; now.drain[j] = column;
    j++;
    onLine.set(row, onLine.get(row) - 1);
    onLine.set(column, onLine.get(column) - 1);
  }
  for (const [lines, share] of [[rowOf, perRow], [columnOf, perColumn]]) for (const net of lines.keys()) cap[net] -= onLine.get(net) * share;
  now.cap.set(cap);
  return new Uint8Array(now.type.buffer);
}
