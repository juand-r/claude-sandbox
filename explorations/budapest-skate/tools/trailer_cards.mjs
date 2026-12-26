// The letters of the trailer as PNG files with a clear ground, in the hand and with the word of the title page (web/index.html).
//   node tools/trailer_cards.mjs <dir> [--size 1280x720]
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { serve } from './serve.mjs';
import { args } from './shot.mjs';

const { chromium } = createRequire(import.meta.url)('playwright'), a = args(process.argv.slice(2)), dir = a._[0], [width, height] = (a.size ?? '1280x720').split('x').map(Number); fs.mkdirSync(dir, { recursive: true });
const word = '<svg class="word" viewBox="-46 -236 848 306"><use href="#cords"/></svg>';
const CARDS = {
  line1: { at: 'low', text: 'All of Budapest is a pencil drawing.' },
  line2: { at: 'low', text: 'A dog on skates paints it real.' },
  enemy: { at: 'low', text: 'The Meszelő cannot bear colour.' },
  city: { at: 'low', text: 'Or just walk, or fly, at any hour of any day.' },
  title: { at: 'middle', text: word + '<p>skate through Budapest</p>' },
  end: { at: 'middle', text: word + '<p>skate through Budapest</p><small>The idea: Off the Page: skate through Vancouver, by Dan Luu<br>The map: © OpenStreetMap contributors<br>All other sources: in the credits of the game</small>' },
};
const { server, port } = await serve(), browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width, height } }), html = fs.readFileSync(new URL('../web/index.html', import.meta.url), 'utf8'), cords = html.match(/<svg[^>]*>\s*(<path class="rule"[\s\S]*?)<\/svg>/)[1];
  await page.route('**/trailer_card.html', (r) => r.fulfill({ contentType: 'text/html; charset=utf-8', body: `<!doctype html><style>
    @font-face { font-family: Hand; src: url(/data/ui/hand.woff2); } @font-face { font-family: Sign; src: url(/data/ui/sign.woff2); }
    html, body { margin: 0; height: 100%; } body { display: flex; flex-direction: column; align-items: center; font-family: Hand; color: #26313a; text-align: center; font-size: ${height / 720 * 34}px; }
    .low { justify-content: flex-end; } .low div { background: #f7f4ecee; padding: .35em 1em .45em; margin-bottom: 1.5em; border-radius: .2em; } .middle { justify-content: center; } p { margin: .2em 0 0; font-size: 1.25em; } small { margin-top: 2.4em; font-size: .62em; line-height: 1.65; }
    .word { width: ${width * 0.5}px; } .word path { fill: none; stroke: var(--c); stroke-width: var(--w); stroke-linecap: round; stroke-linejoin: round; } .rule, .word use { display: none; }
    .c0, .c6 { --c: #26313a; } .c1, .c4 { --c: #1f4a63; } .c2 { --c: #2d3c46; } .c3 { --c: #2b6480; } .c5 { --c: #a63a24; } .c7 { --c: #1b3d52; }</style><body></body>` }));
  await page.goto(`http://127.0.0.1:${port}/trailer_card.html`); await page.evaluate(() => Promise.all(['Hand', 'Sign'].map((f) => document.fonts.load(`20px ${f}`, 'aő©'))));
  for (const [name, c] of Object.entries(CARDS)) { await page.evaluate(([at, text]) => { document.body.className = at; document.body.innerHTML = at === 'low' ? `<div>${text}</div>` : text; }, [c.at, c.text.replace('<use href="#cords"/>', cords)]); await page.waitForTimeout(150); await page.screenshot({ path: path.join(dir, name + '.png'), omitBackground: true }); }
} finally { await browser.close(); server.close(); }
