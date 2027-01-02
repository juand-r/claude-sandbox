# Skating

Physics, tricks, edges to slide on and the camera behind Pamacs. The targets are in `docs/reference.md`, section 8.3; the shared state and the messages in `docs/ENGINE.md`.

## Playing

| Keyboard, mouse | Gamepad | Simple mode (default) | Advanced mode (`g.skate.simple = false`) |
|---|---|---|---|
| W A S D, arrows | left stick | on, left, right; back brakes and turns round | the same |
| Space | A | jump: held 1.8 m high, tapped 1 m | the same; held in a long fall it spreads the cords |
| K, Q | X | the one trick key. An edge near by: grind. A wall at the side: wall ride. In the air: flip, spin or grab by direction and height. In a curve: power slide. Else: manual | flips and combinations by direction; on the ground: manual |
| J, E, left button | Y | as K | grab by direction, as long as it is held |
| L, C, right button | LB | as K | grind by direction, wall ride |
| Shift | RB, RT | faster; begins with a burst of 1.5 s | the same |
| X | B, LT | brake; in a curve: power slide | the same |
| R | cross down | back to the last safe place | the same |
| V | right stick | camera: normal, far, near | the same |

Straight at a wall with more than 4 m/s he runs up it, without any key. A jump leaves the wall; a wall opposite within 14 m is aimed at. An edge that he just misses he catches with his paws.

In the advanced mode left and right turn him in the air, and he falls when he lands sideways, in the middle of a flip, runs into a wall with more than 9 m/s or drops more than 15 m without cords. In the simple mode the cords
open by themselves, turns are finished for him, and only a flip that was cut short in its middle throws him down.

## Files

| File | Holds |
|---|---|
| `game/skate.js` | the object `g.skate`: fixed steps of 1/120 s, what the stick means, safe places, posture, `g.player` |
| `game/skate_feel.js` | every number that decides how it feels, rolling cost by kind of ground |
| `game/skate_ride.js`, `_air.js`, `_wall.js`, `_grind.js` | one function for each state |
| `game/skate_body.js` | his body against the solid world: two balls at the height of knees and chest, a ray through the middle so that nothing is tunnelled, the ground below the wheels |
| `game/tricks.js` | the tricks as data (8 grabs, 15 flips and spins, 10 grinds, 15 moves), and which one fits a moment |
| `world/edges.js`, `world/edges_find.js` | `g.edges`: lines to slide on, linked over their joints, found in the collision tiles within 110 m: kerbs and quays, tops of walls, eaves, ridges |
| `game/chase.js` | `g.chase`: the camera |

## For the other parts

- `g.skate.place(x, z, yaw, y)`, `hold(on)`, `back()`, `simple`, `waiting` (not null while the city below him is still loading).
- A place on the map may lie in a bench, a bus stop or a parked car, which arrive after the street. In the first 4 seconds after `place()` he is moved to the nearest free ground, at most 9 m away (`skate_room.js`).
- `place()` without a height looks for the nearest street from which he can skate 120 m away with dry feet and then stands under the open sky (`Room.leads`, a search over squares of half a metre). It waits until the next tiles of the city and the collision meshes of the landmarks within 120 m are there, 900 frames at most, and not at all while the title is shown: nobody fetches the landmarks then. Where a model has its halls the map may have a yard, and under the walls of some models lie strips of ground a hand wide; before 2 January he was set down there and stood inside the house. With 30 m, the first rule, 23 of 120 chance places in the inner districts of Pest lay in the closed yards of a block, up to 117 m long, and beside a moored ship he stood on the bed of the river; with 120 m and dry feet none did. `tests/landmark_places.test.mjs` tries chance places around the landmarks. A test in a small world gives `place()` a height. This was the "hole in the floor" of the Széchenyi Bath (x 3182.5, z -2298.1).
- The reset key brings him to the last safe place, or, when he has fallen off the way of a task, up to the last place on it (`g.missions.wayBack()`).
- `g.chase.shot({from, look, time})` returns a promise; `kick(0..1)`, `enabled`, `looking` (the player turns the view), `near` (0..1, the camera had to come close: fade the hero). Reads `g.settings.calm` and `g.settings.fov` if they exist. It stands 3.8 m behind him (key V: 6.4 and 2.8 m) and 0.6 m more at full speed, so he fills 22 % of the height of the picture at 9 m/s and 16 % at 19 m/s.
- `g.edges.add(key, [{a, b, kind}])`, `remove(key)`, `near(p, r, fn)`. Rails, benches, tram wires and landmarks have to be added by the part that draws them; edges that nobody sees are worse than none.
- `g.player` has more than `docs/ENGINE.md` lists: `speed`; `ahead` (unit vector in which the skates point, also up a wall); `slide` and `brake` 0..1 (skates across the way, for sound, sparks and posture); `breath` 0..1 (what is left of the burst);
  `rough` 0..1 (shake of the ground); `trick.side` (1 right, -1 left). While he is carried back to a safe place `g.player.state` is `'air'` and `g.skate.state` is `'back'`.
- `trick.group` can also be `'slide'` (power slide) and `'air'` (gaps, drops, near misses, transfers). `land` has `hop: true` for kerbs and small bumps: no applause for those. `bail` has `impact`.

## Measured

Node, tests on small worlds; `docs/skating.png` shows the ways, a dot for every fifth of a second.

| What | Value | Target |
|---|---|---|
| 9 m/s from a standstill; cruise, fast key, burst | after 2 to 2.5 s; 9.6, 16, 22 m/s | after 2 to 2.5 s; 9.5, 16, 22 m/s |
| on grass; on earth and gravel | 6; 6.8 m/s, with the fast key 10 and 11 | the plan said 3.5 and 5 m/s, but five tasks lead mostly over lawns, and two of them could not be won at 3.8 m/s |
| radius of a curve at 5, 9.5, 16 to 21 m/s | 2.2, 5.4, 24 m | speed squared / 17 |
| power slide at 9.5 m/s | 2.2 m, leaves 5.8 m/s | tighter, costs speed |
| jump held, tapped | 1.8 m, 1.0 m; 9.0 and 7.5 m far at 9.5 m/s | |
| straight up a wall with 9.6, 12.5, 15.5, 18.4 m/s | 4.8, 8.2, 12.5, 17.8 m | speed squared / 19 |
| along a facade | 1.9 s, 17 m long, 2.1 m high | |
| low walls in the simple mode | up to 0.42 m he hops, from there to 1 m he vaults by himself, tried at 5 to 16 m/s; the wall costs no speed | |
| kerb around a bend | from 9.3 to 5.9 m/s in 3.6 s, less than 1 cm beside the edge | |
| Hunyadi János út down (540 m, forward held) | up to 17.2 m/s | hills matter |
| Ostrom utca down (200 m of setts) | up to 19.2 m/s | |

Cost: about 40 µs of processor time in a frame for skating and camera together (`process.cpuUsage`, 9,000 frames, one core of the build machine), no memory is kept. Collision tiles and their edges are made in slices of 1.2 and 0.5 ms.

## Tests

`node --test tests/skate.test.mjs tests/skate_moves.test.mjs tests/skate_chase.test.mjs tests/edges.test.mjs tests/skate_robot.test.mjs`

- `skate.test.mjs`: the seven checks of the reference and the ground as it is: kerbs, stairs, slits, posts, thin walls at 25 m/s, torn ground. `skate_moves.test.mjs`: edges, walls, roofs, water, messages, every trick by keys.
- `skate_robot.test.mjs`: two robots, one presses anything, one looks where he goes, both modes, through the real collision data. Each frame is checked: numbers, below the ground, inside a house, jumps in the picture, speeds, stuck.
  `ROBOT_MINUTES=20 ROBOT_SEED=7` lets them play longer and elsewhere. `DATA_DIR` names another data folder. **Run it on the real city with many minutes after every packing**: it finds holes in the data as well.
  It also sends them to landmarks, with their solid shapes: `ROBOT_LANDMARKS=all`, or names with commas between them; four by default.
- `street_world.mjs` puts into this world what stands in the streets: lamps, benches, parked cars, fences, walls, steps, trunks and hedges, with the code of the game. Until 26 December the robots skated through empty streets. Trams, traffic and people that move are still missing there.
- `skate.page.mjs`: the same robot in the browser, with pictures; an upright box stands for the hero until `g.pamacs` exists.
- `skate_paths.mjs` and `skate_paths.py` record and draw `skating.png`. The lines of the two streets are from OpenStreetMap (ODbL, (c) OpenStreetMap contributors, extract in `docs/sources`).

## What did not work

- A ground test at a single point: he fell through slits of a few millimetres between a wall and its roof. Now the ground is looked for up to 22 cm around him.
- A camera that only avoids what it touches: it jumped by up to 4.7 m when he turned at a wall. Now it looks at where he will be within half a second and moves in before, or to the side, or above him.
- Reaching for other parts in a constructor or in `init`: `g.solid` and the index of the city exist only in `ready()`. The game object of the tests now does as `core/loop.js`.
- Speed without a way: held in a corner he gathered 11 m/s and shot off later. Speed now fades when he does not get on.
- Speed from positions: on the way to an edge a wall pushed him out by half a metre in one step, which counted as 67 m/s. The speed now comes from the planned way, and an edge behind a wall is not taken at all.
- The straight way back from the river led him and the camera through the wall of the quay. Now both go up, across and down.
- A post was known by two rays past it in the direction of travel. At a wall struck at an angle one of them began behind the wall, so walls counted as posts: he was pressed into them and kept looking into them. The rays now go across the wall, and he turns along it.
- Looking for the ground only up to the height of a step: what the middle of his body can get across must be found as ground as well, or he is under it afterwards. The same for ground that begins with a step without a face (borders of regions, roofs dug into a hill):
  he climbs up to 1.2 m of it, and is held back from what is higher. Passages under bridges stay open, they are higher than 2.3 m.
- Edges under water: the feet of quay walls were taken for edges. An edge that is covered by ground or water is not taken now, and a slide ends where it dives.
- With his nose in a corner he stood still for as long as forward was held. After 0.3 s he now looks round once and turns to where there is room.

## Unfinished

- Handrails of stairs are not in the data and nobody draws them; whoever does should add them as edges of kind `rail`. The outer edges of bridge decks are not used either.
- Holes under landmarks are closed only when the collision mesh of the landmark is loaded; until then he skates along their border.
- Only robots have played this so far. Whether the simple mode is too kind and the steering feels right has to be tried by people.
- The hanging corridors of courtyards are drawn but not solid: he rides up the wall through them.
- Under a terrace of the castle (-17, 149, 197) the watch once found him in a slot 1.6 m high, below a surface seen from behind. He came out by himself after a third of a second.
  At the Gresham Palace (562, 104, -243) he was inside the arcade for four frames, on the hidden feet of the piers, half a metre below the street. A floor of a landmark counts from both sides; which side is meant is not known for all of them.
- At the Cave Church (971, 1445) a terrace at 109.7 m has no wall below its edge and the floor of the landmark goes on underneath, so he can skate in there. The wall is missing in the data.
- The roads have waves in some places: at 473 of 262,178 places looked at in eight inner regions the road is more than 0.3 m higher or lower than 3 m before and behind, up to 2 m (534, 40; 704, 1064; 496, -1848; 96, 274; Hunyadi János út at -327, -424).
  He is thrown up there. It is in the heights of the ground, not in the skating.
