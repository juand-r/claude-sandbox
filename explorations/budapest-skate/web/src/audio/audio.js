// Sound.  Everything one hears is computed by this program; there are no recordings and nothing is downloaded.  See docs/SOUND.md.
//
//   g.audio.source('tram')            a moving sound, see sources.js
//   g.audio.setVolume('music', 0.5)   'master' 'effects' 'city' 'music', 0..1
//   g.audio.setMute(true), g.audio.setMusic(false)
//   g.audio.state                     'asleep' (waits for a click or a key), 'on', 'hidden' (other tab in front), 'refused' (then .why)
//
// Browsers allow sound only after a click, a touch or a key press, so nothing exists before that.  If the browser refuses, the game goes
// on without sound and tries again at the next click.
import { Bank } from './bank.js';
import { Engine, MESSAGES } from './engine.js';
import { Fleet } from './sources.js';
import { clamp } from '../core/math.js';

const KEYS = { KeyN: 'music', KeyB: 'mute' };
const GESTURES = ['pointerdown', 'pointerup', 'touchend', 'keydown', 'click'];

export class Audio {
  name = 'audio'; awake = true;                                    // goes on behind menus: the music and the city stay, the skates fall silent

  constructor(g) {
    this.g = g; this.done = true; this.volume = { master: 0.8, effects: 1, city: 1, music: 0.8 }; this.mute = false; this.music = true;
    this.bank = new Bank(); this.fleet = new Fleet(); this.ctx = null; this.engine = null; this.heard = 0; this.state = 'asleep'; this.why = '';
  }

  async init(g) {
    const kept = g.save?.get('sound'); if (kept) { Object.assign(this.volume, kept.volume); this.mute = !!kept.mute; this.music = kept.music !== false; }
    for (const name of MESSAGES) g.on(name, (e) => this.engine?.message(name, e));
    if (g.tool) return;                                            // pictures need no sound; a test calls wake() itself
    for (const e of GESTURES) addEventListener(e, () => this.wake(), { capture: true, passive: true });
    addEventListener('keydown', (e) => {
      if (e.repeat || e.metaKey || e.ctrlKey || e.altKey || e.target.matches?.('input, select, textarea')) return;
      if (KEYS[e.code] === 'music') { this.setMusic(!this.music); g.ui?.say?.(this.music ? 'Music on' : 'Music off', 1.5); }
      if (KEYS[e.code] === 'mute') { this.setMute(!this.mute); g.ui?.say?.(this.mute ? 'Sound off' : 'Sound on', 1.5); }
    });
    document.addEventListener('visibilitychange', () => this.shown(!document.hidden));
  }

  // Called by every click and key press; does something only while the sound is not running.
  wake() {
    if (this.ctx?.state === 'running' || document.hidden) return;
    try { this.ctx ??= new AudioContext({ latencyHint: 'interactive' }); } catch (e) { this.refuse(e); return; }
    this.ctx.resume().then(() => { this.state = 'on'; this.why = ''; this.engine?.m.open(!this.mute); }, (e) => this.refuse(e));
  }
  refuse(e) { if (this.state !== 'refused') console.warn('The browser does not allow sound: ' + e.message); this.state = 'refused'; this.why = e.message; }

  // Another tab is in front: fade out and let the sound clock stand still, so that nothing piles up.
  shown(yes) {
    if (!this.ctx) return;
    clearTimeout(this.timer);
    if (yes) this.wake(); else { this.engine?.m.open(false); this.state = 'hidden'; this.timer = setTimeout(() => { if (document.hidden) this.ctx.suspend(); }, 150); }
  }

  update(g, dt) {
    if (!g.isReady && !g.tool) return;                             // the city loads first
    if (!g.tool || this.ctx) this.bank.start();
    if (!this.engine) {
      if (this.ctx?.state !== 'running' || !g.city?.index) return;
      this.engine = new Engine(this.ctx, this.bank, this.fleet, g.city.index); this.apply(); this.engine.m.open(!this.mute, 0.4);
    }
    if (this.ctx.state !== 'running') return;
    const now = this.ctx.currentTime; this.engine.update(g, g.paused ? clamp(now - this.heard, 0, 0.05) : dt); this.heard = now;      // while the world stands still (dt = 0) the sound goes by its own clock
  }

  // ---- for the interface and other parts ----
  source(kind) { return this.fleet.source(kind); }
  setVolume(name, v) { if (!(name in this.volume)) throw new Error(`There is no volume called "${name}"`); this.volume[name] = Math.min(1, Math.max(0, v)); this.apply(); this.keep(); }
  setMute(on) { this.mute = on; if (this.state === 'on') this.engine?.m.open(!on); this.keep(); }
  setMusic(on) { this.music = on; if (this.engine) this.engine.music.on = on; this.keep(); }
  apply() { if (!this.engine) return; for (const k in this.volume) this.engine.m.setVolume(k, this.volume[k]); this.engine.music.on = this.music; }
  keep() { this.g.save?.set('sound', { volume: this.volume, mute: this.mute, music: this.music }); }
}
