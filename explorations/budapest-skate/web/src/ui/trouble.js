// What is shown when something fails.  Works without the game, because the game may be what fails.
//
//   note(text, { key, time, label, act })   a slip of paper at the upper edge; the same key replaces the old slip
//   trouble(kind, why)                      a page that ends the game and offers to start it again
//   watchFiles(), watchGame(g)              turn failed requests, errors and a lost graphics chip into slips and pages
import { h, button, room } from './dom.js';
import { listen, WAITS } from '../core/net.js';

const root = () => document.getElementById('ui'), slips = new Map();

export function note(text, { key = text, time = 6, label = null, act = null } = {}) {
  drop(key);
  let box = document.getElementById('notes'); if (!box) root().append(box = h('div', { id: 'notes', role: 'status' }));
  const e = h('p', { class: 'slip' }, h('span', {}, text), label && button(label, () => { drop(key); act(); }), !time && button('×', () => drop(key), { class: 'x', 'aria-label': 'Close' }));
  slips.set(key, { e, timer: time ? setTimeout(() => drop(key), time * 1000) : 0 }); box.append(e);
}
export function drop(key) { const s = slips.get(key); if (!s) return; clearTimeout(s.timer); s.e.remove(); slips.delete(key); }

const PAGES = {
  webgl: ['No picture', 'This browser does not offer WebGL2, and the city is drawn with it. Current versions of Chrome, Edge, Firefox and Safari do. If yours is one of them, hardware acceleration may be switched off in its settings, or the driver of the graphics chip is very old.', 'Try again'],
  file: ['A file is missing', 'The game asked four times and did not get it. Usually the connection is the reason.', 'Try again'],
  lost: ['The picture is gone', 'The graphics chip was taken away from the page. That happens when a laptop wakes up, when the driver is renewed or when memory runs out. What you have painted is kept.', 'Start again'],
  error: ['Something broke', 'This is a fault of the game and not yours. What you have painted is kept.', 'Start again'],
};
export const kindOf = (e) => (/WebGL2|HDR targets/.test(e.message) ? 'webgl' : /did not arrive/.test(e.message) ? 'file' : 'error');

export function trouble(kind, why = '') {
  if (document.getElementById('trouble')) return;                  // the first failure is the interesting one
  room();                                                          // the interface may not exist yet
  const [title, text, label] = PAGES[kind], go = button(label, () => location.reload(), { class: 'go' });
  document.getElementById('title')?.setAttribute('inert', '');
  root().append(h('section', { id: 'trouble', class: 'page', role: 'alertdialog', 'aria-labelledby': 'trouble-title' },
    h('div', { class: 'sheet' }, h('h2', { id: 'trouble-title' }, title), h('p', {}, text), why && h('p', { class: 'why' }, why), go)));
  go.focus();
}

const short = (url) => url.split('/').slice(-2).join('/');

export function watchFiles() {
  const open = new Set();                                          // files that are being asked for again
  listen((e) => {
    if (e.what === 'again') { open.add(e.url); const left = WAITS.length - WAITS.indexOf(e.wait); note(`The connection is not good. Asking again for ${short(e.url)}, ${left === 1 ? 'the last time' : `${left} tries left`}.`, { key: 'files', time: 0 }); }
    if (e.what !== 'again' && open.delete(e.url) && !open.size) drop('files');
  });
}

export function watchGame(g) {
  g.gpu.canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); g.stop(); trouble('lost'); });
  const heard = (error) => {
    const why = error?.message ?? String(error);
    if (/^Uncaught Region|^Region/.test(why)) { note('A piece of the city did not arrive.', { key: 'region', time: 0, label: 'Ask again', act: () => g.city.retry() }); return; }
    if (/did not arrive/.test(why)) { note('Something in the street did not arrive and is left out.', { key: 'near', time: 8 }); return; }        // lamps, trees, marks on the ground: the game goes on without them
    if (g.within) trouble('error', why); else note(`An error in the game: ${why}`, { time: 12 });             // an error inside a frame ends the loop
  };
  addEventListener('error', (e) => heard(e.error ?? e)); addEventListener('unhandledrejection', (e) => heard(e.reason));
}
