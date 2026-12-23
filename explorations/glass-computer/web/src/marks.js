// Colour on the chip that means something: the wires of an answer, the pixels of a key
// press, the difference between two worlds, a thin line through the places of a story.
//
// In the normal view colour belongs to the picture and to signals that change. As soon as
// anything else wants to speak, the chip goes grey (`grey`), and colour means only that.
//
//   marks.grey = 1                                    0 normal, 1 no colour of its own; it changes softly
//   marks.set("answer", { colour: "#f8b56a", nets, cells, transistors, bits, rows, pads });
//   marks.clear("answer")                             or marks.clear() for everything
//   marks.wave("answer", { colour, steps: [{ nets }, { nets }, ...], seconds: 2 });
//   marks.pixels({ owner, colours });                 owner: for every pixel a place in colours, or -1
//   marks.differ({ nets, lines, bits, rows })         two worlds; null to end it
//   marks.thread([{ place, label }, ...], 0)          a line through places, stops numbered from 1
//
// nets: numbers of chip.nets; cells: numbers of chip.cells; transistors: numbers of
// chip.transistors; bits: numbers of RAM cells, 256 * row + column; rows: instruction
// numbers, address / 4; pads: names of chip.pads; place: as in Places.resolve.

const FADE = 0.2;                                // seconds in which the grey comes and goes

export class Marks {
  constructor({ chip, renderer, places, labels }) {
    Object.assign(this, { chip, renderer, places, labels, grey: 0, shown: 0, groups: new Map(), stops: [], current: null, changed: false });
  }

  set(name, group) { this.groups.set(name, group); this.changed = true; }
  clear(name = null) {
    if (name === null) this.groups.clear(); else this.groups.delete(name);
    this.changed = true;
  }
  thread(stops, current = null) { Object.assign(this, { stops: stops ?? [], current }); }

  /** Once per frame, before the chip is drawn. */
  frame(dt) {
    this.shown += (this.grey - this.shown) * (1 - Math.exp(-dt / FADE));
    if (!this.changed) return;
    this.changed = false;
    const { rects } = this.chip, shapes = [...this.groups.values()].flatMap(({ nets = [] }) => [...nets].flatMap((n) => Array.from(this.chip.netRects(n), (i) => [rects.x0[i], rects.y0[i], rects.x1[i], rects.y1[i]])));
    this.renderer.setHighlight(shapes);
  }
}
