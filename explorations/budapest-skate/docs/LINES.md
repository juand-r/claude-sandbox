# Lines: fences, walls, hedges, railings, gates, steps, tracks

Everything that runs along a line of the map. The browser gets lines, not meshes: rows of points on the ground with the number of a panel. It sets panels between the points, as a fence is built.

| File | What |
|---|---|
| `pipeline/lines_panels.py` | the 46 panels, models of the kit -> `web/data/lines/library.bin` (114 KB, loaded at the start) |
| `pipeline/pack_lines.py` | the lines of each region, with their heights and looks -> part `lines` of the near files |
| `pipeline/wall_heights.py`, `pipeline/walls_check.py` | how far a wall stands above the ground beside it; a count of all that stand high |
| `web/src/world/lines_build.js` | from lines to panels; boxes for the collision world, edges to slide on (runs without a browser) |
| `web/src/world/lines.js` | the feature `g.lines`: draws all panels with one call, adds what is solid |
| `tests/lines.test.mjs`, `tests/lines_cost.mjs` | tests; panels, triangles and milliseconds at a place |

```
python lines_panels.py                      # after a change of a panel; new panels go to the end or all regions must be packed again
python lines_panels.py iron out.png [1]     # quick picture of one panel, level 0 or 1
python pack_lines.py [k/n]                  # BUDAPEST_REGIONS as everywhere
```

## Panels

A panel is `pitch` x n metres long and stands between two points. The vertex shader

- keeps whole pitches (bars) and presses what is too much into the next post, so that bars are never cut and at most 8 % closer or wider than drawn,
- lifts the end by the slope of the ground; posts stay upright,
- cuts both ends at half the angle to the next panel, so that walls, rails and steps meet in bends (`lines.test.mjs` checks this),
- scales height and width by the numbers of the line, and makes the surface patterns from metres along the line, so that courses of stone run on over the joints,
- moves the surface of hedges and ivy by a noise of the place, so that no two panels look alike.

Level 0 has real bars and is used up to about 40 m (60 m for walls and tubes). Beyond that, level 1 is a few faces; the pattern `lattice` lets as much light through as the bars do.
Chains, gates and barriers are `stretch`: scaled to the length.

A tread of a flight is a panel as well: it lies level, `x` runs up the stairs, its riser hangs down by the height of the line.

## Steps

The map gives a line, a width (2.4 m for all but a few), for half of the flights the number of steps, and often a wrong or no direction. The terrain is a grid of 8 m. `flight()` does this:

1. Heights every 20 cm along the line, the higher side of the slope across counts (at most 25 cm). The higher end is up, whatever the map says.
2. Number of steps: that of the map if it gives risers of 10 to 21 cm, else one for each 15.5 cm.
3. If even treads of at most 42 cm nowhere dive below the ground, they are taken. Otherwise treads of 27 to 36 cm, going down from the top, and a landing wherever the ground would come through.

So the first riser stands on the ground, the last tread is level with the ground at the top, and the ground never comes through in between. Flights with more than six steps get side walls (70 % of those that are not beside a house), those with handrails on the map get them where they are, on the side wall if there is one.

Side walls and handrails run along the front edges of the steps and begin beside the first one (`tests/lines_sides_test.py`); until round 6 nearly all of them began with a piece across the foot of the flight, 2.5 times too far out.

### Stairs into the Danube

35 flights of the map lead from a quay down into the river. The terrain is level up to the edge of the quay, so both ends had the same height and nothing was built. `pipeline/river_stairs.py` builds them: every flight that comes nearer to the river than 4 m leads into it, the end nearer to the water is the low one, and where a flight runs along the quay the map says which end it is (`incline`). The ground gets a notch that is open to the river (`pack_ground.load_part`: the notch becomes water, so the wall of the quay stands on its sides), and the steps lead down in it to 35 cm under the water, with steps of 14 to 21 cm. They have neither side walls nor handrails of their own; under the open side of a flight along the quay stands a wall. `python river_stairs.py` lists them, `tests/landing_stages.test.mjs` walks down all of them.

Not built: 219 flights that lead below the ground elsewhere (the ground has no holes there), and flights between two points that lie at the same height in the terrain, about 15 %. The latter are short flights up to a terrace that the terrain does not know, or the way down to an underpass without the tag for it.

## What a fence looks like

The map says it for 1 % only. `choose()` and `of_plot()` decide it, always the same for the same place: from the ground on both sides (sports pitch, playground, railway, cemetery, park), else from the style of the nearest house within 60 m and whether the plot lies on the hills of Buda.
Fences in front of plots are cut every 13 to 24 m, and each owner has his own. The shares are guesses by eye, not counts. Openings of 3.3 to 6.4 m between two pieces in front of a house are drives and get a gate in 80 % of the cases; narrower openings stay open unless the map has a gate there.

Pieces of fences and hedges that lie in the middle of a street are left out: plots and streets come from different sources, and about 3 % of the length did.
Nothing stands across the beginning of a bridge (`on_low_deck`). The ground step knows no bridges, so the bare end of the street under one looked like the front of a plot and got a guessed fence, right across the street (882 m at 268 places). Under a bridge that lies more than 2.2 m over the ground a fence goes on.

Where people walk above a retaining wall higher than 1.1 m and the map has no railing, the wall gets one: cast iron within 120 m of water, bars elsewhere. The barrier of steel tube on tram platforms is not on the map either (`platforms()`): it stands on the street side of platforms that are 30 cm high in the ground step.

### How high a wall stands

One rule for all retaining walls and city walls: `pipeline/wall_heights.py`. `height` in the map counts from the foot to the top, and the foot often lies where nobody sees it (the quays of the Danube are 8 m high from the bed of the river; until round 6 these 8 m stood on top of the quay). So a height never says how far a wall rises above the higher side:

- A wall that holds ground ends 25 cm above the higher side (measured 1.2 m beside the wall; the terrain slopes where the wall has a step), and at least 75 cm above the lower one. Where the height of the map makes it a parapet of at most 1.1 m, it is one. The walls of the castle: 90 cm above the ground 4 m inside.
- Retaining walls on the edge of the river are left out: they are the quay wall that `pack_ground.py` builds between land and water, and it ends level with the quay.
- City walls with level ground on both sides stand free with their height; ruins of Roman and medieval walls are 90 cm high. `barrier=rampart` is a bank of earth and no wall.
- Guessed garden fences do not stand on the edge of the river: strips of quay without a use on the map count as yards.

`python walls_check.py` lists everything that stands more than 1.3 m above the ground beside it, longest first; a retaining wall in that list is a fault. `python tests/wall_heights_test.py` tests the rule.

Heights and colours of the panels: usual sizes, from memory and photographs, none measured. Railings of the eight big bridges belong to their models; other bridges get theirs here.

## Tracks

Rails that the map step does not call `embedded` lie on sleepers: foot of the rail 2 cm above the ground, top 15 cm above the ground (`terrain + lift of the ballast + 0.15`). Drawn up to 85 m; beyond that the flat drawing of `marks.js` stays. `marks.js` leaves out its flat sleepers in the two finest maps (up to about 70 m), because they would lie between the real ones. Rails in paving, and where a street or a path crosses the track, are drawn by `marks.js` alone, level with the street.
