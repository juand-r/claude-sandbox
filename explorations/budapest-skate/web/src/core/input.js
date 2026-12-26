// Keyboard, mouse, gamepad and touch, gathered into one state per frame.
//
//   input.move   [x, y] -1..1        x right, y forward
//   input.look   [dx, dy] radians since the last frame (dy up)
//   input.zoom   notches of the wheel since the last frame
//   input.<button>.down / .pressed / .released
//
// The interface feeds touches with input.touch(...); tests and replays with input.script(fn).

export const BUTTONS = ['jump', 'grab', 'grind', 'trick', 'brake', 'sprint', 'camera', 'reset', 'map', 'pause', 'fly', 'up', 'down', 'interact'];

// One key may stand for several buttons: which one is meant depends on the mode, and every part looks only at its own.
// Never Ctrl, Alt or Cmd: Ctrl and W together close the tab, and no page can prevent it.
export const KEYS = {
  Space: ['jump', 'up'], KeyJ: ['grab'], KeyK: ['trick'], KeyL: ['grind'], KeyE: ['grab', 'interact'], KeyQ: ['trick', 'down'], KeyC: ['grind', 'down'], ShiftLeft: ['sprint'], ShiftRight: ['sprint'],
  KeyX: ['brake'], KeyV: ['camera'], KeyR: ['reset'], KeyM: ['map'], Escape: ['pause'], KeyP: ['pause'], KeyF: ['fly'],
};
const MOVE = { KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1], KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0] };
export const PAD = { 0: ['jump', 'up'], 1: ['down', 'brake'], 2: ['trick'], 3: ['grab', 'interact'], 4: ['grind'], 5: ['sprint'], 6: ['brake', 'down'], 7: ['sprint'], 8: ['map'], 9: ['pause'], 10: ['fly'], 11: ['camera'], 13: ['reset'] };
const MOUSE = { 0: ['grab'], 2: ['grind'] };                        // only while the pointer is caught
const DEAD = 0.14;

export class Input {
  constructor(g) {
    this.g = g; this.move = [0, 0]; this.look = [0, 0]; this.zoom = 0; this.device = globalThis.matchMedia?.('(pointer: coarse)').matches ? 'touch' : 'keyboard'; this.sensitivity = 1; this.invert = false;
    for (const b of BUTTONS) this[b] = { down: false, pressed: false, released: false };
    this.held = new Set(); this.fresh = new Set(); this.mouse = [0, 0]; this.wheel = 0; this.fingers = { move: [0, 0], look: [0, 0], held: new Set(), fresh: new Set() }; this.fn = null;
    if (g.tool) return;                                            // pictures and tests do not listen to a real keyboard
    addEventListener('keydown', (e) => {
      if (e.target.matches?.('input, select, textarea') || e.metaKey || e.altKey) return;
      if (e.code in KEYS || e.code in MOVE) { if (g.mode !== 'title') e.preventDefault(); }
      if (!e.repeat) { this.held.add(e.code); this.fresh.add(e.code); this.device = 'keyboard'; }
    });
    addEventListener('keyup', (e) => { if (e.key === 'Meta') this.held.clear(); else this.held.delete(e.code); });          // a Mac keeps the release of a letter for itself while Cmd is down
    addEventListener('blur', () => { this.held.clear(); });
    const c = g.gpu.canvas; let drag = null;
    c.addEventListener('pointerdown', (e) => {
      if (e.pointerType === 'touch') return;
      if (document.pointerLockElement === c) { this.held.add('mouse' + e.button); this.fresh.add('mouse' + e.button); return; }
      drag = [e.clientX, e.clientY]; c.setPointerCapture(e.pointerId);
    });
    addEventListener('pointerup', (e) => { this.held.delete('mouse' + e.button); drag = null; });
    c.addEventListener('pointermove', (e) => {
      if (e.pointerType === 'touch') return;                       // a finger turns the view in ui/touch.js, also on a laptop whose mouse is caught
      if (document.pointerLockElement === c) { this.mouse[0] += e.movementX; this.mouse[1] += e.movementY; } else if (drag) { this.mouse[0] += (e.clientX - drag[0]) * 1.6; this.mouse[1] += (e.clientY - drag[1]) * 1.6; drag = [e.clientX, e.clientY]; }
    });
    c.addEventListener('contextmenu', (e) => e.preventDefault());
    c.addEventListener('wheel', (e) => { e.preventDefault(); this.wheel -= Math.sign(e.deltaY); }, { passive: false });
  }

  // The pointer is caught so that the mouse turns the view.  Some hosts forbid it: dragging works as well.
  capture() { const p = this.g.gpu.canvas.requestPointerLock?.(); p?.catch?.((e) => { this.refused = e.message; }); }
  release() { if (document.pointerLockElement) document.exitPointerLock(); }
  get captured() { return document.pointerLockElement === this.g.gpu.canvas; }

  // From the touch controls: touch({move: [x, y]}), touch({look: [dx, dy]}) in radians, touch({press: 'jump'}), touch({release: 'jump'})
  touch({ move, look, press, release }) {
    const f = this.fingers; this.device = 'touch';
    if (move) f.move = move; if (look) { f.look[0] += look[0]; f.look[1] += look[1]; } if (press) { f.held.add(press); f.fresh.add(press); } if (release) f.held.delete(release);
  }

  script(fn) { this.fn = fn; }                                     // fn(input, time) sets move, look and calls hold(name, true / false)
  hold(name, on) { if (on && !this.fingers.held.has(name)) this.fingers.fresh.add(name); if (on) this.fingers.held.add(name); else this.fingers.held.delete(name); }

  update(dt) {
    const down = new Set(this.fingers.held), hit = new Set(this.fingers.fresh); let x = this.fingers.move[0], y = this.fingers.move[1], dx = this.mouse[0] * 0.0023 * this.sensitivity, dy = -this.mouse[1] * 0.0023 * this.sensitivity * (this.invert ? -1 : 1);
    const take = (codes, names) => { for (const c of codes) for (const n of names(c) ?? []) (codes === this.held ? down : hit).add(n); }, names = (c) => (c.startsWith('mouse') ? MOUSE[c.slice(5)] : KEYS[c]);
    take(this.held, names); take(this.fresh, names);
    for (const c of this.held) if (MOVE[c]) { x += MOVE[c][0]; y += MOVE[c][1]; }
    if (!this.g.tool) for (const pad of navigator.getGamepads?.() ?? []) {
      if (!pad?.connected || pad.mapping !== 'standard') continue;
      const [lx, ly, rx, ry] = pad.axes, r = Math.hypot(lx, ly), q = Math.hypot(rx, ry);
      if (r > DEAD) { const k = Math.min(1, (r - DEAD) / (0.95 - DEAD)) / r; x += lx * k; y -= ly * k; this.device = 'pad'; }
      if (q > DEAD) { const k = ((q - DEAD) / (1 - DEAD)) ** 1.6 / q * 2.6 * dt * this.sensitivity; dx += rx * k; dy -= ry * k * 0.75 * (this.invert ? -1 : 1); this.device = 'pad'; }
      pad.buttons.forEach((b, i) => { if (b.pressed || b.value > 0.4) { this.device = 'pad'; for (const n of PAD[i] ?? []) down.add(n); } });
      if (pad.buttons[12]?.pressed) y += 1; if (pad.buttons[14]?.pressed) x -= 1; if (pad.buttons[15]?.pressed) x += 1;
    }
    this.fn?.(this, this.g.time);
    if (this.fn) { x = this.fingers.move[0]; y = this.fingers.move[1]; for (const n of this.fingers.held) down.add(n); for (const n of this.fingers.fresh) hit.add(n); }
    dx += this.fingers.look[0]; dy += this.fingers.look[1];        // after the script, which may turn the view too
    const r = Math.hypot(x, y), k = r > 1 ? 1 / r : 1;
    this.move[0] = x * k; this.move[1] = y * k; this.look[0] = dx; this.look[1] = dy; this.zoom = this.wheel;
    for (const n of BUTTONS) { const b = this[n], on = down.has(n) || hit.has(n); b.pressed = on && !b.down; b.released = !on && b.down; b.down = on; }
    this.mouse[0] = this.mouse[1] = this.wheel = 0; this.fingers.look[0] = this.fingers.look[1] = 0; this.fresh.clear(); this.fingers.fresh.clear();
  }
}
