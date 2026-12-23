# Landmarks: sources, method, quality

Made on 22 and 23 December 2026. This page tells where the content of `docs/landmarks.json` and `docs/landmarks.md` comes from, how the step works, and how far the
values can be trusted. Code: `pipeline/landmarks_ref/`.

## What there is

- 106 landmarks. The order asked for about 60. We added more well-known buildings and gave each a rank: A must be excellent, B is a full model, C is
  small or simple.
- 339 dimensions (most from sources, 23 of them estimates), 164 heights read off photographs, 203 colours, 1,232 photographs.
- For each landmark: place, direction of the main front, outline, buildings to be replaced, texts about its look by day and by night, ideas for the skater, and advice
  for the model.
- A division among 14 modellers.

## Sources

| What | Address | Licence | Used for |
|---|---|---|---|
| OpenStreetMap, Budapest extract of BBBike, downloaded on 22 December 2026 | https://download.bbbike.org/osm/bbbike/Budapest/ | ODbL 1.0, (c) OpenStreetMap contributors | outlines, building parts, heights in tags, streets on the plans |
| Wikipedia in Hungarian, English and German, read on 22 December 2026 | 292 articles, addresses with each entry in `docs/landmarks.json` | CC BY-SA 4.0 | years, architects, dimensions. We took facts, not sentences |
| Wikidata | https://query.wikidata.org | CC0 | addresses of the articles |
| Wikimedia Commons | address of every picture in `RAW/ref/landmarks/<key>/photos.json` | different for each picture, see below | photographs to look at while modelling |
| Danube Commission, album of bridges, 2021 | https://www.danubecommission.org/uploads/doc/2021/brucken_ponts_mostov_DE_FR_RU.pdf | not checked. We read numbers from it and do not pass it on | spans, level of the underside of the bridges, drawings of 8 bridges |
| ICESat-2 satellite laser (NASA), through the terrain step | see `docs/sources/terrain.md` | open data, see there | heights of 24 landmarks and road levels on 7 bridges |
| EUBUCCO, open data set of European buildings, through the building step | see `docs/sources/buildings.md` | see there | 6 heights where nothing better was found |

Pages of newspapers and magazines, read on 22 and 23 December 2026. We used only the facts named here.

| Page | Fact |
|---|---|
| welovebudapest.com/toplista/2015/10/02/az-igazi-magaselet-budapest-legmagasabb-epitmenyei/ | heights of the Basilica, SOTE tower, church in Kobanya, St Elizabeth church |
| telex.hu/belfold/2025/12/30/foldmuvelesugyi-miniszterium-kossuth-lajos-ter-magyar-kozlony | delay at the Palace of Justice |
| 444.hu/2026/05/15/magyar-peter-kordont-bontott-a-karmelitanal and welovebudapest.com, 15 May 2026 | state of the Carmelite Monastery |
| infostart.hu/kultura/2018/12/03/meg-fel-sem-epult-... | height of the raised ends of the Ethnography Museum |
| dezeen.com/2022/01/23/house-of-music-budapest-hungary-sou-fujimoto/ and architecturalrecord.com/articles/15828-... | roof and holes of the House of Music |
| hvg.hu/itthon/20061023_felavattak and hvg.hu/kultura/20061024emlekmuavatas | columns and angle of the 1956 memorial |
| welovebudapest.com/cikk/2024/04/17/...kiraly-gyogyfurdo-... | plans for the Kiraly bath |

### Licences of the photographs

The photographs are only for looking at. They are not part of the game and not in the repository. Author, licence and address of each picture are in `photos.json` beside the
pictures. 314 authors.

| Licence | Pictures |
|---|---|
| CC BY-SA 4.0 | 445 |
| CC BY-SA 3.0 | 327 |
| CC0 | 119 |
| CC BY 3.0 | 83 |
| CC BY 2.0 | 67 |
| CC BY 4.0 | 54 |
| CC BY-SA 2.0 | 51 |
| CC BY-SA 2.5, general and Hungarian | 42 |
| public domain | 36 |
| others: CC BY 2.5, CC BY-SA 1.0, GPL, GFDL, "Attribution" | 8 |

## How it works

One command builds everything again: `pipeline/landmarks_ref/run.py`. It needs the city files of the building step and the terrain step.
On 23 December 2026 all its steps ran again without an error, but not in one go: steps 1 to 4 first, then the others after a correction in `laser.py`. The pictures and
articles were already there, so the downloads themselves were not repeated. Together this took about 20 minutes on a busy machine.

1. `osm_features.py` takes from the map everything that can belong to a landmark.
2. `articles.py` reads the Wikipedia articles and puts the sentences with measurements first. We read them and wrote the facts by hand into `facts/`.
3. `drawings.py` cuts the drawings of the bridges out of the album.
4. `photos.py` downloads the chosen photographs, 1280 pixels wide where possible, one at a time with pauses. The choice was made by eye on numbered contact sheets that
   `crawl.py` and `candidates.py` made. It is stored in `selection.json`.
5. `laser.py` collects the laser points that hit a landmark. It gives their height above sea level, and above the ground in front of the main facade.
6. `look.py` reads heights and colours off the photographs. The places where to measure were chosen by eye with a ruler on the picture. They are stored in `measured.txt`
   and `colours.txt`.
7. `build.py` puts all of it together, writes the two files, and draws a contact sheet and a plan for every landmark. `levels.py` gives it the level of the ground on
   the four sides of each landmark.
8. `check.py` compares the result with independent values.

**Heights from photographs.** We took a photograph that shows a front straight on from some distance. The width of the front is known from the map. This gives the scale,
and with it the heights. A thing that stands behind the front comes out too low, a thing in front of it too high.

**Level of the ground.** The modelling kit puts the zero height of a model on the terrain at the middle of the building. This is often not the level of the street. The
terrain comes from satellite radar, and under a large building it still holds a part of the building. So we take the terrain 4 m in front of the main facade, along its
whole width, and use the middle value. The places that finished models have levelled are left out of this. If they were in, a model would read back its own level.

**Direction of the front.** First we took the smallest rectangle round the outline. Then we compared it with the direction of the walls and corrected 39 landmarks by
hand, some of them by up to 29 degrees.

## Measured quality

**Outline against published length.** Six values, middle difference 2.4 percent, largest 7.6 percent. The largest are the depth of the front of the Basilica and the width of the
military amphitheatre. The published values may have been measured at another place.

**Heights from photographs against other values.**

| Landmark | What | Photograph, m | Other, m | Difference | Other source |
|---|---|---|---|---|---|
| Parliament | tip of the dome | 94.7 | 96 | -1 % | Wikipedia |
| Keleti station | corner blocks | 41.5 | 43 | -3 % | Wikipedia |
| Great Market Hall | main gable | 27.7 | 28 | -1 % | Wikipedia |
| Parisi udvar | main cornice | 31.0 | 29 | +7 % | Wikipedia |
| Parisi udvar | towers | 44.8 | 40 | +12 % | Wikipedia |
| Nyugati station | glass gable | 28.8 | 25 | +15 % | Wikipedia |
| Nyugati station | glass gable | 28.8 | 26.2 | +10 % | laser |
| Palace of Justice | cornice | 31.7 | 31.6 | 0 % | laser |
| Technical University | eaves | 24.6 | 25.1 | -2 % | laser |
| Technical University | ridge | 34.4 | 35.1 | -2 % | laser |
| National Archives | eaves | 24.6 | 26.6 | -8 % | laser |
| National Archives | ridge | 34.3 | 35.0 | -2 % | laser |
| Batthyany market | gable | 22.1 | 14.6 | +51 % | laser |
| Ministry of Finance | eaves | 22.8 | 21.5 | +6 % | laser |

The middle difference is 4.8 percent. The largest is 51 percent, at Batthyany market, and the next is 15 percent. We think that the terrain is wrong at Batthyany market
and not the photograph. The laser heights in this table count from the terrain in front of the building, which stands at 108.8 m there. The lowest quarter of the laser
points around the hall lies between 102 and 104 m. Counted from there the gable is 19.6 to 21.5 m high, and the photograph is 3 to 13 percent above that.

Where a height from a photograph is far off, it is too high. The laser does not tell which part of a roof it hit, so eaves were compared with the middle value and ridges
with the highest value. This is a rough comparison. It is also not fully independent, because it uses the terrain of the game.

**Two more checks of the method.** On the photograph of the Basilica the scale was taken from two known heights. The distance of the two towers then comes out as 44 m. The
outline in the map gives about 45 m. For the Inner City church the height of the towers comes out as 54.7 m. The articles say 52 and 56 m.

**Place and frame.** 90 outlines were compared with what the modelling kit makes of the same place and direction. 89 agree within 0.3 m. The other one is the Ethnography
Museum: its outline has two separate halves and the kit returns only one of them.

**Texts against photographs.** In the last hour we put the main photograph of 84 landmarks beside our notes about materials and typical details. 15 entries were wrong,
for example the roof of Sandor Palace, and were corrected. For the bridges, statues and ruins only the notes of three bridges were compared again.

**By eye.** We looked at the plans of 26 landmarks, at the contact sheets while choosing the pictures, and at the place of every colour sample. Colour samples that hit a
window, a tree or a shadow were moved.

## What is weak

- The level of the ground (`ground`, `levels`) is only as good as the terrain of the game, and the terrain was still changing when this was written. Run `laser.py` and
  `build.py` again after the last change of the terrain, and export the models after that.
- On the Pest bank the terrain of 01:47 on 23 December 2026 is wrong. The promenade Dunakorzó goes down to 92.5 m there, 4 m below the river, and is 98 m high in the
  middle of its values. The lowest laser points beside the hotels are at 104 m. So `ground` is too low for the hotels (`promenade_hotels`) and for the Vigado (`vigado`).
- In front of the market hall on Batthyany ter the terrain is about 5 m above the lowest laser points, so `ground` is too high for `batthyany_market`.
- The laser heights above the ground have the same error as `ground`. The laser heights above sea level do not.
- Colours are not corrected for the light. In the shade they are too dark and too blue.
- The height of the towers of St Elizabeth church is open. A city magazine says 76 m. Photographs give 60 to 65 m.
- The fronts of Gul Baba's tomb and of the cave church are estimates.
- Heights with the word "rough" were estimated from doors, storeys or cars, not measured.
- Dimensions marked M are from memory. There is one: the length of the ramp of the National Unity Memorial.
- For the two metro stations and the shoes on the Danube bank there is no height, because almost nothing stands above the ground.
- The texts about light at night and about the state of the building work come from photographs and news. We did not visit the places.
- The points of work in the division are our estimate.
