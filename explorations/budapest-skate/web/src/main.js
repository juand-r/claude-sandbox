// Start of the page.  The title stands in index.html and works before the game has arrived.  With ?tool=1 there is only the picture:
// the tools (tools/shot.mjs, tests) wait for window.game.isReady or window.gameError and drive the game themselves; ?tool=1&ui=1 shows the interface too,
// ?parts=City,Sky loads only these classes of features.js; ?trade=bar,old_restaurant makes every shop one of these (world/facade/room_sheet.js).
import { Start } from './ui/start.js';
import { trouble, kindOf, watchFiles, watchGame } from './ui/trouble.js';

const q = new URLSearchParams(location.search), tool = q.has('tool');
document.documentElement.classList.toggle('tool', tool && !q.has('ui'));
const start = new Start(document.getElementById('title')); watchFiles();
const CODE = 0.04, INIT = 0.55;                                    // shares of the wait: until the program is here, until its parts are ready; the rest is the first view

try {
  const { Game } = await import('./core/loop.js'), { FEATURES } = await import('./features.js'), parts = q.get('parts')?.split(',');
  start.progress(CODE, 'city');
  const game = window.game = new Game(document.getElementById('view'), { tool, compress: q.has('compress'), hidden: q.get('hidden') !== '0', tier: q.get('tier'), trade: q.get('trade'), features: FEATURES.filter((F) => !parts || F.always || parts.includes(F.name)) });
  await game.init((share, what) => start.progress(CODE + (INIT - CODE) * share, what));
  if (!tool) { watchGame(game); game.ui.start(start, INIT); game.run(); }
} catch (e) {
  window.gameError = e.stack ?? String(e);
  trouble(kindOf(e), e.message);
  throw e;
}
