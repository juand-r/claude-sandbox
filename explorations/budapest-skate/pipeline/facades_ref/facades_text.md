# The house fronts of Budapest: rules for the game

This page tells how real house fronts of Budapest are put together, in numbers that a programmer and a modeller can use. The same content is in `docs/facades.json`
in machine-readable form. The tables below are made from that file. Sources, method and measured quality are in `docs/sources/facades.md`.

How to read the numbers: `2.78 (11)` was measured on 11 fronts. `3.2 e` is an estimate from photographs or from common building practice. All sizes are in metres.

## 1. What makes a front look like Budapest

These observations matter most. They come from 437 chosen reference photographs, 42 measured fronts and 560 fronts whose colour was noted.

1. The floors are high. A storey of an apartment house of 1860-1914 is 4.39 m high. The ground floor with its shops is 5.5 m. A house of four storeys is therefore about 21 m tall, as tall as a modern house of seven.
2. The windows are narrow and tall: 1.07 x 2.22 m, twice as high as wide. They have two leaves below and a fixed cross bar at three quarters of the height. This cross is the sign of an old window. Half of them were replaced by white copies in the same division.
3. The wall wins over the glass. In old houses the windows fill only a fifth of the wall. The rest is ornament.
4. The windows lie 12 to 18 cm behind the wall face. The shadow along the top and one side of the opening is what the eye sees first.
5. The first upper floor is the richest. Pediments stand there, straight hoods on the second floor, plain frames on the last one.
6. Above the last floor there is a bare strip of about one metre. Then comes a heavy cornice, 0.76 m high, which stands out by 0.73 m. Its shadow covers the strip.
7. The ground floor is a world of its own: jointed render, wide arches, signs, shutters, graffiti up to 2 m. It often has another colour, and nearly always another state, than the floors above.
8. The colours are pale and dull. Two fronts of three are beige, cream, grey or white. Red and green are rare: 27 of 560 fronts, and 15 of these stand in the Castle or are of that age.
9. No house looks like its neighbour. Eaves jump by one or two metres from house to house. Clean and black houses stand side by side.
10. Balconies are few and stand in one place: above the gate or at the ends, on one or two floors. Balconies on every floor mean 1900 or later.
11. Behind the front there is a yard with open galleries on every floor. It is the most typical inner view of the city.
12. Bare fire walls show wherever a low house stands beside a high one.

## 2. How the height is divided

The eave height of the data is taken as the top of the cornice, where the gutter hangs.

    storey       = (eave - cornice height) / (levels - 1 + split.ground + split.frieze)
    ground floor = split.ground x storey
    frieze       = split.frieze x storey      bare wall between the last storey and the underside of the cornice

If the number of levels is not known: levels = 1 + round((eave - cornice height - ground floor - frieze) / storey), with the mean values of the table.
Three values differ from the table there, because laser heights of roofs showed it: `slab60` without shops has a ground floor of 3.3 m, `eclectic` houses of five and six storeys have storeys of 3.8 m, `villa` of three storeys has 3.0 m.

Note for `facade_table.py`: it now leaves 0.9 m for frieze and cornice together. We measured 1.14 + 0.76 = 1.9 m on eclectic houses of the main streets. The spread of the frieze is large (0.88 m), so vary it from house to house.

<<SIZES>>

The frieze of Art Nouveau houses is slightly negative: their last storey is a little lower than the others and the eave sits right above the windows. The formula uses 0 there.

## 3. House types: which piece on which storey

Choose one house type for a building first. Then take its pieces. Do not choose single pieces at random: a real house repeats one idea on the whole front.
Halls, boxes, churches and glasshouses (`one_field`) have one field from the ground to the eave, whatever number of storeys the data give. Stretch or cut the piece to that height.
Directly under a balcony use a window without pediment (`ecl_hood`, `ecl_frame`): the brackets of the balcony need the place.

Weights are given for three zones. Main: address on a main street and more than two storeys. Outer: at most two storeys, or more than 4.5 km from Deák tér. Side: all others.
A percentage behind a piece is the chance that the whole storey gets this piece. "In turn" means that the two pieces alternate along the axes, A B A B.

<<TYPES>>

## 4. The pieces

There are <<N_PIECES>> pieces. Each has a full description in the JSON: size of the cell, openings with depth and division of the window, and all parts with place, size and depth in centimetres.
Priority 1 is needed everywhere. Priority 2 adds variety. Priority 3 can wait.
The share says on how many houses of the style the piece is seen at least once, over the whole city.

<<PIECES>>

### Windows of 1860-1914 in detail

Measured on Andrássy út 17, Fortuna utca 5 and Belgrád rakpart 2: outer frame 5 to 7 cm wide in view, middle post 11 to 12 cm, cross bar 21 to 23 cm with its moulding, thin bars 3 cm. In houses before 1850 the
cross bar sits lower, 36 % of the height below the top instead of 27 %, and every leaf has one more bar. Old windows have two layers of casements, 15 to 20 cm apart (typical value, not measured), so the inner frames show as a second, darker line behind the first.

### Things that run along the wall

- String courses: 0.24 m high, 0.11 m out. In eclectic houses they lie above the ground floor, often also at every floor, and carry the window sills.
- Jointed ground floor: courses of 0.45 m (measured 0.26 to 0.53 m on five houses in the Castle). Joints 4 cm wide and 3 cm deep.
- Joints over the whole wall (`rustic` 4): courses of 0.36 m, joints 2 cm wide. On about one house of ten in main streets (estimate).
- Plinth: 0.8 m in side streets, with a basement window under two of three axes. Under shops only 0.3 m.
- Downpipes: 12 cm wide, at the border of two houses. The lowest 1.6 m is dark cast iron.

## 5. Colours

The shares of the colour classes were counted by eye. The swatches are pixels of the same walls, corrected as told in the sources page. They describe the wall in soft light, without sun.
They are duller than one remembers. This is right: a memory of a "yellow" house is usually a beige one in evening sun. Let the sun of the game add the warmth.

<<COLOURS>>

- Trim (frames, hoods, cornice): lighter than the wall on 55 % of eclectic houses, the same colour on 30 %, stone grey on 15 %.
- Window frames of eclectic houses: white 54 %, brown 24 %, oxblood 8 %, natural oak 6 %, green 4 %, grey 4 %.
- Soot: it stays under cornices, hoods and sills and on every ledge. Rain washes the free wall between the windows. So a dirty house is light in the middle of the wall and black under everything that stands out.
- Missing render: one eclectic house of six shows bare brick, mostly at the foot, under balconies and beside broken gutters.
- Housing estates: 55 % bare washed concrete, 45 % painted, white and cream first, then yellow, salmon, light green and light blue, with one stronger accent on stairs or loggias.

Bias to know: people photograph beautiful houses. The Castle has many red, green and blue houses in our count because many of them are photographed. Outside the Castle use the eclectic list.

## 6. Roofs, yards, fire walls

- Eclectic houses: dull red tiles, 30 to 35 degrees to the street. From the street one sees them only from far away, because the cornice hides them. Side wings around the yard have single slopes towards the yard.
- Baroque houses of the Castle: 42 to 48 degrees, vivid old tiles, two to four small eyebrow dormers of 0.9 x 0.35 m.
- Chimneys: 6 to 12 brick stacks for each old house, 0.5 x 1.2 to 3.0 m, up to 2.5 m above the ridge, along the fire walls. They make the skyline.
- Flat roofs after 1930: lift heads of 3 x 4 x 2.8 m, vents, aerials.
- Yard galleries: 1.0 to 1.2 m deep, slab 0.14 m, iron brackets every 1.5 to 3 m, iron railing 0.95 to 1.05 m high with a bar every 13 cm. They run on two sides of narrow yards and on three or four sides of wide ones. Doors and kitchen windows of the flats open on them.
- Fire walls: rough render or bare brick, dark strips of old chimneys every 3 to 5 m, the outline of a lost house, a few small windows. Some carry murals over the whole wall, mostly in district VII.

## 7. Ground floor and street

- Gates: 1.96 x 4.21 m (13 measured), arched on 6 of 10 eclectic houses, in the middle axis on 6 of 10. Baroque gates are wide and low: 2.47 x 3.11 m (8 measured), with a flat arch.
- Shop openings: 1.57 x 3.46 m on average. The sign is a board between the shop window and the first floor, or stands across the arch at its springing.
- House numbers: plates of 18 to 21 cm, 2.2 to 3.4 m above the ground, beside the gate. White enamel with black figures is the most common (estimate).
- Street name plates: white enamel, black line around, four screws, about 2.3 times as wide as high. Top line small: "III. kerület, Óbuda". Middle line large: the street. Bottom line: the house numbers of the block with a small feathered arrow, "7 → 6". Letters with serifs. In districts V, VIII and XIII some old plates sit in a black cast iron frame.
- Graffiti: up to 2.1 m, on one house of four in main streets and on every second one in side streets of Pest. Where it was painted over, a patch of slightly wrong colour stays.
- Pavements, kerbs, setts, lamps, bins, bollards, advertising columns, tram stops and the colours of parked cars are in the JSON under `street` and `cars`.

## 8. Real houses on the best known streets

`landmark_facades` lists <<N_HOUSES>> houses with wall colour, storeys, special features, OSM number and photograph. Use the list to override the rules for these houses: a skater who knows the city will look for them.

<<STREETS>>

## 9. From this file to the 64 bytes of a house

| field of `facade_table.py` | take it from |
|---|---|
| floorH, groundH | formula in section 2 |
| bay | cell width of the chosen window piece |
| pier | `end_pier` of the style |
| plinth, cornice, corniceKind | `plinth`, `cornice.height`, `cornice.kinds` |
| wall | one entry of `colours.wall` by weight |
| trim | `colours.trim_rule`: lighter = half way from the wall to #ebe6da |
| frame | `colours.frame` |
| base | `colours.base_rule` |
| mod1, mod2, modTop | `pieces.main`, `pieces.upper`, `pieces.top` of the house type |
| modGround, shop, door, modYard | `ground_floor.window_pieces`, `shop_pieces`, `gate_pieces`, `yard.pieces` |
| balcony, balconyShare | `balcony.pieces` or the list of the house type, `balcony.houses` |
| courses, rustic, quoins, parapet | the house type (`courses`, `rustic`) and the style (`quoins`, `parapet`) |
| dirt | `dirt` |

Two things do not fit into the present fields:

- The engine puts balconies on every storey of an axis. Real eclectic houses have them on one or two floors. One byte with a bit for each floor would solve it. The chances for each floor are in `balcony.floors`.
- Two pieces in turn on one storey need a second piece number and a flag.

## 10. What is not certain

- The weights of the house types were estimated by eye from contact sheets, not counted.
- Sizes marked with e were not measured. All sizes of `new_res`, `new_office`, `house`, the industrial styles, `church`, `palace`, `box` and `glasshouse` are of this kind.
- Depths of ornament are typical values. A photograph from the front does not show them. Measured depths: window recess on 15 fronts and cornice overhang on 9.
- The measured houses stand on well-known streets. We compared the rule with laser heights of 1,739 roofs, storey by storey (table in `docs/sources/facades.md`). It fits for eclectic houses of two to four storeys, for the 1930s, for flats of 1957-1990 of one to five storeys and for new flats.
- Three rules were corrected by that comparison, not by measured fronts. Eclectic houses of five and six storeys have lower storeys (3.8 m, `storey_by_levels`). Villas of three storeys too (3.0 m). Flats of 1957-1990 without shops have a ground floor of 3.3 m, not 4.8 m (`ground_without_shops`).
- Panel blocks with the tag "10 storeys" are as tall as those with 11 (33.2 m and 32.9 m). The tag probably leaves out the ground floor. Draw such a block with 11 rows of windows.
- Sizes of street furniture are typical values and not measured.
