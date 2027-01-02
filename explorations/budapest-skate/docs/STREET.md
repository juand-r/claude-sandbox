# The life of the streets

Everything that stands, hangs, drives or walks in the streets of Budapest: who builds which part, in which files, in which formats. The city itself (ground, houses, landmarks,
sky) is described in docs/ENGINE.md, the modelling kit in docs/LANDMARK_KIT.md.

## Near files

Things that are seen only near the camera are in files of their own, `web/data/city/n_<rx>_<rn>.bin`, one for each region of 1024 m. `web/src/world/nearby.js` loads them within
900 m and gives each to everyone who has registered:

```js
g.nearby.on({ add(key, region, meta, arrays) {...}, remove(key) {...} })     // region: {rx, rn, cx, cz}: number and centre (world x, z)
```

A part of a near file is written by `pipeline/pack_<part>.py` as `BUILD/pack/<part>/r_<rx>_<rn>.npz` (`P.part_dir("<part>")`): numpy arrays with names of their own, and optionally
`tiles`, which arrives in the browser as `meta.<part>`. The part must be listed in `NEAR` of `pipeline/pack.py`; arrays [n, k] of 16-bit numbers listed in `DELTA` are stored as
differences and compress better. Every region needs a file, also an empty one. All packers take `k/n` to share the regions between processes and obey `BUDAPEST_REGIONS="0,0 1,0"`.

For a test with a few regions:

```
BUDAPEST_REGIONS="0,0 0,1 1,0" python pack_<part>.py
python near_test.py <folder> 0,0 0,1 1,0             # <folder>/city with links to all other data and new near files for these regions
DATA_DIR=<folder> node tools/shot.mjs out.png --at 873.3,+1.7,-122 --look 262,-6 --hour 12.5 --size 960x540 --query "parts=City,Nearby,Marks,Models,Props,Solid,Probe"
```

| Part | Written by | Read by | What |
|---|---|---|---|
| `marks` | pack_marks.py | world/marks.js | flat things on the ground, drawn from above into textures round the camera: markings, flush rails, lids, patches |
| `props` | pack_props.py | world/props.js | copies of models: lamps, signs, benches, kiosks, parked cars |
| `attic` | pack_attic.py | world/props.js | copies of the kinds `roof_...` on the roofs and back walls: chimney stacks, steel flues, walkways, railings of flat roofs, roof windows, dormers, aerials, vents, lift houses, air conditioners |
| `lines` | pack_lines.py | world/lines.js | fences, railings, walls, steps, hedges, open rails: meshes made along lines |
| `wires` | pack_wires.py | world/wires.js | overhead wires of trams, trolleybuses and railways, wires with lamps |
| `names` | pack_names.py | world/names.js | shop signs, street name plates, house numbers |

Nothing of the city stands inside a landmark: `pipeline/in_landmarks.py` asks the faces of the placed models, and `pack_props.py`, `pack_trees.py` and `pack_lamps.py` leave out what one of them would pierce (about 90 props, 56 lights, 41 trees).
Masts stay, because their wires would hang in the air. Run the three steps again after a landmark has changed its shape or its place.

The lanes of the cars come before the things at the kerb: `pack_traffic.py` writes them, `pack_props.py` leaves out parked cars that stand in them, and `pack_marks.py` the lines of parking places. After a change of the lanes run these three in the order
`pack_traffic.py`, `pack_marks.py`, `pack_props.py`, then `pack_walks.py` (people walk round what stands on the pavement) and `pack.py near`. How cars drive over crossings, and why the lanes of two carriageways are moved apart: [VEHICLES.md](VEHICLES.md), "How the cars drive".
How many people there are in which street: [PEOPLE.md](PEOPLE.md), "The count".

## Altitudes

`pipeline/surface.py`: `Surface(rx, rn).height(e, n)` is the altitude of the ground with the lift of pavements, `.on_deck(e, n)` that of a bridge (NaN where there is none). In the
browser `g.groundHeight(x, z)` gives the altitude near the camera, from the collision world.

## Props

`pipeline/prop_kinds.py` is the list of all 185 kinds, with the script that makes each, its size and what it looks like, and the table from the objects of the map to kinds. A kind is a
model of the kit, exported with `export(name, build, group="props")` into `web/data/props/<name>.bin`. `python pack_library.py` joins them; kinds without a model are left out.
`pipeline/props/samples.py` shows three simple ones.

- Frame: metres, z up, origin on the ground in the middle of the foot, the front (what the direction in the table of kinds speaks of) looks to -y.
- `tint=True` in `material` lets the colour of the copy through (paint of cars, glass of lamps). The model's own colour of such a material should be white or a light grey. In the city the copy gives that part its paint: TINTS of prop_kinds.py, colours in sRGB as seen on a white part; the glow of lamps takes it too. Whoever draws models with g.models gives tints linear, 128 = unchanged, 255 = twice as bright.
- `kind="light"` glows at night (`lit` 1 = as bright as a lit window times four; a lamp head 1.0 to 2.0). Lamps give light by themselves, from world/lamps.js.
- Clear panes (shelters of stops, telephone boxes, rail vehicles): `kind="glass", pattern="lattice"` with `size` 0.0015 and `line` about 0.00013. That is a veil through which one sees; what it mirrors grows with the flat angle
  (`models.js`), so that a box is not an empty frame. Plain `kind="glass"` is opaque: one sees only what it mirrors.
- Triangles: a small thing (bin, bollard, sign) 100 to 700 at level 0; a rich one (candelabra, kiosk, statue, climbing tower) up to 4,000; a car up to 5,000. Level 1 about a fifth
  of it, level 2 at most 30, a car 150. A level 2 of small things needs its own simple shape: `if k.lod == 2: ...`.
- The collision mesh is level 1 (`solid_level`); only landmarks, which have a place in the city, are mended with level 0 (`docs/LANDMARK_KIT.md`). Put `with k.nocollide():` around things that must not stop a skater (thin arms, leaves, flags).
- What one can slide along (edges of benches, handrails, blocks, tables): give them in `export(..., info={"edges": [[[x, y, z], [x, y, z], kind], ...]})` in the frame of the kit;
  kinds: `rail`, `bench`, `ledge`. props.js hands them to the skating code.
- `info={"detail": 3.4}`: size in metres by which the levels of detail are chosen, for a model whose box is much larger than its body because of a thin rod or tube.

- Memorial plaques: the map knows 1,150 of them, but one model stands for all. So nothing on it can be read: no name and no year is invented. `plaque_places.py` hangs them on the wall between the windows, never over glass or a door; it reads the
  windows that `pack_shops.py` has given to the houses, so `pack_props.py` runs after `pack_shops.py`. Before that 549 of them hung over an opening. Now 485 hang on the wall beside it, about one metre from their true place (median), and
  64 are left out, because the ground floor of their house is one row of glass in the game.

### Places

The things come from sources that do not know each other: the map, rules, `rails.pkl`. Before they are packed they pass these steps, in this order:

1. `masts_places.settle()`: masts of trolleybuses and trams that stand on the carriageway go 0.35 m behind the kerb (at most 3.5 and 1.5 m), and off the crossings. `pack_wires.py` ties the
   wires to the same places, so run `pack_wires.py` and `pack_props.py` together.
2. `transit_room.clear()`: nothing stands in the way of trams.
3. `landmark_solids.Solids`: what a landmark brings itself is left out (statues, lions, shelters, kiosks and clocks of the map within 1.5 m of a face of its collision mesh), and so is what
   would stand in its walls and steps. A landmark that has changed its place or got new statues needs `pack_props.py` and `pack.py near` again.
4. `stairs_places.fit()`: the entrances of the metro are shifted or turned until all of their parapet stands on the pavement; one that lies in a house is left out. Their signs go behind the kerb.
5. `props_tidy.Tidy`: parked cars leave a zebra crossing and 0.6 m beside it free; posts on a crossing go beside it; hoops, bicycles, bins and signs of the metro inside a house are left out;
   of two things that stand in each other the less important one (`RANK`) steps aside, at most 1.6 m and on the same piece of ground, or is left out. Lamps and masts do not move in this step.

`pack_walks.py` reads the things that stand in the way of people from the packed part `props`: run it after `pack_props.py`. Faces of the landmarks between knee and head stop them too (`landmark_solids.py`). Who stands about (talking groups, people at stops) and finds the
carriageway or rails under his feet leaves with his group and does not come back (`settleDown` in `people_crowd.js`).

`python tests/street_test.py 0,0 1,0` checks these rules on made-up streets and looks for things on crossings in the packed regions.

`world/props.js` sorts the copies near the camera every few metres and makes the near ones solid. Both are done in pieces of `MS` = 0.6 ms a frame; until a sort is finished the old lists are drawn.
Only after a leap of more than 30 m, and for pictures (`g.tool`), everything is done at once.

## Places of their own

`pipeline/places_own.json` is the one table for shops, restaurants and houses that somebody has looked up. It says which axes of the wall belong to a place, which room lies behind the glass, what hangs outside, and which fields of the table of houses
its house takes instead of those of the rules. Nothing else hangs on such a front: no name on the wall, no board, no sign at right angles. `places_own.py` explains each word of the table and refuses words that nobody reads; `facade_table.py`,
`pack_shops.py` and `pack_names.py` read it. The shader knows no single place; it knows only that a place with a room of its own (`OWN` in `trades.js`) has smooth frames in the paint of its house and black iron; for other shops both are drawn by lot.

How to add one:

1. Look at photographs of its front and of its room, the newest first, and write down below what they show and what is only inferred. Photographs are looked at, never copied into the game or the repository.
2. Write the house and the place into the table. Which wall it is and how many axes it has tell `names_walls.Region` and `Wall`; axis 0 is at the left for somebody in the street.
3. A front that no piece shows becomes a piece in `pipeline/modules/ground.py` (section "Pieces of single houses" of `FACADE_PIECES.md`), a room an entry at the end of `trades.js` and of `outfits.js` (`inOrder: true` where each thing has its place), its things go into `pipeline/rooms/own.py`.
4. Run `facade_table.py`, `pack_buildings.py`, `pack_shops.py`, `pack_names.py words`, `pack_names.py`, `pack.py all`; for a new thing in the room `pack_rooms.py` before.

Signs on models: a landmark carries no name of today in its shape. What hangs on it stands in the part "landmarks" of the same table: letters on a frieze, along an arch, on an iron frame on the roof or over a canopy, a white cloth on a
balcony. `instead_of` names the shops of the map whose signs these are, so that the rules hang nothing for them a second time. The place is given in the frame of the model, in metres; find it with the preview of the model beside the
photograph. Afterwards run `pack_names.py words`, `pack_names.py` and `pack.py near`.

A new word or a new colour in the tables of signs changes the check that the game makes between `names/words.bin` and the signs of a region. After such a change `pack_names.py words`, `pack_names.py` and `pack.py near` must run
for all regions, not only for the one with the new sign: a region with older signs stops the game with an error.

### Signs of today on landmarks

A landmark model carries no names of today, because shops and hotels change. They stand in the part `landmarks` of `pipeline/places_own.json`, one entry for each model: `instead_of` lists the shops of the map whose signs these are, so that the rules hang nothing
for them a second time; `signs` lists the letters, boards and plates with their place in the frame of the model (x to the right, y into the depth, z up). `places_own.py` explains each word. `pack_names.py` turns and moves them with the model.
Single letters without a board have the form `letters`; with `spaced` each letter stands by itself at equal distances, as on the frieze of the Hotel Astoria. On a roof the iron frame belongs to the model, the letters do not.
The place of a letter is read off a photograph in metres and then checked by rays: the wall has to lie behind all four corners of the text, less than the depth of the letters away.

| model | signs | photograph |
|---|---|---|
| hotel_astoria | ASTORIA and DANUBIUS HOTEL on the roof, the frieze in three words on each street, café, awnings, plaque | 2023, 2024 |
| muzeum_korut_1 | LOFTASTORIA on the board of the top floor | 2023, 2024 |
| gerbeaud_house | GERBEAUD-HÁZ over the columns, GERBEAUD and CUKRÁSZDA on the marble band, GERBEAUD over the door | 2019, 2026. A third word at the far end of the band, of which only the end "ERIE" is seen, is left out |
| rozsavolgyi_house | RÓZSAVÖLGYI SZALON, Arts & Café, RÓZSAVÖLGYI és TÁRSA, Belvárosi Gyógyszertár | 2017 |
| torok_bank_house | Szervita tér 3. | 2024 |
| thonet_house | SWAROVSKI, DOUGLAS twice | September 2026 |
| szervita_square | SZERVITA SQUARE BUILDING on the band under the glass | April 2026 |
| vorosmarty_1 | Half / Price behind the net of tubes, board C&A | April and June 2026 |

### The crossing at Astoria

Two things stand only there and have a kind of their own. `lamp_four_arms`: cast-iron columns 11.2 m high with four arms that end in scrolls, a bell-shaped lamp below each, at the corners of the crossing (places in `objects_by_hand.py`). The photographs of September 2024 and July 2025 show
four arms. `metro_stairs_bars`: the stairs to the underpass with a low kerb of stone and on it a dark railing of close upright bars, instead of the parapet of stone.

### The stairs of the first underground railway on Vörösmarty tér

`metro_stairs_oval`: the two entrances before the Gerbeaud house have a parapet of pale stone with rows of upright oval openings between piers, and at the corners green iron lamps with a yellow globe (street photograph of 3 June 2026). Outline and height are those of `metro_stairs`,
so the same places and the same ledges to skate on hold for it; the real stairs are longer. `OVAL` in `pack_props.py` names the stations that have it.

### Kádár étkezde, Klauzál tér 9 (map: n2317052576, house r18298518)

Looked at: three photographs of the room (one of them looks out through the entrance, a certificate for 2026 hangs in another) and one of the front that the owner of the game sent in December 2026; the one of the front comes from the web, maker and year unknown,
and is about ten years older, so the white frame of the entrance follows the newer one; "Kádár étkezde.jpg" (Top Budapest, 17 December 2008, CC BY 2.0, Wikimedia Commons), and
for the wall of the house "Attila Gérecz by Edit Rácz, 2018 Erzsébetváros.jpg" (CC BY-SA 3.0, Wikimedia Commons).

| Part | Known from a photograph | Inferred |
|---|---|---|
| Opening of the door (axis 0) | tall, round corners, plain surround, box of the roller shutter, step, mat, ashtray (photograph of the front) | sizes, from the height of a door |
| White frame in it | two columns, the one of the door narrower; from below: door with small red ornaments behind its glass, beside it one broad window without a bar and with a menu in a red frame; a clear light with a round blue sticker, beside it a sash of its own for the letters; two lights behind the slats of the shutter, which hangs half down by day (photograph from the inside) | the form of the ornaments, what the sticker says (left unreadable) |
| Pane over the window | clear glass, KÁDÁR in an arch, ÉTKEZDE, ANNO 1957, wine red, a tulip in each corner (photograph from the inside) | the red as it looks in the light of the street |
| Lobby behind the door | glazed, white frame, pine boards below, bottles, tins and boxes on top (photograph from the inside) | where exactly it stands |
| Signs | two tomato red ovals with KÁDÁR and two smaller lines | what the two lines say: the words of the pane |
| Wall | grooves about every 46 cm, warm yellow to cream, grey paint up to about 1.1 m | the same paint along the whole house; in the photograph the wall right of the second sign is darker and grey up to 2.6 m |
| Broad windows with bars (axis 1) | from the inside: four lights wide, two rows, a rendered band, upper lights, an arch with stepped mouldings, thin upright bars | how it looks from the street, and that there is one such axis |
| Rest of the ground floor, upper floors | nothing | kept as plain as the rules allow: one gate, square windows, two framed windows in each axis |
| Next house (Klauzál tér 10) | arched window with bars and wedge stones, brown plinth | that its other axes look the same |
| Room | pale blue walls, cream above 4 m, pine panelling and black and white floor at the door, parquet in the other part, red and white cloths, light chairs, small framed pictures, flag, iron chandelier, cluster of yellow shades | where each table stands |

The opening hours are those of the map (Tuesday to Saturday, 11:00 to 17:00); the game knows no days of the week.

### Hotel Memories Budapest, Wesselényi utca 4 (map: n10600964625, house r3479355)

An entry without `fronts`: windows, door and room are those that the rules give to a hotel; only what hangs outside and the look of the house are its own. `out` in a sign says how far its face stands out from the wall: a box of this depth with the name on its
front, here the canopy over the door. No free photograph of the front was found. The source is the hotel's own page (hotel-memories-budapest.com, read on 2 January 2027; its robots.txt allows everybody), which draws its corner in metres with the map's point as origin
and says "Look for the black canopy with our name".

| Part | Known from the page of the hotel | In the game |
|---|---|---|
| Place of the door | on the cut corner of Wesselényi utca and Rumbach Sebestyén utca, x 1525.8, z 142.3 (4.5 m of wall that look to 98 degrees) | the same. **The older notes asked for x 1522.8, z 147.6: that was only the gate that the rules of the game put into the wall beside the corner** |
| Canopy | black, half round, 4.1 m wide, 1.55 m deep, band 3.28 to 3.92 m above the pavement, HOTEL MEMORIES and BUDAPEST in white on it, lit at night | a box of these sizes with straight corners |
| Front | 19 axes of 2.77 m, ground floor 4.5 m high of cream stone with grooves and tall brown door-windows, upper storeys warmer beige, straight hoods, gables over the windows of the first floor | fields of the table of houses; the windows of the ground floor are square ones with a sill. `seed`: the number of the lots of the house plus 64; with the old one the cream zone took the first floor too (`h.low` in `surfaces.js`, three of ten houses with grooves) |
| Round bay over the door, blue frames in some windows, green gutters, LEVANTE with its awnings | yes | left to the model of the house (`handover/round6c.js`, group new-pest) |

### Small eating houses and wine bars of the old kind

`pack_shops.py` knows them by their name (étkezde, vendéglő, söröző, borozó, presszó, csárda, kocsma, falatozó, kifőzde, also with an ending, as in "Frici papa kifőzdéje"). They get the rooms with chequered cloths and lace curtains. Until December 2026 some of them also got the
carved front of dark wood with columns; the photographs do not show that for this kind of place, so the rule is now the other way round: if the house has two kinds of shop fronts, a place of the old kind takes the one that is not the carved one.

Looked at (Wikimedia Commons, all by Globetrotter19, not in the repository):

| Photograph | Licence | What it shows |
|---|---|---|
| Kazinczystrasse 28, 2024 Erzsébetváros.jpg | CC BY-SA 4.0 | own openings of the house, plain frames, a flat board |
| Akácos kávézó és söröző, 2019 Cinkota.jpg | CC BY-SA 3.0 | the same, plain wooden frame |
| Gulyáskantin étterem, Bartók Béla út 41, 2018 Szentimreváros.jpg | CC BY-SA 3.0 | the same, white frame |
| Bláthy Ottó Straße 22, 2023 Józsefváros.jpg (Szapáry Restaurant) | CC BY-SA 4.0 | the counterexample: dark wooden cladding, in a hotel |

Four photographs are few. They support "not usually", and no share.

### Before the next packing of the whole city

Branch `round6-shops`, 28 December 2026. New since the last packing: Kádár étkezde, the kinds escape, coffee_tea, sweets, china and fabric, plaques beside the openings, lamps before shops that follow the opening hours, words of invented shops, no sign before the
leaf of a door. Only eleven regions were packed with it: 1,0 1,-1 2,0 2,-1 0,0 0,-1 1,1 2,1 0,1 (the middle of Pest) and 0,-2 -2,-1 (Gellért tér, Németvölgy); pictures were taken only in the middle of Pest.

Four things are not steps of `pack_all.sh` or come too late in it. They must run first, inside `pipeline/`. All were run once in private builds on 28 December; the first line takes about six minutes:

```
python objects_fronts.py && python objects_furniture.py && python objects_places.py && python objects_parking.py && python objects_names.py && python objects.py join
python -m modules.base bake shop_tall shop_broad grd_arch_bars ecl_pair_frame && python pack_pieces.py
python props/figures.py plaque
python pack_rooms.py          # step 35 as well; without it the first look at the city shows shops without the new things
```

Then steps 6 `facade_table.py`, 9 `landing_stages.py`, 10 `pack_buildings.py`, 14 `pack_library.py`, 18 `pack_shops.py`, 19 `pack_game.py`, 20 `pack_props.py`, 22 and 23 `pack_names.py`, 25 `pack_walks.py`, 26 `pack.py all`, 27 `pack_far.py`, 28 `pack_lamps.py`, each for all regions: the
numbers of the trades and of the words have changed, and the game stops with an error when two regions come from different lists. A front carries the number of its trade, the place in the list `TRADES` of `trades.js`: whoever adds a trade packs the fronts again (step 18 and what follows it). Afterwards `node --test tests/names_text.test.mjs`
and `python tests/shops_test.py` must pass; before that the test "all signs of the packed regions" fails, because the regions of the shared build still have the words of an older list.

Left to do:

- The bars of the broad window look dashed at tier low from the other side of the street, and the darker wall right of the second oval sign is not modelled.
- Window frames of other houses are painted planks whose joints show from less than about 3 m.
- The game knows no days of the week: Kádár is open from 11 to 17 o'clock on every day.
- The new kinds were looked at in one or two shops each: Röltex and "I love textil" (cloth), Nespresso (coffee), Lindt (chocolate), Zsolnay (porcelain), E-exit (escape room).
- The New York Café is a model of its own with dark glass: no room behind its windows.

## Quality

The measure is a street in Budapest, seen by somebody who lives there. Look at the photographs in `/home/user/budapest-raw/ref/` and search Wikimedia Commons for more (User-Agent
`data-fetch/1.0`, small pictures, a pause between requests; notes with author and licence into docs/sources/street.md; the pictures themselves stay outside the repository and no
pixel of them goes into the game). Typical Budapest details matter more than polish: dark green cast iron, the round advertising columns, yellow trams with a white band, blue street
pumps, the pink and purple of BKK, plane trees with patched bark, cars half on the kerb.

No logos or names of companies on models. Names of real shops from the map are allowed as plain lettering in a typeface of ours, not as logos.

## Budgets, tier "high"

| | at most |
|---|---|
| draw calls per frame for all of this together | 150 |
| triangles per frame | 500,000 |
| work of the main thread per frame | 1.5 ms, no single step above 4 ms |
| near file of a region in the inner city | 700 KB |
| graphics memory | 60 MB |

## Rules for shared work

- Four cores and 16 GB of memory for everybody together. One process of yours at a time, at most 2 GB. One browser at a time (tools/shot.mjs waits for its turn). Pictures 960x540 or
  smaller while you work. Give slow commands a long time limit and run them in the background; the machine is loaded, a picture may take minutes.
- Write only the files you own. Do not use git in the main checkout. In a worktree commit to your branch often.
- Errors must be loud: no try/except that hides one, no silent replacement.
- State in your report what you checked, how, and what is not done.

## What the finished parts of the game ask for (added 23 December, 05:30 UTC)

- **The game is a pencil drawing first.** In the play mode the whole picture is drawn as a pencil drawing until paint makes it real (docs/PENCIL.md). Everything written into the
  G-buffer becomes pencil by itself. Things blended in `drawAfter` are not drawn at all, so wires and other thin things have to go into the G-buffer, at least one pixel wide.
  Things that move carry `moving = 1`: they are hatched on the paper instead of in the world. Look at your part once in this mode: `--js "game.mode='play';game.paint.reset()"`.
- **Edges to slide on.** `g.edges.add(key, [{a, b, kind}])`, kinds kerb rail bench ledge quay wire roof track (docs/SKATING.md). Models give theirs in `info.edges`; without them nothing but kerbs,
  quays and roofs can be used. Benches, planters, rails, barriers, low walls and tables are what a skater looks for: clean straight edges, 0.35 to 1.1 m high.
- **Sound.** `const s = g.audio?.source(kind)` gives a moving sound: `setPosition(x, y, z)` in every frame, `setSpeed(v)`, `signal(name)`, `stop()`. Kinds: tram (doors, gong, brake), car, bus and
  trolley (doors, brake), moto, boat (horn). Only the six loudest are played, so give one to each vehicle within about 100 m.
- **Lamps that hang over the street, the masts of the trams on bridges and all parapets of the eight big bridges** are part of the bridge models (deck = 1 in the objects): leave them out there.
- **Pictures in the software renderer** use twofold filtering, so the far street looks a little blurred; `aniso=8` in `--query` gives the sharp picture.
- Colours of the houses and signs were measured on photographs: Budapest is much greyer than one remembers. The mean chroma (CIE Lab) of house walls is 6, only 2 % are over 30. Keep your colours as quiet.
