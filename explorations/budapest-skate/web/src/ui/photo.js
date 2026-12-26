// The photo mode: the world stands still, the camera is free within a few metres, and the picture can be kept.
//
// Some hosts forbid downloads and do not say so.  Therefore every picture is shown as a print first: the button saves it, and where that does
// nothing, the browser's own menu on the print does.  claude.ai has a way of its own for pages that were published with the capability "downloads";
// without that permission the button goes away there.
import { h, text, hide, button } from './dom.js';
import { clockText, dateOf } from './day.js';
import { note } from './trouble.js';
import { clamp, DEG } from '../core/math.js';

const REACH = 40, SPEED = 5, BODY = 0.35;                          // metres that the camera may go from its place; m/s; metres it keeps from walls
const LENS = { from: 15, to: 100, step: 1 }, TILT = { from: -30, to: 30, step: 1 }, LIGHT = { from: -2, to: 2, step: 0.1 };       // degrees, degrees, steps of light (powers of two)
const signed = (v, digits) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(digits);

export class Photo {
  constructor(g, ui) { this.g = g; this.ui = ui; }

  build() {
    const { menu } = this.ui, row = (label, o) => h('div', { class: 'row' }, h('span', { class: 'label' }, label), this[label] = menu.slider({ value: 0, ...o }));
    this.el = h('section', { id: 'photo', class: 'page', 'aria-label': 'Photo' },
      this.panel = h('div', { class: 'panel strip' }, row('Lens', { ...LENS, value: 62, show: (v) => `${v}°`, set: (v) => this.lens(v) }), row('Tilt', { ...TILT, show: (v) => `${signed(v, 0)}°`, set: (v) => { this.g.cam.roll = v * DEG; this.g.redraw(); } }),
        row('Light', { ...LIGHT, show: (v) => signed(v, 1), set: (v) => { this.g.renderer.look.gain = 2 ** v; this.g.redraw(); } }), h('p', { class: 'do' }, button('Take the picture', () => this.take(), { class: 'go' }), button('Back', () => this.ui.back(), { class: 'link' }))),
      this.print = h('figure', { class: 'print', hidden: true }, this.image = h('img', { alt: 'The picture you took' }), h('figcaption', {}, this.where = h('b'), this.when = h('span')),
        h('p', { class: 'do' }, this.save = h('a', { class: 'go', download: '', hidden: !!window.claude?.use, onclick: (e) => this.keep(e) }, 'Save'), this.other = button('Take another', () => this.again(), { class: 'link' }), button('Done', () => this.ui.back(), { class: 'link' })), this.how = h('p', { class: 'aside' })));
    this.ui.root.append(this.el); window.claude?.use?.('downloads').then((d) => { this.host = d; hide(this.save, !d); });
  }

  async keep(e) {
    if (!this.host) return; e.preventDefault();                     // everywhere else the link does it
    try { await this.host.save({ filename: this.save.download, data: this.blob }); } catch (x) { if (x.code !== 'declined') note(`The picture was not saved: ${x.message}`, { time: 6 }); }
  }

  enter() {
    if (!this.el) this.build(); const { cam } = this.g; this.was = { pos: [...cam.pos], yaw: cam.yaw, pitch: cam.pitch, roll: cam.roll, fov: cam.fov }; this.home = [...cam.pos];
    this.put('Lens', Math.round(cam.fov / DEG)); this.put('Tilt', 0); this.put('Light', 0); cam.roll = 0; this.again(); hide(this.el, false);
  }
  leave() { const { g } = this; Object.assign(g.cam, this.was); g.renderer.look.gain = 1; hide(this.el, true); this.forget(); g.redraw(); }
  put(label, v) { const i = this[label].querySelector('input'); i.value = v; i.dispatchEvent(new Event('input')); }
  lens(v) { this.g.cam.fov = v * DEG; this.g.redraw(); }

  get ownPad() { return !!this.print?.hidden; }                    // while one looks for the picture the sticks move the camera

  // The world stands still, so nobody else moves the camera.
  update(dt) {
    if (this.ui.screen !== 'photo' || !this.print.hidden) return;
    const { g } = this, { cam, input: i } = g, [lx, ly] = i.look, [mx, my] = i.move, pad = i.device === 'pad', up = pad ? 0 : (i.up.down ? 1 : 0) - (i.down.down ? 1 : 0), slow = cam.fov / (62 * DEG);
    if (pad && !this.ui.deaf) { if (i.jump.pressed) { this.take(); return; } if (i.down.pressed) { this.ui.back(); return; } }
    if (lx || ly) { cam.yaw += lx * slow; cam.pitch = clamp(cam.pitch + ly * slow, -1.5, 1.5); g.redraw(); }
    if (i.zoom) this.put('Lens', clamp(cam.fov / DEG - i.zoom * 4, LENS.from, LENS.to));
    if (mx || my || up) {
      const v = SPEED * dt * (i.sprint.down ? 3 : 1), sy = Math.sin(cam.yaw), cy = Math.cos(cam.yaw), sp = Math.sin(cam.pitch), cp = Math.cos(cam.pitch), p = [cam.pos[0] + (sy * cp * my + cy * mx) * v, cam.pos[1] + (up + sp * my) * v, cam.pos[2] + (-cy * cp * my + sy * mx) * v];
      const d = p.map((x, k) => x - this.home[k]), l = Math.hypot(...d); if (l > REACH) d.forEach((x, k) => { p[k] = this.home[k] + x * REACH / l; });
      g.explore.push(g, p, BODY); cam.pos = p; g.redraw();
    }
  }

  // The canvas forgets its picture after each frame, so it is read right after one was drawn.
  take() {
    const { g } = this; g.redraw(); g.frame(1 / 60);
    g.gpu.canvas.toBlob((blob) => {
      if (!blob) { note('The browser could not make a picture of this size. A smaller window helps.', { time: 8 }); return; }
      this.forget(); this.blob = blob; this.address = URL.createObjectURL(blob); const near = this.ui.streets.ready ? this.ui.streets.near(g.cam.pos[0], g.cam.pos[2], 120) : null, t = clockText(g.clock.hour), name = near?.name ?? 'Budapest';
      this.image.src = this.address; text(this.where, name); text(this.when, `${dateOf(g.clock.day)}, ${t}`); this.save.href = this.address; this.save.download = `pamacs ${name} ${t.replace(':', '.')}.png`;
      const button = !this.save.hidden, way = this.ui.device === 'touch' ? 'hold a finger on the picture and choose Save.' : 'click the picture with the right button and choose Save image.'; text(this.how, `${button ? 'If nothing is saved' : 'To keep it'}: ${way}`);
      hide(this.panel, true); hide(this.print, false); (button ? this.save : this.other).focus({ preventScroll: true }); this.g.emit('ui', { what: 'photo' });
    }, 'image/png');
  }
  again() { hide(this.print, true); hide(this.panel, false); this.forget(); }
  forget() { if (this.address) URL.revokeObjectURL(this.address); this.address = this.blob = null; }
}
