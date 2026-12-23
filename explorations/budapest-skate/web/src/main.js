import { Game } from './core/loop.js';
import { FEATURES } from './features.js';

const q = new URLSearchParams(location.search), parts = q.get('parts')?.split(','), canvas = document.getElementById('view');
try {
  const game = window.game = new Game(canvas, { tool: q.has('tool'), compress: q.has('compress'), hidden: q.get('hidden') !== '0', tier: q.get('tier'), features: FEATURES.filter((F) => !parts || F.always || parts.includes(F.name)) });
  await game.init((share, what) => { document.getElementById('progress').textContent = `${Math.round(share * 100)}% ${what}`; });
  document.getElementById('progress').remove();
  if (!game.tool) game.run();
} catch (e) {
  window.gameError = e.stack ?? String(e);
  document.getElementById('progress').textContent = e.message;
  throw e;
}
