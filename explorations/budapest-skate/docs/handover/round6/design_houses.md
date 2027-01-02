# How to design a house from its photograph

For the designers of round 6. Every house of Budapest that has a photograph gets its look from somebody who has that photograph open. Descriptions in words (`described` in the lists) and the rules of `facade_rules.py` only help to find a start: they were right about the style in three of four houses, and they know nothing of the order of the windows.

The photograph is a guide for the eye, as for a painter. Nothing of it goes into the game: no texture, nothing cut out, nothing traced by a program, and no photograph in the repository. What you write down are words and numbers: which piece stands in which window axis, which colours, how many storeys.

## What you get

| thing | where |
|---|---|
| your list of houses | `$S/r6b/houses/list_<n>.json`, with $S = the scratchpad of the session. For each house: id, address, place, photographs (file on disk, title, year, maker, licence, place of the camera), what the map and the game say now, the description. The list begins with the streets that most visitors pass. |
| the photographs | on disk, 1,280 pixels, named in the list; newest first, none older than 2016 |
| pictures of all pieces with their names and sizes | `$S/r6b/houses/pieces_1.jpg` to `pieces_6.jpg`; look at all six once before you begin. Made with `python -m modules.base sheet <file.png>` in `pipeline/` |
| the tool | `tools/house_beside.mjs`: photograph left, game right |
| twenty finished houses | `pipeline/facades_ref/designed/first_twenty.json`; five offices of 1957 to 1990 in `offices_1957.json` |

Your file is `pipeline/facades_ref/designed/<your name>.json`. Nobody else writes into it, so the work of seven designers can be put together without conflicts. Copy title, year, maker and licence of each photograph that you opened into `photos`.

Set up each shell once:

    eval "$($S/bin/own_build <your label>)"
    export HOUSE_STAGE=$S/r6b/houses/stage          # the houses of the lists, already cut out of the city; without it each house costs half a minute once

## The order of the work

1. **Open the photograph** with the Read tool, all photographs of the house if there are several. Four to six houses at a time keep the pictures apart in your mind.
2. **Is it this house?** Titles name a street and a number, but the picture may show the neighbour, a detail of the gate, or a corner seen from the other street. Compare the number of axes and the width with what the tool prints. If the front cannot be seen, leave the house out and write its id with the reason into `note` of the file. Example: the photograph of Rákóczi út 19 shows mainly number 21.
3. **Count** the storeys, with the ground floor and without the attic in the roof, and the window axes from the left end to the right end. Count twice. Write the letters down while you look.
4. **Ask the tool for the sides**: `python house_stage.py tell --list <list> <ids>` in `pipeline/` prints the directions in which the house looks, their lengths and the axes that the rules would take. The side of the photograph is the one whose length and place fit.
5. **Write the design** and look at it:

       node tools/house_beside.mjs <out folder> <ids> --list $S/r6b/houses/list_<n>.json
       node tools/house_beside.mjs <out folder> --designed <your name> --list $S/r6b/houses/list_<n>.json

   It writes `<id>_beside.png` and sheets of four houses. Four houses took 30 seconds, twenty 182 seconds (79 seconds of computing) while the machine was busy with other work.
6. **Compare from the top down**: outline and roof, number of storeys and axes, which windows are wide or in pairs, hoods, balconies, ground floor, colours. Correct what the eye sees first. Two or three rounds are usual; the last round should find nothing that one sees at a glance from the pavement.
7. **Commit** every ten to twenty houses.

Aim at what somebody recognises who knows the house: the rhythm of the windows, a gable, a loggia, one dark storey, shops that are wider than the windows above. Ornaments that the pieces do not have may be missing; note what you miss often in `note` of the file, so that a piece can be made for it.

## A design, field by field

    {"id": "r3508438", "address": "Andrássy út 8", "style": "eclectic", "storeys": 5,
     "photos": [{"title": "...jpg", "year": 2021, "maker": "...", "licence": "CC BY-SA 3.0"}],
     "look": {...}, "letters": {...}, "fronts": [...], "crown": [...], "camera": {...}, "note": "..."}

| field | meaning |
|---|---|
| `id` | of the building. `also`: other ids with the same look, for parts of one building or houses of one row; they get the look but not the fronts |
| `style` | eclectic, secession, baroque, palace, modern30, socreal, slab60, panel, new_res, new_office, villa, house, industrial_brick, ... (`packlib.STYLES`). It decides what the rules add where you say nothing |
| `storeys` | as counted. If the height of the house was only estimated, it follows the storeys; a measured height stays |
| `eave` | height of the eave in metres, only if the photograph tells it, for example beside a neighbour of known height |
| `look` | the look of the whole house, see below |
| `fronts` | sides that are designed window by window. Every other side follows the look |
| `letters` | your own letters for pieces: `{"P": "ecl_pediment"}` |
| `crown` | gables, turrets, dormers: `facade_crowns.py` |
| `camera` | for the tool only: `side` in degrees, `far` in metres, `along` metres to the right along the front, `up` |

**look.** Colours are `"#rrggbb"` of the painted wall in daylight: not the sunlit yellow and not the blue of the shade. Take the colour where the wall is evenly lit and compare the two halves of the picture. The tool shows a wall in the sun with the colour that you wrote (measured on the first twenty: within 6 of 255). Beside the blue sky of the tool every beige looks yellower than it is, so judge it beside the wall of the photograph and not beside the sky.

| fields | meaning |
|---|---|
| `wall`, `trim`, `base`, `frame`, `roof` | wall; hoods, cornice and parapets; ground floor; window frames; roof |
| `plaster`, `baseMat` | surface of the wall and of the ground floor: plaster_smooth, plaster_rough, plaster_weathered, brick_red, brick_old, brick_yellow, limestone_ashlar, limestone_rough, sandstone, granite, concrete_washed, metal_painted, ... |
| `mod1`, `mod2`, `modTop`, `modGround` | window of the first floor, of the floors between, of the last floor, of the ground floor; `mod1b`, `modTopB`: a second one in turn with it |
| `door`, `shop`, `shopB` | gate, shop front, second kind of shop front |
| `balcony` | piece for the letter `b`; `balconyShare` and `balconyFloors` (list of floors) only for sides without rows |
| `corniceKind`, `cornice` | none, classic, simple, slab, eaves; height in metres |
| `parapet` | none, balustrade, solid, gable, panel: what runs along the edge of the roof |
| `courses` | bands between storeys: 1 above the ground floor, 2 above every storey, 4 below the last one; add them up |
| `rustic` | ground floor of cut stones: 0 none, 1 and 2 fine, 3 coarse, 4 the whole wall; `jointed`: joints on the upper floors too |
| `quoins` | corner stones: 0, 1 toothed, 2 a strip |
| `wide` | 1.0 to 1.4: the windows above the ground floor are so much wider than in their pieces. Most pieces of the 19th century have a window of 1.0 to 1.1 m; large flats have 1.3 m |
| `dirt` | 0 freshly painted, 0.4 usual, 0.8 black with soot |
| `tallBase`, `paintedFoot` | colour and stones of the ground floor go on over the first floor; the plinth is painted grey |

Write `null` for a piece that the house does not have (`"balcony": null`). A designed house gets nothing by chance.

**fronts.** One entry for each side: `side` (direction in degrees as printed), `part` (only if the side has several stretches: 0 is the left one as you stand before it), `pier` (plain wall at both ends in metres), and the rows:

    "rows": [".w.wwwwww.w.",        one text for each storey, the top one first; one letter for each window axis, from left to right
             ".k.kkkkkk.k.",
             ".p.pppppp.p.",
             ".w.wwwwww.w.",
             ".s.S>G>S>.s."]

| letter | meaning |
|---|---|
| `.` | plain wall |
| `w` | the window of this storey as the look says |
| `b` | the balcony of the look |
| `S`, `s` | shop, shop of the second kind |
| `G` | gate |
| `>` | the piece on the left goes on over this axis too: shops and gates that are wider than the windows above them |
| others | your own, from `letters` |

`tint` has the same form for the colour of the wall in each field: `-` wall, `t` trim, `b` base, `f` frame. `long` has the same form for a balcony that goes on before several windows: `b` stone balusters, `i` iron bars, `s` solid parapet; the windows behind it are those of `rows`.

## What goes wrong, and what to do

- **The windows look too small and lonely.** Use `wide` (1.15 to 1.3 for large houses). If the wall between the windows is still too broad, you counted too few axes.
- **The axes are not evenly spaced.** Put blank axes (`.`) between them: `w.ww.w`. All axes of a stretch have the same width, so choose the smallest distance as unit.
- **"needs an axis of x m".** The piece is wider than the field. Shops and gates: `S>`, `G>`. Windows: take a narrower piece or fewer axes.
- **Shops are as wide as two windows.** `S>S>` and not `SSSS`.
- **The house has projecting parts.** The map has them as own stretches; the tool prints their lengths. Use `part`, one entry for each.
- **The picture of the tool shows a wall close before the camera.** Give `camera` with a smaller `far`, or another `along`. The camera moves nearer by itself if a neighbour stands in the way.
- **The side is called a courtyard, or the house has no wall to a street.** Name the side nevertheless: it becomes a street side.
- **A violet triangle beside the roof.** The roof of a neighbour seen from below, because your house became lower. Only in the tool.
- **The gate stands at the wrong place.** In a designed front only your `G` makes a gate. The shops that the map knows go to the places where you wrote `S`.
- **A house of 1957 to 1990.** Bands of windows: `pub_band`; posts with coloured sheets: `pub_panel` (sheets have the colour `trim`); concrete grid: `pub_grid`; upright ribs: `pub_ribs`; single wide windows with a coloured panel below: `s60_three`. For a parapet of brick or plaster between bands the wall has that colour and `frame` is the colour of the posts.
- **The 1930s.** `bal_bars30`: balcony with plain bars; `bal_concrete`: solid parapet with round corners; `ori_box30`: closed box before the wall; over two axes with `>`.
- **A photograph older than a renovation.** Take the newest one. If a newer one shows only a part, take colours from it and the order of the windows from the older one, and say so in `note`.
- **Blocks of flats built of slabs** stand in few lists: `estates.py` paints them after descriptions of their estates. If one is in your list, design it like any other house.

## First example: Andrássy út 8

1. The photograph of 2021 shows a brick front with pale stone around all windows, five storeys. The first and the last window stand apart between strips of pale stone; six windows stand close together in the middle.
2. Ten windows, but the pale strips need room. The side is 31.7 m long, so twelve axes of 2.6 m fit: one blank axis on both sides of the outer window. Rows `.w.wwwwww.w.`.
3. Tool: the sheet showed the right rhythm, but a pale brown front. The brick on the photograph is a deeper red: `wall` from `#b06a4e` to `#a85f45`, `plaster` `brick_red`.
4. The pale strips: `tint` `t-t------t-t`; the first floor and the top floor are pale altogether: rows of `t`.
5. Ground floor: the shop windows are twice as wide as the windows above. With `SSSS` they were as narrow as the windows, so they became `S>G>S>`, and the two arched shops at the ends got the second kind, `s` with `"shopB": "shop_arch"`.
6. Balconies: one before the two middle windows of the first floor, one each at the outer windows of the second: `long`. Beside the photograph nothing more caught the eye.

## Second example: Bajcsy-Zsilinszky út 19/a

1. A house of 1938 with slabs of pale stone, seven storeys with dark shops below. On the right a plain wall with letters, then the round corner.
2. Axes from the left: balcony, window, balcony, window, balcony, plain wall. Rows `bwbwb.`, six times the same.
3. First try with `bal_iron`: that is a balcony of the 19th century with curled bars and a tall narrow door, and the photograph has straight thin bars and a wide door with three leaves. There was no such piece; `bal_bars30` was made for it. If you miss something like that on more than ten houses, say it in your report.
4. Above the shops one balcony goes along the whole front: `long` with `iiiiii` in the row of the first floor.
5. Colours: `wall` `#cfc8ba` with `plaster` `limestone_ashlar`; the ground floor is nearly black: `base` `#4a4a4c`, `baseMat` `granite`.
6. The camera stands on the other side of the boulevard, so 23 m before the front; the tool found that by itself.

## At the end

- `python tests/facade_designs_test.py` reads all files of the designers; whoever writes a word that nobody reads, a piece that does not exist or rows of unequal length gets the name of the file and the house.
- The game shows the designs after the houses were packed: `facade_table.py`, `pack_buildings.py`, `pack_shops.py`, `pack_names.py`, `pack.py`. Counted storeys need `buildings.py` before that. Only the lead packs the whole city.
- `--game` takes the same pictures from the real renderer. They show stains, rooms and light as well; use it once for a few houses at the end. The region of the house must have been packed with this version of the programs (the lead or your own build; commands at the top of `tools/house_beside.mjs`), or the picture stops with "No feature knows the height of the ground". Houses across the street stand there too: if the picture shows a roof from above, the camera stands on one of them, and `"camera": {"far": 18}` in the design brings it back into the street.
- Report: number of houses designed, houses left out with the reason, pieces that were missing.
