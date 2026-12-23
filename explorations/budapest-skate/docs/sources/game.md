# Sources of the rules: places, outlines and facts

The tasks of the game stand at real places, and each of them ends with one line that says something true about the place.
This file says where the positions and the facts come from. Everything was read on 23 December 2026.

| Source | Address | Licence | Author | What was used |
|---|---|---|---|---|
| OpenStreetMap | `RAW/bp.osm.pbf`, cut from the BBBike extract of Budapest | ODbL 1.0 | © OpenStreetMap contributors | outlines of the thirteen districts, streets and paths of all routes, lines of trams and railways, towers, pools, monuments, outlines of the 283 places of respect, houses and water for the checks |
| Wikipedia in Hungarian and English | see the table below | CC BY-SA 4.0 | the authors of each article, listed in its history | facts only, told in our own words |
| We Love Budapest | two articles, see the table | facts only | welovebudapest.com | the length of the Faluház, the first painted fire wall |

The articles were stored as plain text in `BUILD/game/pages/` with their address and date (`index.jsonl`); `pipeline/game/wiki.py`
fetches and searches them. No sentence of an article was copied or translated into the game.

## Facts, task by task

"hu" and "en" stand for `https://hu.wikipedia.org/wiki/` and `https://en.wikipedia.org/wiki/`.

| Task | What the game says | Source |
|---|---|---|
| v1 | hotels and nine cafés along the promenade, all looking at the river | hu Dunakorzó |
| v2 | rank 7 in National Geographic's list of tram rides, 2012; the game says "among the ten finest" | hu 2-es villamos (Budapest) |
| v3 | two gates of the town wall at the ends of the street, their plans in the paving | hu Váci utca |
| i1 | outer row of trees changed to Japanese cherries in 2006 and 2009 | hu Tóth Árpád sétány |
| i2 | seven towers for seven chieftains, built from 1899, never a fortress | hu Halászbástya, en Fisherman's Bastion |
| i3 | opened in 1870, second of its kind in Europe, 50 metres of height, two minutes | hu Budavári Sikló |
| ii1 | Gül Baba, a dervish, died in 1541; that the hill has its roses and its name from him is a legend, and the game says "they say" | hu Gül Baba türbéje, hu Rózsadomb (Budapest) |
| ii2 | the Ganz works stood here; first transformer in 1885 by Déri, Bláthy and Zipernowsky | hu Millenáris Park |
| ii3 | 22 homes on small plots, opened in 1931; 22 architects, counted in the list of the article | hu Napraforgó utcai kísérleti lakótelep |
| iii1 | aqueduct of the early second century, five kilometres long, water in clay pipes | hu Aquincumi vízvezeték |
| iii2 | "Várakozók", bronze, by Imre Varga, 1986; his collection is in Laktanya utca | hu Varga Imre (szobrász) |
| iii3 | 315 metres, 15 staircases, ten floors, about three thousand people | https://welovebudapest.com/cikk/2025/01/06/latnivalok-es-kultura-obudai-faluhaz-magyarorszag-legnagyobb-lakoepulete/ |
| vi1 | "the Broadway of Pest" | hu Nagymező utca |
| vi2 | opened in 1896, first electric underground on the continent; the city did not want rails on the avenue | hu Millenniumi Földalatti Vasút, en Line M1 (Budapest Metro) |
| vi3 | plane tree in front of the Hübner house, about 150 years old, 30 metres high, one of the last of its row | hu Kodály körönd |
| vii1 | the first wall painted in an organised way was one on Károly körút, in 2009 | https://welovebudapest.com/cikk/2014/07/02/budapest-arcai-flor-peter-a-szines-varos-fotitkara/ |
| vii2 | ruin bars in abandoned houses; Szimpla Kert opened in 2004 as the first; Kazinczy utca 14 | hu Romkocsma, en Ruin bar, hu Kazinczy utca (Budapest) |
| vii3 | lines 4 and 6, the busiest pair of tram lines in Europe; the ring road follows a former arm of the Danube | hu 4-es villamos (Budapest), hu Nagykörút (Budapest) |
| viii1 | concerts paid for the garden of the museum; Liszt and Erkel took part | hu Magyar Nemzeti Múzeum, hu Múzeumkert |
| viii2 | 22 hectares, work since 2005 | hu Corvin-negyed |
| viii3 | opened in 1884; statues of Watt and Stephenson at the front | hu Budapest Keleti pályaudvar |
| ix1 | two old warehouses, glass body by Kas Oosterhuis, 2013 | hu Bálna Budapest |
| ix2 | called the road to Kecskemét in 1784; restaurants today | hu Ráday utca |
| ix3 | front of the old theatre in the pool; blown up in 1965; the building of the metro was given as the reason, and the article doubts it. The game says "they said" | hu Nemzeti Színház |
| x1 | race of 21 June 1936 on five kilometres of park roads, won by Nuvolari; fastest lap 2:35.68, rounded to 2 minutes 36 | en 1936 Hungarian Grand Prix, hu 1936-os magyar nagydíj |
| x2 | vineyards, quarries, brickworks, tunnels used by brewers, park from 1975 | hu Óhegy park, hu Kőbányai pincerendszer |
| x3 | mail coaches to Jászberény and cattle for the market used the road; the promenade is a part of it that was given up when the main road was moved, 1976 to 1980 | hu Kőrösi Csoma Sándor út |
| xi1 | opened by Franz Joseph in 1896, last rivet of silver. The article tells it in two ways: he drove it in himself, or he pressed the button of a machine. The game tells the second one, which is described in more detail | hu Szabadság híd |
| xi2 | made in 1877, when a brickworks dug too deep; four to five metres deep, 5.4 metres measured once | hu Feneketlen-tó |
| xi3 | built from 1870 to 1876 to make the river narrower, named after a sandbank without plants | hu Kopaszi-gát |
| xii1 | opened in 1874; the first one of the world is from 1869 | hu Budapesti Fogaskerekű Vasút, en Budapest Cog-wheel Railway |
| xii2 | 527 metres, lookout by Frigyes Schulek | hu Erzsébet-kilátó, hu János-hegy |
| xii3 | Rozália Schodel sang the aria from Norma under the tree in 1840 | hu Normafa |
| xiii1 | "island of hares", Margaret the daughter of Béla IV, water tower from 1911 | hu Margit-sziget |
| xiii2 | park from 1934 in the place of a parquet factory; rules for modern houses around it | hu Szent István park (Budapest), hu Újlipótváros |
| xiii3 | by László Rajk; "ship of the market women" | hu Lehel Csarnok |
| xiv1 | two wings with a roof garden, bent along a circle of one kilometre in diameter; exhibition halls under the ground | hu Néprajzi Múzeum (Budapest) |
| xiv2 | fed by the used water of the Széchenyi bath, warm in winter, tropical fish | hu Városligeti-tó |
| xiv3 | the centre circle lies exactly where it lay in the old stadium | hu Puskás Aréna |

Facts that stood in earlier versions of the texts and were taken out because no source was found for them: "eighteen architects" (ii3; that
is the number of houses with one or two architects, not of people), "886 flats" (iii3; 884 in another source), the number of figures
in the group with the umbrellas (iii2), and that the district itself began to paint its fire walls (vii1).

## Places of respect

`pipeline/game/respect.py` takes them from the map: 207 places of worship, 58 memorials to people who were killed or fell, 18 cemeteries.
27 of them have no name in the map; the game then says only what kind of place it is. Plaques, reliefs, busts and statues of kings and poets
are left out on purpose, because they stand in the middle of living streets.

The Shoes on the Danube Bank are a point in the map. Their outline, 56 by 11 metres along the quay, was drawn by hand.
