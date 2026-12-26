// What the buttons of the game are called on the device in use.  The tables are those of core/input.js, so a changed key is right here too.
import { KEYS, PAD } from '../core/input.js';

const CODES = { Space: 'Space', ShiftLeft: 'Shift', ShiftRight: 'Shift', Escape: 'Esc', ArrowUp: '↑', ArrowDown: '↓', ArrowLeft: '←', ArrowRight: '→', Enter: 'Enter' };
const XBOX = ['A', 'B', 'X', 'Y', 'LB', 'RB', 'LT', 'RT', 'View', 'Menu', 'L3', 'R3', 'Up', 'Down', 'Left', 'Right'];
const SONY = ['Cross', 'Circle', 'Square', 'Triangle', 'L1', 'R1', 'L2', 'R2', 'Create', 'Options', 'L3', 'R3', 'Up', 'Down', 'Left', 'Right'];
export const TOUCH = { jump: 'Jump', trick: 'Trick', grab: 'Grab', grind: 'Slide', sprint: 'Sprint', reset: 'Reset', up: 'Up', down: 'Down', map: 'Map', pause: 'Menu', fly: 'Fly' };                // the same words stand on the buttons (touch.js) and in the tasks (game/missions.js)

let layout = null;                                                 // code -> letter, for keyboards on which Q is elsewhere
export function readLayout() {
  if (!navigator.keyboard?.getLayoutMap) return;
  navigator.keyboard.getLayoutMap().then((m) => { layout = m; }, (e) => console.warn('Names of keys follow the American layout: ' + e.message));       // frames may forbid the question
}
export const keyName = (code, map = layout) => CODES[code] ?? map?.get(code)?.toUpperCase() ?? code.replace(/^(Key|Digit)/, '');

const isSony = (id) => /DualSense|DualShock|054c|Wireless Controller/i.test(id);

// Name of one button of the game (BUTTONS in core/input.js).  device: 'keyboard' 'pad' 'touch'
export function nameOf(button, device, { map = layout, pad = '' } = {}) {
  if (device === 'touch') return TOUCH[button] ?? null;
  if (device === 'pad') { const i = Object.keys(PAD).find((k) => PAD[k].includes(button)); return i === undefined ? null : (isSony(pad) ? SONY : XBOX)[i]; }
  const code = Object.keys(KEYS).find((c) => KEYS[c].includes(button)); return code ? keyName(code, map) : null;
}
// The same button in a sentence ("Hold W and roll").  In the simple mode one key does every trick, so the texts name only that one; a phone has no other there.
const ONE = { grab: 'trick', grind: 'trick' }, STICK = { pad: 'the left stick forward', touch: 'your left thumb forward' };          // after "Hold"
export function inText(button, device, { simple = false, ...more } = {}) {
  if (button === 'move') return STICK[device] ?? moveKeys(more.map)[0];
  const n = nameOf((simple && ONE[button]) || button, device, more); if (!n) throw new Error(`No key is called {${button}} on ${device}`); return n;
}
export const moveKeys = (map = layout) => ['KeyW', 'KeyA', 'KeyS', 'KeyD'].map((c) => keyName(c, map));
