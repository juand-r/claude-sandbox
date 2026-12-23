# Sources of the sound

The game contains no recording. Every sound is computed in the browser by the programs in `web/src/audio`. The recordings below were only
used to measure how the real things sound: spectra, lengths, partials, how fast the loudness moves. Nothing of them is in the game or in
this repository. All were read on 22 and 23 December 2026; the libraries do not state the day of every recording.

## Data in the game: `web/src/audio/places.js`

Made by `pipeline/audio_places.py`: a map of traffic noise and green in cells of 128 m, the 60 churches with the height of their bells, the banks of the Danube.

| What | Source | Licence |
|---|---|---|
| Streets, churches, river | OpenStreetMap contributors, https://www.openstreetmap.org/copyright | ODbL 1.0 |
| Green | Copernicus Sentinel-2 (vegetation index, see `terrain.md` and `ground.md`) | free with credit: contains modified Copernicus Sentinel data |
| Height of the towers' feet | Copernicus DEM GLO-30, DLR and Airbus, provided by the European Union and ESA | free with credit |

The strength of the traffic by class of street and the curve over the day are usual planning values written down from memory, not measurements of these streets.

## Recordings used for measuring

BigSoundBank, https://bigsoundbank.com, by Joseph Sardin, all CC0 (https://bigsoundbank.com/licenses.html). Numbers of the sounds:

- trams 0278 3372 3375 3538 3539 3541, skate park 3543 3544
- blackbird 3474 3486 3492 3503, sparrows 1907 1067, crow 3464, insects 3185 3187 0425 1020 1470
- thunder 2718 3115 3181 3183, rain 0740 0124, wind in trees 0904 0659, bells 0829 0830 0135

Wikimedia Commons: Streptopelia decaocto, Eurasian Collared Dove, XC82758, https://commons.wikimedia.org/wiki/File:Streptopelia_decaocto_-_Eurasian_Collared_Dove_XC82758.mp3, CC BY-SA 3.0, from xeno-canto.

Freesound, by way of the data set FSD50K (Fonseca and others, 2020, https://zenodo.org/record/4060432, CC BY 4.0):

| Number | Title | Author | Licence |
|---|---|---|---|
| [18232](https://freesound.org/s/18232/) | nightingale whistle | dobroide | CC BY 3.0 |
| [18239](https://freesound.org/s/18239/) | grind.wav | csw64mm | Sampling Plus 1.0 |
| [27518](https://freesound.org/s/27518/) | Streetcar22.wav | LG | CC BY 3.0 |
| [41357](https://freesound.org/s/41357/) | 20070921.tram.wav | dobroide | CC BY 3.0 |
| [50903](https://freesound.org/s/50903/) | car windshield wipers seamless loop 2 slow squeaky.wav | RutgerMuller | CC0 |
| [53702](https://freesound.org/s/53702/) | great tit | inchadney | CC BY 3.0 |
| [55044](https://freesound.org/s/55044/) | church_bell | suonidigenova | CC0 |
| [56302](https://freesound.org/s/56302/) | black redstart | reinsamba | CC BY 3.0 |
| [71710](https://freesound.org/s/71710/) | swifts | dobroide | CC BY 3.0 |
| [76135](https://freesound.org/s/76135/) | Skating_on_metalic_bridge.wav | cornodrig | CC BY 3.0 |
| [85757](https://freesound.org/s/85757/) | skateboard pop and land_1-2.aif | schatzl03 | Sampling Plus 1.0 |
| [89952](https://freesound.org/s/89952/) | Great Tit song | Gaina | CC BY 3.0 |
| [105053](https://freesound.org/s/105053/) | Skateboard_Fahren_Kurz.wav | mbezzola | CC0 |
| [105055](https://freesound.org/s/105055/) | Skateboard_Geraeusch_I.wav | mbezzola | CC0 |
| [105069](https://freesound.org/s/105069/) | Skateboard_Geraeusch_XV.wav | mbezzola | CC0 |
| [105081](https://freesound.org/s/105081/) | Skateboard_Skate_schlittert.wav | mbezzola | CC0 |
| [105082](https://freesound.org/s/105082/) | Skateboard_Slide_I.wav | mbezzola | CC0 |
| [119943](https://freesound.org/s/119943/) | Skate jump on grass 5.wav | ramagochi | CC BY 3.0 |
| [119945](https://freesound.org/s/119945/) | Skate on road 1.wav | ramagochi | CC BY 3.0 |
| [119946](https://freesound.org/s/119946/) | Skate pass on road 1.wav | ramagochi | CC BY 3.0 |
| [119947](https://freesound.org/s/119947/) | Skate pass on road 2.wav | ramagochi | CC BY 3.0 |
| [128316](https://freesound.org/s/128316/) | Yogamat.10.wav | Plexant | CC0 |
| [128331](https://freesound.org/s/128331/) | Yogamat.7.wav | Plexant | CC0 |
| [128332](https://freesound.org/s/128332/) | Yogamat.6.wav | Plexant | CC0 |
| [141462](https://freesound.org/s/141462/) | roller skates.mp3 | ItsFunnyInc | CC0 |
| [152490](https://freesound.org/s/152490/) | Church-Bells | thecityrings | CC BY 3.0 |
| [154855](https://freesound.org/s/154855/) | skate board screech.wav | pawsound | CC0 |
| [168732](https://freesound.org/s/168732/) | Skating | murkertrer | CC0 |
| [196702](https://freesound.org/s/196702/) | Skateboard Drive And Wooden Ramp.wav | tjandrasounds | CC0 |
| [207475](https://freesound.org/s/207475/) | Diurnal nightingale | AurelioSons | CC0 |
| [219048](https://freesound.org/s/219048/) | Church Clock Strikes 5 | JarredGibb | CC0 |
| [219054](https://freesound.org/s/219054/) | Church Clock Strikes 9 | JarredGibb | CC0 |
| [235667](https://freesound.org/s/235667/) | Rubber Wheel Squeak Loop.mp3 | Coonick | CC0 |
| [238522](https://freesound.org/s/238522/) | skate.wav | ggc9 | CC0 |
| [245688](https://freesound.org/s/245688/) | Church Bells In Amsterdam 01 | TicAshfield | CC0 |
| [256815](https://freesound.org/s/256815/) | Long-Close 1.wav | temawas | CC BY 3.0 |
| [322203](https://freesound.org/s/322203/) | Tram Budapest | freesoundjon01 | CC0 |
| [322458](https://freesound.org/s/322458/) | Riding skateboard on road | FartBiscuit1700 | CC BY 3.0 |
| [340460](https://freesound.org/s/340460/) | TRAM_005.wav | rollingmill | CC0 |
| [348317](https://freesound.org/s/348317/) | Drive over Border.wav | BlackNeon1234 | CC0 |
| [348326](https://freesound.org/s/348326/) | Skateboard_Grinds.wav | BlackNeon1234 | CC0 |
| [353955](https://freesound.org/s/353955/) | Skateboard 1.wav | Moo_Wonders | CC0 |
| [376517](https://freesound.org/s/376517/) | Spinning bearing.wav | Cribbler | CC0 |
| [390244](https://freesound.org/s/390244/) | skateboard.wav | loullipop | CC0 |
| [395629](https://freesound.org/s/395629/) | swifts | BeeProductive | CC0 |
| [398461](https://freesound.org/s/398461/) | Tram passing by - 1223 | KAMARIN | CC BY 3.0 |
| [398683](https://freesound.org/s/398683/) | Tram going over a bridge (recorded from below) | Dominik_W | CC0 |
| [398883](https://freesound.org/s/398883/) | skateboard_ride.wav | PHetish | CC0 |
| [406257](https://freesound.org/s/406257/) | bottle break outside | ChrisReierson | CC BY 3.0 |
| [412041](https://freesound.org/s/412041/) | pencil.mp3 | 1477491 | CC0 |
| [417657](https://freesound.org/s/417657/) | Squeaking tram departing.wav | dersinnsspace | CC0 |
| [417658](https://freesound.org/s/417658/) | Squeaking tram arriving.wav | dersinnsspace | CC0 |
| [417769](https://freesound.org/s/417769/) | Cathedral Bells Close A | InspectorJ | CC BY 3.0 |
| [418542](https://freesound.org/s/418542/) | Skateboard.WAV | 14FPanskaBubik_Lukas | CC0 |
| [426217](https://freesound.org/s/426217/) | Churchbell 1 | derjuli | CC0 |
| [434438](https://freesound.org/s/434438/) | Glass Smash 11 | MysteryPancake | CC BY 3.0 |

Sampling Plus 1.0 does not allow every use. The two files with it were only measured, like all the others.

## Classifier used for measuring

YAMNet, a network by Google that names sounds, trained on AudioSet (https://github.com/tensorflow/models/tree/master/research/audioset/yamnet, Apache 2.0 according to that repository),
file from https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/. It is not part of the game or of this repository. What it was used for stands in `docs/SOUND.md`.

## Books and standards, written down from memory

The numbers were not looked up again: the spectrum of road traffic after EN 1793-3, the partials of church bells after Fletcher and Rossing, "The Physics of Musical Instruments",
the idea of thunder as many short claps along a bent channel after A. A. Few (1969), the filters of the "Audio EQ Cookbook" by R. Bristow-Johnson, the loudness of ITU-R BS.1770-4.
Two of them were checked: the bell against recording 219054 (hum, prime, tierce, nominal and four higher partials agree), and the loudness against the reference tone of the standard (`tests/audio.test.mjs`).
