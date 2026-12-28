# Reading houses from photographs

The game Pamacs shows Budapest as it is at the end of 2026. For most houses the map tells neither style nor colour; the game guesses, and the guess is right about half the time.
You look at photographs of real houses and describe each one **in words**. The game is then built from your words. Nothing of the photographs themselves goes into the game (the person who ordered the game wants exactly this way: "get a verbal description from the photo and then use that to design the look").

## What you have

- `sheets/<batch>_<number>.jpg`: up to eight photographs each. Above every photograph: number of the house, a or b if there are two photographs of the same house, address, year in which it was taken, number of floors according to the map (often missing, sometimes wrong).
  The sheets appear one after the other while the photographs are being loaded (`fetch.log`). If your next one is not there yet, wait with `sleep 50` and look again; go through your batch in order.
- `orders.py`: `/home/user/budapest-raw/venv/bin/python orders.py <batch>` checks your file and says what is missing. `... orders.py "some words"` shows what the game understands in a description.

Look at every sheet yourself with the Read tool. No program may do the judging.

## What you write

One line for each house (not for each photograph) into `out_<batch>.tsv`, five columns with TAB between them:

    number   label   storeys   sure   words

Append after every sheet (for example with `cat >> out_2.tsv <<'E'`), so that nothing is lost. Run the check every ten sheets.

- **label**: letter for the style, letter for the colour of the wall; on painted panel blocks and slabs a third letter for the accent colour. `x` alone: no photograph shows enough of a front (interior, plaque, statue, courtyard, scaffolding all over), or it shows another house than the address says.
- **storeys**: counted on the photograph, ground floor included, attic with small windows not counted, set-back top floor counted; `-` if you cannot count them. Do not copy the number of the map.
- **sure**: 3 sure, 2 probable, 1 guess (for the style above all).
- **words**: what makes this house different from its neighbours, in English, the most striking first, 5 to 25 words. Use the phrases below wherever they fit, word for word; the program understands them. Add free words for what they do not cover. **Never say what is not there** ("no balconies" would be read as balconies).
  A corner house: say "corner house".

If two photographs show the house at different times, the newer one is right. On a slanting view the house of the address is usually the one in the middle. Read signs and house numbers in the picture if they are there.

## Letters for the style

| | style | how to know it |
|---|---|---|
| e | eclectic, 1860 to 1914 | tenement or town house with plaster ornament after old models: hoods and pediments over the windows, cornice on brackets, grooved ground floor, tall windows |
| s | secession, 1898 to 1914 | flowing or folk ornament, curved gables, windows of three lights, bays, tiles or mosaics, smooth plaster with few strong ornaments |
| b | baroque or neoclassical, up to about 1850 | low (one to three floors), steep tiled roof, plain walls with flat frames, arched gate; most of the Castle quarter and parts of Víziváros |
| m | modern, 1920 to 1948 | smooth plaster or stone slabs, flat roof or plain cornice, wide windows, rounded balconies, narrow frames; also the sober houses with a little old ornament from the 1920s |
| c | 1945 to 1960 | heavy, symmetrical, with simplified classical parts, stone frames, square pillars; housing of the fifties |
| f | flats of 1957 to 1990, not prefabricated | plain blocks between old houses, loggias, concrete or washed stone, window bands |
| g | office, school, hotel, hospital, public building of 1957 to 1990 | as f, but no home |
| p | prefabricated housing block | visible panels or a painted, insulated slab of the estates |
| r | flats after 1990 | |
| o | office, hotel, public building after 1990 | much glass, metal, stone panels |
| v | old detached villa, up to 1945 | stands free in a garden |
| h | detached family house, small village house | |
| i | brick factory, mill, barracks of before 1945 | |
| k | church, chapel, synagogue | |
| l | palace or large historic public building (ministry, museum, court, school of before 1945 with a grand front) | |
| q | factory hall, warehouse | |
| z | supermarket, shopping centre, modern hall, box | |

## Letters for the colour of the main wall (upper floors), as it looks on the photograph, light of the day taken into account

W white, G light grey, D dark or sooty grey, C cream, B beige, Y yellow, O ochre or orange, T brown, P pink or salmon, R red plaster, K red or brown brick, L yellow brick, N green, U blue. For glass fronts: the colour of the frame or of the closed parts.
Accent (third letter, only behind p, f, g): O orange, R red, Y yellow, N green, U blue, G grey.
The colour letter already contains the soot. Say "sooty" only if streaks or black patches stand out against a lighter wall.

## Phrases that the program understands

Windows of old houses: `pediments` (triangles over the windows of the first floor), `pediments on the second floor`, `triangular and segmental pediments in turn`, `straight hoods`, `thick frames`, `thin frames`, `rich stucco`, `cartouche`, `relief figures`, `arched windows` (on the upper floors), `arched windows on all floors`, `arched first floor`, `arched second floor`,
`arched top floor`, `twin lights` (pairs of narrow arched windows), `groups of three arched windows`, `giant pilasters over two floors`, `giant columns`, `half columns`.
Secession: `windows of three lights`, `segmental windows`, `bent gables`, `slender columns`. Baroque: `stone frames`, `statues in niches`, `crowned heads`, `pairs of windows under one cornice`.
Modern, fifties, later: `windows of four leaves`, `regular window grid`, `window bands`, `stone slabs`, `scraped render`. Offices of 1957 to 1990, also say: `curtain wall of glass and coloured panels`, `vertical ribs`, `concrete grid`, `single windows in plain wall`.
Walls: `salmon brick`, `cream brick`, `brown brick`, `bands of red brick` (brick with plaster strips), `rusticated wall` (joints over the whole wall).
Ground floor: `shops` (only if you see shop windows), `arched shops`, `arcade`, `arched gate`, `flat shop fronts`, `wooden shop front`, `jointed ground floor` (fine grooves), `rusticated ground floor` (deep grooves), `stone clad ground floor`, `rubble stone`, `yellow base`, `red base`, `sooty base`, `light base`.
Edges and roof: `rusticated corners`, `strips at the corners`, `balustrade on the roof`, `gables`, `heavy cornice`, `orange-red tiles`, `slate roof`, `green dome`. Also say: `mansard roof`, `flat roof`, `corner turret`, `set-back top floor`.
Balconies: `iron balconies`, `bowed iron balconies`, `balconies with balusters`, `balcony over the gate`, `two balconies`, `three balconies`, `long balcony`, `long balcony on the second floor`, `continuous balconies`, `many balconies`, `solid parapets`, `solid parapets on all floors`, `round balconies at both ends`, `loggias`, `glazed loggias`, `long pale balconies`.
Bays: `bay windows` (at the ends), `bay window at the middle`, `four bay windows`, `corner bays`, `round bays`.
Frames: `oxblood windows`, `green windows`, `dark brown windows`, `dark windows`, `white frames`, `cream frames`, `ochre frames`, `light grey frames`. State: `sooty`, `nearly black`, `bright`, `pale`, `painted`, `crumbling plaster`, `freshly painted`.

Example lines:

    1536	eB	4	3	arched windows on all floors, balconies with balusters, long balcony, arched shops, rusticated ground floor
    508	mK	7	3	brown brick, bay window at the middle over five floors with stucco, light base, arched shops, mansard roof
    1407	x	-	3	plaque only
