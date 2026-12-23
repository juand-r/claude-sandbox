# Pamacs, the hero

A puli, 1.15 m tall, on inline skates. His coat of about 300 cords is his brush: the cords fly out in tricks, and the more he is in the middle of a
combo, the more of them carry paint. Everything is built in code; there is nothing to download except the source (39 KB compressed).

| File in `web/src/game/` | What it does |
|---|---|
| `pamacs.js` | the feature `g.pamacs`: reads `g.player`, moves everything, uploads it, draws it |
| `pamacs_poses.js` | poses as formulas: from the situation to 50 numbers |
| `pamacs_rig.js` | recognises the situation, carries changes over softly, solves the 34 bones |
| `pamacs_cords.js` | cords, scarf and tongue: chains of 8 points, simulated on the CPU |
| `pamacs_body.js` | the mesh of body, face and skates |
| `pamacs_shaders.js` | how it is drawn |
| `pamacs_demo.js` | a stand-in for the physics that puts him into any state; loaded only on demand |

## What other parts can use

- `g.pamacs.shown`: `null` (default: seen in every mode but `explore`), `true` or `false`.
- When the camera has to come close (`g.chase.near`) he fades to a veil, and when it is inside him he is not drawn. With `dt = 0` he keeps his pose.
- `g.pamacs.act(name)`: does something once while he stands: `shake look stretch wave`. After some seconds of waiting he does that by himself.
- `g.pamacs.where(bone, side, out)`: world position of `pelvis chest neck head jaw eye ear upper fore thigh shin skate tail`; side 1 is his right.
- `g.pamacs.tips(fn)`: calls `fn(x, y, z, speed)` for the tips of 128 cords of body and arms, for drops of paint and trails.
- `g.pamacs.paint` 0..1: how full of paint the coat is. It rises by 0.22 with every `trick` message and goes to zero after `comboEnd`, `comboLost` and
  `bail`, because then the paint is on the city.
- `g.pamacs.soaked`: 1 after `splash`; when he stands again he shakes himself.
- He listens to `trick`, `land` (`clean` under 0.6: he waves his arms), `comboEnd`, `comboLost`, `bail`, `splash`.

He needs nothing else than `g.player`. He must stand behind the physics and the camera in the list of features, else he is one frame late.
What he expects of `g.player` beyond the table in ENGINE.md:

- The direction of the body is `facing + spin`. When a turn is finished the physics may move it into `facing`; jumps of the sum by whole turns do not matter.
- `trick.side` -1 or 1 chooses the hand that grabs and the direction in which he turns on an edge. Without it he alternates.
- `trick` may already be a grind while the state is still `air`: he then turns into the stance before he touches the edge.
- `flip` during `ride` is a roll over the shoulder.
- `brake` 0..1 is used when it is there; else braking is seen from the loss of speed. `breath` 0..1 makes him pant.

Names of tricks; unknown ones are reported once on the console and the first of the list is shown.

- Grabs: `cannonball safety mute stale judo method rocket kick`.
- Grinds: `frontside backside soul acid royale farv backslide makio mizou unity`. These are general terms of inline skating (glossary: toxboe.net).
- `stride.phase` 0 to 0.27: the left skate pushes, 0.5 to 0.77: the right one.

## Pictures

`g.pamacs.demo(scene, t, options)` holds the moment `t` of a scene still, or plays it with `{play: true}`. Options: `view`, `at: [x, z]`, `heading`
in degrees (200 turns his face to the afternoon sun). On a bare stage that needs no data of the city, and in the city:

    node tests/pamacs_sheet.mjs sheet.png mute:0.5 acid:0.5 bail:0.4 --cols 4
    node tests/pamacs_sheet.mjs stride.png stride:0 stride:0.11 stride:0.22 stride:0.33 stride:0.43 stride:0.54 stride:0.65 stride:0.76 --views left --cols 8
    node tools/shot.mjs mute.png --size 640x480 --hour 15 --js "game.mode='play'; game.pamacs.demo('mute', 0.5, {view: 'side', at: [1090, -420], heading: 200})"

- Scenes: all names above, and `idle roll fast stride sprint start curveRight curveLeft brake crouch jump spin frontflip backflip wallRight wallLeft climb
  manual ledge glide powerRight powerLeft backwards untidy shoulder bail slope shake look stretch wave`. A jump begins at 0 and lasts about 1.05 s.
- Views: `game` (5 m behind, 1.8 m high, like the camera of the game), `near` (the same with a long lens), `behind back34 side left front front34 face feet`.

## How it works

Skeleton: each frame a pose is computed anew from the situation. When the state or the trick changes, the difference to the last pose is kept and dies away
like a damped spring (inertialization), so no transition had to be made by hand. The skates are placed first: their wheels touch the surface, and a rolling
skate points where it really moves, as wheels cannot slip sideways. Then the pelvis is lowered until both skates can be reached, and the legs and arms are
solved as two bones each.

Coat: every cord is a chain that keeps its lengths exactly (dynamic follow the leader, Müller, Kim and Chentanez 2012), in steps of at most 1/110 s, with
gravity, quadratic drag against wind and his own speed, 13 capsules of the body, the ground, and neighbours that push each other apart. Lengths and speeds
are limited in every step, so it cannot explode; when he is set down elsewhere the cords come along.

Drawing: three flat tones and a dark ink outline. The shader of the hero chooses the tone; the light pass only adds the brightness and half of the colour
of the light at that place, with a lower limit, so that he stays readable at night (`MODEL_TOON` in `render/passes.js`). The outline of cords and scarf is a wider
ribbon set back behind them, that of the body an inverted hull; both are about 1.5 pixels of a 1080-line picture wide, more when he is near.

## Cost

| What | Per frame |
|---|---|
| Processor, 60 frames per second (two steps of the coat) | skeleton 0.03 ms, coat 0.40 ms |
| the same at 144 frames per second (one step) and at 30 (four steps) | 0.23 ms and 0.8 ms |
| Upload | one texture of 41 KB |
| Draw calls | 4 in the picture, 3 in each of the two nearest shadow maps |
| Triangles | 46 000 in the picture, 16 000 in each shadow map |
| Memory | 0.3 MB of buffers and textures |

The times are the best of 35 batches of `node tests/pamacs.bench.mjs` on one core of a shared 2.1 GHz Xeon; a laptop of today is faster. Building the
mesh takes about 70 ms there, once while the game loads.

## Tests

`node --test tests/pamacs.test.mjs`: bones keep their lengths and planted wheels stay on the ground in every scene; hands reach the skates in every grab with
either side; turns are those of the physics; no sudden turns when the physics breaks one off; rolls touch the ground; the coat stays whole with uneven
frames, 42 rad/s, falls and being set down elsewhere; it hangs the same at 30, 60 and 144 frames per second; he stands still behind a menu and fades
in front of a close camera; the demo ends at the place asked for with the wheels on its ground.
