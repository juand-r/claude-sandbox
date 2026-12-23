// What the page shows on top of the machine: an answer, the screen by cause, two worlds,
// or nothing. One at a time, so that colour on the chip always means one thing.
//
//   lenses.add("answer", { open(what) {}, close() {}, frame(dt) {}, escape() { return false; } });
//   lenses.open("answer", { x, y });       closes the one that is open
//   lenses.current                         "answer", or null
//
// open() may be asynchronous. escape() is called for the Escape key and returns true if the
// lens has done something with it; otherwise the lens is closed. keys(bits) is called when the
// keys of the game change and returns true if the lens has taken care of them; otherwise they go
// to the machine. All parts but open and close may be left out.

export class Lenses {
  /** changed(name): called after a lens has opened or closed, with its name or null. */
  constructor(changed = () => {}) { Object.assign(this, { changed, all: new Map(), current: null }); }

  add(name, lens) {
    if (this.all.has(name)) throw new Error(`There is a lens "${name}" already`);
    this.all.set(name, lens);
  }
  open(name, what) {
    const lens = this.all.get(name);
    if (!lens) throw new Error(`There is no lens "${name}"`);
    this.close();
    this.current = name;
    document.body.dataset.lens = name;
    this.changed(name);
    return lens.open(what);
  }
  close() {
    const { current } = this;
    if (!current) return;
    this.current = null;
    delete document.body.dataset.lens;
    this.all.get(current).close();
    this.changed(null);
  }
  frame(dt) { this.all.get(this.current)?.frame?.(dt); }
  /** Returns true if the lens has used the keys. */
  keys(bits) { return this.all.get(this.current)?.keys?.(bits) ?? false; }
  /** Returns true if there was something to leave. */
  escape() {
    if (!this.current) return false;
    if (!this.all.get(this.current).escape?.()) this.close();
    return true;
  }
}
