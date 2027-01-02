# Sources of the landmarks of Buda (round 6)

Photographs were looked at and measured; nothing of them is in the game. All are on Wikimedia Commons. Outlines and ids come from OpenStreetMap, ground heights from the terrain of the game,
roof plans from the aerial photograph of 2016. Heights come from cameras that were solved from known corners of the outline (scripts are not kept; the numbers stand at the head of each model script).

## State on 2 January 2027

Twelve models are finished: the nine of the first round, whose details were compared once more with the newest photographs, and three neighbours that the rules for houses cannot show: the former army headquarters on Dísz tér,
the Buda Vigadó on Corvin tér and the house of the Red Hedgehog on Hess András tér. Seventeen other neighbours have an entry of their own in `docs/facades.json`, list `landmark_facades`; their photographs are listed at the end.

What was added to the nine models in the second look:

- Hotel: windows of the old front with one pane in a brown frame and green curtains, brackets and leaf scrolls at the main cornice, capitals with rolled ends, hoods with head and shell, two boys with a fruit basket and hung cloth on the attic
  (true heights 1.25 and 1.75 m), rubble, brick patches and the relief of King Matthias at the tower, flat entrance roof of 2024. The letters on that roof are in `pipeline/places_own.json`, because names of today are no part of a model.
- Old Town Hall: white casements with six panes, stone frames with ears, Pallas Athene with spear and shield.
- Capuchin church: pointed Turkish doors, rubble at the foot of the wall, Saint Elisabeth in the gable, louvres.
- Saint Francis' Wounds: arms of the order between two angels, keystones, louvres, seams of the helmet.
- Tabán church: gable that rolls up at both ends, cornice that steps forward over the pillars, onion and lantern of the helmet in their true outline.
- Krisztina church: Saint Stephen and Saint Ladislaus with crown, sword and mace, patched helmet, grey clock faces, yellow of 2023 with reddish patches at the foot.
- Palace of Archduke Joseph: white casements, fine joints over the whole wall, tower tops with shell and scrolls, rows of brackets.
- Red Cross: green window frames and blinds, gables with wreath, shells in the ledges, lead edges, both flags at the door.
- Franciscans: dark stone capitals and hoods, parapets pierced with rings, rays and cloud in the gable, broken gable round Mary, green and dark helmets.

The cameras solved from the photographs are in `docs/sources/known_buda_cameras.json`. What is left to do is in `docs/handover/reports/round6b_known_buda.txt`.

Known faults:

- Figures of saints and kings are the standing figures of the kit, not portraits of the real ones; shields and stucco are simplified.
- Red Cross: the small brackets round the feet of the domes and the spikes along their ribs are missing (photograph 04); the lion masks stand only at the two front ribs of each dome.
- Hotel, river side: in the city packed on 2 January 2027 the ground below the bays lies at 166.8 m, a metre lower than before, and the bays end 3.3 m above it. After the photographs the real ground is about one metre lower still. The court with the ruins is closed.
- Parts that no photograph shows are guessed; the head of each script and the lines below name them.
- Museum of Military History, Kapisztrán tér 2-4 (`w315142849`): photographs are loaded, no model. The Holy Trinity column needs none: `pipeline/landmarks/finance_ministry.py` builds it.

## Hotel on Hess András tér with the tower of Saint Nicholas and the ruins of the Dominican church

Script `pipeline/landmarks/hilton_budapest.py`. State: finished.

Built 1974 to 1977 by Béla Pintér behind the front of the Jesuit college. Measured with photographs 01, 02, 03 and 14, whose focal lengths are known. Photograph 01 of `hilton_front` (2024) shows the flat entrance roof of today.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 | Hotel Hilton Budapest. Western facade.jpg | 2011 | Dezidor | CC BY 3.0 |
| 02 | Hilton Budapest hotel - panoramio.jpg | 20 March 2012 | ktanaka | CC BY 3.0 |
| 03 | Hotel Hilton Budapest from SE.jpg | 2011 | Dezidor | CC BY 3.0 |
| 04 | Boldog XI. Ince pápa Straße, Hilton Hotel, 2022 Budapest (2).jpg | 15 May 2022 | Globetrotter19 | CC BY-SA 3.0 |
| 05 | Boldog XI. Ince pápa Straße, Hilton Hotel, 2022 Budapest.jpg | 15 May 2022 | Globetrotter19 | CC BY-SA 3.0 |
| 09 | Medieval Church Remains (Dominican yard) Monument. Budapest Hilton (rear view) Buda Castle Quarter, Budapest.JPG | 2015 | Globetrotter19 | CC BY-SA 3.0 |
| 10 | Medieval Church Remains (Dominican yard) Monument. Budapest Hilton from East, Buda Castle Quarter, Budapest.JPG | 2015 | Globetrotter19 | CC BY-SA 3.0 |
| 13 | Budapest, Ipari Anyaghivatal, kilátás, 41.jpg | 6 August 2023 | Random photos 1989 | CC BY-SA 4.0 |
| 14 | Budapest wieza klasztoru sw Mikolaja.jpg | 26 August 2016 | Andrzej Otrębski | CC BY-SA 4.0 |
| 16 | Buda Dominican Church.jpg | 1996 | Elisa.rolle | CC BY-SA 4.0 |
| 17 | Fidesz rally 20260411 191517 HDR.jpg | 11 April 2026 | Vauia Rex | CC0 |
| 21 | Roof decoration of the Hilton Budapest hotel. Sculptures. - András Hess Square. Castle District, Budapest.JPG | 2015 | Globetrotter19 | CC BY-SA 3.0 |
| 22 | Fisherman's Bastion, Matthias Church, Hilton Budapest-2.jpg | 23 September 2026 | Yair-haklai | CC BY-SA 4.0 |
| 01 | Budapest, Hilton-Hotel an tower of the Matthias Church.jpg | 26 October 2024 | Dguendel | CC BY 4.0 |

## Former Capuchin church, Fő utca 32

Script `pipeline/landmarks/capuchin_church.py`. State: finished.

Heights from photograph 07 (focal length known), side and tower from 03, front from 04.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 03 | BudaiKapucinusFotoThalerTamas.jpg | 9 January 2009 | Thaler Tamas | CC BY-SA 4.0 |
| 04 | BudaiKapucinusFotoThalerTamas13.jpg | 25 February 2004 | Thaler Tamas | CC BY-SA 4.0 |
| 06 | Former Capuchin church. North facade. - Corvin Square, Víziváros, Budapest.JPG | 2015 | Globetrotter19 | CC BY-SA 3.0 |
| 07 | Snowy Capuchin church. - Corvin Square, Víziváros, Budapest.JPG | January 2016 | Globetrotter19 | CC BY-SA 3.0 |

## Old Town Hall of Buda, Szentháromság utca 2

Script `pipeline/landmarks/old_town_hall.py`. State: finished.

Heights from photograph 02 of 2009 (camera solved with both fronts and the far corner at Úri utca); colours, orange roof and dark turret from 03 of 2023, after the restoration. Years from the plaque in 01.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 | Műemlék az egykori budai városháza több középkori lakó és kereskedőház maradványain a 18. sz. elején épült. 1741-42-ben emeletessé bővítették, lépcsőháza 1771-72-ből származik.jpg | 31 March 2018 | Spudgun67 | CC BY-SA 4.0 |
| 02 | Old Town Hall, Buda, Budapest 01-2009 - panoramio - adirricor (5).jpg | 4 January 2009 | adirricor | CC BY 3.0 |
| 03 | 20230421.Ansichten von Budapest.-016.jpg | 21 April 2023 | Bybbisch94, Christian Gebhardt | CC BY-SA 4.0 |
| 04 | 20230421.Ansichten von Budapest.-015.jpg | 21 April 2023 | Bybbisch94, Christian Gebhardt | CC BY-SA 4.0 |

## Church of Saint Francis' Wounds, Fő utca 43

Script `pipeline/landmarks/saint_francis_wounds.py`. State: finished.

Heights from 05 and 06 (full frames with known focal length), checked with the far view 08; lower part of the front from 01; colours of today from 01 to 04.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 | Budapest, felsővízivárosi Erzsébet-apácák temploma 2021 01.jpg | 1 November 2021 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| 02 | Budapest, felsővízivárosi Erzsébet-apácák temploma 2021 02.jpg | 1 November 2021 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| 03 | Budapest, felsővízivárosi Erzsébet-apácák temploma 2021 03.jpg | 1 November 2021 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| 04 | Budapest, felsővízivárosi Erzsébet-apácák temploma 2021 04.jpg | 1 November 2021 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| 05 | Facade upper part. Church of Saint Francis. - Budapest.JPG | 2015 | Globetrotter19 | CC BY-SA 3.0 |
| 06 | Single or south tower (1741). Church of Saint Francis. - Budapest.JPG | 2015 | Globetrotter19 | CC BY-SA 3.0 |
| 08 | Budapest, Batthyány tér..JPG | 2014 | Globetrotter19 | CC BY-SA 4.0 |

## Church of Saint Catherine in the Tabán, Attila út 11

Script `pipeline/landmarks/taban_church.py`. State: finished.

Heights from 01 and 02 (solved together), helmet from 09 and 07, long side from 06 and 07. Height of the foot of the wall fitted by eye, so that all heights may be off by half a metre.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 | Budapest, tabáni római katolikus plébániatemplom 2023 01.jpg | 7 May 2023 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| 02 | Budapest, tabáni római katolikus plébániatemplom 2021 01.jpg | 21 September 2021 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| 05 | Saint Catherine Church (Tabán) front side.jpg | 9 May 2016 | Akela | CC BY-SA 4.0 |
| 06 | Saint Catherine Church (Tabán) view from northwest.jpg | 9 May 2016 | Akela | CC BY-SA 4.0 |
| 07 | Saint Catherine Church (Tabán) view from south.jpg | 9 May 2016 | Akela | CC BY-SA 4.0 |
| 09 | Saint Catherine Church from Gellért Hill, 2016 Budapest.jpg | 2015 | Globetrotter19 | CC BY-SA 3.0 |

## Church of Our Lady of the Snow, Krisztina tér

Script `pipeline/landmarks/krisztina_church.py`. State: finished.

Heights from 08 (straight on, focal length known) and 02, checked with the laser scan; long side from 01 and 02, choir from 12, helmet from 11.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 | Budapest, krisztinavárosi templom 2023 01.jpg | 7 May 2023 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| 02 | Budapest, krisztinavárosi templom 2023 02.jpg | 7 May 2023 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| 03 | Budapest, krisztinavárosi templom 2023 03.jpg | 7 May 2023 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| 08 | Church of Krisztinaváros main front.jpg | 22 June 2017 | Akela | CC BY-SA 4.0 |
| 10 | Snow covered roofs and listed buildings in Krisztinaváros, 2016 Budapest.jpg | January 2016 | Globetrotter19 | CC BY-SA 3.0 |
| 11 | Our Lady of the Snow church, clock tower in Krisztina Square, 2016 Budapest.jpg | 2016 | Globetrotter19 | CC BY-SA 3.0 |
| 12 | Church of Krisztinaváros 20160531 001.jpg | 31 May 2016 | Akela | CC BY-SA 4.0 |

## Palace of Archduke Joseph, Szent György tér

Script `pipeline/landmarks/archduke_joseph_palace.py`. State: finished.

Front from 02, north-west side from 03 (both 17 April 2026, focal length known); 06 of May 2025 shows the same shell still behind scaffolding. Back, south-east side and wing are guessed.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 | Várnegyed 2026 (5).jpg | 17 April 2026 | Elekes Andor | CC BY 4.0 |
| 02 | Várnegyed 2026 (6).jpg | 17 April 2026 | Elekes Andor | CC BY 4.0 |
| 03 | Várnegyed 2026 (9).jpg | 17 April 2026 | Elekes Andor | CC BY 4.0 |
| 05 | Várnegyed 2026 (28).jpg | 17 April 2026 | Elekes Andor | CC BY 4.0 |
| 06 | Budapešť, dostavba Budínského hradu 03.jpg | 13 May 2025 | Aktron | CC BY-SA 4.0 |

## Red Cross headquarters, Dísz tér 1

Script `pipeline/landmarks/red_cross_headquarters.py`. State: finished.

All heights from 01 (focal length known), stucco of the first floor from 03, roof and dome from 04, side to Dísz tér from 02. North-east side and court are guessed.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 | Vöröskereszt székház 2025-ben.jpg | 9 March 2025 | Elekes Andor | CC BY 4.0 |
| 02 | Vöröskereszt székház 2025-ben (2).jpg | 9 March 2025 | Elekes Andor | CC BY 4.0 |
| 03 | Vöröskereszt székház 2025-ben (3).jpg | 9 March 2025 | Elekes Andor | CC BY 4.0 |
| 04 | Vöröskereszt székház 2025-ben (5).jpg | 9 March 2025 | Elekes Andor | CC BY 4.0 |
| 05 | Díszplatz 2, 2026 Buda.jpg | August 2026 | Globetrotter19 | CC BY-SA 4.0 |

## Franciscan church, Margit körút 23

Script `pipeline/landmarks/franciscan_church_margit.py`. State: finished.

Front and heights from 01 and 03 (focal lengths known, solved together), the hollow between the towers from 02, roofs of both towers and of the nave from 03 and 05. Long sides and choir are guessed. 04 was only looked at.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 | Országúti Szent István első vértanú templom (front).jpg | 29 December 2015 | Illustratedjc | CC BY-SA 4.0 |
| 02 | Országúti Szent István első vértanú templom (facade).jpg | 29 December 2015 | Illustratedjc | CC BY-SA 4.0 |
| 03 | Országúti Szent István első vértanú templom (angle).jpg | 29 December 2015 | Illustratedjc | CC BY-SA 4.0 |
| 05 | Franciscan St. Stephen Parish, Budapest, II. Margit körút 23.JPG | 2015 | Globetrotter19 | CC BY-SA 4.0 |

## Former army headquarters, Dísz tér 17

Script `pipeline/landmarks/honved_headquarters.py`. Stands for `r165911`. A model of its own, because it is the largest house on the square, between the Red Cross and the palace, and the rules show it as a plain block.

Built 1895 to 1897 by Mór Kallina, burnt out in 1945, built again since 2021. In April 2026 the front with the dome stood finished and the south front was still bare concrete; the model shows the whole house finished. Front and heights from three
photographs together (three pixels off), sculpture from those of August 2026, ornament of the south front after the postcards. The outline of the map makes the block with the dome 24 m wide, the aerial photograph shows 16 m. Guessed: everything between the two
fronts and the courtyard.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 to 04 | Várnegyed 2026 (1).jpg to Várnegyed 2026 (4).jpg | 17 April 2026 | Elekes Andor | CC BY 4.0 |
| 05 | Budapešť, dostavba Budínského hradu.jpg, … 02.jpg, Budapešť, dostavna Budínského hradu 10.jpg | 13 May 2025 | Aktron | CC BY-SA 4.0 |
| 06 | Bau, k.u. Honvédministerium, Frieden und Krieg Skulpturen, Tympanum, 2026 Buda.jpg (also Ecke-Statue, Wappen; Gedenktafel Franz Joseph I., Reliefs) | August 2026 | Globetrotter19 | CC BY-SA 4.0 |
| 07 | Bau, Dísz Platz, 2024 Budapest.jpg | January 2024 | Globetrotter19 | CC BY-SA 4.0 |
| 08 | Ehemaliges Oberkommando Gebäude, Kuppelbau, Dísz-Platz, 2022 Buda Burgviertel.jpg | December 2022 | Globetrotter19 | CC BY-SA 3.0 |
| 09 | Szent György tér 1901.jpg; 03031-Budapest-1903-Honvedministerium-Brück & Sohn Kunstverlag.jpg; 08828-Budapest-1907-Honvedministerium-Brück & Sohn Kunstverlag.jpg | 1890s to 1907 | unknown; Brück & Sohn Kunstverlag Meißen | public domain, CC0 |

## Buda Vigadó, Corvin tér 8

Script `pipeline/landmarks/buda_vigado.py`. Stands for `w234250234`. A model of its own, because it is the main front of the square beside the Capuchin church; with the storeys of the map the rules made it 14.4 m high, the real cornice lies at 21 m.

Front from 01 and 02 together (three to four pixels off), pediment and stucco from 03, east side from 04, roofs from the aerial photograph of 2016. Guessed: number of axes on the long sides, the west side, everything behind the front roof.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 | Budapest, Budai Vigadó 2021 01.jpg | 1 November 2021 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| 02 | Budai Vigadó Front 0001.jpg, Budai Vigadó Front 0002.jpg | 14 October 2011 | Akela3 | CC BY-SA 3.0 |
| 03 | Budai Vigadó. Listed ID 12221. Main facade, detail. - Corvin Square, Budapest.JPG (also Tympanum detail) | 2015 | Globetrotter19 | CC BY-SA 3.0 |
| 04 | Budai Vigadó. Fő street's side. - Budapest District I.JPG | 2015 | Globetrotter19 | CC BY-SA 3.0 |

## House of the Red Hedgehog, Hess András tér 3

Script `pipeline/landmarks/red_hedgehog_house.py`. Stands for `w379070848`. A model of its own, because it closes the square beside the hotel and everybody looks for the red hedgehog over its gate.

Front from 01 (camera placed by the foot of the wall and the eaves of the map), long sides from 02 to 04, roof from the aerial photograph of 2016. Guessed: heights of the ridges, the yard, the middle of the ochre part.
The bookshop of 2022 in the second door is left out, because nothing newer confirms it.

| No. | Title | Date | Maker | Licence |
|---|---|---|---|---|
| 01 | Hess András Platz 3, Fassade, 2022 Budapest.jpg | 15 May 2022 | Globetrotter19 | CC BY-SA 3.0 |
| 02 | Hess András Platz 3, NO, 2022 Budapest.jpg | 15 May 2022 | Globetrotter19 | CC BY-SA 3.0 |
| 03 | Hess András Platz 3, SO, 2022 Budapest.jpg | 15 May 2022 | Globetrotter19 | CC BY-SA 3.0 |
| 04 | Hess András Platz 3, W, 2022 Budapest.jpg | 15 May 2022 | Globetrotter19 | CC BY-SA 3.0 |

## Neighbours with an entry in docs/facades.json

The wall colour was read from the photograph and corrected by eye for its light. Hess András tér 4; Dísz tér 3, 4-5, 12, 13, 16; Krisztina tér 3, 4; Mészáros utca 1; Döbrentei utca 9, 15; Apród utca 10; Fő utca 41, 43 (house left of the church);
Corvin tér 11; Tárnok utca 26; Margit körút 23. The title of the photograph stands in each entry. The newest free photograph of the convent on Margit körút is of 2015, a year older than the limit for houses.

No entry, because no photograph from 2016 or later was found: Dísz tér 14 and 15 (the newest front views are of 2013), Fő utca 30, Szarvas tér 1.
