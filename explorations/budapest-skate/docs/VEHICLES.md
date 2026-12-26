# Vehicles

## Cars and boats

Moving cars, vans, taxis and cyclists, the traffic lights, and the boats on the Danube. Owner of the code: `web/src/world/traffic*.js`, `pipeline/pack_traffic.py`, `pipeline/vehicles/traffic_cyclist.py`.

| File | What it does |
|---|---|
| `pipeline/pack_traffic.py` | writes `web/data/traffic.bin` (0.9 MB for the city): lanes, stop lines with lights, all traffic lights, long ways of main streets, ways of the boats, ships at the quays, sizes of the cars |
| `pipeline/vehicles/traffic_cyclist.py` | writes `web/data/vehicles/cyclist.bin` |
| `traffic_net.js` | makes lanes and curves from the data when somebody drives there; the clock of the traffic lights. Runs in node |
| `traffic_sim.js` | how the cars drive. Runs in node |
| `traffic_draw.js` | the cars nearby with turning wheels, steering, lamps |
| `traffic_far.js` | cars beyond 335 m: boxes by day up to 1.5 km, points of light at night up to 7 km |
| `traffic_boats.js` | boats, their waves, what lies at the quays |
| `traffic.js` | how many cars there are, where they appear, and what other parts get |

To build the data again after a change of the heights, the streets, the lights or the bridges (from `pipeline/`, whole city, about 45 s and 1.7 GB):

    python pack_traffic.py

It reads `ground_cache/roads.pkl`, `ground_cache/part/*` (painted stop lines), `objects.pkl` (lights, signs, crossings, parked cars), the terrain and the decks through `surface.py`, the map layers through `ground_osm.py`, and from `web/data` the car models in `props/` and the bridges in `landmarks/`. The cyclist needs `python vehicles/traffic_cyclist.py` only when he himself is changed.

### What other parts can use

    g.traffic.signal(x, z)      the nearest traffic light within 30 m, or null:
                                { state: 'green' | 'amber' | 'ready' (red and amber) | 'red', since, left (seconds), phase, junction }
    g.traffic.cars              all cars nearby: { id, x, y, z, yaw, v, ux, uz (direction), K: { name, length, width, height, bike } }
    g.movers                    the cars within 70 m of the player and the boats within about 100 m, in the common format; id "traffic:17", "boat:3"; kind "car", "van", "bike", "boat"

What the cars see: the player (`g.player.pos` and `vel`, or the camera of somebody who walks), all vehicles in `g.transit.list` within 410 m, and every box in `g.movers` with `kind: 'person'`. A pedestrian who wants the cars to stop at a zebra crossing only has to be in that list.

### Traffic lights

Every junction of `objects.pkl` has two phases in a cycle of 64 s: green for 34 s, then the other axis for 20 s, with 3 s of amber and 2 s of red and amber. The start is shifted from junction to junction by a hash of its number. The state is a function of the time only, once in JavaScript (`lightAt`) and once in GLSL (`LIGHT_GLSL`), both in `traffic_net.js` from the same constants. `props.js` puts the code of the junction into each copy of a signal; the shader then lets the right lamp burn, with nothing to update from frame to frame. People on foot have green with the cars that go the same way and red 7 s earlier. The real programmes of the lights are not known to us; cycle and shares are guesses.

### How the cars drive

- A lane is a line with a height and a slope across. At a junction every way on is a curve from the end of the lane to the start of the next one. Arrows on the road (`turn:lanes` of the map) and one-way streets are obeyed. Wide streets are preferred.
- A car thinks about eight times a second, those within 20 m of the player in every frame. It tests points along its way against other cars, trams and buses, the player and red lights, and takes the smallest acceleration that follows (the intelligent driver model of Treiber, Hennecke and Helbing).
- At junctions without lights: give-way and stop signs of the map first, then the class of the street, then whoever comes from the right. Left turns wait for oncoming cars. Nobody enters a junction when there is no room behind it. After 9 s of waiting smaller gaps are taken. If cars wait for each other in a circle, one of them drives.
- For the player: braking up to 8 m/s2, and in every frame a test that stops the car before it touches him. It honks when he comes close in front of it or stands in its way for more than 2.5 s. When he is more than 1.35 m above the street the car drives on below him.
- In two-way streets where parked cars leave room for one car only (7,659 blocks), all cars of the game drive in one direction, the same along a street of one name. In the real city drivers give way to each other in gaps.

### How many

`PER_KM` in `traffic.js` (cars on a kilometre of one direction at the fullest hour, by class of the street) times `HOURS` (percent, by hour). Both are guesses, no counts were at hand. At Oktogon this gives about 115 cars within 350 m at 8 and 17 o'clock and 5 at 4 in the morning. The limit is 45, 80, 120 or 150 cars by quality level. New cars appear behind the camera, behind houses, or more than 310 m away.

### Boats

Two lanes run down the whole river and one round lies between Margaret Bridge and Petofi Bridge. The lines keep away from the feet of the bridges, measured on the bridge models. The place of a boat is a function of the time. Speeds, numbers and the times of day are guesses. Public boats do not call at their piers. The five ships that the map names lie where the map has them. Pontoons lie where the map has floating piers; which ship lies at which of them is made up.

### Limits

- Cars do not change lanes, and nobody overtakes except a car a cyclist.
- Trams and buses do not stop for cars (`transit.js`), so a bus can drive through a car that waits at a red light in its lane.
- The far traffic does not stop at lights.
- Cars drive in no underground passage: those streets are not in the ground data either.
