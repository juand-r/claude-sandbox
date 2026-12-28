// What is shown when something fails.  Works without the game, because the game may be what fails.
//
//   note(text, { key, time, label, act })   a slip of paper at the upper edge; the same key replaces the old slip
//   trouble(kind, why)                      a page that ends the game and offers to start it again
//   ask(kind)                               the same as a question before the game is loaded
//   watchFiles(), watchGame(g, visit)       turn failed requests and errors into slips and pages
//   watchPicture(g, visit)                  when the browser takes the graphics context away, the page starts again by itself and goes back to where the player was (core/visit.js)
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
  blocked: ['No picture yet', 'The browser has taken the picture away and does not give it back. Wait a minute, then load the page again with the button of the browser. What you have painted is kept.', 'Try again'],
  lost: ['The picture is gone', 'The browser has taken the graphics chip away from the page. That happens when memory runs out, when a laptop wakes up or when the driver is renewed. What you have painted is kept.', 'Start again'],
  back: ['The picture is gone', 'The browser has taken the graphics chip away from the page. That happens when memory runs out, when a laptop wakes up or when the driver is renewed. The game starts again by itself and brings you back to where you were.', 'Start again now'],
  twice: ['The picture was lost again', 'The browser has taken the picture away twice within a few minutes. Most likely the memory of this device is not enough for the city as it was. What you have painted is kept. With the least memory the game is less sharp and shows less far away.', 'Go on with the least memory', 'To the title'],
  still: ['The picture was lost again', 'The browser has taken the picture away once more, although the game uses the least memory already. It may help to close other pages and programs first. What you have painted is kept.', 'Go on where I was', 'To the title'],
  error: ['Something broke', 'This is a fault of the game and not yours. What you have painted is kept.', 'Start again'],
  fault: ['Something broke', 'This is a fault of the game and not yours. What you have painted is kept.', 'Go on where I was', 'To the title'],
};
const READ = 1.5;                                                  // seconds between the loss of the picture and the new start: the browser needs a moment too
export const kindOf = (e) => (/WebGL2|HDR targets/.test(e.message) ? 'webgl' : /did not arrive/.test(e.message) ? 'file' : 'error');

// act(first): what the buttons do, first: the one that goes on.  Without it the page is loaded again
export function trouble(kind, why = '', act = () => location.reload()) {
  if (document.getElementById('trouble')) return;                  // the first failure is the interesting one
  room();                                                          // the interface may not exist yet
  const [title, text, label, other] = PAGES[kind], go = button(label, () => act(true), { class: 'go' });
  document.getElementById('title')?.setAttribute('inert', '');
  root().append(h('section', { id: 'trouble', class: 'page', role: 'alertdialog', 'aria-labelledby': 'trouble-title' },
    h('div', { class: 'sheet' }, h('h2', { id: 'trouble-title' }, title), h('p', {}, text), why && h('p', { class: 'why' }, why), h('div', { class: 'do' }, go, other && button(other, () => act(false), { class: 'link' })))));
  go.focus();
}

// Before anything large is loaded: the last visits ended by accidents, one soon after the other.  -> true: go on where he was, false: to the title
export const ask = (kind) => new Promise((ok) => trouble(kind, '', (on) => { document.getElementById('trouble').remove(); document.getElementById('title').removeAttribute('inert'); ok(on); }));

const short = (url) => url.split('/').slice(-2).join('/');

export function watchFiles() {
  const open = new Set();                                          // files that are being asked for again
  listen((e) => {
    if (e.what === 'again') { open.add(e.url); const left = WAITS.length - WAITS.indexOf(e.wait); note(`The connection is not good. Asking again for ${short(e.url)}, ${left === 1 ? 'the last time' : `${left} tries left`}.`, { key: 'files', time: 0 }); }
    if (e.what !== 'again' && open.delete(e.url) && !open.size) drop('files');
  });
}

// ---- the picture is lost ----
const SHORT = /out of memory|allocation failed/i;                  // errors of a page that gets no more memory
let over = false;

// Is it the graphics chip or the memory that is missing?  Without the chip many a call fails, sometimes before the browser tells.
export const isLost = (gl, why = '') => !!gl?.isContextLost() || SHORT.test(why);

export async function lost(g, visit) {
  if (over) return; over = true; g?.stop(); g?.save?.flush(true);     // g: null while the game is being made
  const away = document.hidden, state = away ? 'away' : 'lost', kept = visit.leave(state); trouble(kept ? 'back' : 'lost');
  if (away) { await new Promise((ok) => { document.addEventListener('visibilitychange', ok, { once: true }); }); visit.leave(state); }                 // a hidden page would load for nothing, and the browser may need the room
  if (kept) setTimeout(() => location.reload(), READ * 1000);      // otherwise nobody would count how often that happens
}
export function watchPicture(g, visit) { g.gpu.canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); lost(g, visit); }); }

// A fault of the game: the player chooses whether to go on at the same place, which may be the cause.
export function broken(visit, why) { visit.leave('broken'); trouble(visit.note.place ? 'fault' : 'error', why, (on) => { if (!on) visit.forget(); location.reload(); }); }

export function watchGame(g, visit) {
  const heard = (error) => {
    const why = error?.message ?? String(error); if (isLost(g.gpu.gl, why)) { lost(g, visit); return; }
    if (/^Uncaught Region|^Region/.test(why)) { note('A piece of the city did not arrive.', { key: 'region', time: 0, label: 'Ask again', act: () => g.city.retry() }); return; }
    if (/did not arrive/.test(why)) { note('Something in the street did not arrive and is left out.', { key: 'near', time: 8 }); return; }        // lamps, trees, marks on the ground: the game goes on without them
    if (g.within) broken(visit, why); else note(`An error in the game: ${why}`, { time: 12 });             // an error inside a frame ends the loop
  };
  addEventListener('error', (e) => heard(e.error ?? e)); addEventListener('unhandledrejection', (e) => heard(e.reason));
}
