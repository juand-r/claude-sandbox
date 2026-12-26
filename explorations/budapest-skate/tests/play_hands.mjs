// A player for tests/play_page.mjs who has only what a person has: the keys that the hints name, the sign and the strokes that show the way, and eyes for what stands in it.
// He presses real keys of the page (KeyboardEvent), so names of keys, tasks, interface and skating are tried together.  tests/missions_play.mjs has a quicker robot that wins all tasks without a page.
//
//   scene.js: `(${hands})()` starts him; window.hands.on = false lets go of all keys

// Runs in the page.
export function hands() {
  const G = window.game, down = new Set(), hit = { n: [0, 0, 0], p: [0, 0, 0] }, wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), H = window.hands = { on: true, still: 0, tries: 0, back: 0 };
  const key = (code, on) => { if (on === down.has(code)) return; dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code, bubbles: true })); if (on) down.add(code); else down.delete(code); };
  const free = (p, a, far) => (G.solid.world.ray([p.pos[0], p.pos[1] + 0.9, p.pos[2]], [Math.sin(a), 0, -Math.cos(a)], far, hit) && Math.abs(hit.n[1]) < 0.6 ? hit.t : far);
  let t = 0, turn = 0, jump = -9;
  // Where he looks: along the strokes when there are some, otherwise to the sign.
  const eyes = (p, m) => {
    const s = m.step, to = s.target; if (!s.path || s.d.kind === 'tricks') return to;
    const [r, at] = s.path.near(p.pos[0], p.pos[2]); if (r > 25 || at > s.path.length - 8) return to; const q = s.path.at(Math.min(s.path.length, at + 7 + p.speed * 0.5), [0, 0, 0]);
    const behind = to && s.path.near(to[0], to[2])[1] < at - 5;                        // something was missed: the sign shows back, the strokes show on
    return to && (behind || Math.hypot(to[0] - p.pos[0], to[2] - p.pos[2]) < 12) ? to : q;
  };
  const tick = (dt) => {
    const p = G.player, m = G.missions; if (!H.on || !p || G.mode !== 'play') { for (const k of [...down]) key(k, false); return; } t += dt;
    const s = m.step, kind = s?.d.kind, goal = m.active ? eyes(p, m) : null, air = p.state === 'air';
    if (!s || !goal) { key('KeyW', false); key('KeyA', false); key('KeyD', false); key('Space', false); key('KeyK', false); return; }
    let show = kind === 'tricks' || kind === 'enemy' || s.d.combo && s.count > 0, want = Math.atan2(goal[0] - p.pos[0], p.pos[2] - goal[2]); const r = Math.hypot(goal[0] - p.pos[0], goal[2] - p.pos[2]);
    if (kind === 'tricks') { const R = s.area[3]; if (r < R * 0.55) want = p.heading + 0.25; else if (r > R) show = false; }          // round and round in the circle
    if (kind === 'enemy') { if (r < 9) want = p.heading; else if (r > 22) show = false; }
    if (kind === 'slide') { const l = s.lines.map((x) => [x.near(p.pos[0], p.pos[2]), x]).sort((a, b) => a[0][0] - b[0][0])[0], [off, at] = l[0], q = l[1].at(Math.min(l[1].length, at + 5), [0, 0, 0]); if (off < 6) want = Math.atan2(q[0] - p.pos[0], p.pos[2] - q[2]); show = off < 2.2 && p.speed > 4; }
    // the free way that lies nearest to where he wants to go
    if (!air && p.state !== 'grind') { let best = -1e9; for (let k = -8; k <= 8; k++) { const a = want + k * 0.2, f = Math.min(free(p, a, 14), Math.max(4, r)), v = f * 1.1 - Math.abs(k) * 1.1 - Math.abs(wrap(a - p.heading)) * 1.5; if (v > best) { best = v; turn = a; } } }
    const off = wrap(turn - p.heading); H.still = p.speed < 0.5 && !air ? H.still + dt : 0; if (H.still > 1.2) { H.still = 0; H.back = t + 0.9; H.tries++; }
    const back = t < H.back; key('KeyS', back); key('KeyW', !back); key('KeyA', back ? H.tries % 2 === 0 : off < -0.09); key('KeyD', back ? H.tries % 2 === 1 : off > 0.09);
    key('ShiftLeft', kind === 'race' || !!s.d.speed || !!s.d.time && Math.abs(off) < 0.5);
    if (show && !air && p.state !== 'grind' && t > jump + 1.5) jump = t; key('Space', t < jump + 0.35); key('KeyK', kind === 'slide' ? t > jump + 0.2 && t < jump + 6 && show : t > jump + 0.45 && t < jump + 0.6);
  };
  const D = window.drive, step = D.step; if (!D.bare) D.bare = step; D.step = (dt) => { tick(dt ?? 1 / 30); D.bare(dt); };
}

// One task: how he comes to it, how it looks when it starts, in its middle and when it is done.
export const task = (id, { seconds = 240, more = {} } = {}) => ({
  name: id, seconds, log: 10, js: `(${hands})(); window.hands.on = false; window.game.ui.travel({ task: '${id}', name: '${id}' });`, when: { start: `g.missions.active?.id === '${id}' && (window.hands.on = true)`, mid: `g.missions.active && g.missions.time > 14`, done: `d.log.some((l) => l.includes('mission done')) && (d.end ??= d.t) && d.t > d.end + 1.2`, ...more },
  until: 'd.end && d.t > d.end + 7 && !(d.end = null)', after: `({ result: window.game.missions.results['${id}'], turned: window.hands.tries })`,
});
