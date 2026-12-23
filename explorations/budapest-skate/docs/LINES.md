# Lines: fences, walls, hedges, railings, gates, steps, tracks

Everything that runs along a line of the map. The browser gets lines, not meshes: rows of points on the ground with the number of a panel. It sets panels between the points, as a fence is built.

| File | What |
|---|---|
| `pipeline/lines_panels.py` | the 46 panels, models of the kit -> `web/data/lines/library.bin` (114 KB, loaded at the start) |
| `pipeline/pack_lines.py` | the lines of each region, with their heights and looks -> part `lines` of the near files |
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

Not built: 219 flights that lead below the ground (the ground has no holes), and flights between two points that lie at the same height in the terrain, about 15 %. The latter are short flights up to a terrace that the terrain does not know, or the way down to an underpass without the tag for it.

## What a fence looks like

The map says it for 1 % only. `choose()` and `of_plot()` decide it, always the same for the same place: from the ground on both sides (sports pitch, playground, railway, cemetery, park), else from the style of the nearest house within 60 m and whether the plot lies on the hills of Buda.
Fences in front of plots are cut every 13 to 24 m, and each owner has his own. The shares are guesses by eye, not counts. Openings of 3.3 to 6.4 m between two pieces in front of a house are drives and get a gate in 80 % of the cases; narrower openings stay open unless the map has a gate there.

Pieces of fences and hedges that lie in the middle of a street are left out: plots and streets come from different sources, and about 3 % of the length did.

Where people walk above a retaining wall higher than 1.1 m and the map has no railing, the wall gets one: cast iron within 120 m of water, bars elsewhere. The barrier of steel tube on tram platforms is not on the map either (`platforms()`): it stands on the street side of platforms that are 30 cm high in the ground step.

Retaining walls: the terrain slopes where the wall has a step. The top lies 25 cm above the higher side (measured 1.2 m beside the wall), and at least 75 cm above the lower one. The walls of the castle: 90 cm above the ground 4 m inside.

Heights and colours of the panels: usual sizes, from memory and photographs, none measured. Railings of the eight big bridges belong to their models; other bridges get theirs here.

## Tracks

Rails that the map step does not call `embedded` lie on sleepers: foot of the rail 2 cm above the ground, top 15 cm above the ground (`terrain + lift of the ballast + 0.15`). Drawn up to 85 m; beyond that the flat drawing of `marks.js` stays. `marks.js` leaves out its flat sleepers in the two finest maps (up to about 70 m), because they would lie between the real ones. Rails in paving, and where a street or a path crosses the track, are drawn by `marks.js` alone, level with the street.
