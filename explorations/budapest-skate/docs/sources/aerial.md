# The city from straight above

Two series of aerial photographs of the Lechner Knowledge Center (Lechner Non-profit Ltd., the Hungarian state body for mapping), loaded by `pipeline/ortho.py` into `RAW/ortho`.

| year | fineness | how it comes | what it is good for |
|---|---|---|---|
| 2016 (summer) | 40 cm for each pixel | packages of 6 x 4 km, `https://inspire.lechnerkozpont.hu/inspire/hvd/ortho2016/manifest.json`; 24 of 1,589 cover the city | colour, covering and form of each roof; what courtyards, gardens and squares are covered with |
| 2025 | 2.5 m for each pixel | map service, `https://inspire.lechnerkozpont.hu/geoservices/orthoimagery_2025/service` | which roofs have changed since 2016, and their colour |

## How the roofs are read

`buildings.py` asks the photographs for the covering, the colour and the form of every roof. Five programs make the answer. They need the outlines and the heights of the houses, and `buildings.py` needs them, so a new city is built twice:

```
python buildings.py first            # forms, coverings and colours are drawn by chance; only once
python ortho.py fetch                # the photographs
python roofs_lean.py                 # where each photograph was taken from, and how the roofs lean in it
python roofs_look.py                 # the pixels of each roof in 2016
python roofs_later.py                # the colour of each roof in 2025
python roofs_seen.py                 # what the pixels mean -> BUILD/roofs_seen.npz
python buildings.py from assemble    # the same houses with their true roofs
```

`buildings.py` stops with this list if the table is missing. It also stops if the table does not know more than 1 % of the houses, because then it was made for another map.
After a change of the map the whole list runs again. After a change of `roofs_read.tsv` or of a rule only the last two are needed.

1. **Where a roof stands** (`roofs_lean.py`, `roofs_look.py`). The ground of the photograph is in its place, but whatever is high leans away from the point above which the aircraft was. A roof 20 m high stands up to 7 m beside its outline in the map.
   The picture of the city is put together from about ninety photographs, and nobody tells their centres or their seams. They were found from the picture itself: the right centre puts the outlines of thousands of houses on edges of the picture at the same time.
   Then each outline is moved a little until it fits best, and what taller neighbours hide is left out.
   Where the outline fits nowhere and the place is green, the house was not built yet in 2016.
2. **What is measured** (`roofs_features.py`). Brightness and tint of the pixels, how much they scatter, the share of each kind of colour, and whether the brightness changes at the ridge as it must when the sun stands in the south east. Leaves and deep shadows are not counted.
   The tint of the photographs is taken out with the help of asphalt, which is grey.
3. **Flat or pitched** (`roofs_seen.py`). Boosted trees learn it from the roofs whose form is in OpenStreetMap. The covering helps: a white roof is hardly ever a pitched one, and a red one is hardly ever flat.
   The form of the next twelve houses of the same style was tried as well. It changed nothing (86.9 % right without it, 86.7 % with it), so it is not used.
4. **Covering.** 740 roofs were read by eye in the photograph. They are in `pipeline/roofs_read.tsv`: 300 drawn by chance and 240 about which a first version of the program was in doubt are for learning, 200 drawn by chance are only for the test. A forest of 500 trees learns from them.
   A roof with two coverings gets the larger one.
5. **Colour.** The mean of the pixels; on a roof with two coverings only of those that have the tint of the covering that was chosen. `roofs_table.py` turns it into the colour of the clean material, see the next section.
6. **Changed since 2016** (`roofs_later.py`). The photograph of 2025 has 2.5 m for each pixel. That is too coarse for a covering but enough for a colour if a dozen pixels lie wholly on the roof. Each roof is compared with the same pixels of 2016 made just as coarse, and with the roofs around it, because the light differs from place to place.
   The two pictures agree badly in brightness, so only great changes can be told. A roof that is now brighter, and whose colour has moved more than two and a half times as far as usual, gets the colour of 2025 and the covering that roofs of this colour have on other houses of this kind. Roofs that became darker are left as they were, because nearly all of them lie in the shadow of a house or a tree in 2025. A house that was not there in 2016 is treated in the same way.
7. **Too small, under trees, or built later.** Such a house takes form, covering and colour of a seen house of the same style and about the same size nearby, drawn by a dice. So the shares of each quarter are those that were seen there, and not those of the whole city.
8. **Tags of the map win**, unless the photograph plainly contradicts them: then it gives the tag less than 5 % and sees at least a hundred pixels and most of the roof. What was overruled is listed in `BUILD/roofs_overruled.tsv`.

### How often it is right

| What | Against | Right |
|---|---|---|
| flat or pitched | 148 roofs read by eye and kept for the test | 84 % in one run of the program, 85 % in the next (the first: 35 of 44 flat ones, 89 of 104 pitched ones) |
| flat or pitched | 15,465 roofs with a tag in the map, each judged by a model that has not seen its square | 94 % |
| kind of slope (gabled, hipped ...) | 9,555 tagged roofs, in the same way | 79 %; where it is sure enough to be used (two thirds) 90 % |
| covering | 180 kept roofs | 92 % have one of the coverings between which the eye could not decide; 66 % the first of them |

The two lines about flat and pitched differ because mappers tag roofs that are easy to see, while the 148 were drawn by chance. The lower number is the one to expect for the city.
What is mixed up most: brown and grey flat roofs of villas that are taken for tiles, slate and grey tiles (they look the same at 0.4 m), and roofs with plants, which look like trees. So the table has hardly any slate and grass.
In the regions of the game 124,869 roofs (92 %) have what the photograph of 2016 shows, 2,124 what the one of 2025 shows, and 8,241 were drawn from their neighbours. 3 % of the roofs have two coverings of different tints.

**Two runs are not quite equal.** One of the things the program looks at is the height of the house, and that height depends a little on the form that the roof got the time before. When `roofs_seen.py` ran again on its own result, 2 % of the roofs changed between flat and pitched, nearly all of them roofs about which it was undecided (likelihood near 0.54).
4 % got another covering, and for 11 % it named another kind of slope, or was sure about one only once. So run it only when the map, the photographs or the readings have changed, and pack everything from `buildings.py` on afterwards. With the same table `buildings.py` always makes the same houses.

## From the colour in the photograph to the colour of the material

The shader of the roofs takes a clean colour and ages it: it lays dust, lichen and patches on it. The photograph shows roofs that are old already. If its colour went into the game as it is, every roof would age twice and would be lit twice.

So the colour goes the way back. The light and the ageing of the game were measured in pictures of the game from straight above at ten in the morning, each place once as it is and once with the bare colour of its surfaces (`debug: 'albedo'` of `tools/shot.mjs`). The 503 houses of twelve places gave:

| | measured | in `roofs_table.py` |
|---|---|---|
| picture of a pitched roof | 1.60 x surface + 0.075 | `LIGHT["slope"]` |
| picture of a flat roof | 2.23 x surface + 0.035 | `LIGHT["flat"]` |
| surface of tiles and slates | 0.55 x clean colour + 0.31 x colour of lichen | `AGED` |
| surface of grey sheet metal | 0.62 x clean colour + 0.080 | `AGED` |
| surface of felt | 0.92 x clean colour | `AGED` |
| surface of concrete, gravel, painted sheet | 0.88 x clean colour | `AGED` |
| asphalt in the game against the carriageways of the whole city in the photograph | 1.19 times as bright | `EXPOSURE` |

All of it in linear light, where 1 is white.

The houses in the distance have a simpler shader (`roofAfar` in `web/src/world/shaders.js`). `pack_far.py` gives it the colour that looks there as the roof looks nearby.

## Licence

Both are CC BY 4.0. The record of the 2016 pictures, read on 28 December 2026
([address](https://inspire.lechnerkozpont.hu/geonetwork/srv/eng/csw?service=CSW&request=GetRecordById&version=2.0.2&outputSchema=http://www.isotc211.org/2005/gmd&elementSetName=full&id=0eb1013a-89e4-444d-bad2-1779155643af)):

> Orthophoto 2016: 0.4 m/pixel EOV full-resolution data and 2.5 m / 12.5 m overview products are published for reuse under CC BY 4.0. Please credit Lechner Knowledge Center and indicate changes. The historical 10-year restriction in previous documentation does not apply to this pilot distribution.

The record of the yearly series says the same for its 2.5 m pictures, and that finer pictures of newer years are not covered.

Credit that the record asks for when something is made from the pictures (it has to stand on the page of credits, with a link to the text of the licence, https://creativecommons.org/licenses/by/4.0/):

> Based on geospatial data provided by Lechner Knowledge Center, modified by [name]. The original source data are licensed under CC BY 4.0.

For [name] write "the makers of Pamacs"; the name of the person who ordered the game stays out unless the person says otherwise.

**A doubt that remains.** The Hungarian act on surveying (Act XLVI of 2012, section 6/A (1)) asks for a permit when state base data are published or shown in public. On the other side stand the plain words of the licence, which allows sharing and changing for any purpose, and EU regulation 2023/138, which wants such pictures to be released under CC BY 4.0 or something freer.
The game shows no part of the pictures. It contains one colour and one kind of covering for each roof, and the kind of ground for each yard.

## Manners

robots.txt allows everything and asks for 10 seconds between two requests; the terms ask for at most two downloads at once. `ortho.py` keeps to one request in 10 seconds.
