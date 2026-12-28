# Later: the same city in another time

Wish of the owner (26 December 2026), not to be done now: it should be simple to take away the layer of today (cars, clothes and so on) and to put
another one in its place, for example the 1940s or the 1950s, on today's map and houses as a first approximation.

This list was made by reading the code. Nobody has tried an exchange yet.

| What | Where it lives | How separate it is |
|---|---|---|
| Moving cars | `web/src/world/traffic*.js`, list `SHARE` in `traffic.js`, models in `pipeline/props` | a part of its own; other cars = other models and another list |
| People | `web/src/world/people*.js`, clothes in `people_wear.js`, figures in `pipeline/people` | a part of its own; other clothes = other pieces in the wardrobe and other tables |
| Trams, buses, trains | `web/src/world/transit*.js`, `web/data/transit.bin`, models in `web/data/vehicles` | a part of its own, but the lines come from the timetable of today |
| Shop signs, street names, plates | `web/src/world/names*.js`, `web/data/names` | a part of its own; shops and street names would have to be told apart |
| Parked cars, bins, chargers, hire bikes, kiosks | `web/data/props`, packed by `pipeline/pack_props.py` | in one file with benches and statues, but each has its own kind (`car_*`, `charger`, `bubi`, ...) and can be left out by kind |
| Lamps, traffic lights, road signs, markings | `lamps`, `props`, `marks` | kinds of their own; which of them are old is not recorded |
| Shop fronts | which axes belong to which shop, its trade, doors and awnings: array `sf` of the region files, made by `pipeline/pack_shops.py`; the pieces of the ground floors (`web/src/world/facade`) | the table is a part of its own: another list of shops needs only `pack_shops.py`, `pack_names.py` and `pack.py`; an empty table gives a city without shops. The pieces are mixed with the houses |
| Single places and houses with a look of their own | `pipeline/places_own.json` (fronts, signs, look of the house), their rooms in `outfits.js` and `pipeline/rooms/own.py`, their pieces of the ground floor in `pipeline/modules` | one table: another time = another table, an empty one gives them back to the rules |
| Rooms behind shop windows | how they are furnished, lit and when they are open: `web/src/world/facade/outfits.js`; the things in them: `pipeline/rooms`, `web/data/rooms` | a part of its own; another time = another `outfits.js` and other things in the sheet |
| Houses built later | field `style` of every house (`slab60`, `panel`, `new_res`, `new_office`, `glasshouse`, ...) | can be picked by style; only 4,157 of 241,129 houses have a known year |
| Landmarks | `pipeline/landmarks`, one model each | each one can be left out or exchanged; damage of the war would be new models |

Nothing in `web/src/game`, `web/src/audio` and `web/src/ui` was found to call the traffic, the people or the transit directly (searched by name).

Rule until then: things of today stay in these parts and get kinds of their own; they are not built into the ground, the houses or the game.
