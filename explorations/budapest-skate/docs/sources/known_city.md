# Well-known buildings of the inner city

Models of the group "city" (round 6): `pipeline/landmarks/<key>.py`, common parts in `shared_known_city.py`.
The photographs were open beside the design as a guide for the shape; nothing in the models is copied from them. They lie outside of the repository in `RAW/ref/known/<key>/`, each folder with a `list.tsv`.
All are from Wikimedia Commons, where the title leads to the page with the licence.

Outlines come from the map (OpenStreetMap, ODbL). Heights come from the photographs: the camera of a photograph is worked out from the known width of the front, then the height of each storey is read off (tool `cam.py` of this round, not in the repository).

## State

| key | building | on the map | state |
|---|---|---|---|
| gerbeaud_house | Gerbeaud house, Vörösmarty tér 7-8 | r11897 | finished; compared with a photograph from the same place |
| torok_bank_house | Török bank house, Szervita tér 3 | w227214781 | finished; compared with a photograph from the same place |
| rozsavolgyi_house | Rózsavölgyi house, Szervita tér 5 | r3019294 | finished; compared with a photograph from the same place |
| servite_church | Church of Saint Anne (Servite church), Szervita tér 6 | w25042160 | finished; compared with a photograph from the same place |
| thonet_house | Thonet house, Váci utca 11/a | r14637669 | finished; compared with a photograph from the same place |
| hotel_astoria | Hotel Astoria, Kossuth Lajos utca 19-21 | w241524013 | finished; compared with a photograph from the same place |
| orthodox_cathedral | Orthodox Cathedral of the Dormition, Petőfi tér 2 | w248922965 | finished; compared with a photograph from Elisabeth Bridge and one from the square |
| franciscan_church | Franciscan church, Ferenciek tere 9 | w24324325 | finished; compared with photographs from the square and from the corner |
| reformed_kalvin | Reformed church, Kálvin tér 7/a | w129917687 | finished; compared with five photographs solved together |
| university_church | University church, Papnövelde utca 5-7 | w24711190 | finished; form compared with two photographs solved together, colours with one of 2026 |
| anker_house | Anker palace, Deák Ferenc tér 6 | r12944 | added on 2 January 2027; measured in one photograph, compared with it from the same place |
| kalvin_roofs | roof of the tram stop and three glass shells of Kálvin tér | w409239588, w409239589, w409239592; the long roof is not on the map | added on 2 January 2027; measured in one photograph, compared with it from the same place |
| szabadsag_fountain | interactive fountain of Szabadság tér ("Kerengő") | no house; outline w223261686 | added on 2 January 2027; rows of jets, one can skate through |
| karoly_korut_2 | Corner house Károly körút 2 / Kossuth Lajos utca at the crossing of Astoria | w228693186 | new in round 6b |
| muzeum_korut_1 | Múzeum körút 1/b and 3, the two houses beside the Hotel Astoria | w241524022, r3257753 | new in round 6b |
| vorosmarty_1 | Vörösmarty tér 1, glass house of 2007 | w239339482 | new in round 6b |
| szervita_square | Szervita Square Building, glass house of about 2021 | w519696082 | new in round 6b; also takes away a small house of the footprint table in the middle of the square that is not there |
| lutheran_deak | Lutheran church, Deák tér 4 | w24322299 | not begun |
| wenckheim_palace | Wenckheim palace, Reviczky utca 1 | w254044422 | not begun |

Two corrections of ids: the Thonet house (Váci utca 11/a) is r14637669, since w227214768 is Szervita tér 2; the Hotel Astoria is w241524013.

### What is left, and how to go on

Not begun: `lutheran_deak` and `wenckheim_palace`. Before a new script is written: photographs into `RAW/ref/known/<key>/` with a `list.tsv`, camera from known points of the front, then heights and widths. `servite_church.py` (Lutheran church: front with a gable, no tower today, to be checked) and `gerbeaud_house.py` (palace) are the nearest patterns.

One model again, from `pipeline/` with the Python of the project:

    python landmarks/<key>.py                                       # writes web/data/landmarks/<key>.bin and .json
    python landmarks/<key>.py beside out.png photo.jpg eye at fov   # photograph beside the model, from the same place

After the models are in `web/data/landmarks` the houses that they replace have to vanish from the packed city. From `pipeline/`:

    python pack_landmarks.py gerbeaud_house torok_bank_house rozsavolgyi_house servite_church thonet_house hotel_astoria orthodox_cathedral university_church franciscan_church reformed_kalvin
    ONLY="0,-1 1,-1 1,-2" bash pack_all.sh
    python ../tests/landmark_solids.py gerbeaud_house torok_bank_house rozsavolgyi_house servite_church thonet_house hotel_astoria orthodox_cathedral university_church franciscan_church reformed_kalvin

Not done before the pause of 28 December: the packing of the three regions in the shared build, the test `tools/fast`, and the entries in `docs/landmarks.json`. The second look packed the three regions in a private build: the ten old houses vanish (225 to 219, 759 to 756, 332 to 331 buildings), and the ten models were looked at from the street and from the air.
`pack_buildings.py` alone is not enough: until `pack.py` has joined the regions the old houses stand inside the models and look through their walls. With `BUDAPEST_REGIONS` set, `pack.py` writes an index of these regions only; the whole index has to be mended or packed anew.

Overlap of the plans with houses that are not replaced (width of cornices, or small errors of the map): University church with r15843 15 m2 and with r15839 6 m2, Franciscan church with r3295073 11 m2, Hotel Astoria with w241524011 6 m2,
Orthodox cathedral with w248922985 and r3349874 5 m2 each. The others have none. Walls that flicker would show up there first.

Weak points that a next round could repair: the carving of the portal of the University church (the street photographs show its outline and colour only); the place of the tower of the Franciscan church (two metres);
the pattern of the tiles of the Thonet house; everything that faces the yards.

A lesson for models: until round 6b the renderer drew the pattern `panes` only on windows (`kind="window"`), so doors, tiles and other walls have `paving` for the same grid. The preview of the kit shows no patterns at all, so this is only seen with `tools/model.mjs`.
The four materials that had this fault (`folk`, `under`, `canopy` of the Rózsavölgyi house, `carved` of the Servite church) were repaired in the second look.

### Second look, 28 December, 18:38 to 19:00 UTC

Somebody else than the modeller put photographs and pictures of the renderer side by side again. It was cut short by the pause of all work at 19:00 UTC. Repaired, the most visible first:

- **Fronts that are freshly painted are clean.** The renderer grows soot and streaks on all rough masonry. The newest photographs (2021 to 2026) show the cathedral, the Servite, Franciscan and Reformed churches and the Gerbeaud house clean, and the University church was restored in 2020. Their painted walls have the roughness `PAINT` (0.68, in `shared_known_city.py`), below the limit of 0.7 from which the renderer makes stone old. The diagonal wedges of shade on the Franciscan front became weaker by it too.
- **Franciscan church, black triangle:** in the packed city the wall above the left niche was black (5.7 square metres). The light is baked at corners only, and all three corners of that triangle lay behind the architrave or under the hood of the niche. The fields beside the niches are walls of their own now, with corners in the open. A check with rays from front and sides found no other place like it on the ten models at level 0; what is left are recesses of about one square metre.
- **Orthodox cathedral:** white instead of cream-grey; the crosses have thicker bars, because from the bridge one sees them well in the photograph and could not see them in the game.
- **Hotel Astoria:** the ridge of the roof lies at 34.2 m, not at 32.4 m. With the camera of the photograph of 2025 both ends of the ridge fall on the line of the photograph at this height (18 pixels to a metre). Slate darker with a finer net, stone a little darker.
- **Franciscan church:** walls and pilasters warm beige. Measured beside the photograph of 2024 (medians of a box, red, green, blue): pilaster 211, 197, 176 there, 196, 184, 148 in the game before, so too yellow.
- **Thonet house:** net of tiles with a mesh of 15 cm instead of 27 cm, which was about twice as coarse as in the photograph.
- **Servite church:** the bronze on the right beside the door was a bust; it is now the horse with the wounded hussar and two others, in free plain shapes.

Looked for and not found then: a photograph of the front of the University church after 2020 (found in the third look). The CC0 pictures of 2025 with "Egyetem tér" in their titles show the inside of the university.

### Third look, round 6b, 2 January 2027

The person who ordered the game had looked at pictures of these buildings and missed details. Each of the ten was put beside its newest photographs again and the differences were written down before anything was changed. What came of it, for all ten:

- **Carved ornament.** Friezes, garlands, rows of leaves and the little teeth under cornices are drawn by the shader (pattern `carved` of the kit), capitals, consoles, vases and statues are shapes. See "Ornament, figures and ironwork" in `LANDMARK_KIT.md`.
- **Windows** have painted frames, curtains or blinds and rooms behind the glass.
- **Freshly painted fronts are clean.** Dark wedges and smudges on large walls came from baked light that was taken at the corners of the wall squares behind a hood or a pilaster; it is now taken a little in front of the wall.
- **Names of today** are letters of the layer of signs (`pipeline/places_own.json`, "landmarks"; `STREET.md`), not part of a model.
- **Török bank house:** the mosaic is drawn by hand in flat shapes with the photograph open beside it (`shared_torok_mosaic.py`).
- **University church:** the front as it is since the repainting of 2020, from street photographs of March and April 2026: plinth of pale plaster with a strip of reddish limestone at the ground, portal of bare brown-grey stone, window bars of brown wood.
- **Orthodox cathedral:** the portal was a guess in dark red marble. A street photograph of 29 October 2026 shows it: two stout columns on high pedestals, pilasters beside them, a low gable, all of pale pink limestone, and a door with a flat arched head.
- **Gerbeaud house:** the red-brown fields over the two side doors are wide lying ovals under garlands.

Four houses became models, because they fill much of the view and the rules for ordinary houses cannot show them: the corner house Károly körút 2 (pink, arcade, oriel and a pavilion with a dome, opposite the hotel), Múzeum körút 1/b and 3 (beside the hotel),
Vörösmarty tér 1 (the whole western side of the square is a net of steel tubes over glass) and the Szervita Square Building (the whole northern side of the square is glass with upright fins).
The other neighbours that stand within about sixty metres are entries at the end of `landmark_facades` in `facades.json`, thirty of them, each with the photograph that it was read from.

Guessed in the new models: the rear of all four, the ground floors of Múzeum körút 1/b and 3, the order of wide and narrow panes of the Szervita Square Building, what stands on the roof of Vörösmarty tér 1.

Street photographs were used for looking only: © Grab and KartaView Contributors, CC BY-SA 4.0. Numbers of the pictures that were used:

| place | pictures (day) |
|---|---|
| Vörösmarty tér | 2626304595 (30 September 2025), 2630036630 (24 April 2026), 2630395887 (26 May 2026), 2630948492 (3 June 2026), 2632954058 (2 September 2026), 2633078101 (7 September 2026), 2634404901 (21 September 2026), 2635115209 (30 October 2026) |
| Szervita tér | 2627160490 (10 November 2025), 2627560475 (27 November 2025), 2631204163 (21 April 2026), 2630370139 (29 May 2026), 2631687035 (17 July 2026), 2632953881 (2 September 2026) |
| Petőfi tér and Március 15. tér | 2629813063 (27 February 2026), 2630405413 (27 May 2026), 2630454462 (12 May 2026), 2635110533 (29 October 2026, portal of the cathedral) |
| Ferenciek tere | 2630759828 (15 May 2026), 2631664326 (15 July 2026), 2635115384 (30 October 2026) |
| Kálvin tér | 2630621167 (7 April 2026), 2627888504 (4 December 2025), 2629820625 (18 March 2026) |
| Egyetem tér | 2623699918 (7 April 2025), 2629816868 (6 March 2026), 2630621241 (7 April 2026), 2630759767 (15 May 2026), 2635115393 (30 October 2026) |
| Astoria | 2630041697 (27 April 2026), 2632798479 (28 August 2026) |

## Photographs

### gerbeaud_house

| title | year | maker | licence |
|---|---|---|---|
| Gerbeaud-ház, 2019 Lipótváros | 2019 | Globetrotter19 | CC BY-SA 3.0 |
| Fuente de los Leones y Casa Gerbeaud, 2019 Lipótváros | 2019 | Globetrotter19 | CC BY-SA 3.0 |
| Vörösmarty tér 7-9, délkeleti sarok, 2019 Lipótváros | 2019 | Globetrotter19 | CC BY-SA 3.0 |
| Gerbeaud building, corbel supported iron balcony and sculpture, 2019 Lipótváros | 2019 | Globetrotter19 | CC BY-SA 3.0 |
| Gerbeaud Offices, east entry, 2019 Lipótváros | 2019 | Globetrotter19 | CC BY-SA 3.0 |
| Gerbeaud-ház, kávéház, 2019 Lipótváros | 2019 | Globetrotter19 | CC BY-SA 3.0 |
| 97. Feier Buchwoche, Vörösmartyplatz 7-9, 2026 Lipótváros | 2026 | Globetrotter19 | CC BY-SA 4.0 |
| Vörösmarty Square, Gerbeaud, Budapest 2026 (10) | 2026 | Elekes Andor | CC BY 4.0 |
| Budapest, Vörösmarty tér 7-8, Gerbeaud-ház, karácsonyfa, 1 | 2023 | Random photos 1989 | CC0 |
| Budapest vörösmarty ter 7-8 IMG 1058 emil gerbeaud house | 2015 | Bjoertvedt | CC BY-SA 4.0 |

Guessed: the west side (Dorottya utca), the yards and the height of their glass roof.

### anker_house

Found missing on 2 January 2027 by the check of the middle of the city: the yellow palace with six columns, tower and two turrets, the landmark of Deák tér, was a plain house of red brick, because nobody had put it on the list.

Looked at: "Budapest Deák Ferenc tér (54175977554).jpg", Jorge Franganillo, 25 November 2024, CC BY 2.0. The camera was found from three known points far away (cross and towers of Saint Stephen's Basilica, whose heights are known) and the two turrets of the
outline of the map, with errors of 2 pixels at most; it stood at x 1136.6, z 86.0, 1.7 m above the pavement, 50.7 degrees high. Then the sight lines through the picture were cut with the plane of the front and with the axes of the turrets.
Known from it: everything on the front above the tram, the tower, the right turret, the beginning of the side in Károly körút. Inferred: shops and doors behind the tram, the sides in Anker köz and Király utca, the yard; the roofs follow the aerial photograph of 2016.
Left out: the worn lettering on the architrave, the damage of the plaster (the renderer makes walls old by itself).

### kalvin_roofs

Found on 2 January 2027 by the check of the middle of the city: three flat slabs on posts stood in the square, one of them with a red tiled gable and brick walls, and the long glass roof over the tram stop was missing.
The map calls the three shells `building=roof` and does not say of what; the long roof is not on the map at all.

Looked at: "Budapest, the Kálvin tér.jpg", Dguendel, 27 October 2024, CC BY 4.0. The camera stood at x 1633.4, z 898.5, 1.7 m above the pavement, looking to 216.8 degrees and 8.1 degrees up, 28.7 degrees high.
Known from it: the long roof with its ribs, its rim (4.4 m at the north end, 3.9 m at the south end) and its hump (4.9 m), the glass parapets. Its line on the ground is from the state aerial photograph of 2016.
Inferred: the round shells (only one edge is in the photograph), the number of ribs, the blue signs of the underground. The way down ends in a dark floor: the game has no underground.

### szabadsag_fountain

Found on 2 January 2027 by the check of the middle of the city: the map says `amenity=fountain`, and the game dug a pool of 300 m² with a rim of rough stones in the pavement. In reality there is no basin: jets come out of slots and form the walls of a room.

Looked at: "Liberty Square Interactive Fountain (01).jpg" and "Liberty Square Interactive Fountain (06).jpg", Vasyatka1, 17 August 2019, CC BY-SA 4.0. Outline from the map.
Guessed: distance of the jets (0.27 m), the gaps in the middle of the sides, the row across the middle. The jets stand still; close to them they look like white spikes, because there are no moving drops.

### torok_bank_house

| title | year | maker | licence |
|---|---|---|---|
| Budapest, Szervita tér 3 | 2024 | Random photos 1989 | CC0 |
| Török-bankház (1906), Szervita tér, 2017 Belváros-Lipótváros | 2017 | Globetrotter19 | CC BY-SA 3.0 |
| Török bankhaz 01 | 2014 | Brunner Attila | CC BY-SA 3.0 |

The mosaic in the gable (by Miksa Róth) is a free drawing in plain shapes in the same order and colours, made by hand, not a copy. Guessed: everything behind the front.

### rozsavolgyi_house

| title | year | maker | licence |
|---|---|---|---|
| Listed building by Béla Lajta, 5 Szervita Square, 2017 Belváros-Lipótváros | 2017 | Globetrotter19 | CC BY-SA 3.0 |
| Pharmacy, 5 Szervita Square, 2017 Belváros-Lipótváros | 2017 | Globetrotter19 | CC BY-SA 3.0 |
| Rozsavolgyi es Tarsa Budapest Szervita ter IMG 20171227 103248 | 2017 | Misibacsi | CC BY-SA 4.0 |
| Lajta Rózsavölgyi | 2017 | Fransvannes | CC BY-SA 4.0 |

Guessed: the back, the yard, the exact number of windows of the top floor behind the railing.

### servite_church

| title | year | maker | licence |
|---|---|---|---|
| Budapest belvárosi szervita templom 2024 02 | 2024 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| Budapest belvárosi szervita templom 2024 01 | 2024 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| Servite Church (Budapest) | 2026 | Yair-haklai | CC BY-SA 4.0 |
| Annakirche SO, 2024 Belváros-Lipótváros | 2024 | Globetrotter19 | CC BY-SA 4.0 |
| Szervita templom oldalhomlokzat | 2010 | KovacsDaniel | CC BY-SA 3.0 |

The side windows and strips come from the photograph of 2010, taken before the repair. Guessed: the length of the bays of the nave, the heights of the ridges, the size of the annex, the back of the choir.

### thonet_house

| title | year | maker | licence |
|---|---|---|---|
| Thonet House (Budapest) | 2026 | Yair-haklai | CC BY-SA 4.0 |
| Budapest, house 11a Váci utca | 2024 | Dguendel | CC BY 4.0 |
| Thonet house (1888), glazed ceramics facade, Váci Street, 2017 Budapest | 2017 | Globetrotter19 | CC BY-SA 3.0 |
| Thonet ház, kora szecessziós jellegű rácsmotívummal ékesített háromszögletű kis erkélyekkel, 2017 Budapest | 2017 | Globetrotter19 | CC BY-SA 3.0 |
| Budapest - Thonet ház (37578068365), (37578069015) | 2017 | Fred Romero | CC BY 2.0 |

Guessed: the yard, the side to Aranykéz utca, height and slope of the roofs. The pattern of the tiles is a plain net that stands on its corner, not the pattern of the real tiles.

### hotel_astoria

| title | year | maker | licence |
|---|---|---|---|
| Hotel Astoria (Budapest) 01 | 2025 | Derbrauni | CC BY 4.0 |
| Danubius Hotel Astoria (Budapest) - Sep 2024 | 2024 | Cabeza2000 | CC BY-SA 4.0 |
| Astoria Szálló Budapest 2023 áprilisi képek 1 to 5 | 2023 | 12akd | CC BY-SA 4.0 |
| Hotel Astoria, 2016 Budapest | 2016 | Globetrotter19 | CC BY-SA 3.0 |

Guessed: the depth of the arcade, the number of axes to Magyar utca (four are seen), the yard, the roof towards the yard. The lower parts of the hotel in Magyar utca (w241524011, w241524003) keep the look of the city.

### orthodox_cathedral

| title | year | maker | licence |
|---|---|---|---|
| Успенский собор. Будапешт. 2022-12-19 | 2022 | Petefiter2 | CC0 |
| Cathedral of the Assumption (Budapest) | 2026 | Yair-haklai | CC BY-SA 4.0 |
| Budapest, Petőfi tér and Orthodox Cathedral of Our Lady | 2024 | Dguendel | CC BY 4.0 |
| Budapest, pesti Duna-part 2021 01 | 2021 | Pasztilla aka Attila Terbócs | CC BY-SA 4.0 |
| Фасад Успенского собора в Будапеште | 2010 | Brian Harrington Spier | CC BY-SA 2.0 |
| Cathedral of the Assumption, view, 2016 Budapest District V | 2016 | Globetrotter19 | CC BY-SA 3.0 |

The second helmet: missing in the photographs of 2010 to 2016 (a box of boards stands in its place), complete in those of 2021 and later. It is nearly black, the old one is green.

Guessed: number of windows of the nave and the choir, the steps before the door, all walls towards the yards. All heights may be wrong by up to four per cent, because the place of the camera on the bridge is not known better.

### franciscan_church

| title | year | maker | licence |
|---|---|---|---|
| Budapest, the Inner City Franciscan Church, photo 2 | 2024 | Dguendel | CC BY 4.0 |
| Budapest, the Inner City Franciscan Church, portal | 2024 | Dguendel | CC BY 4.0 |
| Franciscan Church - Budapest, Inner City, 1056 Hungary - panoramio (22) | 2015 | hakan kozan | CC BY 3.0 |
| Inner City Franciscan Church (Budapest) | 2026 | Yair-haklai | CC BY-SA 4.0 |
| Budapest, Franziskanerkirche 5 | 2013 | Buchhändler | GFDL |
| Budapest, the Inner City Franciscan Church | 2007 | Dguendel | GFDL |

The eave in the packed city (27.5 m) is wrong: the photographs give 17.6 m, the ridge lies at 28.3 m. The tower stands at the back; its place is known to about two metres only (rays of four photographs), its heights to about one metre.

Guessed: the walls towards the convent and at the back, the lower part of the tower behind the roof. The bronze relief of the flood of 1838 and all statues are free sketches.

### reformed_kalvin

| title | year | maker | licence |
|---|---|---|---|
| 20211009 Kálvin Square Reformed Church-0424, -0425, -0426 | 2021 | Balon Greyjoy | CC0 |
| Autofreier Tag, Kálvinplatz, Magyar Közút, Kirche, 2026 Budapest | 2026 | Globetrotter19 | CC BY-SA 4.0 |
| Kalvin-Square-Reformed-Church-Budapest-2012 | 2012 | Acediscovery | CC BY 4.0 |
| Budapest, the Kálvin Square Reformed Church | 2024 | Dguendel | CC BY 4.0 |
| Bp Kalvin Square Church 1 | 2011 | Funke | CC BY-SA 3.0 |

Guessed: the eastern side and the back of the nave (drawn like the western side, without its door), the lower part of the western door, the wall under the porch where the columns hide it.

### university_church

| title | year | maker | licence |
|---|---|---|---|
| Budapest - Egyetemi Templom (37724033934) | 2017 | Fred Romero | CC BY 2.0 |
| University Church from Károlyi Garden, 2018 Belváros-Lipótváros | 2018 | Globetrotter19 | CC BY-SA 3.0 |
| Az Egyetemi Templom tornya, Fejér György utca 8 felől, 2019 Belváros-Lipótváros | 2019 | Globetrotter19 | CC BY-SA 3.0 |
| ELTE, Üvegkockák (Bojti András), Kisboldogasszony-templom, 2018 Belváros-Lipótváros | 2018 | Globetrotter19 | CC BY-SA 3.0 |
| Károlyi-kert (1), (2) | 2026 | Elekes Andor | CC BY 4.0 |
| University Church (Egyetemi templom), Budapest | 2007 | József Rozsnyai | CC BY-SA 4.0 |
| Aerial photograph, see `aerial.md` | 2016 | Lechner Knowledge Center | CC BY 4.0 |

The church was restored from May 2019 to September 2020 (welovebudapest.com, 14 September 2020). All free photographs from near are older and show it nearly black. The two pictures of February 2026 show the towers and the upper storey
behind trees: apricot fields, cream pilasters, pale stone, gilded sunburst. The lower storey is painted in the same colours, which no photograph shows. A photograph of the front from after 2020 should be looked for.

The aerial photograph shows one roof of tiles from the gable between the towers to the choir; the wing of the university meets it at the same height. Eave and ridge of the nave (20.8 and 27.3 m) are set so that they agree with the height data and may be two metres off.

Guessed: the portal (bushes hide it in every photograph that was found), the blind windows and pilasters at the outer sides of the towers behind the first ones, all walls behind the towers, the windows of the nave.

### karoly_korut_2, muzeum_korut_1 and the crossing at Astoria

| title | year | maker | licence |
|---|---|---|---|
| Cornerhouse. - 2 Karoly Blvd, 2016 Budapest | 2016 | Globetrotter19 | CC BY-SA 3.0 |
| Danubius Hotel Astoria (Budapest) - Sep 2024 | 2024 | Cabeza2000 | CC BY-SA 4.0 |
| Astoria Szálló Budapest 2023 áprilisi képek 1 to 5 | 2023 | 12akd | CC BY-SA 4.0 |
| Hotel Astoria (Budapest) 01, 02 | 2025 | Derbrauni | CC BY 4.0 |
| Budapest, Astoria, 26; Budapest, Astoria, Könyvudvar; Budapest, Astoria, East-West Business Center, 1 and 2; Budapest, Károly körút 1, 3 and 13 | 2025 | Christo | CC0 |
| Budapest Pride 20250628 (152802, 153022, 153545, 153733, 153747, 153753, 153825, 153934) | 2025 | Vauia Rex | CC0 |

### vorosmarty_1, szervita_square

| title | year | maker | licence |
|---|---|---|---|
| 97. Feier Buchwoche, Vörösmartyplatz 1, 2026 Lipótváros | 2026 | Globetrotter19 | CC BY-SA 4.0 |
| Street photographs of KartaView, see the table above | 2025, 2026 | Grab and KartaView Contributors | CC BY-SA 4.0 |

### Neighbours that are entries of facades.json

Their photographs stand in the entry itself (`photo`). Those from Wikimedia Commons:

| title | year | maker | licence |
|---|---|---|---|
| Budapest, house 3 Vörösmarty Square | 2024 | Dguendel | CC BY 4.0 |
| 97. Feier Buchwoche, Vörösmartyplatz 5 und 4, 2026 Lipótváros | 2026 | Globetrotter19 | CC BY-SA 4.0 |
| Kristóf Platz 4, 2020 Budapest | 2020 | Globetrotter19 | CC BY-SA 3.0 |
| Former Phönix Life Insurance HQ, 2018 Belváros-Lipótváros | 2018 | Globetrotter19 | CC BY-SA 3.0 |
| Budapest, house 2 Ferenciek tere, photo 2 | 2024 | Dguendel | CC BY 4.0 |
| Budapest, the houses 1 and 3 Kossuth Lajos utca | 2024 | Dguendel | CC BY 4.0 |
| ELTE University Library, Ferenciek tere, Budapest (33166223483) | 2017 | Dimitris Kamaras | CC BY 2.0 |
| Kálvin Platz 7, NW, 2021 Ferencváros | 2021 | Globetrotter19 | CC BY-SA 3.0 |
| Királyi Pál Straße 20, 2021 Belváros-Lipótváros | 2021 | Globetrotter19 | CC BY-SA 3.0 |
