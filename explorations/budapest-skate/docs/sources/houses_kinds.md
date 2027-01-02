# Kinds of houses for those without a photograph: what was looked at (2 January 2027)

Photographs were looked at by eye while the kinds were made; nothing of them is in the game. All from Wikimedia Commons, by Globetrotter19, CC BY-SA 3.0 or 4.0, except where the table says something else.

## Offices, schools and other public buildings of 1957 to 1990

The readings of 1,594 houses (`docs/handover/readings/`) have 134 such buildings. Their words were counted: how the windows are ordered, and what the walls are made of. 13 descriptions do not say how the windows are ordered.

| order of the windows | buildings | type in `docs/facades.json`, style slab60 | piece | weight |
|---|---|---|---|---|
| bands of windows over the whole front | 51 | "window bands, smooth" (wall of plaster, brick or concrete), "window bands" (stone slabs between the bands) | `pub_band`, `s60_ribbon` | 42 and 5 |
| single windows in a plain wall | 40 | "window grid" | `s60_two`, `s60_three` | 16 |
| single wide windows with a coloured panel below | part of the 40 and of the 15 below | "wide windows over coloured panels" | `s60_three` | 18 |
| thin posts with coloured sheets between them | 15 | "posts and coloured sheets" | `pub_panel` | 12 |
| grid of concrete before large panes | 8 | "concrete grid" | `pub_grid` | 7 |
| upright ribs, narrow windows between them | 7 | "upright ribs" | `pub_ribs` | 5 |

The 40 single windows were shared out between two types by eye, because the words do not say how wide the windows are.

Walls: plaster 77, washed or bare concrete 26, brick 22, stone slabs 5, metal 4. The rule draws the surface with these shares (`OFFICE_WALLS` in `facade_rules.py`), except for the types whose order belongs to one material.

Photographs that were open:

| house | title | year |
|---|---|---|
| Gyáli út 36 | Gyáli Straße 36, 2024 Ferencváros.jpg | 2024 |
| Dankó utca 4-8 | Dankó utca 4, 2018 Józsefváros.jpg | 2018 |
| Kaffka Margit köz 2-6 | Kaffka Margit Gasse 2-6, S, 2021 Nagyzugló.jpg | 2021 |
| Alsó erdősor 14-16 | Alsóerdő sor Straße 14-16, 2024 Erzsébetváros.jpg | 2024 |
| Hungária körút 112-114 | Hungária Straße 112-114, 2021 Istvánmező.jpg | 2021 |
| II. János Pál pápa tér 7 | Kormányépület, II. János Pál pápa tér 7, 2016 Józsefváros.jpg | 2016 |
| Távíró utca 5 | Távíró Straße 5, 2024 Ferencváros.jpg | 2024 |
| Sas utca 23 | Sas Straße 23, 2021 Lipótváros.jpg | 2021 |
| Damjanich utca 41-43 | Damjanich Straße 41-43, Mitte, 2021 Erzsébetváros.jpg | 2021 |
| Mogyoródi út 59-63 | Mogyoródi Straße 59-63, NO, 2021 Nagyzugló.jpg | 2021 |
| Pétervárad utca 11-17 | Pétervárad Straße 11-17, W, 2023 Zugló.jpg | 2023 |
| Újváros park 2 | Újváros park 2, N, 2025 Alsórákos.jpg | 2025 |
| Erzsébet királyné útja 35-37 | Erzsébet királyné Straße 35-37, N, 2020 Zugló.jpg | 2020 |
| Rátót utca 18-20 | Bürogebäude, Rátót Straße 18-20, 2025 Alsórákos.jpg | 2025 |
| Ungvár utca 36 | Ungvár Straße 36, S, 2025 Alsórákos.jpg | 2025 |
| Örs vezér tere 23 | Örs vezér Platz 23, 2025 Rákosfalva.jpg | 2025 |
| Ond vezér park 5 | Ond vezér park 5, NW, 2025 Rákosfalva.jpg | 2025 |
| Bláthy Ottó utca 3 | Bláthy Ottó Straße 3-5, SW, 2023 Józsefváros.jpg | 2023 |
| Fogarasi út 7 | Fogarasi Straße 7, 2021 Zugló.jpg | 2021 |
| Salgótarjáni utca 20 | Salgótarjánistrasse 20, SO, 2023 Kőbánya.jpg | 2023 |
| Napfény utca 26 | Napfény Straße 26, 2024 Ferencváros.jpg | 2024 |
| Várna utca 12-14 | Várna Straße 12-14, 2021 Zugló.jpg | 2021 |
| Kunigunda útja 35 | Kunigunda Straße 35, viergeschossiges Gebäude, 2021 Kaszásdűlő.jpg | 2021 |
| Haller utca 27 | Hallerstrasse 27, NW, 2025 Ferencváros.jpg | 2025 |
| Kőbányai út 30 | Kőbányai Straße 30-36, W Direktion Gebäude, 2021 Kőbánya.jpg | 2021 |
| Losonci tér 2-4 | Losonciplatz 2, 2024 Józsefváros.jpg | 2024 |
| Ifjúmunkás utca 1 | Ifjúmunkásstrasse 1, 2025 Ferencváros.jpg | 2025 |

What was seen and went into the pieces: the parapets between bands of windows are smooth and go over the whole front without a joint; the posts of the windows are white or grey plastic today, every 1.0 to 1.2 m; coloured sheets are light blue, moss green, ochre and caramel, paler than the accents of blocks of flats; a concrete grid stands about 30 cm before the glass; ribs are of washed concrete or ribbed metal. Not made: the round dark red steel columns of Hungária körút 112-114, single strips of colour above some windows (Gyáli út 36).

## The 1930s

| house | title | year |
|---|---|---|
| Bajcsy-Zsilinszky út 19/a | Bajcsy-Zsilinszky út 19A, facade, 2020 Terézváros.jpg | 2020 |
| Belgrád rakpart 12 | Belgrád Kai 12, Fassade, 2021 Belváros-Lipótváros.jpg | 2021 |

Two pieces were missing and were made: `bal_bars30`, a concrete slab with a railing of straight thin bars before a wide door with three leaves, and `ori_box30`, a closed box before the wall with windows at its sides too.

## Blocks of flats built of slabs

See `estates.md`.
