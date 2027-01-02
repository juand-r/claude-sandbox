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
- Measured on all 93 bodies with guides: the middle of each bogie, or the axle of a bus, lies within 1 cm of its guide (the rear body of an articulated bus also has a guide at the joint, where there is no axle), with one exception: the two axles of `siklo` stand 0.3 m outside its guides, which does not matter on its straight track.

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

Boats and landing stages: `boat_tour`, `boat_bkk`, `boat_hotel`, `boat_restaurant`, `boat_barge`, `boat_motor`, `boat_police`, `boat_pontoon`, `boat_pontoon_short`, `boat_gangway_9` to `boat_gangway_27`, `boat_board`. They are not in `transit.pkl`.

- The bow is at y = 0. z = 0 is the water; the hull goes 0.7 m below it, that of the landing stage 1.2 m.
- `info` has `length`, `width`, `edges` and `water_lights`: `[x, y, z, [r, g, b], strength]`, lamps whose light should fall on the water.
- `boat_barge` has two bodies: the barge (76.5 m) and behind it the pusher (24 m).
- `boat_pontoon` (30 m) and `boat_pontoon_short` (18 m): boats lie at x > 0, the gangway comes from x < 0, where the railing has an opening (`PONTOONS` in `boat_all.py`, `ENTRANCE` in `landing_stages.py`).
- `boat_gangway_<length>` is a bridge, not a boat: the end on the landing stage is at y = 0, z = 0, the end on the quay at y = length. It has to be tilted to fit. There are six lengths, so that none is stretched by more than 15 % and railings keep their size. A plate at the land end leads down to the ground.
- `boat_board` is the sign over the way to the 19 long pontoons between the southern railway bridge and Margaret Island, where ships from abroad land: the name of the city on both sides, two posts, upright, 0.5 m behind the land end of the gangway.
- Gangways and sign are designed from this description of the landing stages at Lágymányos. It was written while looking at two photographs of March 2019 by Globetrotter19 on Wikimedia Commons, CC BY-SA 3.0: "Budapest Nr. 37 Donaustation und Ludwig Museum, 2019 Lágymányos" and "Budapest Nr. 36 ship station, Henryk Sławik quay, 2019 Lágymányos". No picture and no part of one is in the game; sizes are estimates from the height of the railing.
  - Gangway: grey steel, about 2 m wide, a deck of steel grating with a joint every metre, on each side posts about every 1.5 m and four round tubes, the top one light and a little thicker, 1.1 m above the deck. At the land end a grey plate of sheet metal, wider than the gangway. At the pontoon a white gate of tubes, 2 m high (left out: it would be closed).
  - Sign: two round white posts, 4.5 m high, 4 m apart; between them a white board of 3.4 x 1.15 m, its lower edge 3.2 m above the ground, with the word "Budapest" in dark blue, capital letter about 0.5 m high, and in the corner the number of the stage (left out: we do not know which number belongs to which stage).
  - Pontoon: a low float of light grey steel, the deck less than a metre above the water, a light railing with two tubes, bollards, a small white board with the number on the side of the river, no roof. The game puts a shelter on its pontoons, as public boats have it; that is a simplification.
- Their sizes are typical ones for each kind of ship, not those of one real ship.

## Cars

Moving cars can use the kinds `car_*`, `motorbike` of `web/data/props/`. They look to -y as well, but the origin is the middle of the car on the ground.

- Their paint is white and gets its colour from the copy. Colours in `prop_kinds.TINTS` are sRGB. `models.js` multiplies the paint by `tint / 255 * 2` in linear light, so the value to give is `127.5 * linear(c)`, where `linear` turns sRGB (0 to 1) into linear light. `pack_library.py` does the same for the parked cars.
- The number plate is one face with the pattern "number" (material `plate_number`); `web/src/world/plates.js` writes three letters and three digits on it, others for every car. Parked cars take the number from their place, moving ones from `c.id`. The letters have no vowels, so that no words come out.
- The lamps are the materials `head`, `tail`, `brake`, `indicator_left`, `indicator_right` and `reverse`. They are off in the files, because parked cars are dark. The values for cars that drive are `LIT` in `pipeline/props/cars.py`.

## Light at night

- Close by (level 0) one looks through dark glass into a lit interior. The lamps inside are baked into the model and are always on; no switch is needed.
- From afar (levels 1 and 2) the windows are panes that glow (materials `pane` on rails, `glassfar` on the road and the river). Their strength was set by measuring a picture, so that a bus does not flash when it changes from level 0 to level 1. If the brightness of the night is changed in the shaders, compare the two levels again.

## Making the models again

From `pipeline/`, with the Python of the project; each script writes its models and lists:

    for f in combino caf csmg tw6000 t5c5 sgp mxa siklo children flirt; do python vehicles/rail_$f.py; done
    python vehicles/road_wheels.py; python vehicles/road_bus.py; python vehicles/boat_all.py

`rail_common.py`, `road_parts.py`, `road_shell.py`, `road_noses.py` and `boat_kit.py` are shared: after a change there all their models have to be made again.

## Moving

This section describes how the public transport moves, and the list of solid moving things that all parts of the game share.

### The public transport

All trams, trolleybuses, buses, suburban trains, the cogwheel railway, the funicular and the Children's Railway of one weekday run on their real lines at their real minutes. At noon about 580 vehicles are out in the whole city; at Oktogon about 80 vehicles with 140 bodies lie within 1.5 km.

| File | What it does |
|---|---|
| `pipeline/pack_transit.py times` | makes `web/data/transit.bin`: the timetable of `docs/sources/transit.md` byte for byte, and altitudes every 8 m along all paths |
| `pipeline/pack_transit.py library` | makes `web/data/vehicles/library.bin`: levels 1 and 2 of all bodies in one mesh, with their palettes, doors, displays and wheels |
| `world/transit_decoder.js` | the decoder of `docs/sources/transit.md`, unchanged; a test compares the two texts |
| `world/transit_worker.js` | loads and searches the timetable; answers once in a second who is within reach (1.5 km at tiers high and ultra, 1.2 km at medium, 0.8 km at low, and 100 m more), and sends the legs that the game does not have yet, and their paths |
| `world/transit_run.js` | one vehicle: its clock, its doors, and the places of its bodies on the path |
| `world/transit_draw.js` | draws all bodies |
| `world/transit_signs.js` | line number and destination on the displays |
| `world/transit_road.js` | finds the stop lines with a light along the way of a vehicle |
| `world/transit.js` | puts these together: the clock, what stands in the way, sounds, headlights, `g.movers` |
| `pipeline/transit_room.py` | keeps parked cars, loose things and posts out of the way of trams and buses: cars and loose things are left out, posts go to the edge of the free space (at most 1.7 m). `pack_props.py` and `pack_lamps.py` call it, so that light and post stay together. Run alone it only counts |

**Clock.** The vehicles run in seconds of real time, starting at the hour of the game. The hour of the game normally stands still, and the vehicles go on. When somebody turns the hour by more than 90 seconds at once, all vehicles are put to their places at the new hour as soon as it has come to rest. When the hour of the game runs fast (`g.clock.speed`), the same happens whenever the two clocks are 45 minutes apart.

**Being late.** Each vehicle has its own clock, which normally shows the time of the timetable. If something stands in its way this clock runs slower or stops, so the vehicle brakes on its path. Afterwards the clock runs 12 percent too fast, and stops are shorter, until the vehicle is on time again. A vehicle is therefore always on its path and always stops where a stop is.

**What stands in the way.** The skater or the walker, up to 60 m ahead: the vehicle brakes with 1.3 m/s2, or with up to 3 (rails) or 5 m/s2 (tyres) when he comes late, and rings or blows its horn every 1.7 seconds. After 5 seconds in front of him it goes on at 0.6 m/s and pushes him. Nobody pushes a vehicle or a car like this.

**Traffic lights.** Trams, trolleybuses and buses within 400 m of the camera obey the lights of the car lanes (`g.traffic.net`): a light counts for a vehicle when its stop line lies at most 13 m beside the way of the vehicle and faces the same direction. A tram therefore stops at the line of the cars beside it. Real trams have signals of their own, which are not in the data. The timetable knows nothing of red lights, so a vehicle loses a few seconds and catches up afterwards.

**Points and single tracks.** Trams and trains that come towards each other, or whose ways cross, do not drive through each other (`meeting` in `transit.js`): each compares its way over the next 80 m with the bodies and the next 130 m of the other one. Who stands on the common piece, or is nearer to it, goes first; the other one waits 4 m before it. A tram that will leave its terminus within 90 seconds counts as one that is about to come. After 100 seconds of waiting the usual rule holds and it goes on.

**Vehicles behind each other.** The timetable has whole minutes and knows no lengths, so it often puts two or three buses on the same metre of a stop. The one that came first stands at its place, the others stand behind it, open their doors there, and drive the missing metres later (`behind` of a vehicle, `standShort`). When a vehicle comes into the list and stands in another one, `settle` moves it back at once, before anybody has seen it. On the way a vehicle keeps 2.2 m from the end of the one ahead, and 1.8 m from a car of `g.traffic.cars`. A bus passes others that rest for 25 seconds or more, at most 4.5 m to the left or 1.5 m to the right of its way, unless its own stop is there; it does not look for oncoming cars then. It drives out only when it gets past the whole row of buses that stand close together, and when no bus of the opposite direction stands beside them (`wholeRow`); else it waits in its lane, 5 m behind. Two buses that meet where their ways lie too near to each other both move to the right, at most 1.5 m (`aside`); where that does not help, one that stands is waited for. A vehicle that could not move for 100 seconds ignores other vehicles for the next 25 seconds; this is the way out of a jam in a circle.

**From one leg to the next.** At a terminus the paths of two legs do not always meet exactly. The difference is taken away over the first 14 m, so that the vehicle does not jump (differences over 8 m are left as a jump; there are few). A tram that turns round changes its front and its rear in place: `lead` is always the end that drives ahead.

**Bodies.** Each body stands with its two guides (the pivots of the bogies, or the axles of a bus) on the path, so its direction, its gradient and the swing of its ends in curves are right. The rear part of an articulated bus hangs at the joint; a module without wheels hangs between its neighbours. In a tunnel a body is hidden when both guides are inside.

**Drawing.** Level 0 (with interior and passengers) up to 65 m, level 1 up to 330 m, level 2 beyond, at tier high; the distances follow the tier and the field of view. All bodies of levels 1 and 2 are one draw call. Level 0 is one call for each kind of body in view (more when only some copies of a kind are in the picture: copies outside it, or hidden behind houses, are left out) and is loaded when the first of its kind comes within 130 m. Shadows use level 1 in the two near cascades and level 2 in the third. Panes of level 0 show the glass in 36 percent of their pixels (8 at night), more at a flat angle, where glass is a mirror, and other pixels in each frame; the smoothing over time makes a clear pane of it. In the pencil part of the city a pane shows only the glass, because the pencil would draw the dots. Doors open by leaving out the closed leaves; at Combino and CAF the leaves appear beside the opening. Bus wheels turn and steer up to 45 m.

**Loading.** The feature is `late` (docs/ENGINE.md): the title does not wait for it, and it does not wait for its own files. The trams appear when `transit.bin` and `library.bin` have arrived. Both have to be packed again when their sources change: `times` after a change of ground heights or decks, `library` after a change of vehicle models. If a model is newer than `library.bin`, the console says so.

**Displays.** One text is written once on a canvas of 256 x 32 pixels, one pixel for each diode, with the sans-serif font of the machine, so no font is shipped. 256 texts fit in the atlas. The Combinos have yellow-green displays, as in photographs; that all others are amber is a simplification.

**For other parts.** `g.transit.list` holds the vehicles near the camera: `type.id`, `type.mode`, `speed`, `stop` (number of the stop where it stands, or -1), `right`, `left` (doors, 0 to 1), `bodies` (with `head`, `tail`, `dir`), `leg.line` and `leg.head`, which are numbers in `g.transit.lines` and `g.transit.heads`. `g.transit.cost` is the time of the last update in milliseconds.

**A shape that is missing.** The timetable draws eight runs of line 112 between 22 and 24 h as one straight line of 3.7 km through the houses of Zugló. `pack_transit.py` finds such paths (a road line that runs straight for more than 2 km), says so, and writes them into `unknown`; the vehicles on them are not shown.

**Not there.** Vehicles whose ways cross each other do not wait for each other. Passengers do not get on or off. The wheels of rail vehicles do not turn.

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
| `was` | `{center, quat}` of the frame before, or null when the box is new or has changed its place at once (a tram that turns round). It is needed to take somebody on the roof along |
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

## Cars and boats

Moving cars, vans, taxis and cyclists, the traffic lights, and the boats on the Danube. Owner of the code: `web/src/world/traffic*.js`, `pipeline/pack_traffic.py`, `pipeline/vehicles/traffic_cyclist.py`.

| File | What it does |
|---|---|
| `pipeline/pack_traffic.py` | writes `web/data/traffic.bin` (0.96 MB for the city): lanes, stop lines with lights, all traffic lights, long ways of main streets, ways of the boats, ships at the quays, sizes of the cars |
| `pipeline/lanes_apart.py` | used by `pack_traffic.py`: lanes of two streets that lie in each other head on |
| `pipeline/vehicles/traffic_cyclist.py` | writes `web/data/vehicles/cyclist.bin` |
| `traffic_net.js` | makes lanes and curves from the data when somebody drives there; the clock of the traffic lights. Runs in node |
| `traffic_sim.js` | how the cars drive. Runs in node |
| `traffic_cross.js` | who may drive into a crossing, and who waits in it. Runs in node |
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

What the cars see: the player (`g.player.pos` and `vel`, or the camera of somebody who walks), all vehicles in `g.transit.list` within 410 m, and every box in `g.movers` with `kind: 'person'`. A pedestrian who wants the cars to stop at a zebra crossing only has to be in that list. His box has no `quat`: it is there for the cars only, and neither the skater nor the camera collides with it (people make room by themselves).

### Traffic lights

Every junction of `objects.pkl` has two phases in a cycle of 64 s: green for 34 s, then the other axis for 20 s, with 3 s of amber and 2 s of red and amber. The start is shifted from junction to junction by a hash of its number. The state is a function of the time only, once in JavaScript (`lightAt`) and once in GLSL (`LIGHT_GLSL`), both in `traffic_net.js` from the same constants. `props.js` puts the code of the junction into each copy of a signal; the shader then lets the right lamp burn, with nothing to update from frame to frame. People on foot have green with the cars that go the same way and red 7 s earlier. The real programmes of the lights are not known to us; cycle and shares are guesses.

### How the cars drive

- A lane is a line with a height and a slope across. At a junction every way on is a curve from the end of the lane to the start of the next one. Arrows on the road (`turn:lanes` of the map) and one-way streets are obeyed. Wide streets are preferred.
- A car thinks about eight times a second, those within 20 m of the player in every frame. It tests points along its way against other cars, trams and buses, the player and red lights, and takes the smallest acceleration that follows (the intelligent driver model of Treiber, Hennecke and Helbing).
- At junctions without lights: give-way and stop signs of the map first, then the class of the street, then whoever comes from the right. Left turns wait for oncoming cars. After 9 s of waiting smaller gaps are taken, after 22 s the others let him in. If cars wait for each other in a circle, one of them drives.
- **Crossings.** In the map a crossing of wide streets is a handful of junctions with pieces of a few metres between them, on which nobody can wait. So a driver chooses his way as far as the next lane on which a car can stand (`STAND`, 7 m), his goal, and drives in only when two things are true. There is room for him on the goal, behind all who stand there and all who are on their way to it, even if nobody leaves it (`room`). And nobody who goes before him comes into his way (`clash`). From the moment in which he could no longer stop in comfort he has a claim, a number that grows: of two drivers whose ways meet the one with the lower number goes first, and the other waits before the place where they meet, also in the middle of the crossing. So two never wait for each other. Two streets that fill the same one take turns. Who waits for room waits at the stop line, and after 9 s he takes another street if one has room. All numbers stand at the top of `traffic_cross.js`.
- Every lane leads on, except in real dead ends: lanes that ended in a hook of a few centimetres had no way on, and cars stood there for ever (967 of 61,442 before 2 January 2027, 894 now; most of these are ends of streets).
- Where the two carriageways of a wide road lie closer together than their lanes are wide, the inner lanes covered the same ground and cars met head on (Kerepesi út behind Keleti station). `lanes_apart.py` takes the inner lane away from the direction that has more, 21 times, and moves single lanes up to 0.8 m towards their kerb; 71 m in 5 places stay. Lanes of the same direction that run together nearer than 1.9 m (1,426 m in the city, the worst at Boráros tér) are left as they are; cars of two such lanes can touch there.
- For the player: braking up to 8 m/s2, and in every frame a test that stops the car before it touches him. It honks when he comes close in front of it or stands in its way for more than 2.5 s. When he is more than 1.35 m above the street the car drives on below him.
- Where a street has several lanes in one direction, a driver behind a slower car or in a longer queue goes over to the next lane when there is room beside and behind him, with his indicator on. Nobody does so within 45 m of the player, who has to be able to tell where a car will go.
- Trams and buses are not in the lanes of the map. `traffic_ways.py` (used by `pack_traffic.py`) moves lanes that lie nearer than about 2.3 m to the way of a tram, trolleybus or bus that comes towards them, as far as the kerb or the parked cars allow, gives up an inner lane that would still be in its way, lets the cars go that park on one side of the street where a lane would still lie more than 0.6 m in the way of a bus (`STILL_MET` in `pack_traffic.py`: streets with parked cars on both sides and buses both ways, 745 of 242,746 cars, most in Máriaremetei út, Nánási út and Mexikói út), and ends 627 lanes earlier, before a track that crosses the street, so that nobody waits on the rails. In 506 blocks the parked cars leave less than 2 m (mostly slanting bays on both sides); there the lane goes where the fewest of them stand in its way (`Parked.room`), and `pack_props.py` leaves these out (`lane_places.py`), so it has to run after `pack_traffic.py`. `pack_traffic.py` has to run again after `transit.pkl` has changed.
- Cars stay out of cycle lanes where that leaves room for them. Lanes of the two directions lie at least 1.95 m apart (0.3 % of the streets are too narrow for that).
- In two-way streets where parked cars leave room for one car only (7,265 blocks), all cars of the game drive in one direction, the same along a street of one name; where a bus runs there in one direction only, in that one. Parked cars that `pack_props.py` leaves out because a tram or a bus drives there (9,436 of 206,778, `transit_room.Room.cars`) do not count: before that they made streets with buses, such as Pongrác út or Istenhegyi út, look too narrow, and the only lane lay in the middle, in the way of the bus. In the real city drivers give way to each other in gaps. Rings of streets that can be entered but not left are closed by `open_traps` (2 lanes at present).

### How many, and where

`PER_LANE` in `traffic_crowd.js` (cars on a kilometre of one lane at the fullest hour, by class of the street) times `HOURS` in `traffic.js` (percent, by hour). Both are guesses, no counts were at hand. On photographs of jams on the main streets of the inner city we counted about 50 cars on a kilometre of lane; the game stays at 31 at most, so that the traffic flows.

**Checked** by `tests/traffic_crossings.test.mjs`: the thirteen busiest crossings at five in the afternoon, each with the cars that belong there (56 to 140) and four different sets of drivers, for four minutes: no car stood for more than two minutes but one (Deák tér). Over five minutes (52 runs, sum of the cars that stood for more than two minutes at the worst moment of each run): 380 before the rule for crossings, 4 with it; pairs of cars that touched: 356 before, 46 now; average speed with all halts 15.3 km/h before, 15.0 now.

The number of cars that the page can afford is far smaller than what all streets within 350 m would need. So the cars go where one can see them:

- Open streets are the one in which the player stands (any lane within 60 m) and everything that goes straight on from it, up to a turn of 32 degrees. They get their full number.
- All other streets lie behind houses. They get 30 % of it at most, and less when the limit is reached, but not under 8 %, so that somebody comes round the corner.
- Whoever is more than 14 to 28 m above the street sees over the roofs. Then all streets share the cars evenly.
- A new car appears in the street that lacks most, behind the camera, behind houses, or more than 310 m away. When the limit is reached, a car is taken out of a hidden street for it.
- After a jump to another place (journey, map) the streets are filled at once and 18 s of traffic are computed before the first picture, so that queues stand at the lights already.

The limit is 70, 110, 140 or 180 cars by quality level. Beyond 335 m the far traffic goes on with the same number of cars on each lane.

### Boats

Two lanes run down the whole river and one round lies between Margaret Bridge and Petofi Bridge. The lines keep away from the feet of the bridges, measured on the bridge models. The place of a boat is a function of the time. Speeds, numbers and the times of day are guesses. Public boats do not call at their piers. Landing stages have a step of their own, `pipeline/landing_stages.py`, which writes one table for all that build there:

- A pontoon lies where the map has a floating pier, or where one of its footbridges ends in the river; before a ship of the map lies one for each footbridge. The 12 ships that the map names lie where the map has them.
- The gangway starts where the ground breaks off, on the packed ground (`pack_ground.py` runs before). The river has its low level in the game, so gangways are steep, up to 0.36; where the map leaves less room the pontoon lies further out. The land end that the map draws up to 14 m behind the edge of the quay is not used.
- Where a house stands in the way or the ground has steps, the stage moves along the bank by up to 18 m.
- Nothing stands on the way from 6 m inland to the pontoon: `pack_lines.py` cuts fences, walls and railings, `pack_props.py`, `pack_trees.py` and `pack_lamps.py` leave the way free, `decks.py` leaves out the footbridges of the map, `pack_ground.py` the outlines of pontoons, `pack_buildings.py` the ships that the map calls houses. `tests/landing_stages.test.mjs` walks over all gangways, both ways and on three lines, through the solid world of the game.

Which pontoons are empty and what lies at the others is a guess, apart from the ships of the map.

### Light at night

- The 14 nearest cars that can be seen have a real beam each (`g.lights`). All others throw two flat pools of light on the road, white before them and red behind them. They are drawn in one call, without shadows; `POOL_GLSL` in `traffic_draw.js`. The far traffic uses the same up to 2.6 km.
- The lamps themselves are points of light. A point is never smaller than about two pixels, and its strength follows the angle from which one sees the lamp: headlights are strong from the front only.
- Boats show a string of warm lamps along the roof (ferries of the public transport a few white ones). Those that sail also have a white light on top and show red to port or green to starboard.

### Limits

- Nobody overtakes in the lane of the other direction, except a car a cyclist.
- There are no motorcycles and no scooters with riders, and no drivers can be seen through the windows.
- Trams and buses see the cars that go their way (`g.traffic.cars`) within 400 m of the camera. A car that crosses their way has to wait itself. One that stands across it (slower than 0.5 m/s, a jam in the junction) is seen: the tram stops 1.8 m before it and lets it drive on (`lets` in `sim.others`), and goes on through it after 25 s.
- A car that has stood for 80 s is taken away when nobody can see it.
- The far traffic does not stop at lights. Streets behind houses close by are emptier than streets far away; from a roof this is not so.
- Cars drive in no underground passage: those streets are not in the ground data either.
