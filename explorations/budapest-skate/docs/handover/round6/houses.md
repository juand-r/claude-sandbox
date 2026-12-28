# Area `houses`: true styles for the houses that the map does not describe, offices of 1957 to 1990, blank walls

> **Photographs: newest first, never older than 2016, every licence will do for looking, and the way is photograph -> description in words -> design.** The person agreed on 28 December. Read the section "Years and licences of photographs" in common.md.

From the list of the person: "Houses: where the map gives no style, my guess is right only about half the time. Offices from 1957 to 1990 all share one window type."

## What is known

- 135,234 houses; 1,132 were read from photographs by eye (pipeline/facades_ref/houses_seen.txt, seen_colours.txt), the rest is guessed by rules (pipeline/buildings_style.py, buildings_quarters.py) from use, height, year and quarter. On 156 houses kept for testing the rules are
  right in 54.5 % (tests/buildings_style_test.py). More rules bring little (docs/handover/reports/round5_houses.txt). Never tune on the 156.
- Wikimedia Commons has a category of its own for 2,120 houses (ref/facades/houses.json); about 1,000 of them are not read yet. They are the remarkable houses that a visitor knows.
- **Wikimedia Commons by coordinates: use this first.** 52,685 photographs of the city carry the place of the camera, 7,652 of them also the direction of view; 7,000 more only name the street and number. List with title, place, direction, size, licence, maker and date:
  $S/v6/cc0/commons.tsv (made with one question to the public service qlever.dev, script ql.sh and the *.rq files there; it answers in seconds and knows no licence limits). Of the addresses within 1.6 km of Deák tér 69 % have such a photograph within 30 m, 30 % five or more; in the whole city 16 %.
  Two sheets of chance pictures: sheet_title_1.jpg, sheet_geo_1.jpg there. They are sharp and large, most were made by people who photograph houses on purpose; about two thirds of the free ones show something else (interiors, vehicles, statues), so sort them by a picture model first. For looking, every licence is fine.
  One photographer of Commons (Globetrotter19, CC BY-SA, 118,000 pictures) writes street, number, year and quarter into nearly every title: 25,869 of them are from Budapest and 7,449 name 2,001 different houses of ours, 1,478 of which no other title names. $S/v6/cc0/g19.pkl holds {house: [titles]}, made by g19.py there (its table of
  street words shows how the German, English and Hungarian titles are read); titles.pkl holds the same for all others.
  Small copies (500 pixels) through `fetch(name, 500)` of pipeline/facades_ref/commons.py, one a second; other owners use the same address of this machine, so obey 429.
- For the streets that Commons does not know: **KartaView** has free street photographs (CC BY-SA 4.0; its terms: "You are free to copy, distribute, transmit and adapt data", credit "© Grab and KartaView Contributors"). Of 240 addresses taken by chance 57 % have a photograph within 30 m, 17 % five or more. Interface:
  `https://api.kartaview.org/2.0/photo/?lat=47.4979&lng=19.0700&radius=60&itemsPerPage=150&page=1`; each entry has lat, lng, heading, shotDate, sequenceId and links to three sizes. **Take the links under cdn.kartaview.org** (`imageLthUrl`: 1280 pixels wide, about 120 KB; `imageThUrl`: small); the ones under openstreetcam.org (`fileurl...`) cannot be reached from here. Example answers: $S/v6/kv/cover.json, script cover.py there.
  **Without an account it allows 100 requests an hour** (its documentation; I learned that after I had sent 240, so do not ask before 05:35 UTC today and then keep to 90 an hour, with a counter in a file). Up to 150 photographs come with one request, so ask for circles
  along whole streets. Picture files come from other servers: one a second, small sizes, keep below 1 GB. Faces and number plates are blurred by the site; look at houses only, keep no picture in the repository. The licence would allow pictures in the game (credit, and the pictures made from them under the same licence); that is a decision of the person who ordered the game and has not been taken, so for now
  use them only for looking. Twelve of them, by chance: $S/v6/kv/look.png.
- Python packages from pypi.org and models from huggingface.co can be loaded (download.pytorch.org cannot). onnxruntime with a small picture model (CLIP or DINOv2 as ONNX) runs on this machine; full PyTorch is too large.

## To do

1. **Houses read from photographs: the reading is done by others, you make the game use it.** Since 06:00 UTC six readers look at photographs of 1,484 houses that nobody had read (named by street and number on Commons, taken in 2016 or later, the newest first) and describe each in words; two more read a part again, blind, to see how far one can trust them.
   Guide, vocabulary and tools: $S/v6/read/README.md, orders.py; results: $S/v6/read/out_0.tsv to out_5.tsv (number, label, storeys, sure 1 to 3, words; the number is the place in $S/v6/read/list.json, which holds the id of the building, the photographs and their years). When all are done and checked the lead writes
   pipeline/facades_ref/houses_described.txt: `id|label|storeys|sure|year|words|title of the photograph`. Until then work with what the out files hold.
   Your part: (a) `seen_houses()` in facade_rules.py reads that file too: style and colour as in seen_colours.txt, storeys as `levels` where they were counted, and the words through `WORDS`, as known_houses() does it for docs/facades.json. (b) New phrases of the vocabulary that the game does not understand yet get a meaning:
   `mansard roof`, `flat roof`, `corner turret`, `set-back top floor`, `curtain wall of glass and coloured panels`, `vertical ribs`, `concrete grid`, `single windows in plain wall`, `freshly painted`, `crumbling plaster`. (c) A phrase must not put a piece of one style on a house of another (`thin frames` on a modern house makes an eclectic window today): let the style decide.
   (d) Look at thirty of these houses beside their description in the game, and repair what comes out wrong. (e) With so many more houses read, count again which styles stand in which quarter and use it for the rest (buildings_quarters.py), tested as before on the 156 houses, which stay out of it.
   Street photographs (KartaView, Panoramax) for the streets that Commons does not know are a second step; begin it only when everything else is done.
2. **Offices, schools and public buildings of 1957 to 1990**: at least three or four kinds of windows (ribbon windows, curtain wall of glass and coloured panels, grid of vertical ribs, single windows), with shares counted on photographs, own pieces (docs/FACADE_PIECES.md, pipeline/modules), chosen by height,
   use and seed; known buildings by hand.
3. **Panel blocks**: colour over whole columns or top storeys, coloured ends, as renovated blocks have since about 2005 (accent colours reach only the parapets today).
4. **Blank walls** seen today at tier low ($S/v6/views/low/): 01 (from Deák Ferenc utca 1 towards the river: a tower without a window, with blocky stains, in the very centre: `--at 724.9,+1.7,248.1 --look 248,4 --hour 15 --day 265`), 14 (Orczy út 2: a concrete box with a faint grey band where windows
   should be: `--at 3920.7,+1.7,1961.2 --look 222,4 --hour 13`), 37 (Jegenye utca 25, a hall; that may be right). How many large walls towards a street have no windows in the whole city, and which rule makes them? Stains must not look like large pixels at tier low.
5. If time is left: pieces for the single houses of issues.md that cannot be shown yet (giant pilasters in a second colour, tiles in a grid of stone, white fins).

After your work: facade_table.py, pack_buildings.py, pack_names.py and so on; give the lead exact commands. The owner `places` changes pack_buildings.py and layout.js for the shop fronts at the same time: keep your changes there small.
Credit in web/data/credits or wherever the sources are listed: "Street photographs for reference: © Grab and KartaView Contributors, CC BY-SA 4.0", if you used them.
