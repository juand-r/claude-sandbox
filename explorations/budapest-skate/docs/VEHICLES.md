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
