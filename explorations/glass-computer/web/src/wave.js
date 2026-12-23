// When the light of a wave gets where. The steps of a wave are lit one after the other, and in
// each of them the light runs along the wires: through a net from the gate that drives it to the
// gates of the next step, and inside a memory block along its rows and columns, from what is lit
// there already to what will be lit next. So a stored pixel is reached by its column, and a number
// that is read leaves the memory at the foot of its columns.
import { LINES, LINES_W } from "./data.js";
import { around } from "./wiring.js";

// The time of a wave is counted in units, so that it fits into 16 bits. The rest is for branches that go on after the end.
export const UNITS = 60000, LATEST = 65535;
const HOP = 1, REACH = 500;              // share of the time for one step; a way of REACH lambda takes as long, one of 4 times the length twice as long
const GATE_FIRST = 0.3;                  // share of a hop in which the gate is lit already, but not yet its wire
const RAM_COLUMNS = 256;
const MANY = 150;                        // nets; the ways in a wave of more nets than this are only estimated

/** steps: [{ nets, lines, bits, cells, ... }, ...] as in marks.wave. rectsOf(step): its things that are no wires.
 *  Returns { parts, starts }: when each step begins, and for each step
 *    things, rects            what it consists of
 *    start, end, from, slope  the light sets out at `from`, and needs `slope` units per lambda
 *    runs                     net -> what Wiring.run says about it, with lead: length of the way before it; leads: whether it goes to the next step
 *    tracks                   line of a memory block -> { boxes, main }: its rectangles, and those of the part that is needed, each { rect, at, entry }
 *    bits                     bit of the RAM -> length of the way to it
 *    path                     the way that the front takes: [{ at, from, to }, ...]
 *  What occurs in several steps is lit in the first one. */
export function planWave(steps, wiring, places, rectsOf) {
  const { driver, readers, linesOf, chip } = wiring, inside = ([a, b, c, d]) => [a + 2, b + 2, c - 2, d - 2];      // a wire that only touches the edge of a gate does not belong to it
  const ram = chip.macros.findIndex((m) => m.bank === undefined), isNew = ((seen) => (what) => !seen.has(what) && !!seen.add(what))(new Set());
  const many = steps.reduce((sum, { nets = [] }) => sum + nets.length, 0) > MANY;
  const gatesOf = (step) => [...(step?.cells ?? []), ...(step?.nets ?? []).map((n) => driver[n]).filter((i) => i >= 0)];
  // The bits of this wave by the lines they lie on. A bit is written if a gate drives a data input of the RAM in the same step or the one before.
  const bits = new Map(), writes = (net) => driver[net] >= 0 && (linesOf.get(net) ?? []).some((at) => Math.floor(at / LINES_W) === ram && at % LINES_W >= LINES.d);
  const isWritten = steps.map((_, k) => steps.slice(Math.max(0, k - 1), k + 1).some(({ nets = [] }) => nets.some(writes)));
  steps.forEach((step, k) => {
    for (const n of step.bits ?? []) if (isNew(`bit ${n}`)) {
      const row = Math.floor(n / RAM_COLUMNS), column = n % RAM_COLUMNS, bit = { n, step: k, rect: places.arrayCell(places.ram, column, row), at: 0 };
      for (const line of [LINES.row + row, LINES.colA + column, LINES.colB + column]) { const at = ram * LINES_W + line; if (bits.has(at)) bits.get(at).push(bit); else bits.set(at, [bit]); }
    }
  });

  const lit = new Map();                         // memory block -> its lines that are lit already
  let here = null;                               // where the signal has got to, as a rectangle
  const legs = steps.map((step, k) => {
    const rects = rectsOf(step), next = new Set(gatesOf(steps[k + 1])), nets = (step.nets ?? []).filter((n) => isNew(`net ${n}`)), runs = new Map(), tracks = [];
    if (rects.length) here = rects[0];

    /** Lights a line of a memory block. from: { point, at }, where the light comes from, or nothing if the block knows best. */
    const track = (line, from = null) => {
      const boxes = wiring.lineBoxes(line);
      if (!boxes.length || !isNew(`line ${line}`)) return null;
      const block = Math.floor(line / LINES_W), all = around(boxes), v = all[3] - all[1] > all[2] - all[0] ? 1 : 0, own = bits.get(line) ?? [];      // v: it runs along x or along y
      const read = own.find((bit) => bit.step < k || (bit.step === k && !isWritten[k]));
      if (!from && read) from = { point: middle(read.rect), at: 0 };
      if (!from) {
        // From the nearest line of the block. One that leads to a bit does not begin at the other line that leads there.
        let least = Infinity, by = null;
        for (const o of lit.get(block) ?? []) if (!own.some((bit) => bits.get(o.line)?.includes(bit))) for (const p of o.boxes) for (const q of boxes) if (gap(p, q) < least) { least = gap(p, q); by = { o, point: meeting(p, q) }; }
        if (by) { by.o.goals.push(by.point); from = { point: by.point, at: by.o.step === k ? by.o.from.at + apart(by.o.from.point, by.point) : 0 }; }
      }
      from ??= { point: middle(here ?? all), at: 0 };
      const t = { line, step: k, block, boxes, v, from: { ...from, point: into(all, from.point) }, goals: own.filter((bit) => bit !== read && bit.step >= k).map((bit) => middle(bit.rect)) };
      for (const bit of own) if (bit.step === k && bit !== read) bit.at = Math.max(bit.at, t.from.at + Math.abs(middle(bit.rect)[v] - t.from.point[v]));
      tracks.push(t);
      if (lit.has(block)) lit.get(block).push(t); else lit.set(block, [t]);
      return t;
    };
    /** Lights a net, and then the lines by which it goes on in the memory blocks. */
    const run = (net, source, lead) => {
      const own = linesOf.get(net) ?? [], to = (readers.get(net) ?? []).filter((i) => next.has(i)).map((i) => ({ rect: inside(places.cellRect(i)) }));
      const inward = driver[net] >= 0 ? own.filter((line) => isUsed(Math.floor(line / LINES_W), k)).flatMap((line) => wiring.lineBoxes(line)).map((rect) => ({ rect, any: true })) : [];
      const r = { net, lead, leads: to.length + inward.length > 0, ...(many ? wiring.glance(net, source, [...to, ...inward]) : wiring.run(net, source, [...to, ...inward])) }, first = wiring.start[net];
      runs.set(net, r);
      for (const line of own) {
        let least = Infinity, from = null;
        if (many) from = { point: r.way[0].from, at: lead };
        else for (const q of wiring.lineBoxes(line)) {
          const [i, away] = wiring.nearest(net, q);
          if (away >= least) continue;
          const p = wiring.box(i), v = p[3] - p[1] > p[2] - p[0] ? 1 : 0, point = into(p, meeting(p, q));
          least = away;
          from = { point, at: lead + r.at[i - first] + Math.abs(point[v] - r.entry[i - first]) };
        }
        track(line, from);
      }
      return r;
    };

    // First the nets that a gate or a pad drives, then the lines, then the nets that a memory block drives.
    const later = [];
    for (const net of nets) { const source = wiring.sourceOf(net).map(inside); if (source.length) run(net, source, 0); else later.push(net); }
    for (const line of step.lines ?? []) track(line);
    for (const net of later) {
      // It begins at the pin of a block in which something is lit, the one that is nearest to that.
      const pin = (linesOf.get(net) ?? []).map((line) => ({ line, others: lit.get(Math.floor(line / LINES_W)) ?? [] })).filter(({ others }) => others.length)
        .map(({ line, others }) => ({ line, others, away: Math.min(...others.flatMap((o) => o.boxes.flatMap((p) => wiring.lineBoxes(line).map((q) => gap(p, q))))) })).sort((a, b) => a.away - b.away)[0];
      const t = pin && (track(pin.line) ?? pin.others.find(({ line }) => line === pin.line));
      run(net, t ? t.boxes : here ? [here] : [], t?.step === k ? t.from.at : 0);
    }

    const main = [...runs.values()].find((r) => r.leads) ?? runs.values().next().value;
    if (main) here = [...main.end, ...main.end]; else if (tracks.length) here = tracks.at(-1).boxes[0]; else if (step.bits?.length) here = places.arrayCell(places.ram, step.bits[0] % RAM_COLUMNS, Math.floor(step.bits[0] / RAM_COLUMNS));
    return { things: step, rects, runs, tracks, main, here };
  });
  /** Is there anything else of this wave in a memory block, from step k on? */
  function isUsed(block, k) {
    return steps.some(({ lines = [], bits: own = [] }, i) => i >= k && i <= k + 2 && (lines.some((line) => Math.floor(line / LINES_W) === block) || (block === ram && own.length > 0)));
  }

  for (const leg of legs) {
    leg.far = Math.max(0, ...[...leg.runs.values()].filter((r) => r.leads === leg.main.leads).map((r) => r.lead + r.far));
    leg.path = (leg.main?.way ?? leg.main?.path)?.map(({ at, from, to }) => ({ at: leg.main.lead + at, from, to })) ?? null;
    let longest = -1;
    leg.tracks = new Map(leg.tracks.map(({ line, boxes, v, from, goals }) => {
      const e = from.point[v], ends = goals.length ? goals.map((p) => p[v]) : boxes.flatMap((r) => [r[v], r[v + 2]]), lo = Math.min(e, ...ends), hi = Math.max(e, ...ends), last = hi - e > e - lo ? hi : lo;
      const shapes = (rects) => rects.map((rect) => { const p = into(rect, from.point); return { rect, at: from.at + apart(p, from.point), entry: Math.round(p[v]) }; });
      const far = from.at + Math.abs(last - e), half = Math.min(boxes[0][2] - boxes[0][0], boxes[0][3] - boxes[0][1]) / 2;
      if (goals.length || !leg.main?.leads) leg.far = Math.max(leg.far, far);          // a pin beside the way does not count
      if (!leg.main && far > longest) { longest = far; leg.path = [{ at: from.at, from: from.point, to: from.point.with(v, last) }]; }
      const needed = boxes.filter((r) => r[v] <= hi && r[v + 2] >= lo).map((r) => r.with(v, Math.round(Math.max(r[v], lo - half))).with(v + 2, Math.round(Math.min(r[v + 2], hi + half))));
      return [line, { boxes: shapes(boxes), main: goals.length ? shapes(needed) : null }];
    }));
    leg.path ??= leg.here ? [{ at: 0, from: middle(leg.here), to: middle(leg.here) }] : [];      // a step without wires: the light stands at its things
  }

  const weights = legs.map(({ far }) => HOP + Math.sqrt(far / REACH)), all = weights.reduce((s, w) => s + w, 0), starts = [], own = legs.map(() => new Map());
  for (const list of bits.values()) for (const bit of list) own[bit.step].set(bit.n, bit.at);
  let t = 0;
  const parts = legs.map(({ things, rects, runs, tracks, far, path }, k) => {
    const start = t, end = t += (weights[k] / all) * UNITS, wait = ((end - start) * HOP * GATE_FIRST) / weights[k];
    starts.push(start);
    return { things, rects, runs, tracks, path, bits: own[k], start, end, from: start + wait, slope: far > 0 ? (end - start - wait) / far : 0 };
  });
  return { parts, starts };
}

/** The point of the die where the front is during a step. */
export function frontOf({ path, from, slope }, time) {
  const gone = slope > 0 ? Math.max(0, (time - from) / slope) : Infinity;
  let point = path[0]?.from ?? null;
  for (const p of path) {
    if (gone < p.at) break;
    const long = apart(p.from, p.to), share = long > 0 ? Math.min(1, (gone - p.at) / long) : 1;
    point = [0, 1].map((v) => p.from[v] + (p.to[v] - p.from[v]) * share);
  }
  return point;
}

const middle = ([a, b, c, d]) => [(a + c) / 2, (b + d) / 2];
const apart = ([a, b], [c, d]) => Math.abs(a - c) + Math.abs(b - d);
/** How far two rectangles are from each other, and the point where they meet or come nearest. */
const gap = (p, q) => Math.max(p[0] - q[2], q[0] - p[2], 0) + Math.max(p[1] - q[3], q[1] - p[3], 0);
const meeting = (p, q) => [0, 1].map((v) => (Math.max(p[v], q[v]) + Math.min(p[v + 2], q[v + 2])) / 2);
/** The point of a rectangle that is nearest to a point. */
const into = (r, p) => [0, 1].map((v) => Math.min(r[v + 2], Math.max(r[v], p[v])));
