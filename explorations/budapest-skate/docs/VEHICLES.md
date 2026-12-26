# Vehicles

## Moving

This section describes how the public transport moves, and the list of solid moving things that all parts of the game share.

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
