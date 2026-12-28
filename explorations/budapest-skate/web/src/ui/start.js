// The title page.  Its text and its tickets are in index.html, so it can be read before anything else has arrived.  A click before the
// game is ready is kept: the ticket is punched and the game starts by itself.  Until this file is here a few lines in index.html keep it.
import { h } from './dom.js';
import { listen } from '../core/net.js';

export const FIRST_LOAD = 8;                                       // megabytes until the title can be left; measured with tools/loading.mjs, see docs/INTERFACE.md

// What the parts of the game are called while they load.
export const NAMES = {
  code: 'the program', save: 'your last visit', city: 'the plan of the city', roomSheet: 'the rooms behind the windows', far: 'the horizon', farRest: 'the horizon', lampList: 'street lamps', solid: 'firm ground', models: 'lamp posts and benches', landmarks: 'bridges and churches',
  explore: 'a pair of shoes', shaders: 'light', ui: 'paper and pencils', view: 'the houses by the river', skate: 'skates', chase: 'a camera', edges: 'kerbs and rails', score: 'a pot of paint', paint: 'paint', pencil: 'pencils',
  districts: 'thirteen districts', missions: 'things to do', missionMarks: 'things to do', end: 'things to do', enemy: 'whitewash', pamacs: 'a dog', hero: 'a dog', audio: 'sounds', clouds: 'clouds', weather: 'the weather', falling: 'the weather', trees: 'trees', grass: 'grass', reflect: 'windows', probe: 'windows', nearby: 'the street in front of you', marks: 'zebra crossings', props: 'lamp posts and benches', lines: 'fences and steps', wires: 'overhead wires', names: 'street signs', transit: 'trams', traffic: 'cars', people: 'passers-by', water: 'the Danube', lights: 'street lamps', lamps: 'street lamps',
};
const TICKETS = { skate: 'play', explore: 'explore' };

export class Start {
  constructor(root) {
    this.root = root; this.choice = null; this.back = false; this.go = null; this.share = 0; this.what = 'code'; this.bytes = 0;
    this.word = root.querySelector('.word'); this.line = root.querySelector('#load'); this.buttons = Object.entries(TICKETS).map(([id, mode]) => [root.querySelector('#' + id), mode]);
    for (const [b, mode] of this.buttons) { b.addEventListener('click', () => this.choose(mode)); if (b.getAttribute('aria-pressed') === 'true') this.choice = mode; }
    addEventListener('keydown', (e) => { if (/^(Space|Enter|NumpadEnter)$/.test(e.code) && !e.repeat && !root.inert && !this.back && !e.target.closest?.('button, a, input')) { e.preventDefault(); this.choose('play'); } });       // who presses a key wants to play
    listen((e) => { if (e.what === 'here') { this.bytes += e.bytes; this.write(); } });
    this.write();
  }

  // share: 0..1 of everything that must be there before one can start; what: a key of NAMES
  progress(share, what) {
    this.share = Math.max(this.share, share); this.what = what ?? this.what;
    this.word.style.setProperty('--p', this.share.toFixed(3)); this.line.setAttribute('aria-valuenow', Math.round(this.share * 100)); this.write();
  }

  write() {
    if (this.go) return;
    const n = (this.bytes / 1e6).toFixed(1), size = this.bytes < FIRST_LOAD * 1e6 ? `${n} of about ${FIRST_LOAD} MB` : `${n} MB`;
    this.line.replaceChildren(`${this.back ? 'Back to where you were' : this.choice ? 'Punched. Starts by itself' : `Loading ${NAMES[this.what] ?? this.what}`}: `, h('b', {}, Math.floor(this.share * 100) + '%'), ', ' + size);
    this.line.setAttribute('aria-valuetext', this.line.textContent);
  }

  choose(mode) {
    this.choice = mode;
    for (const [b, m] of this.buttons) b.setAttribute('aria-pressed', m === mode);
    if (this.go) this.go(mode); else this.write();
  }

  // After an accident nothing is chosen: the page only covers the way back (core/visit.js).
  comeBack(why) { this.choice = null; this.back = true; this.root.classList.add('back'); this.words = this.root.querySelector('.line'); this.plain = this.words.textContent; this.words.textContent = why; this.write(); }

  // Everything is there: go(mode) begins.  Called at once when a ticket was punched before.
  open(go) {
    this.progress(1); this.go = go; this.line.textContent = '';
    if (this.choice) go(this.choice);
  }

  // What the ticket says to somebody who has been here before.  done, all: numbers of tasks
  known(done, all) { const e = this.buttons[0][0].querySelector('.why'); this.fresh ??= e.textContent; e.textContent = done ? `Go on where you stopped. ${done} of ${all} tasks ${done === 1 ? 'is' : 'are'} done.` : this.fresh; }

  // Back from the game: both tickets are whole again.
  again() { if (this.back) { this.back = false; this.root.classList.remove('back'); this.words.textContent = this.plain; } this.choice = null; for (const [b] of this.buttons) b.setAttribute('aria-pressed', 'false'); }
}
