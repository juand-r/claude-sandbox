# Well-known buildings of the theatre and synagogue quarter

Scripts: `pipeline/landmarks/<key>.py`. Shared parts: `shared_known_quarter.py` (walls, mouldings), `shared_known_quarter_detail.py` (window frames, leaves, masks, railings, flags) and
`shared_known_quarter_street.py` (parts of the houses beside the theatres), all in `pipeline/landmarks/`.
All shapes were measured by eye or with a fitted camera in photographs. No photograph is in the game or in the repository, and nothing was cut out, copied or traced from one.
Outlines and places: OpenStreetMap (ODbL). Roofs: state aerial photograph of 2016 (0.4 m for each pixel), looked at only.

The seven buildings were built on 28 December 2026 and gone over on 2 January 2027, because they still missed details: window frames, ornament that throws a shadow, railings, figures, colour of the stone.
In the second round four houses beside them got models of their own. The list of what was missing, line by line with the photograph that shows it, is at the end of this document.

## State

| Building | Key | Map pieces it stands for |
|---|---|---|
| Operetta Theatre, Nagymező utca 17 | operetta_theatre | w188329204 (auditorium and stage), w188329198 (house on the street) |
| Orthodox synagogue, Kazinczy utca 29-31 | kazinczy_synagogue | w259153134 |
| Synagogue in Rumbach Sebestyén utca | rumbach_synagogue | w259555819, w259555837 |
| Párizsi Nagyáruház, Andrássy út 39 | parizsi_nagyaruhaz | r20573252 |
| Drechsler palace, Andrássy út 25 | drechsler_palace | r18974 |
| Uránia National Film Theatre, Rákóczi út 21 | urania_theatre | w261802921 |
| Mai Manó house, Nagymező utca 20 | mai_mano_house | w25291053 |
| House of Dávid Löbl, Nagymező utca 26 | lobl_house | w261301468 |
| Thália Theatre, Nagymező utca 22-24 | thalia_theatre | r3508408 |
| Rákóczi út 23, left of the Uránia | rakoczi_23 | w261802933 |
| Bank house by Béla Lajta, Rákóczi út 18, opposite the Uránia | rakoczi_18 | w259308693 |
| Church of Saint Teréz | left out, no time | w25215160 (part 0) |
| Madách theatre, Erzsébet körút 29-33 | left out, no time | r20144871 |
| Hotel Memories Budapest, Wesselényi utca 4 | left out, no photograph of the front looked at | r3479355 |

To change one: `python landmarks/<key>.py` in `pipeline`, then `python pack_landmarks.py <key>`. The four houses of the second round replace houses of the map, so the regions 1,0 and 1,-1 must be packed
again when one of them is added or taken away. For the three that are left out no script exists yet.

@@SIZES@@

What is known for the three that are left out (metres of the game: x east, second number north):

- Church of Saint Teréz: middle at (1696.8, 483.1), eave of the map 13.3 m, built 1811 by the map. Photographs: Commons category "Saint Teresa of Ávila Church in Budapest".
- Madách theatre: middle at (2136.8, 378.3), eave of the map 17.9 m. Three houses with fronts of their own: number 29 is the Pálffy house of 1892, 31 the new wing of 1953, 33 the north wing of 1897.
- Hotel Memories Budapest: middle at (1495.3, -151.4), eave of the map 22.6 m.

A rule for the baked light: the light is kept in the corners of the faces. If the corners of a large plain wall lie behind frames, mouldings or corner stones, they see no sky, and the dark runs
across the wall in streaks and wedges, most of all at dusk. The preview of the kit does not show this fault, the real renderer does. The cure is `plain_wall()` in `shared_known_quarter.py`: the plain
wall ends 6 cm outside every raised part. (A first attempt let the wall end 3 cm under the frames. That was worse.) It is used in the Uránia, in the brick storeys of the Drechsler palace and behind the
letters of the synagogue in Kazinczy utca.

The second round found two more cures. `calm_wall()` in `shared_known_quarter_detail.py` cuts the plain wall into strips at the height of ledges, so that the dark under a ledge stays in its own strip; and each
window with its frame is a piece of wall of its own. And a large pane needs to be divided into fields: one single face gets one light at night, and the dark of its corners runs across all of it.

@@STREAKS@@

## Operetta Theatre

- Shape of the front measured in one photograph of the whole front with a fitted camera, errors 1 to 7 pixels of 960.
- The ground floor of the right range is as it is since about 2018: dark pink plaster, three cream arches. The red awnings and the glass dome of the photographs of 2015 and 2016 are gone.
- The name of the theatre over the doors and on the arch of the gable and the name of the café hang in the layer of signs (`pipeline/places_own.json`, part "landmarks"). The words on the arch follow its curve (`"arch": 5.2`).
- In relief since the second round: wooden frames with their posts, the woman with the lyre, the canopy with its palmettes and fan of ribs, shields with the monogram, masks, garlands, capitals with leaves, consoles, the
  portal with lanterns and poster cases. Two flags and two tall prints without words hang on the piers, as in the photographs of 2018 to 2020.
- Left out: the fruit garlands on both sides of the letters in the gable. The tall consoles under the cornice are hardly seen from the street.
- Guessed: heights behind the front house. The aerial photograph leans by 0.18 m for each metre of height (measured at the cornice of the street house, 15.7 m). That gives about 20 m for the stage house,
  16.5 m for the ring roof and 12 m for the low flat parts. No laser point hits the building.

| Photograph (Wikimedia Commons) | Taken | Maker | Licence | Used for |
|---|---|---|---|---|
| Operett Theater - Budapest, 2015.03.23.JPG | 23 March 2015 | Elekes Andor | CC BY-SA 4.0 | measuring the whole front |
| Budapest - Budapesti Operettszínház.jpg | 14 August 2020 | Fred Romero | CC BY 2.0 | newest state, colours, ground floor |
| Operettszinhaz-2019.jpg | 27 January 2019 | AnnElliot | CC BY-SA 4.0 | entrance, canopy, gable |
| Operettszínház, kávézó, 2018 Terézváros.jpg | September 2018 | Globetrotter19 | CC BY-SA 3.0 | ground floor on the right |
| Woman with harp by Károly Antal, 2016; Budapest Operetta Theater, facade detail, 2016 | 2016 | Globetrotter19 | CC BY-SA 3.0 | statue, ornament |
| Vue sur le Budapesti Operettszínház de nuit v1.jpg | 24 April 2014 | LoreleiXScorpio | CC BY-SA 3.0 | floodlight: warm white |

## Orthodox synagogue in Kazinczy utca

- Measured with three fitted cameras that share all heights (photographs "(4)" of 2017, "Kazinczy Street Synagogue.jpg" of 2025, "Eingang" of 2024), errors 1 to 8 pixels of 960.
- The front is 23.7 m wide by the photographs and the aerial photograph, not 20.3 m as in the map. The wings stand on the street line of the map.
- The frieze carries the verse Genesis 28:17 in Hebrew letters, as on the building.
- The tall brick bay to the left of the front stands on the map piece of the neighbour, Dob utca 31 (w259153145), who stays as he is. The bay stands 0.34 m before his wall and covers 3.6 m of it. It was measured with a
  fourth camera (photograph "(3)", errors 1 to 9 pixels; the rail of the balcony, 1.05 m high, gives the scale). `places_own.json` keeps the cornice of the neighbour flat and his wall without balconies, so that
  nothing of him sticks through the bay.
- In relief since the second round: the crest of half circles, the frieze with letters and rosettes, ribbed arches on thick columns, leaded glass with borders, the tablets with the vase and the lantern below, the gate of
  studded steel, urns and rolls on the curved walls, travertine in blocks of different tone, brick of several tones.
- Guessed: the slope of the roof (eave 19 m, ridge 22 m) and the walls to the courtyards. The photograph of the back shows yellow plaster and tall arched windows.

| Photograph (Wikimedia Commons) | Taken | Maker | Licence | Used for |
|---|---|---|---|---|
| Budapest - Sasz-Chevra ortodox nagyzsinagóga (4).jpg | 12 August 2017 | Fred Romero | CC BY 2.0 | measuring the front |
| Kazinczy Street Synagogue.jpg | 16 July 2025 | Derbrauni | CC BY 4.0 | measuring from the street, left wing |
| Eingang, Kazinczystrasse Synagoge, 2024 Erzsébetváros.jpg | June 2024 | Globetrotter19 | CC BY-SA 4.0 | measuring the portal |
| Kazinczystrasse Synagoge, SW / Mitte / Detail / Zehn Gebote, 2024; Fenster / Bogenfenster, 2024 | June 2024 | Globetrotter19 | CC BY-SA 4.0 | tablets, frieze, windows |
| Kazinczy Street Synagogue from Budapest (2025-07-03).jpg | 3 July 2025 | A.Donaire2005 | CC BY-SA 4.0 | colours |
| Budapest - Sasz-Chevra ortodox nagyzsinagóga (2), (3), plain and (26688428899).jpg | August 2017 | Fred Romero | CC BY 2.0 | wings, right bay |
| Kazinczy Street Synagogue, backside. - 2015 Budapest.jpg | 2015 | Globetrotter19 | CC BY-SA 3.0 | back |

## Synagogue in Rumbach Sebestyén utca

- Measured with three fitted cameras that share all heights (photographs "Synagoge Rumbach utca 02" and "Rumbach utcai zsinagóga1" of 2025, "Rumbach Street Synagogue from Budapest" of 2025):
  60 points, errors mostly 0 to 3 pixels of 960, up to 7. The heights are good to about 4 %.
- The map gives a front of 39.0 m, the photographs 36 m. The model fills the map. So the windows of the wings stand a little further apart and the piers at the ends are wider than in reality.
- The striped brick, the small crosses and the bands are patterns of the kit in colours chosen by eye.
- Guessed: the walls of the hall and of the courtyard. The heights of the hall (18.5, 25 and 28.5 m) come from the lean of the aerial photograph.
- Only the lanterns of the porch shine at night. No photograph at night was found.
- In relief since the second round: voussoirs and ropes of the arches, pleated cornice, pierced parapets, capitals of the porch, net of stars between the storeys, painted window frames with their posts.

| Photograph (Wikimedia Commons) | Taken | Maker | Licence | Used for |
|---|---|---|---|---|
| Synagoge Rumbach utca 01 to 05.jpg | 16 July 2025 | Derbrauni | CC BY 4.0 | measuring the front (02), details |
| Rumbach Street Synagogue from Budapest (2025-07-03).jpg | 3 July 2025 | A.Donaire2005 | CC BY-SA 4.0 | measuring |
| Rumbach utcai zsinagóga1 to 5.jpg | 13 and 15 June 2025 | 12akd | CC0 | measuring from the street (1), porch, wings |
| Budapest Synagoge Rumbach utca 723.jpg | 15 December 2015 | GFreihalter | CC BY-SA 3.0 | shape of the towers |
| Rumbach St Synagogue Pest Hungary.jpg | 7 October 2010 | Emmanuel Dyan | CC BY 2.0 | shape of the towers |

## Párizsi Nagyáruház

- Measured with two fitted cameras (street photograph of 2021 and the photograph from the house opposite of 2023): errors 0 to 4 pixels of 960, one 7.
- The words PARISI = NAGY = ÁRUHÁZ in the gable belong to the monument (stone letters) and are made. The packed signs may hold the same name once more: leave one of the two out.
- The eaves of the neighbours, Andrássy út 37 and 41, are at 21.8 and 22.0 m in the photograph of 2023. The map knows only their four storeys, from which the game made 18.5 m. The heights are in `buildings_byhand.py`
  now and count as soon as the houses of the city are made again (`buildings.py from assemble`).
- In the second round: frames of bronze and oak, lower storeys of rough blocks, the smith and the woman beside the clock, the balcony with its slabs, glazed tiles, showcases and lamps of the ground floor, the railing with
  plants and rods on the roof. The great window is divided into fields, each with a light of its own, because the hall behind it is lit in parts.
- Guessed: everything behind the front house, and most of the back front in Paulay Ede utca (one photograph of its reliefs).

| Photograph (Wikimedia Commons) | Taken | Maker | Licence | Used for |
|---|---|---|---|---|
| Andrássy Straße 39, Fassade, 2021 Terézváros.jpg | April 2021 | Globetrotter19 | CC BY-SA 3.0 | measuring the front |
| Andrássy Straße 39 von Andrássy Straße 36, 2023 Terézváros.jpg | 13 May 2023 | Globetrotter19 | CC BY-SA 3.0 | measuring the upper part and the roof |
| Andrássy Straße 39, 2021; Balustrade und Tier; Statuen; Uhr | April 2021 | Globetrotter19 | CC BY-SA 3.0 | gable, figures, clock |
| Párizsi Nagy Áruház 2023-ban1 to 3.jpg | 4 March 2023 | 12akd | CC BY-SA 4.0 | ground floor, newest state |
| Budapest - Párisi Nagyáruház (37703806914).jpg | 7 August 2017 | Fred Romero | CC BY 2.0 | colours |
| Reliefs on Paulay Ede 54 - DSCN3981.jpg | 23 May 2009 | Yoav Dothan | public domain | back front |

## Drechsler palace

- Measured with one fitted camera (photograph from the terrace of the Opera, 2025). The two planes of the front have four corners in the map, so the scale is absolute: errors 1 to 4 pixels of 960, one 7.
- Brick and stone are the cleaned colours since the restoration (hotel). The signs of the hotel and of the restaurant come from the map.
- In the second round: dormers with volutes and obelisks, balustrade, crest, lanterns of the turrets in two stages, dark bronze frames, the tall loggia with its balcony, piers with half columns and bands of leaves.
- Guessed: the fronts in Hajós utca, Dalszínház utca and Paulay Ede utca. They have the storeys, windows and strings of the front, but the number and order of the windows is free. Also guessed: the courtyards,
  the depth of the roofs and the two steep roofs at the back corners. The aerial photograph of 2016 is older than the restoration.

| Photograph (Wikimedia Commons) | Taken | Maker | Licence | Used for |
|---|---|---|---|---|
| Budapest, Drechsler-palota.jpg | 13 August 2025 | Christo | CC0 | measuring the front |
| Budapest, Drechsler-palota, 10, 11, 12.jpg | 13 August 2025 | Christo | CC0 | porch, balcony, colours |
| Drechsler Palace.jpg | 28 July 2023 | Salome mi | CC BY-SA 4.0 | left wing, porch from the side |
| Andrássy Straße 25, 2021 Terézváros.jpg | April 2021 | Globetrotter19 | CC BY-SA 3.0 | wings |
| Budapest - Drechsler-palota (38386823532), (38408991266), (38408986996).jpg | August 2017 | Fred Romero | CC BY 2.0 | roofs, small gables |
| Former Ballet Institute, Drexler Palace, triangle shaped balcony, 2016 Terezvaros.jpg | 2016 | Globetrotter19 | CC BY-SA 3.0 | small balcony |

## Uránia National Film Theatre

- Measured with one fitted camera in one nearly frontal photograph. The width of the map piece (27.0 m) gives the scale. Errors 1 to 3 pixels of 960, two points 5 and 6. The cornice is at 25.0 m, the attic ends at 26.7 m.
- The camera also gives the eaves of the neighbours: about 18.2 m for Rákóczi út 23 (18.5 in the game) and about 24 m for Rákóczi út 19 (21.6 in the game when this was written).
- The two lines of letters on the front (name of the cinema, name of the university) hang in the layer of signs. Posters and banners are left out, the cases for posters are plain. The national flag hangs on the second floor.
- In the second round: red frames, red doors with patterned glass, blue half columns with gold rings, pierced balcony on consoles, lobed arches with bands of ornament, small figures in relief, two rows of arches under the
  cornice, palmettes on the attic. The colours follow the photograph of 2025.
- Guessed: everything behind the front. The aerial photograph of 2016 shows flat pale roofs round a courtyard of about 7 x 7 m. They are made, the windows of the courtyard are free.

| Photograph (Wikimedia Commons) | Taken | Maker | Licence | Used for |
|---|---|---|---|---|
| The 1890s Uránia Cinema, Rákóczy út 21.jpg | published 26 January 2020, the banner is the one of September 2013 | Backofbourke99 | public domain | measuring the front |
| Uránia mozi1.JPG | 30 September 2013 | Thaler | CC BY-SA 3.0 | colours, ground floor |
| Uránia mozi.JPG | 16 September 2013 | MarlaSinger7 | CC BY-SA 3.0 | upper storeys, roof edge |
| Uránia mozi, Budapest.jpg | 20 April 2013 | Varius | CC BY-SA 3.0 | general look |
| Budapest Urania.jpg | 15 July 2010 | Andrzej Otrębski | CC BY-SA 3.0 | arches from below, ground floor |

| Budapest, Uránia.jpg | 30 May 2025 | Christo | CC0 | newest state, red frames, reliefs, letters, the neighbours on both sides |

## Mai Manó house

- Measured with one fitted camera in one photograph of 2016. The width of the map piece (14.0 m) gives the scale. Errors mostly 1 to 4 pixels of 960, three points 8 to 12: the front is not quite symmetrical, the model is.
- The ground floor is hidden in that photograph. It was built after two others (portal 2016, whole front 2017), and its heights are good to about 0.3 m only.
- In the second round: rosy brown stone with joints and soot, glazed ceramic frames with garlands and a mask, dark green tiles of different tone, door of wrought iron, the green iron bay, niches with bronze groups and
  coloured columns, blue frieze with gold garlands, dormers, the glass roof of the studio. The white cloth on the balcony with the name of the house hangs in the layer of signs.
- The top is narrower than the house: the third floor is 11.3 m wide and stands 1.6 m behind the front, between two terraces.
- The painted walls of the third floor carry red and blue fields of colour. The paintings are not copied. The bronze figures are simple shapes without likeness.
- Guessed: everything behind the front house. A courtyard with a glass roof at 4.6 m (laser: 3.3 to 4.7 m) and a back house of 15 m are made.

| Photograph (Wikimedia Commons) | Taken | Maker | Licence | Used for |
|---|---|---|---|---|
| Mano Mai House, Nagymezo Street, 2016 Terezvaros.jpg | 2016 | Globetrotter19 | CC BY-SA 3.0 | measuring the front from the first floor up |
| Budapest - Mai Manó Ház (38386826252).jpg | 7 August 2017 | Fred Romero | CC BY 2.0 | ground floor, colours in the sun |
| Budapest - Mai Manó Ház (26641777909).jpg | 7 August 2017 | Fred Romero | CC BY 2.0 | glass bay, side bays |
| Hungarian House of Photography, portal, 2016 Terezvaros.jpg | 2016 | Globetrotter19 | CC BY-SA 3.0 | door, tiles, ceramic frames |

## The four houses beside them

Which houses got a model: those that stand in the same view as one of the seven, and whose look the rules for houses cannot give (giant pilasters with fluting, white stucco on red brick, a theatre under flats, carved
terracotta between the windows). Simple at the back, exact at the front. Names of shops and theatres hang in the layer of signs.

**House of Dávid Löbl, Nagymező utca 26** (lobl_house), opposite the Operetta. Red brick with white stucco, five axes, 1899 (year in the title of the photograph). Measured with one camera fitted to eleven pairs of points left and
right of the axis, errors 0 to 3 pixels of 1280; the width of 13.72 m comes from the map. Guessed: depth of the ornament, what lies behind the sun blinds, the whole back.

**Thália Theatre, Nagymező utca 22-24** (thalia_theatre), opposite the Operetta. Two high storeys of dark green marble with a round canopy, over them flats with bays and loggias, two small towers with gables. Measured in a
photograph of 2017 from twelve pairs of points; scale from two heights that the photograph of number 26 shows too. Heights are good to about 0.3 m, places along the front to 0.1 m. Guessed: depth of bays, loggias and cornice,
the whole back. The year 1913 is from general knowledge and was not looked up.

**Rákóczi út 23** (rakoczi_23), left of the Uránia. Eight fluted white pilasters before a dark brown wall, an ochre top storey, and on the roof the iron frame of an old neon sign with the outline of a bottle and the letters
S Z T Á R. The camera of the photograph of 2016 was fitted to eleven points of the Uránia, whose size is known, so the house is measured with its neighbour as the ruler (errors 1 to 7 pixels of 1280). Guessed: the ground floor behind the
blind, the whole back.

**Bank house by Béla Lajta, Rákóczi út 18** (rakoczi_18, 1912), opposite the Uránia. Base of glass with blue bands between pillars of pinkish stone, four storeys of brick with carved terracotta plates, a pleated white parapet, a
pink attic. Two photographs with cameras fitted on their own: places along the front from the frontal one of 2023 (errors 1 to 6 pixels of 1581), heights from the oblique one of 2017. Check of the scale: a course of brick with
its joint comes out as 7.4 to 7.5 cm, the usual size. The house is 32 m high with storeys of 4.0 m; the map had four storeys and an eave of 19 m. Guessed: the side street beyond its first 12 m, the back.

| Photograph (Wikimedia Commons) | Taken | Maker | Licence | Used for |
|---|---|---|---|---|
| Dávid Löbl building (1899), 2018 Terézváros.jpg | September 2018 | Globetrotter19 | CC BY-SA 3.0 | measuring number 26, colours |
| Budapest - Thália Színház (38386824932).jpg | 7 August 2017 | Fred Romero | CC BY 2.0 | measuring the Thália |
| Rákóczi út - Uránia Ékszerház - panoramio.jpg | 21 June 2016 | Mister No | CC BY 3.0 | measuring Rákóczi út 23 |
| Budapest (37595302475).jpg | 8 August 2017 | Fred Romero | CC BY 2.0 | axes and roof sign of Rákóczi út 23 |
| Budapest, Uránia.jpg | 30 May 2025 | Christo | CC0 | Rákóczi út 23 as it is today |
| Rákóczi út épület182.jpg | 8 April 2023 | 12akd | CC BY-SA 4.0 | measuring the front of the bank house |
| Lajta Budapest-Erzsébetvárosi Bank.jpg | 12 June 2017 | Fransvannes | CC BY-SA 4.0 | heights of the bank house and of Rákóczi út 16 |
| Budapest - Erzsébetvárosi Banknak (38407501812).jpg | 8 August 2017 | Fred Romero | CC BY 2.0 | attic and side of the bank house, Rákóczi út 16 and 20 |

## Neighbours that the rules for houses show

Described in `docs/facades.json`, part `landmark_facades`, each with its photograph: Nagymező utca 18 and 28, Mozsár utca 1, Andrássy út 23, 27, 32, 37 and 41, Rumbach Sebestyén utca 9 and 15/b, Dob utca 31 and 35, Kazinczy utca 23-27,
Rákóczi út 16 and 20. Rákóczi út 19, right of the Uránia, was already among the houses read from photographs.

Heights measured with a landmark as the ruler, in `pipeline/buildings_byhand.py` (they count when the houses of the city are made again):

| House | Eave measured | Eave in the game on 2 January 2027 | Measured beside |
|---|---|---|---|
| Andrássy út 37 | 21.8 m | 18.5 m | Párizsi Nagyáruház, photograph of 2023 |
| Andrássy út 41 | 22.0 m | 18.5 m | the same |
| Rákóczi út 19 | about 24 m | 21.6 m | Uránia |
| Rákóczi út 16 | 25.7 m, seven storeys and a top floor set back | 21.6 m, five storeys | bank house |
| Rumbach Sebestyén utca 9 | 13.1 m, three storeys | 19.1 m, four storeys | synagogue, photograph of 2025 |

Not looked up, because no photograph of them was at hand: Nagymező utca 30, Mozsár utca 2, Kazinczy utca 30 to 34, Dob utca 29, Rumbach Sebestyén utca 10/A, 12 and 14, Rákóczi út 22 and 24. They keep the look that the
rules give them.

| Photograph (Wikimedia Commons) | Taken | Maker | Licence |
|---|---|---|---|
| Nagymező Straße 18, O / NO / S, 2021 Terézváros.jpg | April 2021 | Globetrotter19 | CC BY-SA 3.0 |
| Andrássy Straße 23 / 27 / 37 / 41, Fassade, 2021 Terézváros.jpg; Andrássy Straße 32, S and SW, 2021 | April 2021 | Globetrotter19 | CC BY-SA 3.0 |
| Polish Institute, Haggenmacher building, Nagymező street side, 2018 Terézváros.jpg | September 2018 | Globetrotter19 | CC BY-SA 3.0 |
| Operettszinhaz-2019.jpg (Mozsár utca 1 at its left edge) | 27 January 2019 | AnnElliot | CC BY-SA 4.0 |
| Synagoge Rumbach utca 01.jpg | 16 July 2025 | Derbrauni | CC BY 4.0 |
| Budapest - Sasz-Chevra ortodox nagyzsinagóga (2).jpg | 12 August 2017 | Fred Romero | CC BY 2.0 |
| Budapest - Orthodox izraelita hitközség lakóháza (38408975596).jpg | 8 August 2017 | Fred Romero | CC BY 2.0 |
| Mátyás király (Mayer Ede. 1902), Rákóczi út 19., 2017-08-08 Budapest (24567708948).jpg | 8 August 2017 | Fred Romero | CC BY 2.0 |

## Years and architects

Looked up on 28 December 2026.

| Building | Year in the model | Source |
|---|---|---|
| Rumbach synagogue | 1872, Otto Wagner | [Wikipedia (en)](https://en.wikipedia.org/wiki/Rumbach_Street_Synagogue): built 1869 to 1872. The Hungarian article says 1870 to 1873 |
| Párizsi Nagyáruház | 1911, Zsigmond Sziklai | [hvg.hu](https://hvg.hu/kultura/20110411_szaz_eves_parisi_nagy_aruhaz): opened in March 1911. The casino that was rebuilt was by Gusztáv Petschacher |
| Drechsler palace | 1886, Ödön Lechner and Gyula Pártos | [Wikipedia, Gyula Pártos](https://en.wikipedia.org/wiki/Gyula_P%C3%A1rtos): 1883 to 1886. Other pages say 1882 to 1884 |
| Uránia | 1896, Henrik Schmahl | [urania-nf.hu](https://urania-nf.hu/en/history) (mid 1890s), [Wikipedia (en)](https://en.wikipedia.org/wiki/Urania_National_Film_Theatre) |
| Mai Manó house | 1894, Rezső Nay | [welovebudapest.com](https://welovebudapest.com/cikk/2016/12/05/epitette-mano-es-muki-a-mai-mano-haz-tortenete), [fszek.hu](https://fszek.hu/en/Entities/110/0601anzix-mai-mano): permit 1893, moved in July 1894. A second architect, Strausz, has different first names in the sources and is not in the model |
