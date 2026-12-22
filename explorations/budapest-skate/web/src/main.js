import { Game } from './core/loop.js';

const q = new URLSearchParams(location.search), canvas = document.getElementById('view');
try {
  const game = window.game = new Game(canvas, { tool: q.has('tool'), tier: q.get('tier') });
  await game.init((share, what) => { document.getElementById('progress').textContent = `${Math.round(share * 100)}% ${what}`; });
  document.getElementById('progress').remove();
  if (!game.tool) game.run();
} catch (e) {
  window.gameError = e.stack ?? String(e);
  document.getElementById('progress').textContent = e.message;
  throw e;
}
