# Wires over the street

Contact wires of trams, trolleybuses and railways with everything that holds them, and the wires of the lamps that hang over the middle of a street. The masts are not here: they are props. `pack_props.py` asks `pack_wires.masts_in_use()` which masts hold a wire, and whether they stand on a bridge.

| File | What |
|---|---|
| `pipeline/pack_wires.py` | from `rails.pkl` and `objects.pkl` to pieces of round things -> part `wires` of the near files |
| `web/src/world/wires.js` | the feature `g.wires`: draws them, gives the edges to slide on; table `KINDS` with thickness and colour |
| `tests/wires.test.mjs` | tests of the edges and of the packed data |
| `tests/wires_motion.mjs` | the same picture from a standing and from a moving camera, as numbers and as files |

```
python pack_wires.py [k/n]                  # BUDAPEST_REGIONS as everywhere; one minute for the whole city
python pack.py near
```

It must run after `pack_ground`, `pack_buildings`, `pack_sky` and `decks.py`: it takes heights from `surface.py`, the ends of the wires from the packed walls, and the share of the sky.

## Data

A piece is 16 bytes: two ends (2 cm in plan, 1 cm in height), kind, sag in the middle, share of the sky. Kinds below 16 are wires, the others are bars. The pieces of a tile lie together, first those that sag, then the straight ones, then the bars.

## What is made up by rules

The map says where a wire is and where it is held. The rest is the usual construction:

- Tram: the contact wire hangs on two short ropes from the cross wire (delta suspension). One cross wire in ten carries the feeding cable as well.
- Trolleybus: two wires 60 cm apart, each on its own short hanger below the cross wire or below a tube arm with an insulator and a stay rope. Where wires cross there are insulated runners, where they part a frog.
- Railway: a carrying cable with sag, droppers every few metres, cantilevers with two brown insulators, lattice portals over several tracks.
- A cross wire ends at a mast or at the wall of the house as it is drawn. If the house is too low, a pole stands on its roof.
- Trolleybus lanes get wires only where the map has `trolley_wire=yes` within 14 m: 101 of 126 km. In the other streets the buses run on batteries.
- What stands on a bridge with a model of its own is left to the model.
- Under a bridge the wire comes down, by at most 1.4 m and with a slope of 5 % on both sides.
- A wire ends at its last support; what the data draws beyond it is cut off.
- Two masts less than 2 m apart are one. A tram or trolleybus wire more than 6.5 m from its mast is pulled by a rope instead of held by a tube.

## How it is drawn

A wire of 13 mm is thinner than a pixel from 4 m on (540 lines). So it is not in the G-buffer:

1. `drawAfter` draws each piece as a strip that faces the camera, about two pixels wide. The pixel shader computes how much of the pixel the wire covers and blends with that. So a wire gets fainter with the distance, and is neither jagged nor broken.
2. A blended wire has no depth. The temporal filter would move it with the sky behind it and wipe it out. So the motion of the wire is written into the velocity buffer first, wherever the wire decides the look of the pixel.
3. The covered share is raised as if 2.4 wires hung side by side (`STRONG`). This is by eye, against photographs: with the true share the wires look too faint.

Bars, insulators and clamps become round geometry in the G-buffer and in the nearest shadow map when they are thicker than 1.3 pixels, and strips beyond that. Both shaders ask the same function, so nothing is drawn twice or left out.

In the pencil world of the play mode only the G-buffer counts. There the wires are drawn as lines one pixel wide, hangers and small parts only up to 45 m, ropes up to 70 m, contact wires up to 130 m.

Everything fades out between 380 and 500 m.
