// Progress, best results, settings and the painted map, kept in the browser between two visits.
//
//   g.save.get('score')   g.save.set('score', { ... })   g.save.clear()
//
// Values live in memory and are written as JSON, one entry per key, a little later and when the page is hidden.  Storage may be
// missing (private windows, embedded pages) or full: the game says so once and goes on without it.  A saved game that this program
// does not understand stays untouched until the player clears it.  Two tabs would overwrite each other's progress: the one that wrote
// last goes on, the other one stops saving and says so.
const PREFIX = 'pamacs.', VERSION = '1', PAINT = 'paint';          // the map of the paint is written by game/paint.js under this key
const WAIT = 2;                                                    // seconds between a change and its writing
const REST = 0.7, STILL = 0.5;                                     // packing the paint takes some 30 ms: done after REST seconds slower than STILL m/s
const NEW_PAINT = 400;                                             // square metres

const TEXT = {
  refused: 'This browser does not let the game save. You can play, but nothing is kept.',
  version: 'The saved game here is from another version. It stays as it is, and nothing new is saved. Settings can clear it.',
  elsewhere: 'The game goes on in another tab. This one saves nothing any more; load the page again to play on here.',
  damaged: 'The saved game here cannot be read. It stays as it is, and nothing new is saved. Settings can clear it.',
};

export class Save {
  name = 'save';

  constructor(g, storage = () => globalThis.localStorage) {
    this.g = g; this.open = storage; this.values = new Map(); this.changed = new Set(); this.trouble = null; this.told = false; this.wait = 0; this.rest = 0; this.area = 0;
    this.read();
    if (typeof addEventListener === 'function') {
      addEventListener('pagehide', () => this.flush(true));
      addEventListener('storage', (e) => { if (e.key?.startsWith(PREFIX) && e.newValue !== null) this.fail('elsewhere', `another tab wrote ${e.key}`); });          // comes only from other tabs
      addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') this.flush(true); });
    }
  }

  // Runs something that the browser may refuse.
  attempt(fn) { try { fn(); } catch (e) { this.fail('refused', e.message); } }
  fail(kind, why) { if (this.trouble) return; this.trouble = kind; console.warn(`Saving is off (${kind}): ${why}`); }

  read() {
    this.attempt(() => {
      const s = this.storage = this.open(); if (!s) throw new Error('there is no storage');
      const found = s.getItem(PREFIX + 'version');
      if (found !== null && found !== VERSION) return this.fail('version', `version ${found} instead of ${VERSION}`);
      for (let i = 0; i < s.length; i++) {
        const k = s.key(i), key = k.slice(PREFIX.length); if (!k.startsWith(PREFIX) || key === 'version' || key === PAINT) continue;
        let v; try { v = JSON.parse(s.getItem(k)); } catch (e) { this.values.clear(); return this.fail('damaged', `${k}: ${e.message}`); }
        this.values.set(key, v);
      }
      s.setItem(PREFIX + 'version', VERSION);                      // also tells at once whether writing is allowed
    });
  }

  init(g) {
    if (g.paint) g.on('pause', (e) => { if (e.on) this.flush(true); });                            // behind a menu or the map nobody notices the packing, and an accident there takes no paint
    if (this.trouble || !g.paint) return;
    try { g.paint.load(); } catch (e) { this.fail('version', e.message); }
    this.area = g.paint.area;
  }

  get(key) { return this.values.get(key); }
  set(key, value) { if (value === undefined) throw new Error('save: no value for ' + key); this.values.set(key, value); this.changed.add(key); if (this.wait <= 0) this.wait = WAIT; }

  clear() {                                                        // everything from the start; the other parts listen to the message
    this.values.clear(); this.changed.clear(); this.trouble = null; this.told = false; this.area = 0;
    this.attempt(() => { const s = this.storage = this.open(); for (const k of Array.from({ length: s.length }, (_, i) => s.key(i))) if (k.startsWith(PREFIX)) s.removeItem(k); s.setItem(PREFIX + 'version', VERSION); });
    this.g.paint?.reset();
    this.g.emit('save', { what: 'cleared' });
  }

  flush(paint = false) {
    if (this.trouble) return;
    this.attempt(() => { for (const k of this.changed) this.storage.setItem(PREFIX + k, JSON.stringify(this.values.get(k))); this.changed.clear(); });
    const p = this.g.paint;
    if (paint && p && !this.trouble && Math.abs(p.area - this.area) > NEW_PAINT) { if (p.save()) this.area = p.area; else this.fail('refused', 'the map of the paint does not fit'); }
  }

  update(g, dt) {
    if (this.trouble) { if (!this.told && g.ui && g.mode !== 'title') { this.told = true; g.ui.say(TEXT[this.trouble], 8); } return; }
    if (this.wait > 0 && (this.wait -= dt) <= 0) this.flush();
    const v = g.player?.vel; this.rest = !v || Math.hypot(v[0], v[1], v[2]) < STILL ? this.rest + dt : 0;
    if (this.rest > REST && g.mode === 'play') { this.rest = -5; this.flush(true); }
  }
}
