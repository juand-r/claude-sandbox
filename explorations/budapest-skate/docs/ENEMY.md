# The Meszelő, the enemy

A whitewasher's brush, two to three storeys tall and alive: a fussy old housepainter who cannot bear colour. He has no face.
He speaks with posture, tilt and pace: a skirt of raffia on which he walks, a wooden head, a pole that sways like a mast, on its
tip the hat that Hungarian housepainters fold from a newspaper, and a lime bucket on a hook.

## What he does

He comes out of a puddle of lime at the end of a painted street, and a camera shot shows him. He mops the pavement, strokes the
house fronts, throws lime to the other side of the street, and takes the colour away in many small steps. He works on the side
that has houses; in an open square he keeps to the middle. Under anything lower than 11 m he bends, and he gets through where
there are 4.8 m; trunks, lamps and cars do not stop him. When he notices the player he shoots up, bends down and looks. The nearer the
player, the lower he stoops, because the usual picture ends below the hat of somebody who stands upright. When he is angry he goes
after a player who is 13 to 48 m away and wipes what lies between them.

| Blow | Warning | What it does | How to avoid it |
|---|---|---|---|
| sweep of the skirt | 0.6 s: he jumps up to 2.4 m towards the player and winds himself up; a dashed ring lies where he will stand and shows the reach (5.4 m) | throws the player 9 m/s away | leave the ring, or be more than 1.9 m up |
| slap with the pole | 0.75 s: he stretches, the pole far back | a wave runs 46 m along the street | jump: 0.5 m is enough. From behind it only lifts and carries |
| flood | 0.9 s: he looks into his bucket, a dashed ring shows the place | a slippery puddle of 9.5 m for 8 s | ride around it |

A blow costs the combo, nothing else. After one he waits at least 3.5 s. He strikes only when he is angry, which begins with
the first colour on him, never at somebody who rides away, and only while the player has him in the picture. His skirt is solid:
whoever rides into it bounces off, without a fall.

**The one way to beat him is colour.** Every landing with a trick within 30 m splashes him at once, and the end of the combo throws
the rest: most within 9 m, more for a big combo. A lost combo throws nothing more. Extra counts: a jump over him or over his lying
pole, a slide on the pole, a full circle around him (each further one without a trick half as much). Three good hits make him stagger,
and then everything counts 1.6 times. Full of colour he is shocked, then delighted, dances for a minute, gives back every place
that he has whitened, and dives into a puddle of paint.

It gets easier with time and with every blow that hits the player: up to 2.6 times as much colour for each hit, longer warnings,
longer pauses. He leaves after 60 s without the player and after four minutes at the latest. What he took comes back with one
good trick in that street; that holds for the last six streets, an older one gets its colour back by itself. On a visit of his own he
also leaves, and gives everything back, when a task begins or the player goes exploring.

Without a task he comes by himself, not more often than every four minutes, to a street with at least 60 m of colour, not nearer
than 28 m to the player, never in the middle of a combo; while the camera shows him the skating is held. He never enters places of respect or finished districts. The numbers stand in `RULES`, `WAVE`, `SWEEP`
and `FLOOD` in `enemy_brain.js`.

## Interface

| `g.enemy` | |
|---|---|
| `active`, `pos`, `colour`, `friendly` | he is there; his place on the ground; 0..1 full of colour; full, dancing |
| `top` | height of his hat above his feet, metres; 0 when he is not there. For the camera, see below |
| `call(where, {paint, own})` | `where`: `[x, z]`, or a list of `[x, z]` or `[x, y, z]` along which he works. `paint` (true): a white street gets its colour first, so that there is something to lose |
| `dismiss()` | he goes: into his puddle, or with a bow when he is full |
| `slippery(x, z)` | 0..1, his flood on the ground |
| `demo(name, t, options)` | shows an act without a player, for pictures |

Messages: `enemy {pos, what: 'coming' 'hit' 'turned' 'gone'}`, and `gone` also says `beaten`. `enemyMove {pos, what}` for sound and
picture: `out notice angry warn sweep slap flood wipe fling stagger slipped dodged extra delight dance`. `knock {push, why, hard}`
hits the player.

**What skating has to do** (he only sends the message, the player's body belongs to `skate.js`). Tested with the skating of the branch
build-skate on real streets:

```js
// in init(g):  g.on('knock', (k) => this.knock(k));
knock({ push, why, hard }) {                                       // push: change of the velocity, m/s; hard: he falls, otherwise he is only shoved
  if (this.waiting || this.state === 'back' || this.state === 'bail') return;
  if (this.state === 'grind' || this.state === 'wall') this.g.emit(this.state + 'End', { along: 0 });
  this.leave(); const { v } = this, keep = hard ? 0.3 : 1; for (let i = 0; i < 3; i++) v[i] = v[i] * keep + push[i];
  this.s = Math.hypot(v[0], v[2]); if (this.s > 0.5) this.a = Math.atan2(v[0], -v[2]);
  if (hard) this.fall(why);
}
// in step(), where the grip is set:  this.grip *= 1 - 0.65 * (this.g.enemy?.slippery(this.p[0], this.p[2]) ?? 0);
```

**What the camera should do** (`chase.js`): look up a little when he is near. In `turn()`, after `tilt` is known, for every state but a steep wall:

```js
const e = this.g.enemy; if (e?.active && e.pos) {
  const x = e.pos[0] - p.pos[0], z = e.pos[2] - p.pos[2], far = Math.hypot(x, z);
  if (far > 2 && far < 26 && Math.abs(wrapAngle(Math.atan2(x, -z) - this.yaw)) < 0.7) tilt = Math.max(tilt, Math.min(0.16, Math.atan2(e.pos[1] + e.top - this.g.cam.pos[1], far + this.dist) - this.g.cam.fov / 2 + 0.03));
}
```

## How it is made

| File | |
|---|---|
| `enemy.js` | puts him together, draws him |
| `enemy_streets.js` | net of streets with the free width to the fronts, paths. He has two coordinates, along the street and across it; the second is held between the fronts, so he cannot walk into a house |
| `enemy_brain.js` | what he does and when, the fight, coming and going |
| `enemy_moves.js` | every act as a pose over time, about twenty numbers |
| `enemy_rig.js` | the numbers follow on springs. 18 chains of bristles whose tips stay where they stand until it is their turn to step; an elastic pole; a bucket on a rope |
| `enemy_mesh.js`, `enemy_shaders.js` | 600 bristles between the chains, bent in the vertex shader; the stiff parts with an ink outline; ink and wash |
| `enemy_skin.js` | the splashes that stay on him, a small picture wrapped around him |
| `enemy_lime.js` | drops, wave, puddles, warning rings, and the marks above his hat |
| `enemy_demo.js` | acts and cameras for pictures |

The streets are packed by `pipeline/pack_streets.py` into `web/data/enemy/streets.bin` (source: docs/sources/streets.md).

Pictures, for example half a second into the dance, seen from the front:

    node tools/shot.mjs out.png --js "game.enemy.demo('dance', 0.5, { at: [808, -347], view: 'front34', colour: 1 })"

Acts and views are listed at the top of `enemy_demo.js`; `{ play: true }` lets the act run on. The camera stays in the street: where
a house is in its way it goes to his other side, or comes nearer and sees wider.

Tests: `node --test tests/enemy_*.test.mjs`. `enemy_stage.mjs` holds a small street and scripted skaters. `enemy_city.test.mjs`
lets him work in real streets between the real walls, and at the places where the missions call him; it is skipped where these
data are missing.
