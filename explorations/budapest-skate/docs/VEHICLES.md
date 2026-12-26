# Vehicles

## Moving

This section describes how the public transport moves, and the list of solid moving things that all parts of the game share.

### The public transport

All trams, trolleybuses, buses, suburban trains, the cogwheel railway, the funicular and the Children's Railway of one weekday run on their real lines at their real minutes. At noon about 580 vehicles are out in the whole city; at Oktogon about 80 vehicles with 140 bodies lie within 1.5 km.

| File | What it does |
|---|---|
| `pipeline/pack_transit.py times` | makes `web/data/transit.bin`: the timetable of `docs/sources/transit.md` byte for byte, and altitudes every 8 m along all paths |
| `pipeline/pack_transit.py library` | makes `web/data/vehicles/library.bin`: levels 1 and 2 of all bodies in one mesh, with their palettes, doors, displays and wheels |
| `world/transit_decoder.js` | the decoder of `docs/sources/transit.md`, unchanged; a test compares the two texts |
| `world/transit_worker.js` | loads and searches the timetable; answers once in a second who is within 1.6 km, and sends the next legs of each new vehicle and their paths |
| `world/transit_run.js` | one vehicle: its clock, its doors, and the places of its bodies on the path |
| `world/transit_draw.js` | draws all bodies |
| `world/transit_signs.js` | line number and destination on the displays |
| `world/transit.js` | puts these together: the clock, what stands in the way, sounds, headlights, `g.movers` |

**Clock.** The vehicles run in seconds of real time, starting at the hour of the game. The hour of the game normally stands still, and the vehicles go on. When somebody turns the hour by more than 90 seconds at once, all vehicles are put to their places at the new hour as soon as it has come to rest. When the hour of the game runs fast (`g.clock.speed`), the same happens whenever the two clocks are 45 minutes apart.

**Being late.** Each vehicle has its own clock, which normally shows the time of the timetable. If something stands in its way this clock runs slower or stops, so the vehicle brakes on its path. Afterwards the clock runs 12 percent too fast, and stops are shorter, until the vehicle is on time again. A vehicle is therefore always on its path and always stops where a stop is.

**What stands in the way.** The skater or the walker, up to 60 m ahead: the vehicle brakes with 1.3 m/s2, or with up to 3 (rails) or 5 m/s2 (tyres) when he comes late, and rings every 1.7 seconds. After 5 seconds in front of him it goes on at 0.6 m/s and pushes him. Also the vehicle ahead of it, of its own kind or a car in `g.movers`, but not after it has lost two minutes. It does not look at traffic lights.

**Bodies.** Each body stands with its two guides (the pivots of the bogies, or the axles of a bus) on the path, so its direction, its gradient and the swing of its ends in curves are right. The rear part of an articulated bus hangs at the joint; a module without wheels hangs between its neighbours. In a tunnel a body is hidden when both guides are inside.

**Drawing.** Level 0 (with interior and passengers) up to 65 m, level 1 up to 330 m, level 2 beyond, at tier high; the distances follow the tier and the field of view. All bodies of levels 1 and 2 are one draw call. Level 0 is one call for each kind of body in view and is loaded when the first of its kind comes within 130 m. Shadows use level 1 in the two near cascades and level 2 in the third. Panes of level 0 show the glass in 22 percent of their pixels, others in each frame; the smoothing over time makes a clear pane of it. Doors open by leaving out the closed leaves; at Combino and CAF the leaves appear beside the opening. Bus wheels turn and steer up to 45 m.

**Displays.** One text is written once on a canvas of 256 x 32 pixels, one pixel for each diode, with the sans-serif font of the machine, so no font is shipped. 256 texts fit in the atlas. The Combinos have yellow-green displays, as in photographs; that all others are amber is a simplification.

**For other parts.** `g.transit.list` holds the vehicles near the camera: `type.id`, `type.mode`, `speed`, `stop` (number of the stop where it stands, or -1), `right`, `left` (doors, 0 to 1), `bodies` (with `head`, `tail`, `dir`), `leg.line` and `leg.head`, which are numbers in `g.transit.lines` and `g.transit.heads`. `g.transit.cost` is the time of the last update in milliseconds.

**Not there.** Vehicles do not see traffic lights and may meet at crossings. Passengers do not get on or off. A bus has no horn yet, because the sound part has none; when `bus` or `trolley` get a signal named `horn` in `audio/sources.js`, it is used at once.

### Solid things that move: g.movers

`g.movers` is an array of boxes. Trams, buses and trains are in it, one box for each body of a vehicle, and so may be cars and everything else that is solid and moves. A part puts its own boxes in when they come within about 100 m of the player (`g.player.pos`, or the camera when there is no skater), changes the same objects in every frame, and takes them out again when they are farther away. Nobody empties the list or touches the boxes of others.

| Field | Meaning |
|---|---|
| `id` | text, unique, the same as long as the thing exists: `transit:2231:0`, `traffic:17` |
| `kind` | `tram`, `bus`, `trolley`, `hev` (suburban train), `cog`, `children`, `funicular`; for traffic for example `car`, `van`, `truck`, `bike` |
| `center` | `[x, y, z]`, middle of the box in metres of the world |
| `half` | `[half width, half height, half length]` in the frame of the box |
| `quat` | `[x, y, z, w]`: turns the frame of the box into the world. In this frame z points along the vehicle, y up |
| `velocity` | `[x, y, z]` in m/s |
| `speed` | m/s, along the vehicle |
| `roof` | true: one may stand and skate on it. With false the box still pushes, but nothing finds a floor there |
| `was` | `{center, quat}` of the frame before, or null. It is needed to take somebody on the roof along |
| `events` | array of words that is valid for one frame: `ring`, `brake`, `doors`. Only the first box of a vehicle has it filled |

How the other parts use it:

- `world/collide.js` tests the boxes in `down`, `ray` and `sphere`. Whatever collides with the city therefore collides with them too: the skater, the walker, the camera. The surface code is `MOVER` (1280) from `world/movers.js`, and `out.mover` is the box. The list is given to the collision world as `g.solid.world.movers = g.movers`.
- `game/skate.js` takes the skater along when he stands on a box (`ferry`), counts his speed from the roof (`board`), pushes him aside when a side touches him, and throws him over when that happens faster than 3.5 m/s.
- The order of the features matters: whoever moves boxes has to do so before `Skate` in `features.js`.

To be a mover a part needs nothing but this:

```js
const box = { id: 'traffic:17', kind: 'car', center: [x, y, z], half: [0.9, 0.7, 2.2], quat, velocity: [0, 0, 0], speed: 0, roof: true, was: null, events: [] };
g.movers.push(box);                                   // when it comes near
box.was = { center: [...box.center], quat: [...box.quat] };    // in every frame, before the new place is written
g.movers.splice(g.movers.indexOf(box), 1);            // when it is far away
```
