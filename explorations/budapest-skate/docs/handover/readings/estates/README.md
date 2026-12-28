# Housing estates, described in words

The game Pamacs shows Budapest as it is at the end of 2026. Its blocks of flats of 1965 to 1990 ("panel") look too much alike: one kind of loggia, colours by chance, the second colour only on the parapets. In the city each estate has its own habits: which system the blocks were built in, how they were painted when they were insulated after about 2005, which parts got the strong colour.
You look at photographs of the estates and describe them **in words and numbers**. The game is then built from your words. Nothing of the photographs goes into the game.

- `sheets2/<estate>_<n>.jpg`: up to six photographs each. Above each: number of the estate, its quarter, number of the photograph, year, place of the camera (metres east, metres north), direction in which it looks (KartaView; 0 may also mean unknown), title. `list.json` holds the same (`estate`, `quarter`, `at`, `pieces` = number of panel blocks in the game, `photos`).
  A single picture in full size: `kvpics/<number>.jpg` (KartaView, 1280 pixels wide), or `commons.fetch(title, 960)` of `/home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref/commons.py`.
- These pictures are a start only: they were chosen by a program from place and title, and about half of them show a tree, a shop or a parked car. **Look for better ones of every estate** on Wikimedia Commons: pages of categories (for example Category:Housing estates in Budapest, Category:Plattenbau in Budapest, and the estates by name: Óbudai, Békásmegyeri, Újpalotai, Kelenföldi, Gazdagréti, Őrmezői, Kispesti, Újpesti, Csepeli, Füredi úti, Újhegyi, Havanna, József Attila, Lágymányosi, Vizafogó, Pók utcai, Kaszásdűlő, Rákoskeresztúr ... lakótelep),
  and searches by street name in `../cc0/titles.pkl` and `../cc0/commons.tsv` (62,016 titles with places). Rules: year 2015 or later (year of taking, not of upload), any free licence, User-Agent `budapest-game-data/1.0`, one request every three seconds for pages and one picture a second (commons.fetch keeps this by itself), on answer 429 wait two minutes. No other site. Never the site datashare.ed.ac.uk.
  Write title, year, maker and licence of every photograph that you used into `used_<your letter>.tsv`.
- Houses of the game: `/tmp/claude-0/s/116568036333/scratchpad/v6/orto/polys.pkl` (id, geom in metres east and north, levels, style, roof ...); titles often name street and number.

Write one JSON file for each estate, `out_<two digits>.json` (number of the estate in list.json; an estate that is not in the list gets a number from 50 on, with its middle in `at`):

    {"estate": 0, "name": "Óbuda, Flórián tér to Szentendrei út", "at": [east, north], "photos_used": [0, 3, 5, "title of one that you found yourself"], "photos_useless": [1], "years": [2025, 2026],
     "share_painted": 0.7,                      share of the blocks that are insulated and painted (smooth wall, no joints); the rest shows its panels
     "raw": "what the unpainted blocks look like: colour and surface of the panels (washed gravel grey, ochre tiles ...), joints, windows, loggias",
     "colours": [["cream", 0.4], ["pale yellow", 0.3], ["white", 0.3]],        main colour of the painted blocks with shares
     "accents": [["orange", 0.5], ["brick red", 0.3], ["green", 0.2]],         second colour with shares
     "where": [["loggia parapets", 0.4], ["whole columns of loggias", 0.3], ["fields between windows", 0.1], ["gable ends", 0.1], ["top storey", 0.05], ["ground floor", 0.05]],     what carries the second colour, with shares
     "loggias": "one for each flat, 3 m wide, solid parapets, about a third glazed in",
     "windows": "size, division, white plastic frames ...", "ground_floor": "flats, storage with small windows, shops ...", "entrances": "...", "roof": "flat, lift heads, aerials ...", "storeys": [[10, 0.8], [4, 0.2]],
     "ends": "gable walls: windows or not, painted how", "around": "trees, lawns, parked cars, paths, playgrounds, benches",
     "blocks": [{"where": "Szentendrei út 13" or [east, north], "id": "way id if you can tell it", "storeys": 10, "main": "cream", "accent": "orange", "accent_where": "whole columns of loggias", "photo": 3, "sure": 3}],    every single block that you can tell apart
     "sure": 1 to 3, "special": "anything that makes this estate recognisable"}

Write only what you see. Say in `sure` how much the photographs really show. Distances and sizes are estimates; mark them with "about". Look at every sheet yourself with the Read tool; no program may do the judging.
