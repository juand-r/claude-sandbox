// Where the player is, written down every few seconds, so that an accident costs him nothing but the time of loading.
//
//   const visit = new Visit(start), last = await visit.open()   at the start of the page: how the last visit ended, see judge()
//   visit.follow(g)                                             from now on the place comes from the game
//   visit.leave('lost')                                         this page ends by an accident, the next one goes on from here; false when the note could not be kept
//   prepare(g, place), there(g, place), resume(g, place)        put the player back: before the streets are loaded, is his floor there, and when it is
//
// There are two kinds of accidents: the browser takes the graphics context away while the page lives, or it ends the whole page and loads it again, as tablets do when memory runs short.  Both
// end in the same way, with a page that starts.  A new page frees everything (heaps, workers, the chip); a restart inside the old one would hold two games at the worst moment, and every part
// would have to learn how to take itself apart.
const KEY = 'pamacs-visit';                                        // not "pamacs.": core/save.js reads and clears all of those, and takes it as a second game when another tab writes one
const VERSION = 1, EVERY = 3;                                      // seconds between two notes
export const RULES = {
  seen: 600, hidden: 3 * 3600,                                     // seconds of silence after which it is an ordinary visit: when the page was looked at, and when it was hidden
  soon: 300,                                                       // two accidents within so many seconds: nothing goes on by itself any more
  waking: 5,                                                       // seconds after somebody has come back to the page: what is missing then was lost while it slept
  most: 2, kept: 5,                                                // highest step of `thrift` (core/settings.js); accidents that are remembered with their time
};
// How a page ends.  open: without a word, or it lives;  ended: it said good-bye;  lost: it saw that the picture is gone;  away: the same, while nobody looked at it;  broken: a fault of the game

// What the last page left behind.  last: its note or null, now: milliseconds, elsewhere: another tab with the game is alive, so an open note is not the one of a dead page
//   -> {back: the place to go to or null, ticket: or else the one that was punched at the title, why, stop, thrift, accidents: [milliseconds], total}
//   why: '' an ordinary visit;  'gone' the page fell silent while somebody looked at it;  'lost' and 'broken' as above;  'away' it was hidden, and the browser needed the room for something else:
//        no accident, and no reason to save memory.   stop: '', or the question that comes first: 'twice', or 'still' when the game saves all it can already
export function judge(last, now, elsewhere = false) {
  const { thrift = 0, accidents = [], total = 0, state, at, hidden, place, ticket } = last ?? {}, plain = { back: null, ticket: null, why: '', stop: '', thrift, accidents, total };
  if (!last || state === 'ended' || state === 'open' && elsewhere) return plain;
  const away = state === 'away' || state === 'open' && hidden, silent = (now - at) / 1000, on = { ...plain, back: place, ticket: place ? null : ticket };
  if (silent < 0 || silent > (away ? RULES.hidden : RULES.seen)) return plain;
  if (away || state === 'broken') return { ...on, why: away ? 'away' : 'broken' };
  const again = accidents.length > 0 && at - accidents.at(-1) < RULES.soon * 1000;
  return { ...on, why: state === 'lost' ? 'lost' : 'gone', stop: !again ? '' : thrift < RULES.most ? 'twice' : 'still', thrift: Math.min(RULES.most, thrift + 1), accidents: [...accidents, at].slice(-RULES.kept), total: total + 1 };
}

// Where the note lies: in the storage of the browser.  Where that is refused or full, the name of the window takes it, which lives through a new start of the page, but no longer than its tab.
class Shelf {
  constructor(win) { this.win = win; this.own = false; }           // own: this tab alone knows the note
  attempt(fn) { if (this.own) return null; try { return fn(this.win.localStorage); } catch (e) { this.own = true; console.warn(`The place is kept in the name of the window: ${e.message}`); return null; } }
  get() {
    const { name } = this.win, notes = [this.attempt((s) => s.getItem(KEY)), name.startsWith(KEY) ? name.slice(KEY.length) : null].map(read).filter(Boolean);
    return notes.sort((a, b) => b.at - a.at)[0] ?? null;
  }
  set(note) { const text = JSON.stringify(note); this.attempt((s) => s.setItem(KEY, text)); if (this.own) this.win.name = KEY + text; }
}
function read(text) {
  if (text === null) return null; let note = null;
  try { note = JSON.parse(text); } catch (e) { console.warn(`The note about the last visit cannot be read: ${e.message}`); }
  return note?.v === VERSION ? note : null;
}

export class Visit {
  // start: the title (ui/start.js), whose `choice` is the ticket that was punched
  constructor(start, win = window, now = Date.now) {
    this.start = start; this.win = win; this.now = now; this.shelf = new Shelf(win); this.g = null; this.mine = this.over = false; this.woke = -Infinity;
    this.note = { v: VERSION, state: 'open', hidden: false, place: null, ticket: null };
  }

  async open() {
    const last = this.shelf.get(), { back, thrift, accidents, total } = this.last = judge(last, this.now(), await this.elsewhere());
    Object.assign(this.note, { place: back, thrift, accidents, total }); this.listen(); return this.last;
  }

  // A page with the game holds a lock as long as it lives.  Without locks, or with a note that no other tab can read, every page counts as the only one.
  async elsewhere() {
    const { locks } = this.win.navigator; this.locks = this.shelf.own || !locks ? null : locks; if (!this.locks) return false;
    try { return (await locks.query()).held.some((l) => l.name === KEY); } catch (e) { console.warn(`The browser does not tell whether the game runs in another tab: ${e.message}`); this.locks = null; return false; }
  }
  // Of several tabs the one that was looked at last writes the note: it takes the lock away from the others.
  claim() {
    const hold = () => { this.mine = true; this.write(); return new Promise(() => {}); }; if (!this.locks) { hold(); return; }
    this.locks.request(KEY, { steal: true }, hold).catch((e) => { this.mine = false; if (e.name !== 'AbortError') throw e; });
  }

  listen() {
    const { win } = this, doc = win.document, seen = () => { const hidden = this.note.hidden = doc.visibilityState === 'hidden'; if (!hidden && !this.mine) this.claim(); else this.write(); };
    seen(); doc.addEventListener('visibilitychange', () => { this.woke = this.now(); seen(); }); win.setInterval(() => this.write(), EVERY * 1000);
    win.addEventListener('pagehide', () => { if (this.note.state === 'open') { this.note.state = 'ended'; this.write(); } });
    win.addEventListener('pageshow', (e) => { if (e.persisted && this.note.state === 'ended') { this.note.state = 'open'; this.write(); } });                      // the page was kept and comes back alive
  }

  get asleep() { return this.note.hidden || this.now() - this.woke < RULES.waking * 1000; }

  write() {
    const { g, note } = this; if (!this.mine || this.over) return;
    if (g) { const p = describe(g); if (p !== undefined) note.place = p; note.thrift = g.settings.thrift; }
    note.ticket = this.start.choice; note.at = this.now(); this.shelf.set(note);
  }

  follow(g) { this.g = g; g.visit = this; if (g.settings.raised) g.settings.keep(); this.write(); }              // `thrift` has gone up: it is remembered for the device
  leave(state) { this.over = false; this.note.state = state; this.write(); this.over = true; const kept = this.shelf.get(); return this.mine && kept?.state === state && kept.at === this.note.at; }
  forget() { this.g = this.note.place = this.start.choice = null; this.leave('ended'); }              // the next visit is an ordinary one
}

// ---- the place ----
const TALL = 3;                                                    // metres from the eyes down to a floor that he may have stood on
const round = (v, k = 100) => Math.round(v * k) / k;

// null: he is at the title; undefined: on a journey, on the way back or in the middle of a jump, where the last note is the better one
export function describe(g) {
  const { clock: c, cam, player: p, missions: m } = g; if (g.ui.title.back || g.ui.travels.busy) return undefined; if (g.mode === 'title') return null;
  const at = { mode: g.mode, hour: round(c.hour, 1000), day: c.day, speed: c.speed, weather: g.weather };
  if (g.mode === 'explore') return { ...at, pos: cam.pos.map((v) => round(v)), yaw: round(cam.yaw, 1000), pitch: round(cam.pitch, 1000), fly: g.explore.flying };
  if (!g.skate.stands) return undefined;
  return { ...at, pos: p.pos.map((v) => round(v)), yaw: round(p.heading, 1000), task: m.active ? { id: m.active.id, step: m.index, time: round(m.time, 10) } : null };
}

// While the title still covers the picture: hour and weather, and the camera or Pamacs at the place, so that only its streets are fetched.  Bridges and churches come at once too, he may stand on one.
export function prepare(g, { mode, pos, yaw, pitch, hour, day, speed, weather, task }) {
  Object.assign(g.clock, { hour, day, speed }); g.weather = weather; g.sky.settle(); g.early = false;
  if (mode === 'play') { const q = task && g.missions.origin(task.id, task.step); if (q) g.skate.place(q[0], q[2], q[3]); else g.skate.place(pos[0], pos[2], yaw, pos[1]); return; }            // a race begins again
  g.setMode('explore'); g.player = null; g.explore.flying = true; Object.assign(g.cam, { pos: [...pos], yaw, pitch });              // a walker hangs in the air until his floor is there
}

// Is the floor there on which he stood?  A bridge comes later than the quay below it.  g.skate knows it by itself (`waiting`).
export function there(g, { mode, pos: [x, y, z], fly }) {
  if (mode === 'play' || fly) return true; if (!g.solid.ready(x, z)) return false;
  const floor = g.solid.heightAt(x, z, y); return g.landmarks.done || floor !== undefined && y - floor < TALL;
}

export function resume(g, { mode, pos, yaw, pitch, fly, task }) {
  if (mode === 'explore') { if (!fly) { g.explore.place(pos[0], pos[2], yaw, pos[1]); g.cam.pitch = pitch; } return; }
  g.missions.from = { pos, yaw, task }; g.setMode('play');
}
