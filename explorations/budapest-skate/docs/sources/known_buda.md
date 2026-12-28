# Sources of the landmarks of Buda (round 6)

Photographs were looked at and measured; nothing of them is in the game. All are on Wikimedia Commons. Outlines and ids come from OpenStreetMap, ground heights from the terrain of the game,
roof plans from the aerial photograph of 2016. Heights come from cameras that were solved from known corners of the outline (scripts are not kept; the numbers stand at the head of each model script).

## State on 28 December 2026

Nine models are finished: the hotel on Hess András tér, the Capuchin church, the old Town Hall, the church of Saint Francis' Wounds, the churches of the Tabán and of Krisztinaváros, the palace of Archduke Joseph, the Red Cross
headquarters and the Franciscan church on Margit körút. All pass `tests/landmark_solids.py` (nothing open, invisible or missing), and were looked at beside photographs in the preview. Together they take 771 KB in `web2/sights`.
Contact sheets in the real renderer were made at the end; no picture was taken in the city itself, because the ground and the houses round the models have to be packed first.

Not begun, although photographs are loaded and looked at (in `ref/known/hedgehog` and `ref/known/museum` of the raw data):

- Red Hedgehog house, Hess András tér 3 (`w379070848`; the neighbour `w379070849` is a house of its own): white, two storeys, front of 18 m to the square with painted joints, stone window frames with round fields above and panels below,
  brown double door in a stone frame with four steps; the side to Táncsics Mihály utca has two round-headed doors and the hedgehog on a bracket; hipped roof of brown tiles.
- Museum of Military History, Kapisztrán tér 2-4 (`w315142849`, 4909 square metres).

The Holy Trinity column needs no model: `pipeline/landmarks/finance_ministry.py` builds it.

Next commands, in this order: copy the models to `web/data/landmarks`, then `ONLY="-1,0 -1,1 0,-1 -1,-1" bash pipeline/pack_all.sh`; then look at each building from the pavement across the street and from 200 m at tier low.

Known faults:

- The hotel stands on ground that is about 2 m too high on the river side; the bays there end 2.3 m above it. The court with the ruins is closed. At night whole bays of its glass wall glow, more than in reality.
- Level 2 of the old Town Hall has 554 triangles (aim 500), of Saint Francis 928, the palace 906 and the Franciscan church 914 (aim 900).
- Figures of saints and kings are the standing figures of the kit, not portraits of the real ones; shields and stucco are simplified.
- Parts that no photograph shows are guessed; the head of each script and the lines below name them.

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

