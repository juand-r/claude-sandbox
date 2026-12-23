// The end of the game.  When the thirteenth district is finished, evening falls over the Danube and Pamacs stands on Gellért Hill, where
// the last run begins.  While he rolls down to the river it gets dark and the lamps go on.  Afterwards the whole city is real, also
// outside the districts, and stays open.
export const LAST = 'last';                                        // id of the last run in missions.json
const DUSK = 20.6, DARK = 21.7;                                    // o'clock at midsummer: the sun touches the hills; the river mirrors all lamps
const FALL = 12, RUN = 80;                                         // seconds: how long the evening falls, how long it takes to get dark during the run
const PAUSE = 1.5, OVER = 11;                                      // seconds between the last gate and the last picture, and how long that is shown
const EVENING = { from: [640, 268, 1100], look: [250, 120, -250] };                                     // from the hill over the river to the Chain Bridge
const NIGHT = { from: [1125, 132, 1372], look: [560, 125, 420] };  // from Liberty Bridge up the river to the castle
const OUTWARDS = 700;                                              // m/s of the last wave, which has no border

export class End {
  name = 'end';

  constructor(g) {
    this.g = g; this.scene = null; this.t = 0; this.until = null;
    g.on('district', (e) => { if (e.what === 'shown' && g.districts.count === g.districts.list.length && !g.missions.results[LAST]) this.evening(); });
    g.on('mission', (e) => { if (e.id !== LAST) return; if (e.what === 'start') this.turn(DARK, RUN); if (e.what === 'done') { this.scene = 'wait'; this.t = 0; } });
    g.on('mode', () => this.stop());
  }

  // Lets the clock run so that it is `hour` in so many seconds.  Later than that it stays as it is until morning.
  turn(hour, seconds) {
    const c = this.g.clock, way = hour - c.hour; if (way <= 0 && c.hour < 24) return;
    this.until = hour; c.speed = way * 3600 / seconds;
  }

  stop() {
    if (this.until !== null) { this.g.clock.speed = 0; this.until = null; }
    if (this.scene) { this.g.skate.hold(false); this.scene = null; }
  }

  evening() {
    const { g } = this; this.scene = 'evening'; this.t = 0; this.turn(DUSK, FALL); g.skate.hold(true);
    g.chase.shot({ ...EVENING, time: FALL }).then(() => { if (this.scene === 'evening') this.t = FALL; });         // a key ends the picture; the clock then runs a little faster
    g.ui.say('All thirteen districts are real, and evening falls. One run is left, down to the river.', FALL - 2);
  }

  night() {
    const { g } = this, p = g.player.pos; this.scene = 'night'; this.t = 0; g.skate.hold(true);
    g.chase.shot({ ...NIGHT, time: OVER }).then(() => { if (this.scene === 'night') this.t = OVER; }); g.paint.wave(() => true, p[0], p[2], OUTWARDS);
    g.ui.say('Budapest is real, and it stays that way. Thank you for skating.', OVER - 1);
  }

  update(g, dt) {
    if (this.until !== null && g.clock.hour >= this.until) { g.clock.hour = this.until; g.clock.speed = 0; this.until = null; }
    if (!this.scene || g.mode !== 'play') return; this.t += dt;
    if (this.scene === 'evening' && this.t > FALL) { this.stop(); g.missions.travel(LAST); }                          // on its mark the last run begins by itself
    else if (this.scene === 'wait' && this.t > PAUSE) this.night();
    else if (this.scene === 'night' && this.t > OVER) { this.stop(); if (g.missions.last?.first) g.ui.open('credits'); }
  }
}
