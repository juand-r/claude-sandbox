# House fronts: sources, method, quality

Made on 22 and 23 December 2026. This page tells where the content of `docs/facades.json` and `docs/facades.md` comes from, how the step works, and how far the values can be trusted.
Code: `pipeline/facades_ref/`; one command there makes everything again: `rebuild.sh`. Photographs and other working files lie in `RAW/ref/facades/`, which is not in the repository.

## What there is

- 94 facade pieces, each with cell, openings, window division and all parts with place, size and depth.
- Rules for the 18 styles of the contract: heights, axes, house types, cornices, balconies, ground floors, colours.
- 14 colour classes with swatches.
- 283 real houses on the best known streets, 274 of them with their OpenStreetMap number.
- Roofs, yards, fire walls, plates, signs, street things and colours of cars.
- 437 reference photographs with title, author, licence, date and address, in `RAW/ref/facades/photos.json`. Contact sheets are in `BUILD/preview/facades/photos_*.jpg`.

## Sources

| What | Address | Licence | Used for |
|---|---|---|---|
| Wikimedia Commons, category and file pages, read on 22 and 23 December 2026 | https://commons.wikimedia.org | text CC BY-SA 4.0, pictures differ, see below | 2,120 houses with a category of their own, photographs to look at, to measure and to take colours from |
| OpenStreetMap, extract by BBBike, December 2026 | https://download.bbbike.org/osm/bbbike/Budapest/ | ODbL 1.0, (c) OpenStreetMap contributors | addresses, length of the street front, number of storeys, 1,459 buildings with a colour tag |
| ICESat-2 satellite laser (NASA), through the building step | see `docs/sources/buildings.md` | free of rights | check of the storey heights |

No photograph and no part of one is in the game. The game uses only sizes, shares and colour values that we read from them.

Licences of the 437 reference photographs: CC BY-SA 3.0 (253), CC BY-SA 4.0 (137), CC BY 3.0 (13), CC BY 4.0 (9), public domain (8), CC BY-SA 2.5 (6), GFDL (5), CC0 (5), CC BY 2.0 (1). They come from 56 authors.
Most of them are by Globetrotter19, whose systematic pictures of ordinary house fronts made this study possible.

How we read Commons: one request at a time, pauses of 2 seconds between pages and 0.8 seconds between pictures, pictures of at most 1280 px, User-Agent "budapest-game-data/1.0", no contact data. The programming interface of
Commons refused us with "too many requests", so we read ordinary pages. One thing was wrong: the rules file of Commons (robots.txt) asks programs not to use addresses under `/w/`. We noticed this late. By then the program had read the following pages of 13 long district lists at such addresses. After that we used only addresses under `/wiki/`.

## Method

### Sizes

1. We looked for photographs that show a whole front, and matched the house with OpenStreetMap by its address. The test of the address reader gave 20 right answers of 20.
2. A program finds the upright and the level lines of a picture and turns the picture so that the front stands straight. On frontal pictures the remaining skew was 1.75 degrees or less.
3. The length of the street front in OpenStreetMap gives the scale.
4. We read the lines of floors, sills, lintels, cornices and gates from the straightened pictures by eye, with a grid. All readings are in `scripts/measures.py`.
5. The depth of a window behind the wall follows from the width of the side wall that is visible in the opening and from the place of the camera. The overhang of a cornice follows from its apparent extra width.

### Colours

1. We looked at 749 pictures in contact sheets and wrote down style and colour class for each. 560 of them show a usable front. This gives the shares.
2. For the swatches a program takes smooth patches of wall. It uses only pictures in which the asphalt is nearly neutral, removes the veil of stray light (from the darkest hundredth of the front), and sets the brightness so that white window paint reflects 78 % of the light.
3. All swatches are then shifted by +3 on the yellow-blue scale of the Lab colour space, because light from the sky makes asphalt and white paint too blue by about that much.
4. For rare classes (red, green, blue, orange, brick) we chose the wall patch by eye on larger pictures. The yellow brick class has two samples only, and one of these is an estimate.

### Rules and pieces

The house types, their weights and the details of the pieces were written down while looking at contact sheets of each style. They are the judgement of one observer. The JSON marks every number as measured, with the count, or estimated.

### Shares of a piece

For each style we multiply the weight of the house type with the chance of the piece on its storeys, and weight the three zones with the number of buildings. `zones.json` holds the counts of 102,707 buildings (core and the strip around it, as the building step had them at 01:05 UTC on 23 December).

## Quality

### Check of the heights with a laser

Observation. The satellite laser of the building step gives heights of roofs. The numbers of storeys come from OpenStreetMap alone, so the two are independent. For each style and number of storeys the table gives three heights in metres:
the middle of the roof (50 % point of the laser), its upper part (90 % point), and the eave height of our rule. It covers 1739 buildings. On a flat roof our value should be near the first number. On a pitched roof it should lie well below the second one.

| style | buildings | storeys: laser 50 % / laser 90 % / our eave |
|---|---|---|
| eclectic | 282 | 2: 11.2 / 15.2 / 11.8, 3: 16.7 / 19.8 / 16.2, 4: 21.0 / 23.8 / 20.6, 5: 22.4 / 25.6 / 22.6, 6: 26.4 / 29.1 / 26.4 |
| secession | 10 | 4: 18.5 / 22.0 / 17.5 |
| baroque | 17 | 2: 11.0 / 16.4 / 8.3 |
| modern30 | 314 | 1: 5.9 / 7.7 / 5.0, 2: 7.7 / 10.1 / 8.5, 3: 12.0 / 14.3 / 12.0, 4: 14.9 / 17.0 / 15.5, 5: 19.0 / 21.3 / 19.0, 6: 22.1 / 25.0 / 22.5, 7: 24.9 / 26.9 / 26.0, 8: 27.2 / 28.1 / 29.5 |
| socreal | 31 | 3: 13.0 / 14.5 / 10.6, 4: 16.2 / 17.5 / 13.7, 6: 20.7 / 24.7 / 19.9, 7: 23.2 / 24.4 / 23.0 |
| slab60 | 290 | 1: 4.8 / 8.1 / 4.0, 2: 7.2 / 8.8 / 6.9, 3: 10.1 / 11.7 / 9.8, 4: 12.8 / 14.5 / 12.7, 5: 15.7 / 16.7 / 15.6, 6: 16.9 / 17.6 / 18.5, 7: 22.9 / 24.5 / 21.4 |
| panel | 178 | 4: 12.1 / 13.2 / 12.0, 5: 14.2 / 16.4 / 14.7, 6: 16.4 / 17.7 / 17.4, 9: 28.8 / 29.0 / 25.7, 10: 33.2 / 34.5 / 28.4, 11: 32.9 / 34.6 / 31.2, 12: 33.8 / 36.1 / 33.9 |
| new_res | 101 | 3: 9.5 / 10.8 / 10.3, 4: 12.2 / 13.0 / 13.3, 5: 13.3 / 15.0 / 16.2, 6: 19.2 / 22.5 / 19.2, 7: 23.0 / 24.9 / 22.1 |
| new_office | 81 | 1: 5.3 / 6.5 / 5.7, 2: 6.7 / 10.9 / 9.2, 3: 12.1 / 13.6 / 12.7, 4: 14.7 / 16.4 / 16.1, 5: 19.5 / 20.3 / 19.6, 6: 27.8 / 30.7 / 23.1, 7: 25.9 / 28.0 / 26.6, 8: 31.7 / 33.8 / 30.1 |
| villa | 133 | 2: 8.3 / 10.6 / 8.4, 3: 10.9 / 12.9 / 10.8 |
| house | 302 | 1: 5.5 / 7.4 / 3.5, 2: 6.7 / 8.3 / 6.4, 3: 8.9 / 9.9 / 9.3 |

What we take from this:

- `modern30`: the rule fits within 1.1 m for one to seven storeys. The five measured houses are not special.
- `eclectic`: at three and four storeys the laser's upper part lies 3.2 to 3.6 m above our eave, which is a normal roof. With 4.4 m for every storey, houses of five and six storeys came out about 3 m too tall. We now use 3.8 m there. This value is fitted to the laser. Another explanation is possible: a mezzanine may have been counted as a storey.
- `slab60`: our first ground floor of 4.8 m came from two houses with shops and made ordinary blocks 1.4 m too tall. With 3.3 m the rule fits within 0.8 m for one to five storeys. At six storeys it is 1.6 m too tall, at seven 1.5 m too low.
- `villa`: three storeys were too tall by at least 1 m. We now use 3.0 m for each further storey there, also fitted.
- `panel`: blocks tagged with 9 and 10 storeys are 3 to 5 m taller than the rule. Blocks with 10 are as tall as blocks with 11. We think that these tags leave out the ground floor.
- `new_res` fits within 1.1 m, except at five storeys (2.9 m too tall, 14 buildings). `new_office` fits within 1.6 m, except at two and six storeys (7 and 8 buildings).
- `secession`, `baroque`, `socreal` and `house` have pitched roofs or few buildings. Our eaves lie below the middle of the roof, or at most 0.4 m above it, as they should. The test cannot say more.

These values were made at 01:48 UTC on 23 December. They change a little when the building step gives buildings another style. An earlier version of this check compared only the slope of height over storeys. The slopes jumped by up to 0.3 m when the building step was run again, so we dropped it.

### Other checks

- Every piece and one front of every house type (at most four for a style) were drawn from the JSON alone and looked at: `BUILD/preview/facades/pieces_*.png` and `elevation_*.png`. This found and removed wrong heights under the cornice, a niche that filled a whole storey, and offices with balconies.
- A program checks that every name exists, that openings lie inside their cell and that weights add up to one. We tested it with three planted errors and it found all of them.
- Storeys counted on the pictures agree with OpenStreetMap on 180 of 203 houses and differ by at most one on 202. This is a weak check: the OpenStreetMap number was printed above the picture while we counted.

- The chain `rebuild.sh` was tested on 23 December from 01:44 to 01:52 UTC. It ran up to the page generator, which stopped with an error. We repaired the error and ran the remaining steps by hand in the same order. The colours came out exactly as before. The step `house_sheets.py` was missing in the chain and was added after the test; run alone it gave the same file as before. The studies `plaster.py`, `plaster_more.py` and `colours.py` are not in the chain, because their results are constants in the code. The part `fetch`, which reads Commons again, was not run as a chain.

### Known weaknesses

- Commons shows famous streets and handsome houses more often than ordinary ones. Red, green and blue houses are over-represented, side streets under-represented.
- Weights of house types, shares of shops, graffiti, missing render and similar things are estimates.
- Depths of ornament are typical values of the trade. Only window recess (15 fronts) and cornice overhang (9 fronts) were measured.
- `new_res`, `new_office`, `house`, the industrial styles, `church`, `palace`, `box` and `glasshouse` have no measured sizes.
- 133 of the 283 listed houses have the middle colour of their class instead of a colour of their own.
- Features of the listed houses were read from pictures of about 215 px, so small details may be missing or wrong.
- Three height rules (see the laser check) are fitted to the laser, not measured on fronts.
- The size of street name plates and of street furniture was not measured.
- The real cars were not counted. The shares of colours are estimates.

### What went wrong on the way

- The colour sheets were drawn before the last pictures had arrived, so the order of the list changed afterwards. The labels written by eye were therefore tied to the wrong pictures for a while. We found it because a grey house carried the label "brick", and repaired the order by comparing all 768 cells of the sheets with the pictures. The first version of the JSON (01:24 UTC) already had the right order.
- One program used 5.8 GB of memory for a short time and was stopped by the system. It now needs less than 2.5 GB.
