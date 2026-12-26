# Vehicles

The models are in `web/data/vehicles/`, made by `pipeline/vehicles/`. This file says what the code that moves them can rely on.
The sections "Rails" and "Road and river" are about the models. Sections about the movement belong below them.

## Files

- `<type>.json`: the list of a vehicle, `{"bodies": [{"model", "turned", "lamps"}, ...]}`, from front to rear, in the order and number of `transit.pkl["types"][type]["bodies"]`. Checked for all types of `transit.pkl`.
- `<model>.bin` and `<model>.json`: one body with three levels of detail and its collision mesh. The `.json` is for reading by people and tools; the same facts are in the head of the `.bin`.
- A type and a model never share a name. (`siklo.bin` was left over from an older version of the funicular; nothing names it. The model is `siklo_car`.)

## Frame of every body

- x across, y along, z up, in metres, in the frame of the kit. The front of the body lies at y = 0 and looks to -y, the body reaches to y = +length. x < 0 is the right side in the direction of travel.
- z = 0 is the top of the rail, the road, or the surface of the water. x = 0 is the middle.
- In the game (x east, y up, z south) a point of the model (x, y, z) becomes (x, z, -y) before it is turned.
- `turned: true`: the same model the other way round. It stands with its origin at `start + length` of the body and is turned by 180 degrees.
- The length is that of `transit.pkl`. Neighbours overlap by a few centimetres. Articulated bodies reach further, so that no gap opens in a curve: the bellows of the rear body of a bus go 1.14 m under the front one.
- The points of a body that follow the track are not in the model: they are `guides` of `transit.pkl["types"]`, in metres from the front of the whole vehicle. A body without guides hangs between its neighbours.
- Measured on all 93 bodies with guides: the middle of each bogie, or the axle of a bus, lies within 1 cm of its guide (the rear body of an articulated bus also has a guide at the joint, where there is no axle), with two exceptions. The front bogies of `csmg` and `kcsv7` are 4.2 m from the front and those of `tw6000` 4.3 m, as in the photographs, while their guides are at 3.0 and 2.94 m (an estimate in `transit_vehicles.py`). In a curve of 25 m these bogies then stand about 0.15 m beside the rail. The two axles of `siklo` stand 0.3 m outside its guides, which does not matter on its straight track.

## `info` of a body

| key | what it is |
|---|---|
| `edges` | `[from, to, kind]`: the edges of the roof for sliding, both sides |
| `display` | the four corners of each display, seen from outside: bottom left, bottom right, top right, top left. The models have a dark field there, the engine writes on it |
| `shows` | for each display: `both` (line and destination), `line`, or `side` (a small one beside the door) |
| `lights` | `head` and `tail`: where the lamps are, for halos and for light on the road |
| `doors` | `[y of the middle, width]` of each door |

The doors are part of the skin and do not open.

## Rails

Types: `combino`, `caf5`, `caf9`, `csmg`, `kcsv7`, `tw6000`, `t5c5_2`, `t5c5_3`, `sgp`, `mxa`, `mx`, `flirt`, `kiss`, `children`, `siklo`.

- Doors are on both sides at the same y.
- Bodies with a cab have `lamps` in the list: `head`, `tail` or `off`. The files hold the white lamps switched on (material `headlight`, `lit` 1.6) and the red ones off (`taillight`, `lit` 0). For `tail` and `off` the engine uses a second palette in which these two numbers are changed. In a vehicle that drives the other way, `head` and `tail` change places.
- Wheels and bogies are fixed; they do not turn.
- Pantographs are part of the body, raised to the height of the wire.
- `siklo`: the only body that leans. y = 0 is always the upper end, so it runs backwards on its way down. The y axis lies along the track; `slope` (0.48) in the list is the gradient by which it must be tilted, then its floors are level. `lights.lower` is the lamp at the lower end. The doors in its sides are a guess.
- The three double doors of the `mxa` are spaced evenly: also a guess.

## Road and river

Buses and trolleybuses (from `transit.pkl`): the city buses are blue, the trolleybuses red.

- Doors are on one side only, `door_side: -1`, which is x < 0.
- `wheels`: `at` (middle of the outer face), `r`, `w`, `steer`, `model` (`bus_wheel_front` or `bus_wheel_rear`) and `scale`. Every body has fixed wheels already. The two wheel models are 1 % larger and hide them: put them there if the wheels are to turn. Their axle is x, the origin is the middle of the outer face, the outside is +x, so wheels at x < 0 are turned by 180 degrees.
- The first body has `head` lamps, the last one `tail` lamps; there is no `lamps` in the list.
- Level 0 has "BUDAPEST" in white under the windscreen and above the windows. Buses have number plates with invented letters (`NUMBERS` in `road_bus.py`; the Volvo of the older kind has a yellow plate, as in two photographs). Trolleybuses have no plate, as in all photographs that were looked at, but a white number at the front and the rear. All vehicles of one type show the same number.
- The driver sits in the dark: the baked lamps begin 3.7 m behind the front.
- The poles of the trolleybuses are part of the body and reach a wire at 5.6 m, straight behind the bus.
- Between the bodies of an articulated bus the skin ends 0.62 m before the joint on either side. Two halves of a grey bellows fill the gap and stay closed up to at least 25 degrees (looked at).

Boats and landing stages: `boat_tour`, `boat_bkk`, `boat_hotel`, `boat_restaurant`, `boat_barge`, `boat_motor`, `boat_police`, `boat_pontoon`, `boat_gangway`. They are not in `transit.pkl`.

- The bow is at y = 0. z = 0 is the water; the hull goes 0.7 m below it, that of the landing stage 1.2 m.
- `info` has `length`, `width`, `edges` and `water_lights`: `[x, y, z, [r, g, b], strength]`, lamps whose light should fall on the water.
- `boat_barge` has two bodies: the barge (76.5 m) and behind it the pusher (24 m).
- `boat_pontoon`: boats lie at x > 0, the gangway comes from x < 0.
- `boat_gangway` is a bridge, not a boat: the end on the landing stage is at y = 0, z = 0, the end on the quay at y = 14. It has to be tilted to fit.
- Their sizes are typical ones for each kind of ship, not those of one real ship.

## Cars

Moving cars can use the kinds `car_*`, `motorbike` of `web/data/props/`. They look to -y as well, but the origin is the middle of the car on the ground.

- Their paint is white and gets its colour from the copy. Colours in `prop_kinds.TINTS` are sRGB. `models.js` multiplies the paint by `tint / 255 * 2` in linear light, so the value to give is `127.5 * linear(c)`, where `linear` turns sRGB (0 to 1) into linear light. `pack_library.py` does the same for the parked cars.
- The lamps are the materials `head`, `tail`, `brake`, `indicator_left`, `indicator_right` and `reverse`. They are off in the files, because parked cars are dark. The values for cars that drive are `LIT` in `pipeline/props/cars.py`.

## Light at night

- Close by (level 0) one looks through dark glass into a lit interior. The lamps inside are baked into the model and are always on; no switch is needed.
- From afar (levels 1 and 2) the windows are panes that glow (materials `pane` on rails, `glassfar` on the road and the river). Their strength was set by measuring a picture, so that a bus does not flash when it changes from level 0 to level 1. If the brightness of the night is changed in the shaders, compare the two levels again.

## Making the models again

From `pipeline/`, with the Python of the project; each script writes its models and lists:

    for f in combino caf csmg tw6000 t5c5 sgp mxa siklo children flirt; do python vehicles/rail_$f.py; done
    python vehicles/road_wheels.py; python vehicles/road_bus.py; python vehicles/boat_all.py

`rail_common.py`, `road_parts.py`, `road_shell.py`, `road_noses.py` and `boat_kit.py` are shared: after a change there all their models have to be made again.

## Cars and boats

Moving cars, vans, taxis and cyclists, the traffic lights, and the boats on the Danube. Owner of the code: `web/src/world/traffic*.js`, `pipeline/pack_traffic.py`, `pipeline/vehicles/traffic_cyclist.py`.

| File | What it does |
|---|---|
| `pipeline/pack_traffic.py` | writes `web/data/traffic.bin` (0.84 MB for the city): lanes, stop lines with lights, all traffic lights, long ways of main streets, ways of the boats, ships at the quays, sizes of the cars |
| `pipeline/vehicles/traffic_cyclist.py` | writes `web/data/vehicles/cyclist.bin` |
| `traffic_net.js` | makes lanes and curves from the data when somebody drives there; the clock of the traffic lights. Runs in node |
| `traffic_sim.js` | how the cars drive. Runs in node |
| `traffic_crowd.js` | how many cars there are, in which streets, where they appear and when they go. Runs in node |
| `traffic_draw.js` | the cars nearby with turning wheels, steering, lamps, the light they throw on the road |
| `traffic_far.js` | cars beyond 335 m: boxes by day up to 1.5 km, points of light at night up to 7 km |
| `traffic_boats.js` | boats, their waves and lamps, what lies at the quays |
| `traffic.js` | joins these parts, and gives other parts what they need |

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
- At junctions without lights: give-way and stop signs of the map first, then the class of the street, then whoever comes from the right. Left turns wait for oncoming cars. Nobody enters a junction when there is no room behind it. After 9 s of waiting smaller gaps are taken, after 22 s the others let him in. A driver whose way is full turns off into another street. If cars wait for each other in a circle, one of them drives.
- For the player: braking up to 8 m/s2, and in every frame a test that stops the car before it touches him. It honks when he comes close in front of it or stands in its way for more than 2.5 s. When he is more than 1.35 m above the street the car drives on below him.
- Where a street has several lanes in one direction, a driver behind a slower car or in a longer queue goes over to the next lane when there is room beside and behind him, with his indicator on. Nobody does so within 45 m of the player, who has to be able to tell where a car will go.
- Cars stay out of cycle lanes where that leaves room for them. Lanes of the two directions lie at least 1.95 m apart (0.3 % of the streets are too narrow for that).
- In two-way streets where parked cars leave room for one car only (7,659 blocks), all cars of the game drive in one direction, the same along a street of one name. In the real city drivers give way to each other in gaps. Rings of streets that can be entered but not left are closed by `open_traps` (2 lanes at present).

### How many, and where

`PER_LANE` in `traffic_crowd.js` (cars on a kilometre of one lane at the fullest hour, by class of the street) times `HOURS` in `traffic.js` (percent, by hour). Both are guesses, no counts were at hand. On photographs of jams on the main streets of the inner city we counted about 50 cars on a kilometre of lane; the game stays at 31 at most, so that the traffic flows.

The number of cars that the page can afford is far smaller than what all streets within 350 m would need. So the cars go where one can see them:

- Open streets are the one in which the player stands (any lane within 60 m) and everything that goes straight on from it, up to a turn of 32 degrees. They get their full number.
- All other streets lie behind houses. They get 30 % of it at most, and less when the limit is reached, but not under 8 %, so that somebody comes round the corner.
- Whoever is more than 14 to 28 m above the street sees over the roofs. Then all streets share the cars evenly.
- A new car appears in the street that lacks most, behind the camera, behind houses, or more than 310 m away. When the limit is reached, a car is taken out of a hidden street for it.
- After a jump to another place (journey, map) the streets are filled at once and 18 s of traffic are computed before the first picture, so that queues stand at the lights already.

The limit is 70, 110, 140 or 180 cars by quality level. Beyond 335 m the far traffic goes on with the same number of cars on each lane.

### Boats

Two lanes run down the whole river and one round lies between Margaret Bridge and Petofi Bridge. The lines keep away from the feet of the bridges, measured on the bridge models. The place of a boat is a function of the time. Speeds, numbers and the times of day are guesses. Public boats do not call at their piers. The five ships that the map names lie where the map has them. Pontoons lie where the map has floating piers; which ship lies at which of them is made up.

### Light at night

- The 14 nearest cars that can be seen have a real beam each (`g.lights`). All others throw two flat pools of light on the road, white before them and red behind them. They are drawn in one call, without shadows; `POOL_GLSL` in `traffic_draw.js`. The far traffic uses the same up to 2.6 km.
- The lamps themselves are points of light. A point is never smaller than about two pixels, and its strength follows the angle from which one sees the lamp: headlights are strong from the front only.
- Boats show a string of warm lamps along the roof (ferries of the public transport a few white ones). Those that sail also have a white light on top and show red to port or green to starboard.

### Limits

- Nobody overtakes in the lane of the other direction, except a car a cyclist.
- There are no motorcycles and no scooters with riders, and no drivers can be seen through the windows.
- Trams and buses see the cars only within 70 m of the player, where these are in `g.movers`.
- A car that has stood for 80 s is taken away when nobody can see it.
- The far traffic does not stop at lights. Streets behind houses close by are emptier than streets far away; from a roof this is not so.
- Cars drive in no underground passage: those streets are not in the ground data either.
