// The way back (web/src/core/visit.js) in the real game: takes the graphics context away, or ends the whole page, in many moments, and looks where the player is afterwards.
//
//   node tests/visit_page.mjs [--out dir] [--size 640x400] [--scale 0.4] [--only walk,race] [--all] [--talk]        in Chromium; --all: with trees, people and all the rest, which takes much longer
//   node tests/visit_page.mjs --webkit [tools/webkit.mjs]                                         in WebKitGTK: a module with webkit({size}) -> {go, run, shot, close}
//   node tests/visit_page.mjs --only chance [--places 5] [--seed 1]                               on streets that nobody has chosen
//
// One visit goes on through all accidents.  Between them the list of accidents is emptied, because the second one within a few minutes ends at a page that asks; that has its own scene.
// The scenes end by a state and never by a time: a picture takes seconds with the software renderer.
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
import { serve } from '../tools/serve.mjs';
import { slot, args } from '../tools/shot.mjs';

const a = args(process.argv.slice(2)), out = a.out ?? path.join(process.env.TMPDIR ?? '/tmp', 'pamacs-visit'), size = a.size ?? '640x400', only = a.only?.split(','), t0 = Date.now(); fs.mkdirSync(out, { recursive: true });
const say = (...x) => console.log(((Date.now() - t0) / 1000).toFixed(1).padStart(7), ...x), sleep = (ms) => new Promise((ok) => { setTimeout(ok, ms); }); let wrong = 0;
const PARTS = 'Save,Ui,City,Far,Solid,Models,Landmarks,Edges,Explore,Skate,Chase,Paint,Pencil,Enemy,Pamacs,Score,Districts,Missions,MissionMarks,End';
const NEAR = 1.5, TURN = 0.06, LATER = 0.1;                        // what may differ afterwards: metres, radians, hours of the clock

// Chromium with the functions that the scenes need.  kill ends the process of the page, like a system without memory: nothing of the page runs any more.
async function chromium() {
  const release = await slot(), [width, height] = size.split('x').map(Number), browser = await createRequire(import.meta.url)('playwright').chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-watchdog', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'] });
  const context = await browser.newContext({ viewport: { width, height }, hasTouch: true, isMobile: true }); let page = null;
  const fresh = async () => { page = await context.newPage(); page.setDefaultTimeout(600000); page.on('pageerror', (e) => { wrong++; say('ERROR', (e.stack ?? e.message).slice(0, 700)); }); page.on('console', (m) => { if (m.type() === 'error' && !/context|WebGL/i.test(m.text())) { wrong++; say('ERROR', m.text().slice(0, 300)); } }); };
  await fresh();
  return {
    go: (url) => page.goto(url, { waitUntil: 'commit' }), shot: (file) => page.screenshot({ path: file }), close: async () => { await browser.close(); release(); },
    run: (code) => page.evaluate(`(() => { ${code} })()`).catch((e) => { if (/context was destroyed|navigat/i.test(e.message)) return undefined; throw e; }),         // the page has just started again
    kill: async () => { const old = page; old.on('crash', () => {}); await fresh(); const c = await context.newCDPSession(old); c.send('Page.crash').catch(() => {}); await sleep(1500); },
  };
}

// The same for WebKit.  Its process of the page is a child of the child of the driver that this program has started.
function pageProcesses() {
  const all = fs.readdirSync('/proc').filter((d) => /^\d+$/.test(d)).flatMap((d) => { try { const s = fs.readFileSync(`/proc/${d}/stat`, 'utf8'), end = s.lastIndexOf(')'); return [{ pid: +d, up: +s.slice(end + 2).split(' ')[1], name: s.slice(s.indexOf('(') + 1, end) }]; } catch (e) { if (/ENOENT|ESRCH/.test(e.code)) return []; throw e; } });      // some end while one reads
  const below = (pid) => all.filter((p) => p.up === pid).flatMap((p) => [p, ...below(p.pid)]); return below(process.pid).filter((p) => /^WebKitWebProc/.test(p.name)).map((p) => p.pid);
}
async function webkit() {
  const w = await (await import(a.webkit === true ? '../tools/webkit.mjs' : path.resolve(a.webkit))).webkit({ size });
  return { ...w, run: (code) => w.run(code).catch((e) => { if (/navigat|reload|not found|no such|context/i.test(e.message)) return undefined; throw e; }), kill: async () => { for (const pid of pageProcesses()) process.kill(pid, 'SIGKILL'); await sleep(2000); } };
}

const b = a.webkit ? await webkit() : await chromium(), { server, port } = await serve(), url = `http://127.0.0.1:${port}/index.html?tier=low${a.all ? '' : '&parts=' + PARTS}`;
const until = async (what, test, seconds = 600) => { let n = 0; for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(200)) { if (await b.run(`const g = window.game, t = document.getElementById('trouble'); try { return !!(${test}); } catch { return false; }`)) return; if (a.talk && ++n % 100 === 0) say('  waits for', what, await b.run('const g = window.game; return document.getElementById("load")?.textContent + " " + g?.ui?.screen + " " + g?.features?.filter((f) => f.done === false).map((f) => f.name)')); } throw new Error(`Waited in vain for: ${what}.  ${await b.run('return String(window.gameError ?? "") + document.getElementById("ui").innerText.slice(0, 400)')}`); };
const see = (expr) => b.run(`const g = window.game; return JSON.stringify(${expr})`).then((s) => (s ? JSON.parse(s) : undefined));
const playing = () => until('the game', `!window.old && g.ui.screen === 'play' && !g.ui.travels.busy && !g.skate.waiting && g.solid.ready(...(g.player?.pos ?? g.cam.pos).filter((_, i) => i !== 1))`);        // everything farther away may still be on its way
const LOSE = `g.gpu.gl.getExtension('WEBGL_lose_context').loseContext()`, mark = () => b.run('window.old = true');
const shot = (name) => b.shot(path.join(out, name.replace(/[ ,]+/g, '_') + '.png'));
const turned = (p, q) => Math.abs(Math.atan2(Math.sin(p - q), Math.cos(p - q)));

// What must be the same afterwards.  start: where a race begins again, instead of the place
function compare(name, was, is, start) {
  const p = start ?? was.pos, d = is.pos && Math.hypot(is.pos[0] - p[0], is.pos[2] - p[2]), faults = [];
  if (is.mode !== was.mode) faults.push(`mode ${is.mode}`); if (!(d < NEAR)) faults.push(`${d?.toFixed(1)} m away`); if (!start && !(Math.abs(is.pos?.[1] - was.pos[1]) < NEAR)) faults.push(`${(is.pos?.[1] - was.pos[1]).toFixed(1)} m higher`);
  if (!start && !(turned(is.yaw, was.yaw) < TURN)) faults.push(`direction ${is.yaw} for ${was.yaw}`); if (was.mode === 'explore' && (is.fly !== was.fly || Math.abs(is.pitch - was.pitch) > TURN)) faults.push(`fly ${is.fly}, pitch ${is.pitch}`);
  if (is.day !== was.day || is.weather !== was.weather || is.speed !== was.speed || Math.abs(is.hour - was.hour) > LATER) faults.push(`day ${is.day}, hour ${is.hour}, ${is.weather}, speed ${is.speed}`);
  if (was.task && (is.task?.id !== was.task.id || is.task?.step !== was.task.step)) faults.push(`task ${JSON.stringify(is.task)} for ${JSON.stringify(was.task)}`);
  wrong += faults.length; say(faults.length ? 'WRONG' : 'right', name, faults.join('; '), `| ${JSON.stringify(was)} -> ${JSON.stringify(is)}`);
}

// One accident.  how: code that takes the picture away, or a function; at: the state in which it happens
async function accident(name, how, { start = null, thrift = 1, why = 'lost' } = {}) {
  await b.run(`const g = window.game; g.visit.note.accidents.length = 0; g.settings.set('thrift', 0); g.visit.write();`); const was = await see('g.visit.note.place'), points = await see('g.missions.count'); await shot(name + '-1');
  await mark(); const t = Date.now(); if (typeof how === 'string') { await b.run(`const g = window.game; ${how}`); await until('the page of the loss', `t`); await shot(name + '-2'); } else await how();
  await until('the way back', '!window.old && document.querySelector("#title.back")'); await shot(name + '-3'); await playing(); const is = await see('(g.visit.write(), g.visit.note.place)');
  say(name, 'back after', ((Date.now() - t) / 1000).toFixed(1), 's'); compare(name, was, is, start); await shot(name + '-4');
  await until('the settings are stored', `JSON.parse(localStorage['pamacs.settings']).thrift === g.settings.thrift`); const now = await see('({ thrift: g.settings.thrift, kept: JSON.parse(localStorage["pamacs.settings"]).thrift, why: g.visit.last.why, count: g.missions.count })');
  if (now.thrift !== thrift || now.kept !== thrift || now.why !== why || now.count !== points) { wrong++; say('WRONG', name, JSON.stringify(now)); }
}

const goTo = async (code) => { await b.run(`const g = window.game; ${code}`); await sleep(500); await playing(); };
const mode = async (m) => { if (await see('g.mode') !== m) { await b.run(`game.ui.leave(); document.getElementById('${m === 'play' ? 'skate' : 'explore'}').click();`); await playing(); } await b.run('game.missions.cancel?.();'); };
const SKATE = (x, z, yaw) => `g.missions.cancel(); g.skate.place(${x}, ${z}, ${yaw});`;

const scenes = {
  // The visit begins with a ticket that is punched before the program is there, and the picture goes while everything loads: the ticket stays punched.
  async loading() {
    await b.run('localStorage.clear()'); await b.go(url); await b.run('document.getElementById("explore").click()'); say('ticket:', await b.run('return document.getElementById("explore").getAttribute("aria-pressed") + ", program there: " + !!window.game + ", " + document.getElementById("load").textContent'));
    await until('the context', 'g.gpu.gl'); await b.run(`const g = window.game; g.settings.set('resolution', ${a.scale ?? 0.4}); window.old = true; ${LOSE}`); await until('the page of the loss', 't'); say('lost while it loads:', await b.run('return document.querySelector("#trouble p").textContent')); await until('the new page', '!window.old && window.game');
    say('again:', await b.run('return document.getElementById("load").textContent')); await playing(); const s = await see('({ mode: g.mode, thrift: g.settings.thrift, total: g.visit.note.total })'); if (s.mode !== 'explore' || s.thrift !== 1 || s.total !== 1) wrong++; say('begun by itself:', JSON.stringify(s)); await shot('loading');
  },
  async walk() {                                                   // on the Chain Bridge, which comes later than the quays below it
    await mode('explore'); await goTo(`const o = g.landmarks.list.find((l) => /chain/i.test(l.name)).one.center; g.explore.flying = true; g.cam.pos = [o[0], 140, o[2]];`); await until('the bridge', 'g.landmarks.list.find((l) => /chain/i.test(l.name)).solid');
    await goTo(`const p = g.cam.pos; g.explore.place(p[0], p[2], 2.2, 130); g.cam.pitch = 0.1; Object.assign(g.clock, { hour: 20.7, day: 300, speed: 0 }); g.weather = 'rain'; g.sky.settle();`); await accident('walk', LOSE);
  },
  async fly() { await mode('explore'); await goTo(`g.explore.flying = true; g.explore.vel = [0, 0, 0]; Object.assign(g.cam, { pos: [1330, 190, -420], yaw: 0.7, pitch: -0.45 }); Object.assign(g.clock, { hour: 7.2, day: 120, speed: 60 }); g.weather = 'fair'; g.sky.settle();`); await accident('fly', LOSE); },
  async skate() { await mode('play'); await goTo(SKATE(744, 513, -0.54)); await goTo(`g.missions.start('v1', 2); g.clock.speed = 0;`); await accident('skate', LOSE); },
  async race() { await mode('play'); await goTo(SKATE(529, -20, 3.1)); await goTo(`g.missions.start('v2', 0);`); await accident('race', LOSE, { start: await see('g.missions.byId.get("v2").steps[0].from') }); },
  async map() { await mode('play'); await goTo(SKATE(1461, -689, 2.42)); await b.run(`window.game.ui.open('map')`); await until('the map', 'g.ui.map.complete && !g.ui.map.dirty'); await accident('map', LOSE); },
  // Nobody looks at the page: no accident, and it waits with the new start.
  async hidden() {
    await mode('play'); await goTo(SKATE(744, 513, -0.54)); await b.run(`window.game.visit.note.accidents.length = 0; window.game.settings.set('thrift', 0);`);
    const show = (on) => `Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => '${on ? 'visible' : 'hidden'}' }); Object.defineProperty(document, 'hidden', { configurable: true, get: () => ${!on} }); document.dispatchEvent(new Event('visibilitychange'));`;
    await b.run(show(false)); const was = await see('g.visit.note.place'); await mark(); await b.run(`const g = window.game; ${LOSE}`); await until('the page of the loss', 't'); await sleep(4000); if (!await b.run('return window.old === true')) { wrong++; say('WRONG', 'it did not wait'); }
    await b.run(show(true)); await until('the way back', '!window.old && document.querySelector("#title.back")'); say('hidden:', await b.run('return document.querySelector("#title .line").textContent')); await playing(); compare('hidden', was, await see('(g.visit.write(), g.visit.note.place)')); const s = await see('[g.settings.thrift, g.visit.last.why, g.visit.note.accidents.length]'); if (String(s) !== '0,away,0') { wrong++; say('WRONG', JSON.stringify(s)); }
  },
  async killed() { await mode('explore'); await goTo(`g.explore.flying = true; g.cam.pos = [600, 130, -400]; g.cam.yaw = 1; g.cam.pitch = -0.1;`); await accident('killed', async () => { await b.kill(); await b.go(url); }, { why: 'gone' }); },
  // The second accident within a few minutes: a page that asks, then the least memory.
  async twice() {
    await mode('play'); await goTo(SKATE(744, 513, -0.54)); await b.run(`const g = window.game; g.settings.set('thrift', 0); g.visit.note.accidents = [Date.now() - 60000]; g.visit.write();`); const was = await see('g.visit.note.place'); await mark(); await b.run(`const g = window.game; ${LOSE}`);
    await until('the question', '!window.old && t'); await shot('twice-1'); say('twice:', await b.run('return document.querySelector("#trouble").innerText.replace(/\\n+/g, " | ") + "; the game was loaded: " + !!window.game')); await b.run('document.querySelector("#trouble .go").click()');
    await playing(); compare('twice', was, await see('(g.visit.write(), g.visit.note.place)')); if (await see('g.settings.thrift') !== 2) wrong++; await b.run(`window.game.ui.open('settings')`); await sleep(1500); await shot('twice-2');
  },
  // Any street of the city, by foot and on skates in turn.
  async chance() {
    let seed = +(a.seed ?? 1); const rand = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
    for (let i = 0; i < +(a.places ?? 5); i++) {
      const [x, z] = await see(`(() => { const { start, x, z, cls } = g.ui.streets.lines, on = Array.from({ length: start.length - 1 }, (_, i) => i).filter((i) => cls[i] < 6 && x[start[i]] > -2500 && x[start[i]] < 4500 && z[start[i]] > -4500 && z[start[i]] < 4000), k = start[on[Math.floor(${rand()} * on.length)]]; return [x[k], z[k]]; })()`), yaw = +(rand() * 6 - 3).toFixed(2);
      await mode(i % 2 ? 'explore' : 'play'); await goTo(i % 2 ? `g.explore.place(${x}, ${z}, ${yaw});` : SKATE(x, z, yaw)); await accident(`chance ${i} at ${x}, ${z}`, LOSE);
    }
  },
  // Who closes the page begins at the title.
  async ordinary() { await b.go('about:blank'); await b.go(url); await until('the title', `g.isReady && g.ui.screen === 'title' && g.ui.title && !g.ui.title.ready`); const s = await see('({ mode: g.mode, why: g.visit.last.why, back: g.visit.last.back })'); if (s.mode !== 'title' || s.why || s.back) wrong++; say('an ordinary visit:', JSON.stringify(s)); await shot('ordinary'); },
};

try {
  await b.go(url); if (only && !only.includes('loading')) { await until('the settings', 'g.settings'); await b.run(`window.game.settings.set('resolution', ${a.scale ?? 0.4}); document.getElementById('explore').click();`); await playing(); }
  for (const [name, scene] of Object.entries(scenes)) if (only ? only.includes(name) : name !== 'chance') { say('----', name); await scene(); }
} catch (e) { wrong++; say('stopped:', e.stack); } finally { await b.close(); server.close(); }
say(wrong ? `${wrong} faults` : 'everything right'); process.exitCode = wrong ? 1 : 0;
