# The house fronts of Budapest: rules for the game

This page tells how real house fronts of Budapest are put together, in numbers that a programmer and a modeller can use. The same content is in `docs/facades.json`
in machine-readable form. The tables below are made from that file. Sources, method and measured quality are in `docs/sources/facades.md`.

How to read the numbers: `2.78 (11)` was measured on 11 fronts. `3.2 e` is an estimate from photographs or from common building practice. All sizes are in metres.

## 1. What makes a front look like Budapest

These observations matter most. They come from 437 chosen reference photographs, 42 measured fronts and 560 fronts whose colour was noted.

1. The floors are high. A storey of an apartment house of 1860-1914 is 4.39 m high. The ground floor with its shops is 5.5 m. A house of four storeys is therefore about 21 m tall, as tall as a modern house of seven.
2. The windows are narrow and tall: 1.07 x 2.22 m, twice as high as wide. They have two leaves below and a fixed cross bar at three quarters of the height. This cross is the sign of an old window. Half of them were replaced by white copies in the same division.
3. The wall wins over the glass. In old houses the windows fill only a fifth of the wall. The rest is ornament.
4. The windows lie 12 to 18 cm behind the wall face. The shadow along the top and one side of the opening is what the eye sees first.
5. The first upper floor is the richest. Pediments stand there, straight hoods on the second floor, plain frames on the last one.
6. Above the last floor there is a bare strip of about one metre. Then comes a heavy cornice, 0.76 m high, which stands out by 0.73 m. Its shadow covers the strip.
7. The ground floor is a world of its own: jointed render, wide arches, signs, shutters, graffiti up to 2 m. It often has another colour, and nearly always another state, than the floors above.
8. The colours are pale and dull. Two fronts of three are beige, cream, grey or white. Red and green are rare: 27 of 560 fronts, and 15 of these stand in the Castle or are of that age.
9. No house looks like its neighbour. Eaves jump by one or two metres from house to house. Clean and black houses stand side by side.
10. Balconies are few and stand in one place: above the gate or at the ends, on one or two floors. Balconies on every floor mean 1900 or later.
11. Behind the front there is a yard with open galleries on every floor. It is the most typical inner view of the city.
12. Bare fire walls show wherever a low house stands beside a high one.

## 2. How the height is divided

The eave height of the data is taken as the top of the cornice, where the gutter hangs.

    storey       = (eave - cornice height) / (levels - 1 + split.ground + split.frieze)
    ground floor = split.ground x storey
    frieze       = split.frieze x storey      bare wall between the last storey and the underside of the cornice

If the number of levels is not known: levels = 1 + round((eave - cornice height - ground floor - frieze) / storey), with the mean values of the table.
Three values differ from the table there, because laser heights of roofs showed it: `slab60` without shops has a ground floor of 3.3 m, `eclectic` houses of five and six storeys have storeys of 3.8 m, `villa` of three storeys has 3.0 m.

Note for `facade_table.py`: it now leaves 0.9 m for frieze and cornice together. We measured 1.14 + 0.76 = 1.9 m on eclectic houses of the main streets. The spread of the frieze is large (0.88 m), so vary it from house to house.

(Number of buildings: count of 23 December 2026 for the thirteen districts. Later versions have other numbers; see `another_city/05_houses_landmarks.md`.)

| style | buildings | storeys in side streets | ground floor | storey | frieze | axis | window | cornice height | cornice overhang |
|---|---|---|---|---|---|---|---|---|---|
| `eclectic` | 6318 | 3-4 | 5.5 (14) | 4.39 (29) | 1.1 (14) | 2.78 (11) | 1.07 (42) x 2.22 (42) | 0.76 (13) | 0.73 (9) |
| `secession` | 367 | 4-5 | 5.2 (5) | 3.97 (22) | -0.2 (6) | 4.26 (3) | 1.89 (28) x 2.09 (28) | 0.45 e | 0.6 e |
| `baroque` | 1232 | 2-2 | 4.0 (9) | 3.6 e | 0 e | 3.06 (9) | 1.07 (10) x 1.92 (10) | 0.69 (8) | 0.45 e |
| `modern30` | 6488 | 5-7 | 4.5 (5) | 3.49 (16) | 0.3 e | 3.03 (3) | 2.15 (22) x 1.79 (22) | 0.22 e | 0.35 e |
| `socreal` | 754 | 3-4 | 3.6 e | 3.1 e | 0.4 e | 3.35 e | 1.2 e x 1.56 e | 0.35 e | 0.45 e |
| `slab60` | 5298 | 4-6 | 4.8 (2) | 2.91 (6) | 0.5 e | 3.3 e | 1.9 e x 1.45 e | 0.18 e | 0.15 e |
| `panel` | 1937 | 10-11 | 2.8 e | 2.75 (1) | 0.9 e | 3.03 (1) | 1.68 (1) x 1.29 (1) | 0 e | 0 e |
| `new_res` | 1785 | 5-7 | 3.8 e | 2.95 e | 0.5 e | 3.4 e | 1.6 e x 1.6 e | 0.12 e | 0.08 e |
| `new_office` | 893 | 5-7 | 4.5 e | 3.5 e | 1 e | 3 e | 2.6 e x 2.4 e | 0.15 e | 0.1 e |
| `villa` | 8894 | 2-3 | 4 e | 3.64 (5) | 0.3 e | 3.2 e | 1.35 (7) x 1.99 (7) | 0.45 e | 0.6 e |
| `house` | 43290 | 1-2 | 3.1 e | 2.9 e | 0.2 e | 3.7 e | 1.6 e x 1.4 e | 0.22 e | 0.45 e |
| `industrial_brick` | 1883 | 1-4 | 5.2 e | 4.4 e | 0.7 e | 3.6 e | 1.9 e x 3 e | 0.55 e | 0.25 e |
| `industrial_shed` | 4767 | 1-2 | 6.5 e | 3.8 e | 0.5 e | 5 e | 4.4 e x 1.3 e | 0 e | 0 e |
| `shed` | 15813 | 1-1 | 2.6 e | 2.6 e | 0.2 e | 3 e | 0.7 e x 0.8 e | 0.15 e | 0.15 e |
| `church` | 340 | 1-1 | 12 e | 8 e | 1 e | 4.8 e | 1.5 e x 5.2 e | 0.9 e | 0.7 e |
| `palace` | 650 | 3-4 | 5.8 e | 5 e | 0.9 e | 3.7 e | 1.35 e x 2.7 e | 1.05 e | 1 e |
| `box` | 1899 | 1-2 | 6 e | 4.5 e | 0.8 e | 6 e | 5 e x 2.8 e | 0 e | 0 e |
| `glasshouse` | 99 | 1-1 | 4.4 e | 4 e | 0 e | 2.4 e | 2.3 e x 3.8 e | 0.2 e | 0.12 e |

The frieze of Art Nouveau houses is slightly negative: their last storey is a little lower than the others and the eave sits right above the windows. The formula uses 0 there.

## 3. House types: which piece on which storey

Choose one house type for a building first. Then take its pieces. Do not choose single pieces at random: a real house repeats one idea on the whole front.
Halls, boxes, churches and glasshouses (`one_field`) have one field from the ground to the eave, whatever number of storeys the data give. Stretch or cut the piece to that height.
Directly under a balcony use a window without pediment (`ecl_hood`, `ecl_frame`): the brackets of the balcony need the place.

Weights are given for three zones. Main: address on a main street and more than two storeys. Outer: at most two storeys, or more than 4.5 km from Deák tér. Side: all others.
A percentage behind a piece is the chance that the whole storey gets this piece. "In turn" means that the two pieces alternate along the axes, A B A B.

### `eclectic`: Apartment house of 1860-1914 (historicism)

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| hoods | 26 / 24 / 6 | 1865-1905 | `ecl_pediment` 45%, `ecl_hood` 55% | `ecl_hood` | `ecl_frame` 80%, `ecl_segment` 20% | everywhere inside and along the Great Boulevard |
| segments | 14 / 14 / 3 | 1870-1905 | `ecl_pediment` 60%, `ecl_segment` 40% in turn | `ecl_arch_hood` 50%, `ecl_segment` 50% | `ecl_segment` 40%, `ecl_frame` 60% | Teréz and Erzsébet körút, Belgrád rakpart, Józsefváros |
| round arches in ashlar | 7 / 4 / 1 | 1875-1890 | `ecl_arch_ring` | `ecl_arch_ring` | `ecl_arch_ring` | Andrássy út, Bajcsy-Zsilinszky út, Teréz körút |
| Florentine twin lights | 3 / 1 / 0 | 1880-1895 | `ecl_bifora` | `ecl_bifora` | `ecl_bifora` | Teréz körút 13, Andrássy út |
| pairs of windows | 17 / 9 / 1 | 1885-1910 | `ecl_pair_segment` 50%, `ecl_pair_hood` 50% | `ecl_pair_hood` 60%, `ecl_pair_segment` 40% | `ecl_pair_hood` | Ferenc and József körút, Rákóczi út |
| brick and render | 9 / 10 / 4 | 1880-1908 | `ecl_brick_window` | `ecl_brick_window` | `ecl_brick_window` 60%, `ecl_arch_hood` 40% | Ferenc körút, Belgrád rakpart 3-4, Ferencváros, schools |
| brick with blind arches | 3 / 1 / 0 | 1880-1895 | `ecl_arcade_blind` | `ecl_arcade_blind` | `ecl_arcade_blind` | Ferenc körút 12 |
| neo-Baroque cartouches | 13 / 9 / 1 | 1888-1912 | `ecl_cartouche` 60%, `ecl_pediment` 40% | `ecl_cartouche` | `ecl_cartouche` 40%, `ecl_frame` 60% | Great Boulevard, Lipótváros, Bartók Béla út |
| plain | 3 / 18 / 62 | 1860-1914 | `ecl_plain` | `ecl_plain` | `ecl_plain` | outer Józsefváros, Ferencváros, Angyalföld, Óbuda, Kőbánya; all houses of one or two storeys |
| ornament lost | 5 / 10 / 22 | 1860-1914 | `ecl_bare` | `ecl_bare` | `ecl_bare` | houses repaired after 1945 with smooth render, all districts |

Cornice: classic 75%, simple 25%. Balconies on 90% / 55% / 5% of the houses: `bal_iron` 55%, `bal_baluster` 35%, `ori_old` 10%. A house has one to three balconies, on one or two floors, not on every floor. 13 of 14 measured houses on main streets have one. Shops on 90% / 40% / 15% of the ground floor fields. Gate: `gate_arch`, `gate_rect`, `gate_baroque`, `gate_modern`, `gate_secession`. Walls: beige 26%, cream 18%, light grey 13%, white 9%, yellow 6%, red or brown brick 6% (counted on 282 fronts).

### `secession`: Art Nouveau apartment house

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| wide windows | 40 / 40 / 60 | 1902-1914 | `sec_triple` | `sec_segment` 60%, `sec_triple` 40% | `sec_triple` 60%, `sec_arch` 40% | Belgrád rakpart, Bartók Béla út, Városliget |
| tall windows with flower fields | 25 / 30 / 30 | 1898-1908 | `sec_tall` | `sec_tall` | `sec_arch` 50%, `sec_tall` 50% | Teréz- and Erzsébetváros, Lipótváros |
| bent gables | 20 / 20 / 10 | 1905-1914 | `sec_gable_hood` | `sec_triple` | `sec_gable_hood` | Belgrád rakpart, Újlipótváros, Bartók Béla út |
| columns through the floors | 15 / 10 / 0 | 1905-1914 | `sec_pair_columns` | `sec_pair_columns` | `sec_triple` | Belgrád rakpart 13-15 |

Cornice: simple 45%, eaves 30%, classic 25%. Balconies on 95% / 85% / 40% of the houses: `bal_bowed` 45%, `ori_old` 30%, `bal_iron` 25%. Balconies stand above each other on several floors. Every second house has a bay window through three storeys. Shops on 75% / 35% / 10% of the ground floor fields. Gate: `gate_secession`, `gate_rect`, `gate_arch`. Walls: beige 24%, light grey 19%, white 19%, cream 17%, ochre, orange 8%, pink, salmon 4% (counted on 72 fronts).

### `baroque`: Town house of the 18th and early 19th century

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| stone frames | 55 / 62 / 80 | 1700-1850 | `bar_stone` | `bar_stone` | `bar_stone` | Castle: Fortuna, Országház, Úri utca; Víziváros; old Óbuda |
| crowned windows | 22 / 18 / 5 | 1720-1800 | `bar_crown` | `bar_crown` | `bar_crown` | Castle, Batthyány tér |
| coupled windows | 12 / 12 / 10 | 1790-1850 | `bar_pair` | `bar_pair` | `bar_pair` | Úri utca 18, Víziváros |
| windows and niches in turn | 11 / 8 / 5 | 1780-1830 | `bar_stone` 50%, `bar_niche` 50% in turn | `bar_stone` | `bar_stone` 50%, `bar_niche` 50% in turn | Fortuna utca 13 |

Cornice: classic 35%, simple 65%. Balconies on 12% / 5% / 0% of the houses: `bal_iron` 100%.  Shops on 30% / 8% / 5% of the ground floor fields. Gate: `gate_baroque`, `gate_arch`. Walls: white 23%, cream 18%, yellow 17%, red render 12%, pink, salmon 10%, light grey 7% (counted on 84 fronts).

### `modern30`: Apartment house of 1920-1945

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| three-leaf windows | 38 / 36 / 25 | 1930-1945 | `mod_three` | `mod_three` | `mod_three` | Újlipótváros: Pozsonyi út, Szent István park; Bartók Béla út |
| four-leaf windows | 30 / 20 / 10 | 1932-1942 | `mod_four` | `mod_four` | `mod_four` | Belgrád rakpart 2, Attila út 69, Újlipótváros |
| two-leaf windows | 25 / 36 / 60 | 1920-1948 | `mod_two` | `mod_two` | `mod_two` | Bartók Béla út, Attila út, Margit körút, Zugló |
| French windows | 7 / 8 / 5 | 1936-1948 | `mod_french` | `mod_french` | `mod_two` | Attila út 57 |

Cornice: slab 55%, simple 30%, none 15%. Balconies on 90% / 80% / 50% of the houses: `bal_concrete` 75%, `bal_iron` 10%, `mod_french` 15%. Same axis on every floor. Bays that stand out by 0.8 to 1.0 m and carry the balconies between them are common. Shops on 85% / 45% / 10% of the ground floor fields. Gate: `gate_modern`, `gate_rect`. Walls: beige 42%, light grey 22%, cream 16%, white 9%, yellow 4%, red or brown brick 2% (counted on 45 fronts).

### `socreal`: Housing and public buildings of 1945-1960

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| plain rows | 45 / 65 / 80 | 1948-1960 | `soc_window` | `soc_window` | `soc_window` | Üllői út, Kerepesi út, Lágymányos, József Attila lakótelep |
| accents on the first floor | 55 / 35 / 20 | 1950-1958 | `soc_hood` | `soc_window` | `soc_window` | main streets |

Cornice: simple 75%, slab 25%. Balconies on 70% / 60% / 50% of the houses: `bal_concrete` 50%, `bal_iron` 50%.  Shops on 60% / 15% / 5% of the ground floor fields. Gate: `gate_modern`, `gate_rect`. Walls: beige 26%, yellow 26%, cream 17%, ochre, orange 13%, light grey 13%, pink, salmon 4% (estimated).

### `slab60`: Flats and offices of 1957-1990, not prefabricated

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| three-part windows | 25 / 40 / 45 | 1958-1985 | `s60_three` | `s60_three` | `s60_three` | Etele út, Kelenföld, Óbuda, gaps in the inner districts |
| two-leaf windows | 25 / 45 / 50 | 1957-1985 | `s60_two` | `s60_two` | `s60_two` | Bimbó út, Németvölgyi út, side streets |
| window bands | 5 / 5 / 5 | 1957-1990 | `s60_ribbon` | `s60_ribbon` | `s60_ribbon` | offices, schools: Belgrád rakpart 5, Sas utca 23 |
| window bands, smooth | 42 / 42 / 42 | 1957-1990 | `pub_band` | `pub_band` | `pub_band` | offices, schools: Gyáli út 36, Távíró utca 5, Örs vezér tere 23, Salgótarjáni utca 20, Kruspér utca 2 |
| window grid | 16 / 16 / 16 | 1957-1990 | `off_punched` | `off_punched` | `off_punched` | offices, schools: Etele út 59-61, Lajos utca, Margit körút 43 |
| wide windows over coloured panels | 18 / 18 / 18 | 1957-1990 | `s60_three` | `s60_three` | `s60_three` | offices, schools: Kaffka Margit köz 2-6, Ifjúmunkás utca 1 |
| posts and coloured sheets | 12 / 12 / 12 | 1957-1990 | `pub_panel` | `pub_panel` | `pub_panel` | offices, schools: Dankó utca 4-8, Bláthy Ottó utca 3, Kunigunda útja 35 |
| concrete grid | 7 / 7 / 7 | 1957-1990 | `pub_grid` | `pub_grid` | `pub_grid` | offices, schools: Alsó erdősor 14-16, Ungvár utca 36 |
| upright ribs | 5 / 5 / 5 | 1957-1990 | `pub_ribs` | `pub_ribs` | `pub_ribs` | offices, schools: Hungária körút 112-114, Ond vezér park 5, Losonci tér 2-4 |

Cornice: none 70%, slab 30%. Balconies on 50% / 80% / 80% of the houses: `bal_steel60` 60%, `bal_concrete` 25%, `pan_loggia_glazed` 15%.  Shops on 80% / 30% / 10% of the ground floor fields. Gate: `gate_panel`, `gate_modern`. Walls: light grey 21%, blue 16%, white 16%, beige 10%, ochre, orange 10%, yellow 10% (counted on 19 fronts).

The first two types are for flats, the other seven for offices, schools, shops and hotels (`uses` of the type; `WORK` in `facade_rules.py`). Their weights were counted on photographs of 134 such buildings (`docs/sources/houses_kinds.md`). The surface of their walls is drawn from `OFFICE_WALLS`: rough plaster 31%, smooth plaster 30%, washed concrete 21%, red brick 11%, old brick 5%, yellow brick 2%. Of 12 houses of these years that the map calls office, public, hotel or shop, 11 have no balcony on photographs, so houses of `WORK` get none; the same holds for `modern30`, `socreal` and `panel` (`BARE_AT_WORK`). Their storeys are 3.3 m high.

### `panel`: Prefabricated housing estate

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| two-part windows | 45 / 45 / 45 | 1965-1990 | `pan_two` | `pan_two` | `pan_two` | Óbuda, Kelenföld, Gazdagrét, Őrmező, Újpalota |
| three-part windows | 40 / 40 / 40 | 1965-1990 | `pan_three` | `pan_three` | `pan_three` | Békásmegyer, Füredi utca, Havanna |
| kitchen side | 15 / 15 / 15 | 1965-1990 | `pan_small` | `pan_small` | `pan_small` | rear fronts |

Cornice: none 100%. Balconies on 100% / 100% / 100% of the houses: `pan_loggia` 62%, `pan_loggia_glazed` 38%.  Shops on 35% / 10% / 5% of the ground floor fields. Gate: `gate_panel`. Walls: bare washed concrete 55 %, painted 45 % (estimated).

### `new_res`: Flats after 1990

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| plain windows | 35 / 45 / 60 | 1990-2026 | `new_two` | `new_two` | `new_two` | Angyalföld, Ferencváros, Józsefváros |
| coloured panels | 35 / 35 / 25 | 2003-2026 | `new_colour` | `new_colour` | `new_french` | Váci út, Balázs Béla utca, Corvin sétány |
| tall windows | 30 / 20 / 15 | 2008-2026 | `new_french` | `new_french` | `new_french` | Corvin sétány, Kopaszi-gát, inner districts |

Cornice: none 85%, slab 15%. Balconies on 95% / 95% / 90% of the houses: `new_loggia` 50%, `bal_glass` 50%.  Shops on 80% / 40% / 10% of the ground floor fields. Gate: `door_office`, `door_house`. Walls: white 42%, light grey 17%, cream 12%, red or brown brick 12%, ochre, orange 8%, beige 8% (estimated).

### `new_office`: Offices, hotels and public buildings after 1990

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| curtain wall | 45 / 35 / 30 | 1995-2026 | `off_curtain` | `off_curtain` | `off_curtain` | Váci út, Hungária körút, Millennium quarter |
| grid of stone or render | 35 / 45 / 40 | 1990-2026 | `off_punched` | `off_punched` | `off_punched` | inner districts, Váci út |
| window bands | 20 / 20 / 30 | 1990-2010 | `s60_ribbon` | `s60_ribbon` | `s60_ribbon` | Váci út 191, Budaörsi út |

Cornice: none 90%, slab 10%. Balconies on 10% / 10% / 10% of the houses: `bal_glass` 100%.  Shops on 60% / 30% / 10% of the ground floor fields. Gate: `door_office`. Walls: light grey 35%, beige 22%, white 17%, red or brown brick 9%, cream 9%, dark, sooty grey 9% (estimated).

### `villa`: Old detached villa

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| stucco | 60 / 35 / 15 | 1870-1914 | `vil_ornate` | `vil_ornate` | `vil_ornate` | City Park: Benczúr utca, Városligeti fasor, Andrássy út 90-130; Rózsadomb |
| shutters | 20 / 35 / 50 | 1890-1940 | `vil_shutter` | `vil_shutter` | `vil_shutter` | Svábhegy, Zugliget, Zugló, Hűvösvölgy |
| 1930s | 20 / 30 / 35 | 1925-1945 | `vil_wide` | `vil_wide` | `vil_wide` | Rózsadomb, Pasarét, Sashegy |

Cornice: simple 40%, eaves 40%, classic 20%. Balconies on 70% / 70% / 50% of the houses: `bal_iron` 40%, `bal_concrete` 40%, `bal_baluster` 20%.  Shops on 2% / 1% / 0% of the ground floor fields. Gate: `door_house`. Walls: white 57%, yellow 13%, light grey 10%, cream 10%, beige 7%, ochre, orange 3% (counted on 30 fronts).

### `house`: Detached family house

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| cube and gable houses | 60 / 60 / 60 | 1955-1995 | `hou_three` | `hou_three` | `hou_three` | Rákospalota, Csillaghegy, Pestszentlőrinc, Zugló, Kelenvölgy |
| old low houses | 25 / 25 / 25 | 1850-1945 | `hou_old` | `hou_old` | `hou_old` | Óbuda, Békásmegyer, Pesthidegkút, Budafok, Rákosfalva |
| new houses | 15 / 15 / 15 | 1995-2026 | `new_two` | `new_two` | `new_two` | hills of Buda, outer districts |

Cornice: eaves 85%, slab 15%. Balconies on 40% / 40% / 30% of the houses: `bal_concrete` 50%, `bal_steel60` 30%, `bal_iron` 20%.  Shops on 3% / 2% / 2% of the ground floor fields. Gate: `door_house`, `grd_garage`. Walls: white 19%, cream 19%, beige 16%, yellow 14%, light grey 12%, ochre, orange 7% (estimated).

### `industrial_brick`: Brick factory, mill, engine shed, barracks

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| arched steel windows | 100 / 100 / 100 | 1870-1940 | `ind_arch` | `ind_arch` | `ind_arch` | Kőbánya, Ferencváros mills, Angyalföld, Óbuda gasworks, Eiffel Hall |

Cornice: simple 100%. Shops on 10% / 5% / 0% of the ground floor fields. Gate: `ind_door`, `gate_arch`. Walls: red or brown brick 54%, yellow brick 31%, red render 8%, ochre, orange 8% (estimated).

### `industrial_shed`: Factory hall and warehouse

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| concrete or masonry hall | 50 / 50 / 50 | 1950-1990 | `ind_ribbon` | `ind_ribbon` | `ind_ribbon` | Kőbánya, Kelenföld, Angyalföld, Csepel |
| sheet hall | 50 / 50 / 50 | 1980-2026 | `box_clad` | `box_clad` | `box_clad` | Szerémi út, Budaörsi út, Kőbánya |

Cornice: none 100%. Gate: `ind_door`. Walls: light grey 35%, white 30%, beige 13%, blue 9%, dark, sooty grey 9%, yellow brick 4% (estimated).

### `shed`: Garage, hut, transformer house

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| row of doors | 100 / 100 / 100 | 1920-2026 | `grd_garage` | `blank` | `blank` | housing estates, yards |

Cornice: slab 100%. Gate: `grd_garage`. Walls: light grey 33%, beige 22%, white 17%, dark, sooty grey 17%, cream 11% (estimated).

### `church`: Church and chapel

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| Baroque and neoclassical | 55 / 55 / 50 | 1700-1870 | `chu_arch` | `chu_arch` | `chu_arch` | Víziváros, Krisztinaváros, Óbuda, Belváros |
| neo-Gothic and Romanesque | 45 / 45 / 50 | 1880-1940 | `chu_lancet` | `chu_lancet` | `chu_lancet` | Szilágyi Dezső tér, Rózsadomb, Kőbánya |

Cornice: classic 55%, simple 45%. Gate: `gate_arch`. Walls: yellow 26%, white 22%, cream 15%, red or brown brick 15%, light grey 11%, beige 7% (estimated).

### `palace`: Historic public building and town palace

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| giant order | 45 / 40 / 40 | 1850-1930 | `pal_order` | `pal_order` | `ecl_frame` | ministries, banks, museums, theatres |
| pediments | 40 / 40 / 40 | 1860-1910 | `pal_pediment` | `ecl_hood` | `ecl_frame` | Pollack Mihály tér, Andrássy út, Lipótváros |
| round arches | 15 / 20 / 20 | 1870-1900 | `ecl_arch_ring` | `ecl_arch_ring` | `ecl_frame` | Andrássy út, Bajcsy-Zsilinszky út |

Cornice: classic 100%. Balconies on 80% / 70% / 50% of the houses: `bal_baluster` 100%.  Shops on 15% / 5% / 0% of the ground floor fields. Gate: `gate_arch`. Walls: beige 30%, light grey 18%, cream 15%, yellow 12%, white 9%, red or brown brick 6% (estimated).

### `box`: Supermarket, shopping centre, hall

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| clad box | 100 / 100 / 100 | 1960-2026 | `box_clad` | `box_clad` | `box_clad` | along Budaörsi út, Hungária körút, on every housing estate |

Cornice: none 100%. Shops on 100% / 100% / 100% of the ground floor fields. Gate: `box_entrance`. Walls: light grey 35%, white 27%, beige 15%, dark, sooty grey 12%, red render 8%, ochre, orange 4% (estimated).

### `glasshouse`: Glasshouse

| house type | weight main / side / outer | years | first upper floor | floors between | last floor | where |
|---|---|---|---|---|---|---|
| iron and glass | 100 / 100 / 100 | 1870-2026 | `gla_bay` | `gla_bay` | `gla_bay` | Botanical Garden, Zoo |

Cornice: simple 50%, none 50%. Gate: `door_house`. Walls: white 100% (estimated).

## 4. The pieces

There are 94 pieces. Each has a full description in the JSON: size of the cell, openings with depth and division of the window, and all parts with place, size and depth in centimetres.
Priority 1 is needed everywhere. Priority 2 adds variety. Priority 3 can wait.
The share says on how many houses of the style the piece is seen at least once, over the whole city.

| no | name | what | role | cell | opening: width x height at sill height | share of the houses of a style | author file | priority |
|---|---|---|---|---|---|---|---|---|
| 0 | `blank` | Wall without opening | blind | 2.8 x 4.4 | - | shed 100% | ground | 1 |
| 1 | `ecl_hood` | Window with a straight hood on two brackets | upper | 2.8 x 4.4 | 1.07 x 2.25 at 0.9 | palace 40%, eclectic 22% | eclectic | 1 |
| 2 | `ecl_pediment` | Main floor window with a triangular pediment | upper | 2.8 x 4.4 | 1.15 x 2.45 at 0.75 | eclectic 20% | eclectic | 1 |
| 3 | `ecl_segment` | Window with a segmental pediment on brackets | upper | 2.8 x 4.4 | 1.05 x 2.2 at 0.9 | eclectic 14% | eclectic | 1 |
| 4 | `ecl_arch_ring` | Round arched window in a ring of wedge stones | upper | 2.9 x 4.4 | 1.14 x 2.25 at 0.9, arched | palace 20%, eclectic 4% | eclectic | 1 |
| 5 | `ecl_arch_hood` | Round arched window between colonnettes, straight hood | upper | 2.8 x 4.4 | 1 x 2.2 at 0.9, arched | eclectic 10% | eclectic | 1 |
| 6 | `ecl_frame` | Top floor window in a flat frame | upper | 2.8 x 4.4 | 1.03 x 2.05 at 0.9 | palace 100%, eclectic 30% | eclectic | 1 |
| 7 | `ecl_cartouche` | Window in an eared frame with a cartouche | upper | 2.5 x 4.4 | 1.08 x 2.15 at 0.9 | eclectic 8% | eclectic | 1 |
| 8 | `ecl_pair_hood` | Pair of windows in one frame, common hood | upper | 4.2 x 4.4 | 0.92 x 2.25 at 0.9; 0.92 x 2.25 at 0.9 | eclectic 9% | eclectic | 1 |
| 9 | `ecl_pair_segment` | Pair of windows under one segmental pediment | upper | 4.2 x 4.4 | 0.92 x 2.25 at 0.9; 0.92 x 2.25 at 0.9 | eclectic 6% | eclectic | 1 |
| 10 | `ecl_bifora` | Twin arched lights with a column under one arch | upper | 3.06 x 5 | 0.6 x 2.05 at 0.9, arched; 0.6 x 2.05 at 0.9, arched | eclectic 1% | eclectic | 2 |
| 11 | `ecl_arcade_blind` | Two arched windows with a blind arch between | upper | 4.6 x 4.2 | 1.05 x 2.15 at 0.9, arched; 1.05 x 2.15 at 0.9, arched | eclectic 1% | eclectic | 2 |
| 12 | `ecl_bare` | Window of a house that lost its ornament | upper | 2.8 x 4.4 | 1.07 x 2.15 at 0.9 | eclectic 11% | eclectic | 1 |
| 13 | `ecl_attic` | Low window in the frieze under the main cornice | attic | 2.8 x 1.9 | 0.95 x 0.8 at 0.55 | eclectic (not counted) | eclectic | 2 |
| 14 | `ecl_brick_window` | Window in a brick wall with toothed rendered edges | upper | 2.6 x 4.1 | 1 x 1.95 at 0.95, segmental | eclectic 9% | eclectic | 1 |
| 15 | `ecl_plain` | Window of a plain apartment house in the outer districts | upper | 2.7 x 3.9 | 1.1 x 1.75 at 1.05 | eclectic 23% | eclectic | 1 |
| 16 | `sec_triple` | Wide window of three lights | upper | 3.4 x 4 | 1.92 x 2.05 at 0.85 | secession 71% | secession | 1 |
| 17 | `sec_segment` | Wide window with a flat arch | upper | 3.4 x 4 | 1.92 x 2.05 at 0.85, segmental | secession 25% | secession | 1 |
| 18 | `sec_arch` | Wide round arched window or balcony door in a ring of tiles | upper | 3.4 x 4 | 1.55 x 2.15 at 0.8, arched | secession 31% | secession | 2 |
| 19 | `sec_tall` | Two-leaf window with a relief field above | upper | 2.9 x 4 | 1.1 x 2.25 at 0.85 | secession 29% | secession | 1 |
| 20 | `sec_gable_hood` | Three-part window under a bent hood | upper | 4 x 4.1 | 2.05 x 2.05 at 0.85 | secession 20% | secession | 2 |
| 21 | `sec_pair_columns` | Pair of windows between slender twisted columns | upper | 3.6 x 3.95 | 0.9 x 2 at 0.9; 0.9 x 2 at 0.9 | secession 10% | secession | 2 |
| 22 | `bar_stone` | Window in a flat stone frame | upper | 3.05 x 3.6 | 1.07 x 1.9 at 0.85 | baroque 78% | houses | 1 |
| 23 | `bar_crown` | Window with an eared frame and a crown | upper | 3.5 x 3.6 | 1.1 x 1.9 at 0.85 | baroque 11% | houses | 1 |
| 24 | `bar_pair` | Coupled windows with a cornice | upper | 3.65 x 3.6 | 0.8 x 1.55 at 0.95; 0.8 x 1.55 at 0.95 | baroque 11% | houses | 2 |
| 25 | `bar_niche` | Blind niche between two windows | blind | 3.05 x 3.6 | - | baroque 5% | houses | 3 |
| 26 | `bar_ground` | Ground floor window with an iron basket | ground | 3.05 x 3.9 | 1.08 x 1.6 at 1.1 | baroque 94% | houses | 1 |
| 27 | `mod_four` | Window of four leaves | upper | 4.4 x 3.45 | 2.9 x 1.68 at 0.92 | modern30 17% | modern | 1 |
| 28 | `mod_three` | Window of three leaves | upper | 3.4 x 3.45 | 2.1 x 1.6 at 0.95 | modern30 32% | modern | 1 |
| 29 | `mod_two` | Window of two leaves in a thin frame | upper | 2.3 x 3.45 | 1.3 x 1.72 at 0.9 | modern30 76% | modern | 1 |
| 30 | `mod_small` | Small window of a bathroom or stair | upper | 1.9 x 3.45 | 0.7 x 1 at 1.55 | modern30, socreal, slab60 (not counted) | modern | 3 |
| 31 | `mod_french` | French window with a guard rail | upper | 2.66 x 3.4 | 1.15 x 2.6 at 0.15 | modern30 16% | modern | 2 |
| 32 | `soc_window` | Two-leaf window in a flat frame | upper | 3.3 x 3.1 | 1.2 x 1.55 at 0.9 | socreal 100% | modern | 1 |
| 33 | `soc_hood` | Accented window with a hood | upper | 3.3 x 3.1 | 1.2 x 1.6 at 0.9 | socreal 27% | modern | 2 |
| 34 | `s60_ribbon` | Part of a continuous window band | upper | 3.2 x 2.9 | 3.1 x 1.18 at 0.95 | new_office 24%, slab60 11% | modern | 1 |
| 35 | `s60_three` | Three-part window with an apron panel | upper | 3.3 x 2.9 | 2.1 x 1.45 at 0.9 | slab60 42% | modern | 1 |
| 36 | `s60_two` | Two-leaf window without frame | upper | 2.8 x 2.9 | 1.5 x 1.45 at 0.9 | slab60 100% | modern | 1 |
| 37 | `pan_two` | Panel with a two-part window | upper | 3 x 2.75 | 1.68 x 1.35 at 0.85 | panel 100% | modern | 1 |
| 38 | `pan_three` | Panel with a three-part window | upper | 3.4 x 2.75 | 2.1 x 1.35 at 0.85 | panel 40% | modern | 1 |
| 39 | `pan_small` | Panel with a kitchen window | upper | 2.4 x 2.75 | 0.9 x 1.35 at 0.85 | panel 15% | modern | 2 |
| 40 | `pan_blank` | Panel without opening | blind | 3 x 2.75 | - | panel 47% | modern | 2 |
| 41 | `pan_loggia` | Open loggia | balcony | 3 x 2.75 | 2.6 x 2.5 at 0.1 | panel 53% | modern | 1 |
| 42 | `pan_loggia_glazed` | Loggia closed with glass by its owner | balcony | 3 x 2.75 | 2.6 x 1.4 at 1.12 | panel 32%, slab60 11% | modern | 2 |
| 43 | `pan_stair` | Stair window strip | stair | 3 x 2.75 | 1.4 x 2.35 at 0.2 | panel, slab60 (not counted) | modern | 2 |
| 44 | `new_two` | Two-leaf window flush in render | upper | 3.4 x 2.95 | 1.7 x 1.45 at 0.85 | new_res 100%, house 15% | modern | 1 |
| 45 | `new_french` | Tall window with a glass or bar guard | upper | 2.6 x 2.95 | 1.1 x 2.35 at 0.08 | new_res 49% | modern | 1 |
| 46 | `new_colour` | Window with a coloured panel beside it | upper | 3.4 x 2.95 | 1.4 x 1.45 at 0.85 | new_res 31% | modern | 1 |
| 47 | `new_loggia` | Loggia with a glass parapet | balcony | 3.4 x 2.95 | 3.1 x 2.55 at 0.08 | new_res 46% | modern | 1 |
| 48 | `off_curtain` | Curtain wall | upper | 3 x 3.5 | 2.92 x 3.42 at 0.04 | new_office 88% | modern | 1 |
| 49 | `off_punched` | Deep window in a stone or metal grid | upper | 2.7 x 3.5 | 1.5 x 1.9 at 0.8 | new_office 100% | modern | 1 |
| 50 | `vil_shutter` | Villa window with shutters | upper | 3.2 x 3.6 | 1.2 x 1.95 at 0.85 | villa 74% | houses | 1 |
| 51 | `vil_ornate` | Villa window with a stucco frame and key stone | upper | 3.3 x 4.2 | 1.35 x 2.25 at 0.85, segmental | villa 19% | houses | 1 |
| 52 | `vil_wide` | Wide villa window of the 1930s | upper | 3.6 x 3.4 | 1.7 x 1.6 at 0.9 | villa 67% | houses | 1 |
| 53 | `hou_three` | Window of a family house | ground | 3.7 x 3 | 1.8 x 1.45 at 0.9 | house 100% | houses | 1 |
| 54 | `hou_old` | Window of an old one-storey house | ground | 2.7 x 3.2 | 0.95 x 1.35 at 0.95 | house 25% | houses | 1 |
| 55 | `ind_arch` | Factory window with a flat arch and steel bars | upper | 3.6 x 5.2 | 1.9 x 3.1 at 1.3, segmental | industrial_brick 100% | houses | 1 |
| 56 | `ind_ribbon` | High window band of a shed | ground | 5 x 6 | 4.4 x 1.3 at 3.6 | industrial_shed 100% | houses | 1 |
| 57 | `ind_door` | Sectional loading door | gate | 5 x 6 | 3.6 x 4 at 0 | industrial_shed 100%, industrial_brick 70% | houses | 1 |
| 58 | `chu_arch` | Church window with a round arch | upper | 5 x 10 | 1.7 x 5.2 at 3.2, arched | church 100% | houses | 1 |
| 59 | `chu_lancet` | Pointed church window between buttresses | upper | 4.6 x 10 | 1.3 x 5.6 at 2.8, pointed | church 72% | houses | 2 |
| 60 | `pal_order` | Window between giant pilasters or half columns | upper | 3.8 x 5.4 | 1.4 x 2.9 at 0.9, arched | palace 40% | eclectic | 1 |
| 61 | `pal_pediment` | Large window with pediment and balustrade | upper | 3.4 x 5 | 1.3 x 2.5 at 0.95 | palace 40% | eclectic | 1 |
| 62 | `box_clad` | Sheet cladding of a hall or supermarket | ground | 6 x 6 | - | box 100%, industrial_shed 72% | houses | 1 |
| 63 | `box_entrance` | Glass front of a supermarket | gate | 6 x 6 | 5.2 x 3 at 0 | box 100% | houses | 2 |
| 64 | `gla_bay` | Glasshouse bay | ground | 2.4 x 4.4 | 2.3 x 3.8 at 0.6 | glasshouse 100% | houses | 3 |
| 65 | `bal_baluster` | Stone balcony with balusters | balcony | 2.8 x 4.4 | 1.1 x 2.85 at 0.05 | palace 63%, eclectic 16%, villa 7% | balconies | 1 |
| 66 | `bal_iron` | Balcony with an iron railing | balcony | 2.8 x 4.4 | 1.1 x 2.85 at 0.05 | socreal 27%, eclectic 25%, secession 21% | balconies | 1 |
| 67 | `bal_bowed` | Balcony with a bowed railing | balcony | 3.4 x 4 | 1.5 x 2.7 at 0.05 | secession 38% | balconies | 1 |
| 68 | `bal_concrete` | Balcony with a solid parapet | balcony | 3.4 x 3.45 | 1.7 x 2.45 at 0.05 | modern30 51%, villa 32%, socreal 27% | balconies | 1 |
| 69 | `bal_steel60` | Balcony with a steel railing and sheets | balcony | 3.3 x 2.9 | 1.6 x 2.2 at 0.05 | slab60 42%, house 9% | balconies | 1 |
| 70 | `bal_glass` | Balcony of a new block | balcony | 3.4 x 2.95 | 2.2 x 2.3 at 0.05 | new_res 46%, new_office 8% | balconies | 1 |
| 71 | `ori_old` | Closed bay window | balcony | 3.2 x 4.2 | 1.3 x 1.9 at 0.9 | secession 25%, eclectic 5% | balconies | 2 |
| 72 | `yard_gallery` | Door and kitchen window of a flat on the access gallery | upper | 3 x 4.2 | 0.95 x 2.45 at 0.05; 0.95 x 1.55 at 0.95 | eclectic 75%, secession 60% | houses | 1 |
| 73 | `yard_window` | Courtyard wall without gallery | upper | 3 x 4.2 | 0.9 x 1.6 at 0.95 | baroque 100%, modern30 50%, secession 40% | houses | 1 |
| 74 | `yard_shaft` | Light shaft window | upper | 2 x 4.2 | 0.6 x 0.9 at 1.6 | eclectic, secession (not counted) | houses | 3 |
| 75 | `gate_arch` | Arched gate of an apartment house | gate | 3.2 x 5.2 | 2.05 x 4.15 at 0, arched | palace 100%, church 100%, eclectic 60% | ground | 1 |
| 76 | `gate_rect` | Straight gate with a transom light | gate | 2.9 x 5 | 1.9 x 4 at 0 | socreal 40%, eclectic 40%, secession 30% | ground | 1 |
| 77 | `gate_baroque` | Carriage gate with a basket arch | gate | 3.4 x 3.9 | 2.45 x 3.1 at 0, segmental | baroque 100% | ground | 1 |
| 78 | `gate_secession` | Art Nouveau gate of iron and glass | gate | 3.4 x 4.8 | 2 x 3.6 at 0, arched | secession 70% | ground | 2 |
| 79 | `gate_modern` | Entrance of the 1930s: steel and glass in a stone frame | gate | 3.8 x 4.5 | 2.7 x 3.3 at 0 | modern30 100%, socreal 60%, slab60 40% | ground | 1 |
| 80 | `gate_panel` | Stair entrance of an estate block | gate | 3.6 x 2.9 | 2.6 x 2.3 at 0 | panel 100%, slab60 60% | ground | 1 |
| 81 | `door_house` | Front door of a villa or family house | gate | 3.4 x 3.2 | 1.3 x 2.45 at 0.15 | villa 100%, glasshouse 100%, house 75% | ground | 1 |
| 82 | `door_office` | Glass entrance of an office or a new block | gate | 4.5 x 4 | 3.6 x 3 at 0 | new_office 100%, new_res 60% | ground | 1 |
| 83 | `shop_arch` | Shop in an arched opening of the ground floor | shop | 3 x 5.2 | 2.05 x 3.55 at 0, arched | eclectic 13%, secession 8%, palace 4% | ground | 1 |
| 84 | `shop_rect` | Shop in a straight opening with a sign board | shop | 3 x 5 | 2.2 x 3.3 at 0 | secession 20%, eclectic 14%, modern30 10% | ground | 1 |
| 85 | `shop_wood` | Wooden shop front of 1880-1930 | shop | 3.2 x 5 | 1.9 x 2.7 at 0 | secession 6%, eclectic 4%, baroque 3% | ground | 2 |
| 86 | `shop_wide` | Wide shop window of 1930-1990 | shop | 3.6 x 4.4 | 2.9 x 2.85 at 0.35 | new_res 29%, new_office 24%, modern30 20% | ground | 1 |
| 87 | `shop_shutter` | Closed shop: roller shutter down | shop | 3 x 4.8 | 2.2 x 3.2 at 0 | secession 6%, eclectic 6%, modern30 3% | ground | 1 |
| 88 | `grd_arch` | Arched ground floor window in rustication | ground | 2.8 x 5.2 | 1.3 x 2.7 at 1.3, arched | palace 73%, eclectic 17% | ground | 1 |
| 89 | `grd_rect` | Ground floor window of an apartment house | ground | 2.8 x 5 | 1.1 x 2.2 at 1.45 | secession 68%, eclectic 50%, palace 24% | ground | 1 |
| 90 | `grd_modern` | Ground floor window of 1930-1960 with a stone base | ground | 3.3 x 4.3 | 1.6 x 1.6 at 1.35 | modern30 73%, slab60 33%, socreal 27% | ground | 1 |
| 91 | `grd_garage` | Garage door | gate | 3 x 2.8 | 2.45 x 2.15 at 0 | shed 100%, new_res 31%, house 25% | ground | 1 |
| 92 | `grd_blank` | Blank base with vents and pipes | blind | 2.8 x 4 | - | eclectic, modern30, socreal, slab60 (not counted) | ground | 2 |
| 93 | `bal_iron_pair` | Wide balcony before a pair of doors | balcony | 4.2 x 4.4 | 0.95 x 2.95 at 0.05; 0.95 x 2.95 at 0.05 | eclectic 5% | balconies | 1 |
| 103 | `pub_band` | Part of a window band in a smooth wall | upper | 3.2 x 3.3 | 3.1 x 1.55 at 1 | slab60 | offices | 1 |
| 104 | `pub_panel` | Wide window over a coloured sheet, between thin posts | upper | 3 x 3.3 | 2.94 x 1.74 at 0.98 | slab60 | offices | 1 |
| 105 | `pub_grid` | Large pane behind a grid of concrete | upper | 3.6 x 3.3 | 3.3 x 2.25 at 1 | slab60 | offices | 1 |
| 106 | `pub_ribs` | Narrow window between upright ribs | upper | 3 x 3.3 | 1.26 x 1.65 at 0.95 | slab60 | offices | 1 |
| 101 | `bal_bars30` | Concrete balcony with straight thin bars, door of three leaves | balcony | 3.3 x 3.45 | 2.1 x 2.5 at 0.05 | modern30 (designed houses only) | balconies | 1 |
| 102 | `ori_box30` | Closed box before the wall with windows at its sides | balcony | 3.4 x 3.45 | - | modern30 (designed houses only) | balconies | 1 |

### Windows of 1860-1914 in detail

Measured on Andrássy út 17, Fortuna utca 5 and Belgrád rakpart 2: outer frame 5 to 7 cm wide in view, middle post 11 to 12 cm, cross bar 21 to 23 cm with its moulding, thin bars 3 cm. In houses before 1850 the
cross bar sits lower, 36 % of the height below the top instead of 27 %, and every leaf has one more bar. Old windows have two layers of casements, 15 to 20 cm apart (typical value, not measured), so the inner frames show as a second, darker line behind the first.

### Things that run along the wall

- String courses: 0.24 m high, 0.11 m out. In eclectic houses they lie above the ground floor, often also at every floor, and carry the window sills.
- Jointed ground floor: courses of 0.45 m (measured 0.26 to 0.53 m on five houses in the Castle). Joints 4 cm wide and 3 cm deep.
- Joints over the whole wall (`rustic` 4): courses of 0.36 m, joints 2 cm wide. On about one house of ten in main streets (estimate).
- Plinth: 0.8 m in side streets, with a basement window under two of three axes. Under shops only 0.3 m.
- Downpipes: 12 cm wide, at the border of two houses. The lowest 1.6 m is dark cast iron.

## 5. Colours

The shares of the colour classes were counted by eye. The swatches are pixels of the same walls, corrected as told in the sources page. They describe the wall in soft light, without sun.
They are duller than one remembers. This is right: a memory of a "yellow" house is usually a beige one in evening sun. Let the sun of the game add the warmth.

| letter | class | samples | swatches from dark to light, with weight |
|---|---|---|---|
| W | white | 50 | #a8aaab 16%, #bdbab6 22%, #c3bfb9 30%, #d6d2c8 18%, #e0dfdb 14% |
| G | light grey | 61 | #767c76 2%, #aca8a5 34%, #bab7b2 36%, #c7c3bc 25%, #cbcacb 3% |
| D | dark, sooty grey | 11 | #525456 27%, #56544d 9%, #68665d 27%, #888386 27%, #968c89 9% |
| C | cream | 36 | #b9b1a6 11%, #bcb8b1 31%, #cfc0aa 28%, #d8d2cb 17%, #e3deda 14% |
| B | beige | 62 | #9e8c7d 11%, #afa49d 32%, #b8b2ad 24%, #c2b5a3 16%, #d8cdc6 16% |
| Y | yellow | 15 | #b0914e 27%, #bea272 20%, #bbaa72 13%, #cbbd98 33%, #ecca82 7% |
| O | ochre, orange | 8 | #a48348 12%, #b99c6d 12%, #ba9d7b 25%, #d3a76f 38%, #d6b082 12% |
| T | brown | 9 | #746356 22%, #797269 11%, #847a70 33%, #957f62 22%, #b8b4a1 11% |
| P | pink, salmon | 20 | #9e7e6f 10%, #c79e87 15%, #c8a788 15%, #bba79e 35%, #cfc5be 25% |
| R | red render | 9 | #9f483d 11%, #a7513a 22%, #9f6f6c 22%, #bd765a 22%, #cf744c 22% |
| K | red or brown brick | 16 | #9a654e 12%, #9b8376 31%, #a3867c 19%, #b68557 6%, #cea68f 31% |
| L | yellow brick | 2 | #b69b66 50%, #c9b39b 50% |
| N | green | 10 | #919789 10%, #a5a79a 30%, #99a893 20%, #bdbea4 30%, #c5c7a9 10% |
| U | blue | 4 | #65849c 25%, #8396b1 25%, #a1a1a4 25%, #96abad 25% |

- Trim (frames, hoods, cornice): lighter than the wall on 55 % of eclectic houses, the same colour on 30 %, stone grey on 15 %.
- Window frames of eclectic houses: white 54 %, brown 24 %, oxblood 8 %, natural oak 6 %, green 4 %, grey 4 %.
- Soot: it stays under cornices, hoods and sills and on every ledge. Rain washes the free wall between the windows. So a dirty house is light in the middle of the wall and black under everything that stands out.
- Missing render: one eclectic house of six shows bare brick, mostly at the foot, under balconies and beside broken gutters. In the middle of the wall it is rare: 3 of the 35 eclectic houses in `photos.json`, one of them badly. The shader gives large patches to 12 % of the neglected houses (chosen by eye) and none to concrete slabs and new houses.
- Joints of cut stone: 11 of those 35 houses, most of them on Andrássy út and the boulevards, have them above the ground floor too. The rule (`JOINTED`) gives 26 % on main streets and 14 % in side streets; the second number is a guess.
- Housing estates: 55 % bare washed concrete, 45 % painted, white and cream first, then yellow, salmon, light green and light blue, with one stronger accent on stairs or loggias.

### Houses that somebody has looked at

`pipeline/facades_ref/seen_colours.txt` holds the style and the colour class of about 1130 real houses, read by eye from photographs: one line for each, `osm id|style letter and colour letter|address`. `facade_rules.py` takes both from there
(`seen_houses`). Paint of such a house keeps 60 to 85 % of the colour of its swatch (`SEEN_FADED`; 75 to 100 % on the baroque houses of the Castle, which are painted afresh); the paint of all others fades to 35 to 95 % (`FADED`), except one house in ten that was painted lately. Before this list the rules had the right style for 72 % of these houses.

Two corrections of the swatches (`warm`): yellow walls lose the green cast and grey walls the violet one that the light of the sky gives them on photographs; a grey paint has at least b* = 2 (`LEAST_YELLOW`).
On the show streets (`LOOKED_AFTER`: Andrássy út, Váci utca, the squares around Parliament and Basilica, the Castle) dirt ends at 0.5, so no plaster has fallen there. That is general knowledge, not a count.

The mean chroma of 39 walls measured by hand in photographs is 12.0 (median 7.7); the same houses had 7.2 in the game before. Yellow and brown paints keep a little red (`WARM`), because the pictures were taken in the light of the sky and turned them into khaki.

Bias to know: people photograph beautiful houses. The Castle has many red, green and blue houses in our count because many of them are photographed. Outside the Castle use the eclectic list.

## 6. Roofs, yards, fire walls

- Eclectic houses: dull red tiles, 30 to 35 degrees to the street. From the street one sees them only from far away, because the cornice hides them. Side wings around the yard have single slopes towards the yard.
- Baroque houses of the Castle: 42 to 48 degrees, vivid old tiles, two to four small eyebrow dormers of 0.9 x 0.35 m.
- Chimneys: 6 to 12 brick stacks for each old house, 0.5 x 1.2 to 3.0 m, up to 2.5 m above the ridge, along the fire walls. They make the skyline.
- Flat roofs after 1930: lift heads of 3 x 4 x 2.8 m, vents, aerials.
- Yard galleries: 1.0 to 1.2 m deep, slab 0.14 m, iron brackets every 1.5 to 3 m, iron railing 0.95 to 1.05 m high with a bar every 13 cm. They run on two sides of narrow yards and on three or four sides of wide ones. Doors and kitchen windows of the flats open on them.
- Fire walls: rough render or bare brick, dark strips of old chimneys every 3 to 5 m, the outline of a lost house, a few small windows. Some carry murals over the whole wall, mostly in district VII.

## 7. Ground floor and street

- Gates: 1.96 x 4.21 m (13 measured), arched on 6 of 10 eclectic houses, in the middle axis on 6 of 10. Baroque gates are wide and low: 2.47 x 3.11 m (8 measured), with a flat arch.
- Shop openings: 1.57 x 3.46 m on average. The sign is a board between the shop window and the first floor, or stands across the arch at its springing.
- House numbers: plates of 18 to 21 cm, 2.2 to 3.4 m above the ground, beside the gate. White enamel with black figures is the most common (estimate).
- Street name plates: white enamel, black line around, four screws, about 2.3 times as wide as high. Top line small: "III. kerület, Óbuda". Middle line large: the street. Bottom line: the house numbers of the block with a small feathered arrow, "7 → 6". Letters with serifs. In districts V, VIII and XIII some old plates sit in a black cast iron frame.
- Graffiti: up to 2.1 m, on one house of four in main streets and on every second one in side streets of Pest. Where it was painted over, a patch of slightly wrong colour stays.
- Pavements, kerbs, setts, lamps, bins, bollards, advertising columns, tram stops and the colours of parked cars are in the JSON under `street` and `cars`.

## 8. Real houses on the best known streets

`landmark_facades` lists 283 houses with wall colour, storeys, special features, OSM number and photograph. Use the list to override the rules for these houses: a skater who knows the city will look for them.

| street | houses | with OSM number | examples |
|---|---|---|---|
| Andrássy út | 51 | 51 | 1: corner house, round bays at both corners, columns over two floors, balustrade on the roof; 2: giant pilasters over two floors, continuous balconies |
| Ferenc körút | 31 | 31 | 2-4: pale upper floors over a yellow base, rounded corner; 6: pale, two balconies |
| Váci utca | 31 | 31 | 3: department store, giant columns between wide glass, grey stone; 11B: department store, stone ribs, rounded corner |
| József körút | 19 | 17 | 6: ochre and red brick, rounded corner, arched windows; 7: half columns and figures over two floors, balustrade with vases |
| Szent István körút | 19 | 17 | 1: thick frames, dark windows; 2: pale yellow corner house with a tower, many balconies |
| Belgrád rakpart | 18 | 17 | 2: grey stone slabs, windows of four leaves, round balconies at both ends; 3-4: pale yellow brick, balconies with balusters over the full middle part on five floors |
| Országház utca | 17 | 15 | 4: mustard yellow, white frames, red-brown gate; 5: white with pink fields, dark columned gate |
| Erzsébet körút | 15 | 14 | 1-3: pale yellow corner house with a dome; 2: ochre corner house, stone pediments |
| Úri utca | 14 | 14 | 6: smooth ochre yellow, stone frames; 15: pale green, white frames, red stone base |
| Teréz körút | 12 | 12 | 3: brown brick, cream bay windows under tiled roofs at both ends; 11: bright orange-red with white frames |
| Vámház körút | 12 | 12 | 2: Corinthian pilasters over two floors; 5: arched windows, balcony with balusters |
| Fortuna utca | 11 | 11 | 3: white with black shutters, letters on the wall, red awning; 5: yellow fields between white strips, grey stone frames, dark brown windows |
| Bartók Béla út | 8 | 8 | 29: corner bays, thin stucco; 40: studio wing with curved gables, yellow with brown brick lines |
| Rákóczi út | 8 | 8 | 7: pointed arches, loggias in the middle, small turrets on the roof line; 11: corner house, small pointed turrets |
| Tárnok utca | 5 | 5 | 1: white, stone gate, dark red windows, eyebrow dormers; 3: white, strip of dormers |
| Pozsonyi út | 4 | 3 | 20: corner balconies with solid parapets; 25: white, bay windows over five floors |
| Károly körút | 3 | 3 | 5: white block with a small tower; 13-15: red brick blocks around a garden, regular window grid |
| Apáczai Csere János utca | 2 | 2 | 1: end wall of the 1960s with a relief and one strip of narrow windows; 7: long block of equal fronts, arched ground floor |
| Múzeum körút | 2 | 2 | 7: red-brown brick, arched windows; 15: rich middle axis with figures, bowed iron balconies |
| Bem rakpart | 1 | 1 | 30: concrete bands and long windows of the 1970s |

## 9. From this file to the 64 bytes of a house

| field of `facade_table.py` | take it from |
|---|---|
| floorH, groundH | formula in section 2 |
| bay | cell width of the chosen window piece |
| pier | `end_pier` of the style |
| plinth, cornice, corniceKind | `plinth`, `cornice.height`, `cornice.kinds` |
| wall | one entry of `colours.wall` by weight |
| trim | `colours.trim_rule`: lighter = half way from the wall to #ebe6da |
| frame | `colours.frame` |
| base | `colours.base_rule` |
| mod1, mod2, modTop | `pieces.main`, `pieces.upper`, `pieces.top` of the house type |
| modGround, shop, door, modYard | `ground_floor.window_pieces`, `shop_pieces`, `gate_pieces`, `yard.pieces` |
| balcony, balconyShare | `balcony.pieces` or the list of the house type, `balcony.houses` |
| courses, rustic, quoins, parapet | the house type (`courses`, `rustic`) and the style (`quoins`, `parapet`) |
| dirt | `dirt` |

Two things that did not fit at first have fields of their own since 26 December:

- balconies on single floors: `balconyFloors`, one bit for each floor; the chances are in `balcony.floors`
- two pieces in turn on one storey: `mod1b` and `modTopB`

## 10. What is not certain

- The weights of the house types were estimated by eye from contact sheets, not counted.
- Sizes marked with e were not measured. All sizes of `new_res`, `new_office`, `house`, the industrial styles, `church`, `palace`, `box` and `glasshouse` are of this kind.
- Depths of ornament are typical values. A photograph from the front does not show them. Measured depths: window recess on 15 fronts and cornice overhang on 9.
- The measured houses stand on well-known streets. We compared the rule with laser heights of 1,739 roofs, storey by storey (table in `docs/sources/facades.md`). It fits for eclectic houses of two to four storeys, for the 1930s, for flats of 1957-1990 of one to five storeys and for new flats.
- Three rules were corrected by that comparison, not by measured fronts. Eclectic houses of five and six storeys have lower storeys (3.8 m, `storey_by_levels`). Villas of three storeys too (3.0 m). Flats of 1957-1990 without shops have a ground floor of 3.3 m, not 4.8 m (`ground_without_shops`).
- Panel blocks with the tag "10 storeys" are as tall as those with 11 (33.2 m and 32.9 m). The tag probably leaves out the ground floor. Draw such a block with 11 rows of windows.
- Sizes of street furniture are typical values and not measured.
