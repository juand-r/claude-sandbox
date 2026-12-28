// Start of the page.  The title stands in index.html and works before the game has arrived.  With ?tool=1 there is only the picture:
// the tools (tools/shot.mjs, tests) wait for window.game.isReady or window.gameError and drive the game themselves; ?tool=1&ui=1 shows the interface too,
// ?parts=City,Sky loads only these classes of features.js; ?trade=bar,old_restaurant makes every shop one of these (world/facade/room_sheet.js).
import { Start } from './ui/start.js';
import { trouble, ask, kindOf, watchFiles, watchGame, watchPicture, isLost, lost, broken } from './ui/trouble.js';
import { Visit, RULES } from './core/visit.js';

const q = new URLSearchParams(location.search), tool = q.has('tool');
document.documentElement.classList.toggle('tool', tool && !q.has('ui'));
const start = new Start(document.getElementById('title')); watchFiles();
const CODE = 0.04, INIT = 0.55;                                    // shares of the wait: until the program is here, until its parts are ready; the rest is the first view
const BACK = { lost: 'The browser had taken the picture away.', gone: 'The browser had closed the game.', away: 'The browser had put the game away.', broken: 'The game had stopped.' };
const TRIES = 16, PAUSE = 500;                                     // ms; after a lost picture the browser may need some seconds until it gives a new one
const canvas = document.getElementById('view'), visit = new Visit(start); let gl = null, game = null, last = {};

try {
  if (!tool) {                                                     // how did the last visit end?
    last = await visit.open(); if (last.stop) { if (await ask(last.stop)) last.thrift = RULES.most; else last.back = last.ticket = null; }
    if (last.back) start.comeBack(BACK[last.why]); else if (last.ticket) start.choose(last.ticket);
  }
  const { Game } = await import('./core/loop.js'), { FEATURES } = await import('./features.js'), { contextOf } = await import('./core/gl.js'), parts = q.get('parts')?.split(',');
  start.progress(CODE, 'city');
  gl = contextOf(canvas); if (last.why) for (let i = 0; i < TRIES && !gl; i++) { await new Promise((ok) => { setTimeout(ok, PAUSE); }); gl = contextOf(canvas); }
  game = window.game = new Game(canvas, { tool, compress: q.get('compress'), picture: +q.get('picture') || null, touch: q.get('touch') === '1', hidden: q.get('hidden') !== '0', tier: q.get('tier'), thrift: last.thrift ?? (+q.get('thrift') || 0), trade: q.get('trade'), features: FEATURES.filter((F) => !parts || F.always || parts.includes(F.name)) });
  if (!tool) watchPicture(game, visit);
  await game.init((share, what) => start.progress(CODE + (INIT - CODE) * share, what));
  if (!tool) { watchGame(game, visit); game.ui.start(start, INIT, last); visit.follow(game); game.run(); }
} catch (e) {
  if (!tool && isLost(gl, e.message)) lost(game, visit);           // nothing works then, and nothing of it is a fault of its own
  else {
    window.gameError = e.stack ?? String(e); const kind = kindOf(e);
    if (tool) trouble(kind, e.message); else if (kind === 'error') broken(visit, e.message); else { visit.leave('away'); trouble(kind === 'webgl' && last.why ? 'blocked' : kind, e.message); }           // the next try goes on from here
    throw e;
  }
}
