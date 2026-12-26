// The few things of the DOM that the interface needs.

// h('button', { class: 'go', onclick: fn, 'aria-label': 'Close' }, 'text', node, ...)
export function h(tag, props = {}, ...children) {
  const e = document.createElement(tag); set(e, props); e.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false)); return e;
}

export function svg(tag, props = {}, ...children) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag); set(e, props); e.append(...children); return e;
}

function set(e, props) {
  for (const [k, v] of Object.entries(props)) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'hidden') e.hidden = !!v; else e.setAttribute(k, v === true ? '' : v);
  }
}

// These write only when something changes, so they may be called in every frame.
export function text(e, s) { if (e.shown !== s) { e.shown = s; e.textContent = s; } }
export function flag(e, name, on) { const k = 'is_' + name; if (e[k] !== on) { e[k] = on; e.classList.toggle(name, on); } }
export function style(e, name, v) { const k = 'css_' + name; if (e[k] !== v) { e[k] = v; e.style.setProperty(name, v); } }
export function hide(e, on) { if (e.hidden !== on) e.hidden = on; }

// How much room the window has, counted in letters: their size is the choice of the player and of the browser, and CSS cannot ask for it.
// The style sheet reads the classes: narrow (not everything fits side by side), upright, tall (a phone held upright), slim (the same with large letters), flat (a phone held across), tight (the same with large letters).
const ROOM = { narrow: (w) => w < 85, upright: (w, h) => h > w, tall: (w, h) => w < 43 && h > w, slim: (w, h) => w < 23.5 && h > w, flat: (w, h) => h < 32 && w >= h, tight: (w, h) => h < 20.5 && w >= h };
export const shape = (w, h) => Object.keys(ROOM).filter((k) => ROOM[k](w, h));                     // w, h: of the window, in rem
export function room() {                                           // sets the classes and returns the pixels of 1 rem
  const e = document.documentElement, rem = parseFloat(getComputedStyle(e).fontSize), now = shape(innerWidth / rem, innerHeight / rem);
  for (const k in ROOM) flag(e, k, now.includes(k)); return rem;
}

// A button that calls fn.  Keys and the gamepad reach it like the mouse.
export const button = (label, fn, props = {}) => h('button', { type: 'button', ...props, onclick: fn }, label);
