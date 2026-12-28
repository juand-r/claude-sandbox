# Area `houses`: true styles for the houses that the map does not describe, offices of 1957 to 1990, blank walls

> **Photographs: newest first, never older than 2016, with title, year and licence written down** (section "Years and licences of photographs" in common.md, a rule of the person who ordered the game). **CC BY-SA photographs, so most of Commons (Globetrotter19 too) and all of KartaView, wait for a yes of that person;
> look into that section again before you open one.** Until then: CC0, public domain and CC BY photographs of 2016 and later (commons.tsv holds licence and date; $S/v6/cc0/lic_years.py shows how to read both; they name 171 of our houses by number and stand within 30 m of 26 % of the addresses of the inner city), points 3 and 4,
> the shapes of the windows of point 2, and the program of point 1. If the program would have to learn from the 1,132 houses that were read by eye: about a fifth of those photographs are older than 2020, few are older than 2016; leave these few out.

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

1. **Read the style from pictures by a program that is measured.** Suggestion: cut the house out of a street photograph by projecting its known walls into the picture (position, heading; both are a few metres and degrees off), describe the cut by a picture model, and train a small classifier on
   the 1,132 houses that were read by eye (their Commons photographs, and street photographs of the same houses). Combine its probabilities with the rule as prior knowledge. Test honestly: folds by street, the 156 test houses apart; compare with 54.5 %. Use a result only where it is surer
   than the rule. Then run it over the houses along the streets where people walk: V, VI, VII, VIII, IX inside the great ring first, then the main streets of the other districts, as far as the limit allows. If it does not beat the rule clearly, read Commons photographs by eye instead, the
   main streets first (contact sheets of twelve pictures; you can judge about 300 houses in an hour).
   The same pictures can say more than the style: number of storeys, tone of the wall, bare or decorated, ground floor with shops or not. Take what is reliable.
2. **Offices, schools and public buildings of 1957 to 1990**: at least three or four kinds of windows (ribbon windows, curtain wall of glass and coloured panels, grid of vertical ribs, single windows), with shares counted on photographs, own pieces (docs/FACADE_PIECES.md, pipeline/modules), chosen by height,
   use and seed; known buildings by hand.
3. **Panel blocks**: colour over whole columns or top storeys, coloured ends, as renovated blocks have since about 2005 (accent colours reach only the parapets today).
4. **Blank walls** seen today at tier low ($S/v6/views/low/): 01 (from Deák Ferenc utca 1 towards the river: a tower without a window, with blocky stains, in the very centre: `--at 724.9,+1.7,248.1 --look 248,4 --hour 15 --day 265`), 14 (Orczy út 2: a concrete box with a faint grey band where windows
   should be: `--at 3920.7,+1.7,1961.2 --look 222,4 --hour 13`), 37 (Jegenye utca 25, a hall; that may be right). How many large walls towards a street have no windows in the whole city, and which rule makes them? Stains must not look like large pixels at tier low.
5. If time is left: pieces for the single houses of issues.md that cannot be shown yet (giant pilasters in a second colour, tiles in a grid of stone, white fins).

After your work: facade_table.py, pack_buildings.py, pack_names.py and so on; give the lead exact commands. The owner `places` changes pack_buildings.py and layout.js for the shop fronts at the same time: keep your changes there small.
Credit in web/data/credits or wherever the sources are listed: "Street photographs for reference: © Grab and KartaView Contributors, CC BY-SA 4.0", if you used them.
