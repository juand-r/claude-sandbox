# 3. Sources: what was used, how to find the same for another city, and what the law allows

This document says where the data of Budapest came from, how to get the same for another city, and which rules bind what is published. All facts were looked up on 28 and 29 December 2026 in the code, in the log of the work, or on the web, and compared with the code again on 2 January 2027. "Inferred" marks a conclusion that no test confirms.

Words used here:

| Word | Meaning |
|---|---|
| RAW | the folder of downloads, `/home/user/budapest-raw`, 8.0 GB, not in the repository (`pipeline/common.py:16`) |
| BUILD | the folder of half-finished results, `/home/user/budapest-build`, not in the repository (`pipeline/common.py:17`) |
| the map | OpenStreetMap, the free map of the world that volunteers draw; every thing in it carries tags such as `building=yes` |
| extract | a file with the map of one area, ending in `.osm.pbf` |
| the area, or core | the districts in which one can skate; for Budapest thirteen districts, 228.1 km2, and the island that they enclose: 229.8 km2 (`common.py:25`) |
| backdrop | the ring of 3 km round the area that is only seen (`common.py:26`) |
| region | a square of 1024 m; the city is packed and loaded in regions (`common.py:23`) |
| timetable | a GTFS file: a zip of tables with stops, lines, trips and times, as transport companies publish it |
| bare earth | heights of the ground without houses and trees |

Marks: KEEP works for any city as it is. VALUE means change a number, a name or a table. NEW means it has to be researched or written anew.

The full histories stand in [docs/sources/](../sources/), one file for each subject. This document gives the essence and what those files do not say.

## 0. Order of work

1. Run the script of section 1. It shows in seconds which hosts can be reached.
2. Settle with the person: the area, the rule about photographs, and accounts or keys (section 6). Everything else can be decided without them.
3. Get the map, cut it, write the borders of the districts (section 3.1). This gives the projection and the box for all other downloads.
4. Run the survey (section 4). It tells what the map knows, and so how much has to be estimated or modelled.
5. Look for the three things that decide how true the city becomes, in this order: a national laser scan or height model, a list of house heights or years from the city, and the timetable (sections 3.2, 3.3, 3.4).
6. Change the constants of the fetch scripts (section 8) and start them. Without surface pictures and photographs they came to about 2 GB for Budapest.
7. Write down address, date, licence and the wording of the credit on the day of the download. Some pages, like that of the timetable (https://opendata.bkk.hu/data-sources), can only be read in a browser with scripts.

## 1. The hosts that must be reachable

A container in the cloud often lets only some addresses through. Test them before planning anything. Save this as `hosts.sh` and run `bash hosts.sh`. It asks each host for a hundred bytes and is done in 6 to 9 seconds. Replace the three `city` lines by those of the new city.

```bash
#!/bin/bash
# asks every host for a few bytes, 12 at once
A="data-fetch/1.0"
ask() { IFS='|' read -r need name url <<< "$1"; printf '%-6s%-34s %s\n' "$need" "$name" "$(curl -sS -L -m 25 -r 0-99 -A "$A" -o /dev/null -w '%{http_code} %{time_total}s' "$url" 2>&1 | tail -1 | cut -c1-90)"; }
export -f ask; export A
sed '/^ *$/d;s/^ *//' <<'LIST' | tr '\n' '\0' | xargs -0 -P 12 -I{} bash -c 'ask "$1"' _ {} | sort
must|street map, BBBike|https://download.bbbike.org/osm/bbbike/Budapest/Budapest.osm.pbf
must|Overture (houses, S3 west)|https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/
must|bare ground GEDTM30|https://s3.opengeohub.org/global/dtm/v1.2/gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v1.2.tif
must|surface GLO-30|https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N47_00_E019_00_DEM/Copernicus_DSM_COG_10_N47_00_E019_00_DEM.tif
must|sea level EGM2008|https://cdn.proj.org/us_nga_egm08_25.tif
must|laser ICESat-2|https://openaltimetry.earthdatacloud.nasa.gov/data/api/v2/icesat2/collections/atl08/tracks/381/dates
must|trees, canopy height Meta|https://dataforgood-fb-data.s3.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/1202310303.tif
must|Sentinel-2, list|https://earth-search.aws.element84.com/v1/collections/sentinel-2-c1-l2a
must|house heights WSF3D|https://download.geoservice.dlr.de/WSF3D/files/global/WSF3D_V02_BuildingHeight.tif
must|surfaces Poly Haven|https://api.polyhaven.com/files/clean_asphalt
must|surfaces ambientCG|https://ambientcg.com/api/v2/full_json?limit=1
must|fonts|https://raw.githubusercontent.com/google/fonts/main/ofl/voltaire/OFL.txt
must|Wikimedia Commons, pages|https://commons.wikimedia.org/wiki/Category:Budapest
must|Wikimedia Commons, pictures|https://upload.wikimedia.org/wikipedia/commons/a/a9/Example.jpg
must|Wikipedia|https://hu.wikipedia.org/wiki/Budapest
must|Wikidata|https://query.wikidata.org/sparql?format=json&query=ASK%7B%7D
must|Python packages|https://pypi.org/simple/osmium/
must|Node packages|https://registry.npmjs.org/playwright
city|timetable (BKK)|https://go.bkk.hu/api/static/v1/public-gtfs/budapest_gtfs.zip
city|Europe: Urban Atlas heights|https://image.discomap.eea.europa.eu/arcgis/rest/services/UrbanAtlas/UA_BuildingHeights_2012_10m/ImageServer?f=json
city|Hungary: photographs from the air|https://inspire.lechnerkozpont.hu/inspire/hvd/ortho2016/manifest.json
help|list of Commons photographs|https://qlever.dev/api/wikimedia-commons?query=ASK%7B%7D
help|street photographs KartaView|https://api.kartaview.org/2.0/photo/?lat=47.4979&lng=19.0700&radius=30&itemsPerPage=1
other|Geofabrik (map extracts)|https://download.geofabrik.de/europe/hungary-latest.osm.pbf.md5
other|Overpass (questions to the map)|https://overpass-api.de/api/status
LIST
```

How to read the result:

- 200 or 206: good.
- 000: no connection. Either the network of the container blocks the host, and only the person can open it, in the settings of the environment; ask once, with the complete list. Or the host itself is down: repeat an hour later.
- 403 or 404: the address is wrong or the service refuses.
- 429: too many questions from this address. Containers share addresses, so Wikimedia gives this even for the first question. It is not a block. Wait and repeat.

On 28 and 29 December 2026 all `must` lines answered, Wikimedia sometimes with 429. On 2 January 2027 all but one did: the server of WSF3D broke off every connection. Two of the sources of this project have gone within two weeks, so load everything on the first day and keep RAW. These were blocked or refused:

| Host | Wanted for | State | Replaced by |
|---|---|---|---|
| download.geofabrik.de | extract of the country | blocked (000) | BBBike, which cuts 238 cities ready to use |
| overpass-api.de | questions to the map | blocked (000) | osmium and pyosmium on the local extract; faster and repeatable |
| image.discomap.eea.europa.eu | Urban Atlas heights | gave the file on 22 December, 403 for every address since 28 December | an empty raster, section 5; the loss stands in 3.3 |
| download.geoservice.dlr.de | WSF3D heights | answered until 29 December, 000 on 2 January | the same |
| api.eubucco.com, service of GlobalBuildingAtlas | house heights | 403 and 404 on 22 December | the plain files at s3.eubucco.com and data.source.coop |
| Commons programming interface (`/w/api.php`) | search of photographs | robots.txt forbids `/w/`, and 429 | the normal pages under `/wiki/`, and QLever for lists (section 5) |

## 2. All sources that were used

Sizes are those in RAW, 1 MB is a million bytes. "By hand" means that no script fetches it; the command stands in section 5. Scripts are in `pipeline/`.

### 2.1 What the game is built from

| What for | Address | Licence; date of the data | Size | Fetched by | Read by | Another city |
|---|---|---|---|---|---|---|
| Street map: everything with a place | download.bbbike.org/osm/bbbike/Budapest/Budapest.osm.pbf | ODbL 1.0; state of 19 Dec 2026 | 62 MB, cut to 50 MB | by hand | all files named `*osm*.py`, `pack_map.py`, `audio_places.py` | VALUE: other file (3.1) |
| Borders of the districts | from the map | ODbL | 92 KB | by hand; use `districts.py` in 3.1 | `common.py:50` | VALUE |
| Timetable of BKK | go.bkk.hu/api/static/v1/public-gtfs/budapest_gtfs.zip | CC BY 4.0; valid 21 Dec 2026 to 1 Feb 2027 | 72 MB | by hand | `transit_base.py:12`, `transit_gtfs.py`, `objects_check.py:23` | VALUE and some NEW (3.4) |
| Bare earth, 30 m: GEDTM30 v1.2 | s3.opengeohub.org | CC BY 4.0; 2006 to 2015 | 12 MB window | `terrain_dem.py` | `terrain_base.py` | VALUE: window; the file covers 85 N to 65 S |
| Heights with houses, 30 m: Copernicus GLO-30 | copernicus-dem-30m.s3.amazonaws.com | free with credit; 2011 to 2015 | 35 MB | `terrain_dem.py`, `buildings_fetch.py` | `terrain_known.py:61`, `terrain_check.py` | VALUE: names of the tiles |
| Sea level against ellipsoid: EGM2008 | cdn.proj.org/us_nga_egm08_25.tif | public domain | 8 KB window | `terrain_dem.py` | `terrain_dem.py:71` | KEEP |
| Laser heights: ICESat-2 ATL08 and ATL03 v7 | openaltimetry.earthdatacloud.nasa.gov | NASA, free, cite NASA and NSIDC; 2018 to 2026 | 144 MB | `terrain_laser_fetch.py atl08`, then `atl03` | `terrain_laser.py`, `buildings_laser.py` | VALUE: box and tracks (3.2) |
| Houses the map lacks: Overture 2026-12-16.0, outlines by Microsoft | s3://overturemaps-us-west-2 | ODbL | 51 MB | `buildings_fetch.py` | `buildings_extra.py`, `buildings_sources.py` | VALUE: box, release. Only the two newest releases stay on the server |
| House heights, 10 m, Urban Atlas 2012 | image.discomap.eea.europa.eu | free with credit | 20 MB | `buildings_fetch.py`; refuses now | `buildings_sources.py`, `buildings_extra.py`, `buildings_guess.py` | Europe only; else NEW |
| House heights, 90 m: WSF3D V02 | download.geoservice.dlr.de | CC BY 4.0 | 0.4 MB window | `buildings_fetch.py` | `buildings_guess.py` | VALUE: box; 84 N to 56 S |
| Crowns of trees, 0.8 m: canopy height v2 of Meta and WRI | dataforgood-fb-data.s3.amazonaws.com | CC BY 4.0 | 106 MB, 4 tiles | `objects_fetch.py` | `objects_canopy.py`, `objects_crowns.py`, `buildings_extra.py` | KEEP: finds its tiles itself |
| What is green: Sentinel-2, 9 scenes of tile 34TCT | earth-search.aws.element84.com | free with credit; 2025 and 2026 | 46 MB result | `ground_green.py` | `ground_sides.py`, `ground_partition.py`, `audio_places.py` | VALUE: list of scenes (3.6) |
| Roof colours and courtyards: photographs from the air 2016 (0.4 m) and 2025 (2.5 m) | inspire.lechnerkozpont.hu | CC BY 4.0 | 1.4 GB and 49 MB | `ortho.py fetch` | `roofs_lean.py`, `roofs_look.py`, `roofs_later.py`, `roofs_seen.py` | NEW: other service in each country (3.8) |
| Surfaces (asphalt, plaster, stone, bark) | api.polyhaven.com, ambientcg.com | CC0 | 3.4 GB and 15 MB | `materials.py`, `trees/bark.py` | texture scripts | KEEP |
| Typefaces | github.com/google/fonts | OFL 1.1 | 16 MB | by hand; `pack_ui.py --files` for two | `names_glyphs.py`, `props/signs.py`, `rooms/prints.py` | KEEP for Latin letters, else NEW (3.12) |

### 2.2 Loaded for comparison only: do not load these again

| Source | Licence | Size | Why not |
|---|---|---|---|
| EUBUCCO v0.2 (s3.eubucco.com) | ODbL | 45 MB | in Budapest it repeats OpenStreetMap and Urban Atlas; only 6 heights of landmarks came from it |
| GlobalBuildingAtlas LoD1 (data.source.coop) | CC BY-NC 4.0 | 40 MB | the best ready-made heights, but the licence forbids commercial use |
| 3D-GloBFP (figshare.com) | CC BY 4.0 | 543 MB | its heights had no relation to the true ones |
| ESA WorldCover 2021 (`ground_check.py cover`) | CC BY 4.0 | 0.5 MB | a check of the ground, not needed for the build |

The last line but one of `buildings_fetch.py` loads the first three, 629 MB, with addresses that hold the region of Budapest. So does `buildings_sources.py`, in the three lines of build() that fill `eub_h`, `bfp_h` and `gba_h`. No script reads these columns. Take `eubucco, gba, globfp` out of the first and the three lines out of the second. GLO-30 stays: build() reads it, and the names of its two tiles stand in the function glo30().

### 2.3 Looked at, or read for facts, never copied

| What for | Address | Licence | Size | Fetched by | Another city |
|---|---|---|---|---|---|
| Photographs of house fronts, landmarks, vehicles | commons.wikimedia.org | each picture its own | 1.5 GB | `facades_ref/crawl.py`, `landmarks_ref/photos.py`, `transit.py --photos`; one quarter by hand | VALUE: lists of streets and categories |
| Street photographs | api.kartaview.org | CC BY-SA 4.0, credit "© Grab and KartaView Contributors" | in the above | by hand | KEEP |
| Facts on 292 landmarks | Wikipedia, Wikidata | CC BY-SA 4.0 and CC0; numbers and dates only | | `landmarks_ref/articles.py`, `game/wiki.py`, `transit_web.py` | VALUE: titles, language |
| Bridges; limits of heights; survey points | album of the Danube Commission; decree 74/2014 and others | not checked; numbers only | 1 MB | `landmarks_ref/drawings.py`; by hand | NEW |

Each folder of photographs has a `list.tsv` with title, file, date, maker and licence. Keep that habit.

One trap: `pipeline/facades_ref/commons.py:18` finds its folders only when the scripts of that folder lie in `RAW/ref/facades/scripts`. Copy them there first (section 5).

## 3. How to find each thing for a new city

Seven small helpers belong to this document, all tested on 29 December 2026: [survey.py](scripts/survey.py), [districts.py](scripts/districts.py), [feeds.py](scripts/feeds.py), [feedcheck.py](scripts/feedcheck.py), [fonts.sh](scripts/fonts.sh), [photos.rq](scripts/photos.rq), [sights.rq](scripts/sights.rq). `$RAW` is the folder of downloads, `$PY` its Python, `$RAW/venv/bin/python`.

### 3.1 The street map, the borders, the box

1. Look for the city at BBBike. It cuts 238 cities, among them Porto, Sydney, Tokyo and Cairo: `curl -s -A data-fetch/1.0 https://download.bbbike.org/osm/bbbike/ | grep -oE 'href="[A-Z][A-Za-z]+/"'`. The file is `https://download.bbbike.org/osm/bbbike/<City>/<City>.osm.pbf`.
2. If it is not there, take the country from `https://download.openstreetmap.fr/extracts/` (not every country: Hungary is missing), or ask the person to open download.geofabrik.de.
3. Read the borders from the whole extract, choose the districts, then cut:

```bash
osmium tags-filter -O -o borders.osm.pbf Porto.osm.pbf r/boundary=administrative
$PY districts.py borders.osm.pbf 7 $RAW/districts.pkl '^Porto$'  # 7 = admin_level of the borders, then the names to play in
osmium extract -b <box printed by districts.py> --strategy=smart -O -o $RAW/bp.osm.pbf Porto.osm.pbf
```

`districts.py` writes the file that `common.py:50` reads. It also prints the line `PROJ` for `common.py:22`, the area, the number of pieces and regions, and the box for the cut (the area, 3 km of backdrop, 0.5 km to spare). For Budapest: 23 districts in 5 seconds, 228.1 km2 in 1 piece, 277 regions (278 with the origin really used), box `18.875,47.395,19.27,47.645` (the one really used is a little wider).

The level of the borders differs from country to country. In Budapest 8 is the city and 9 the district; in Porto 7 is the town and 8 the parish. The survey prints all levels with examples.

What can go wrong:

- The borders of Budapest were read from a first cut that was too small. Six of the 23 districts are missing in `districts.pkl` to this day, so streets there have no name plates (`objects_names.py:245`). Read the borders from the uncut file.
- `common.core()` (`common.py:54-57`) keeps only the outer line of the united districts. That fills holes, which was wanted for an island that belongs to no district. An area in several pieces will fail there (inferred from the code). `districts.py` must print "1 pieces".
- `CORE_DISTRICTS` (`common.py:25`) compares the first word of the name, "IX." of "IX. kerület". Names of another form need another test in line 57.

### 3.2 Heights of the ground

No laser scan of Budapest is free. The ground is a worldwide model of the bare earth (GEDTM30), corrected with laser points of the satellite ICESat-2. Usual error on open ground: 0.80 m, against 1.29 m for GEDTM30 alone and 2.07 m for GLO-30 ([terrain.md](../sources/terrain.md)).

1. Look for a national laser scan or height model with cells of 1 to 5 m. This search is worth half a day: a scan makes slopes, steps and embankments true and gives the height of every house as well. One register of open data:

```bash
curl -s https://s3.amazonaws.com/registry.opendata.aws/roda/ndjson/index.ndjson | grep -iE '"Name": ?"[^"]*(lidar|elevation|aerial|ortho|imagery)' |
  python3 -c "import json,sys; [print(d['Name'],'|',' '.join(str(d.get('License','')).split())[:90]) for d in map(json.loads,sys.stdin)]"
```

   On 28 December 2026 it held free scans or models of the USA (3DEP, public domain), Canada, New Zealand, Scotland, prefectures of Japan, São Paulo, and a collection of European countries (bucket `open-lidar-data`; read the licence of each set). Search the web too: "<country> lidar open data licence".
2. A new raster enters at `SOURCES` in `terrain_dem.py:23-28` and is used at `terrain_base.py:206`, where `gedtm30` is named. The satellite laser then serves only as a check.
3. If there is none, do as in Budapest. Change `WINDOW` (`terrain_dem.py:20`), the names of the GLO-30 tiles (lines 21, 22, 26), and box and tracks in `terrain_laser_fetch.py:26` and `:29`.
4. The tracks come from the question below. Widen the box of the city by about 0.7 degrees to the west and east, because the satellite often looks a few kilometres aside. For Budapest the narrow box gives 4 tracks, the wide one 14, with all 12 that were used.

```bash
curl -s "https://openaltimetry.earthdatacloud.nasa.gov/data/api/icesat2/getTracks?minx=18.2&miny=47.2&maxx=19.95&maxy=47.84&outputFormat=json"
```

How to judge: `terrain_check.py` keeps some passes of the satellite back and compares; that works anywhere. `check_stage1.py:34-40` compares with known heights of Budapest; put in ten summits, squares and stations of the new city. Farther than 150 m from a laser point the ground is no better than GEDTM30.

### 3.3 Heights and years of the houses

This decides more than anything else whether the city looks true. In Budapest three of four heights are estimates. The area has 102,707 houses: 98,348 of the map, of which some are cut into parts, and 3,047 outlines by Microsoft. 1,581 have a height in the map, 19,911 a number of storeys, 4,277 got one from the satellite laser, and 76,938 (75 %) are estimated. Half of the estimates are within 1.7 m, nine of ten within 4.8 m ([buildings.md](../sources/buildings.md)).

Search in this order:

1. A list or 3D model with storeys, heights or years: "<city> 3D city model open data", "<city> building age open data", the open data page of the city. None was found for Budapest.
2. A laser scan (3.2): height of the roof minus height of the ground.
3. The map. The survey tells the share.
4. The estimate of `buildings_guess.py`. It learns from the known houses of the same city, so the method is KEEP. It reads two rasters: WSF3D, which exists worldwide, and Urban Atlas, which exists only in Europe and refuses at present. A worldwide substitute is GHS-BUILT-H (average height in a cell, 2018, CC BY 4.0, bucket `jrc-ghsl`, in the register of 3.2). Not tried.

The city can be built without both rasters. Measured on 2 January 2027 on 3,413 houses that have no height in the map, each time hiding the laser of their whole square: half of the first estimates lie within 1.8 m and nine of ten within 5.2 m with both rasters, 2.0 m and 6.0 m without Urban Atlas, the same without WSF3D as well. Houses above 200 m2 lose most (1.9 and 5.7 m become 2.4 and 6.9 m). `buildings_extra.py` takes an outline by Microsoft only where Urban Atlas saw a house: with the empty raster it keeps none instead of 3,047, half of them sheds under 31 m2. With `MIN_BUILT = 0` it keeps 7,081; most of the additional ones are pools, terraces and lorries (inferred). Do that only where the map is poor.

Years: 2,865 houses of the area had one from the map, Wikipedia or a photograph. The others are guessed; the period was right for 74 of 100 tested houses. GHS-AGE (same bucket and licence, worldwide) tells in which period from 1975 to 2020 half of the built surface of a cell stood. It separates old quarters from new estates, but knows nothing before 1975. Not tried.

### 3.4 The timetable

1. The list of the Mobility Database had 4,801 timetables from 98 countries on 28 December 2026, 4,609 of them without a key. `feeds.py` prints those that cover a point, the smallest area first:

```bash
curl -sS -o feeds.csv https://files.mobilitydatabase.org/feeds_v2.csv
python3 feeds.py 19.04 47.50  # longitude, latitude; first line: BKK, active, with the address that was used
```

2. Look at the open data page of the city too. For Porto the list has only old files of the bus company and the metro, but a link to that page.
3. Test the file: `python3 feedcheck.py timetable.zip` (2 seconds for Budapest). It names missing tables and columns, the days, the lines by kind of vehicle, and how many trips have a drawn way. Budapest: 322,675 trips, all with a drawn way, 44 days named one by one.
4. Enter file and day in `transit_base.py:12` and `:17`. The day must be an ordinary working day inside the validity.

Where other timetables differ:

- `transit_gtfs.py:58-60` takes the day only from `calendar_dates.txt`. If `feedcheck.py` shows weekly rules in `calendar.txt`, this finds too little or nothing. NEW, small.
- The kinds of vehicle are numbers in `transit_gtfs.py:15`: 0 tram, 3 bus, 11 trolleybus, 109 suburban railway. Line 14 names the cogwheel railway.
- Trips without a drawn way (`shapes.txt`) must be led along the tracks and streets of the map. NEW, medium.
- No timetable at all: the map often has the lines and stops as relations (`route=tram`), but no times. The intervals must be assumed. NEW, medium (inferred).

### 3.5 Shops, street furniture, addresses

All of it comes from the map; the survey shows how much there is. Overture has a theme "places" (licence CDLA 2.0, permissive), which could fill gaps; not tried.

### 3.6 Trees and green

- `objects_fetch.py` finds the tiles of the crown heights by itself. Tiles were found for Sydney, Lima, Tokyo, Moscow and Cairo too. The raster lies up to 5 m beside the map; `objects_crowns.py` shifts it.
- `ground_green.py:25-29` lists nine pictures of the satellite Sentinel-2, six with leaves, three without. This prints clear ones for another place; for Porto it found six with less than 1 % clouds:

```bash
curl -s https://earth-search.aws.element84.com/v1/search -H 'Content-Type: application/json' -d '{"collections":["sentinel-2-c1-l2a"],
 "intersects":{"type":"Point","coordinates":[-8.61,41.15]},"datetime":"2026-05-01T00:00:00Z/2026-08-31T23:59:59Z",
 "query":{"eo:cloud_cover":{"lt":3}},"limit":30}' | python3 -c "import json,sys; [print(f['id'], f['properties']['eo:cloud_cover']) for f in json.load(sys.stdin)['features']]"
```

   Take pictures of one tile only (`T29TNF` in the name). A city on the edge of a tile needs two; the script does not join them (inferred).
- Many cities publish a register of trees. Read its licence; that of Budapest had none and was not used.

### 3.7 Photographs to look at

Section 6.2 says what may be done with them.

- Wikimedia Commons is the best source. `photos.rq` lists all photographs with a place. Budapest has 62,016. Within 1.6 km of the centre 69 % of the addresses have one within 30 m, in the whole city only 16 %. Most show sights: of 100 random ones five to ten show an ordinary house front.
- Porto, the box of the inner town: about 23,000, of them 13,645 under CC BY, 8,101 under CC BY-SA 2.0 or 4.0, 627 under CC0.
- KartaView has pictures from cars. Of 240 addresses in Budapest 57 % had one within 30 m.
- Mapillary needs an account and a key of the person. Ask at the start. Panoramax had 26,008 pictures of Budapest (CC BY-SA 4.0).

More numbers: [photographs.md](../sources/photographs.md), [facades.md](../sources/facades.md).

### 3.8 Photographs from the air

They gave the colours of the roofs and the shape of courtyards ([aerial.md](../sources/aerial.md)). `ortho.py` is written for one Hungarian server and its map sheets, so this is NEW. Search the register of 3.2 and "<country> orthophoto open data licence". Accept only public domain, CC0, CC BY or an equal licence. Cells of 0.4 m were enough. OpenAerialMap (CC BY 4.0) is worldwide, with large gaps.

### 3.9 Surfaces and sounds

Surfaces come from Poly Haven and ambientCG, both CC0; `materials.py` holds the list. KEEP. Add local paving if it differs. All sounds of the game are computed; real recordings (bigsoundbank.com, FSD50K at zenodo.org/records/4060432) were only measured. KEEP.

### 3.10 Sights

`sights.rq` asks a copy of Wikidata what lies in the box, sorted by the number of Wikipedias that have an article. For Budapest it gives the Parliament (57), Buda Castle (48), the Chain Bridge and Heroes' Square (46) and so on, mixed with states and events, to be struck out by hand. Heights are rare: three of 60 had one. Then `landmarks_ref/articles.py` reads the articles; its list of titles is VALUE.

### 3.11 Climate

Leaves: `web/src/core/season.js:8` (out by the end of April, gone by late November). Clothes: `web/src/world/people_wear.js:19-20` (daily means from -0.5 degrees in January to 22 in July, from the Hungarian weather service). Take those of the new country.

### 3.12 Letters

Eight typefaces make the shop signs, two the menus and street signs; `fonts.sh` loads them. The list of letters is Latin (`names_glyphs.py:32-34`). The same collection has free families for other scripts, for example `notosansjp`, `notosansthai`, `notonaskharabic`.

## 4. The survey of the first hour

[survey.py](scripts/survey.py) counts what the map knows about a city. It needs only the extract and took 50 seconds for each of these two.

```bash
$PY -I survey.py Porto.osm.pbf  # whole file: prints the levels of borders with examples
$PY -I survey.py Porto.osm.pbf 7 '^Porto$'  # only inside the borders of level 7 whose name matches
$PY -I survey.py bp.osm.pbf 9 '^(I|II|III|V|VI|VII|VIII|IX|X|XI|XII|XIII|XIV)\. '  # Budapest, the thirteen districts
```

"Big" means a ground plan of 200 m2 and more; these houses make the look of a street.

| What the map holds | Budapest, 228.1 km2 | Porto, 41.5 km2 | What follows from it |
|---|---|---|---|
| houses | 98,371 (431 for each km2) | 43,724 (1,054) | time of the build, size of the data |
| big houses | 42,101 | 11,215 | |
| with storeys or height | 22.1 % (big ones 34.4 %) | 19.6 % (21.8 %) | teachers for the estimate of heights (3.3) |
| with a height in metres | 1.1 % | 0.7 % | towers have to be looked up one by one |
| with a roof shape | 10.0 % | 26.4 % | the rest comes from rules |
| with a year | 2.3 % | 0.3 % | styles need another source of years |
| house number drawn on the house | 47.4 % | 5.4 % | in Porto the numbers are single points and must be joined to houses by place |
| addresses, all | 357 for each km2 | 243 | |
| half of the houses edited since | April 2021 | September 2023 | how fresh the map is |
| single trees | 97 for each km2 | 298 | |
| street lamps | 66 for each km2 | 7 | few: lamps must be set by rule |
| shops; places to eat | 46; 19 for each km2 | 74; 46 | |
| streets for cars | 2,092 km | 610 km | |
| of these with surface; sidewalk; lanes; name | 90; 57; 39; 98 % | 80; 32; 50; 97 % | widths and sidewalks that are not in the map are estimated |
| tram track | 268 km | 12 km | |
| coastline | none | 1.6 km | see section 7 |

How to read it (our judgement, not a tested limit):

- A city near these numbers can be built with the same pipeline. Porto is such a city.
- With storeys for fewer than about 5 % of the big houses the estimate has too few teachers. Then search harder for a scan or a list of the city (3.2, 3.3) before anything else.
- With surface and sidewalk for fewer than a third of the streets the ground needs more rules and photographs from the air.
- The line "letters of the street names" shows whether the typefaces will do (3.12).

How many houses the map lacks shows `buildings_extra.py`. In the wider area of Budapest 10,904 outlines by Microsoft had no house in the map; 3,047 were kept. About half were pools, terraces and lorries.

## 5. The commands that no script holds

```bash
RAW=/home/user/budapest-raw; REPO=<this repository>/explorations/budapest-skate; A="data-fetch/1.0"; mkdir -p $RAW/fonts; cd $RAW
apt-get install -y osmium-tool gdal-bin libcgal-dev libgmp-dev libmpfr-dev
python3 -m venv venv && venv/bin/pip install -r $REPO/pipeline/requirements.txt  # 827 MB
curl -sS --retry 3 --retry-all-errors -C - -L -A "$A" -o budapest_bbbike.osm.pbf https://download.bbbike.org/osm/bbbike/Budapest/Budapest.osm.pbf  # 62 MB, 4 s
osmium extract -b 18.86,47.385,19.28,47.655 --strategy=smart --overwrite -o bp.osm.pbf budapest_bbbike.osm.pbf  # 50 MB
curl -sS -L -A "$A" -o bkk_gtfs.zip https://go.bkk.hu/api/static/v1/public-gtfs/budapest_gtfs.zip  # 72 MB, 6 s
(cd fonts && bash $REPO/docs/another_city/scripts/fonts.sh)  # tested: the same files as in the game
```

If Urban Atlas or WSF3D refuse, as on 2 January 2027, or for a city outside Europe, put empty rasters in their place, after the boxes in `buildings_fetch.py` are set. The scripts that read them were tried with these files, `buildings.py` as a whole was not:

```bash
cd $REPO/pipeline; $RAW/venv/bin/python - <<'E'
import numpy as np, pyproj, rasterio, buildings_fetch as F
def empty(name, crs, step, x0, y0, x1, y1, kind, value):
    p = F.DIR / name; p.parent.mkdir(parents=True, exist_ok=True); w, h = int((x1 - x0) / step), int((y1 - y0) / step)
    with rasterio.open(p, "w", driver="GTiff", width=w, height=h, count=1, dtype=kind, crs=crs, transform=rasterio.Affine(step, 0, x0, 0, -step, y1), compress="deflate") as f:
        f.write(np.full((h, w), value, kind), 1)
x0, y0, x1, y1 = (round(v, -3) for v in pyproj.Transformer.from_crs(4326, 3035, always_xy=True).transform_bounds(F.LON0, F.LAT0, F.LON1, F.LAT1))
empty("ua/ua_bh2012_10m_3035.tif", 3035, 10, x0 - 2000, y0 - 2000, x1 + 2000, y1 + 2000, "uint8", 255)   # 255: nothing known here
empty("wsf3d/height.tif", 4326, .001, F.LON0 - .03, F.LAT0 - .03, F.LON1 + .03, F.LAT1 + .03, "int16", 0)
E
```

The scripts fetch the rest. They ask `common.py` for the core, so make `districts.pkl` (3.1) and set `common.py` first. All keep what they have, so they can be started again:

```bash
cd $REPO/pipeline; PY=$RAW/venv/bin/python
$PY terrain_dem.py
$PY terrain_laser_fetch.py atl08 500; $PY terrain_laser_fetch.py atl03 500  # 500 = seconds; repeat both until they say "complete"
$PY buildings_fetch.py; $PY objects_fetch.py; $PY ground_green.py  # first take out the three useless sources, see 2.2
$PY materials.py; $PY trees/bark.py; $PY pack_ui.py --files
$PY landmarks_ref/run.py; $PY transit.py --photos  # pictures to look at
S=$RAW/ref/facades/scripts; mkdir -p $S; cp facades_ref/* $S; sh $S/rebuild.sh fetch  # pictures of house fronts, hours; later steps need the finished houses
$PY ortho.py fetch  # last: 1.4 GB, stops when the disk is nearly full
```

Questions to Commons and Wikidata: the files `photos.rq` and `sights.rq` hold the question and, in the second line, the command that sends it. The service (QLever) allows an address 600 seconds of computing time an hour. When that is used up the answer is a text with "Please retry in 42s". The licences come as numbers: CC0 `Q6938433`; CC BY 4.0, 3.0, 2.0 `Q20007257`, `Q14947546`, `Q19125117`; CC BY-SA 4.0, 3.0, 2.0 `Q18199165`, `Q14946043`, `Q19068220`.

KartaView, at most 100 questions an hour without an account: `https://api.kartaview.org/2.0/photo/?lat=47.4979&lng=19.0700&radius=60&itemsPerPage=150&page=1`. The answer gives place, `heading`, `shotDate` and three sizes (`fileurlProc`, `fileurlLTh`, `fileurlTh`).

## 6. Licences, photographs, credits

This is a reading of the rules by a program, not legal advice.

### 6.1 Which licence allows what

| Licence | Into the game? | What it asks | Met with |
|---|---|---|---|
| CC0, public domain | yes | nothing; credit is given all the same | surfaces, a few photographs |
| CC BY | yes | maker, licence, link, note that it was changed | timetable, GEDTM30, WSF3D, crowns, photographs from the air |
| ODbL 1.0 | yes | notice; a data file made from it stays under ODbL (6.4) | the map, outlines by Microsoft |
| Copernicus, NASA | yes | a prescribed credit | GLO-30, Sentinel-2, Urban Atlas, ICESat-2 |
| OFL 1.1 | yes | licence text beside the font; a changed font needs a new name | all typefaces |
| CC BY-SA | facts yes, pictures only to look at | what is made from it must carry the same licence | Wikipedia, most photographs, KartaView, Panoramax |
| CC BY-NC | no | no commercial use | GlobalBuildingAtlas |
| none stated | no | nothing is allowed | register of trees of Budapest |

### 6.2 Photographs: what was agreed with the person on 28 December 2026

- Into the game only CC0, public domain, or CC BY with credit.
- To look at, any free licence, CC BY-SA too. Looking means that the picture lies open beside the design, as a painter would use it. Nothing is copied, traced or cut out, and no texture is made from it.
- Newest first. For houses, shops and streets nothing older than 2016 (one exception: housing estates of 2015). Landmarks may be older.
- Never Google Maps and Street View, Apple Look Around or Bing. Their terms forbid it.
- Sites whose robots.txt shuts out AI programs by name were not read: Unsplash, Pexels, Pixabay, rawpixel, StockSnap, PublicDomainPictures, OpenGameArt and datashare.ed.ac.uk (state of December 2026). A person can download from them by hand.

Ask the person again for a new city, also for the oldest year.

### 6.3 Manners

- Every request carries `USER_AGENT` (`common.py:27`). It names the project and says nothing about the person.
- Pauses: Commons 2.0 s between pages and 0.8 s between pictures, 10 s for the photographs from the air, 0.3 s for the laser. Obey the header `Retry-After`.
- Take thumbnails of 960 or 500 pixels, not the originals.

### 6.4 The Open Database License of the map

Read on 28 December 2026 at https://opendatacommons.org/licenses/odbl/1-0/. Two cases matter:

- What the player sees is a "Produced Work". It needs only the notice that the data come from OpenStreetMap under this licence (4.3).
- A data file made from the map is a "Derivative Database". If it is published, it must be under ODbL as well (4.4), and everybody must be able to get the file or the method by which it was made, free, over the internet (4.6).

The notice stands in `credits.js:4` and on the page with the map (`map_page.js:35`). [map.md](../sources/map.md) calls the map files a derived database and offers the scripts.

The licence of the repository is MIT for the code. Since 2 January 2027 the credits of the game and the README say that the data files made from OpenStreetMap are under ODbL 1.0. The address of the repository is NOT in the credits: it contains the name of an account, and the person who ordered the game decided on 2 January 2027 that it stays out. Do not add it. The repository itself is public and holds the programs (4.6). Ask the person anew for another city.

### 6.5 The law of the country

For Hungary three things were looked up ([photographs.md](../sources/photographs.md)). Ask the same three for another country:

1. May buildings and works of art in public places be shown? (Hungary: Act LXXVI of 1999, section 68, yes.) The rule of each country: https://commons.wikimedia.org/wiki/Commons:Freedom_of_panorama.
2. Is there a special rule for one building or symbol? (Hungary: pictures of the Parliament, Act XXXVI of 2012, sections 27/D to 27/I. Townscape pictures are free; games are not named there. The person was told.)
3. Which data of the state are free? (Hungary: Act XLVI of 2012, section 6/A. In the EU, regulation 2023/138 lists data that states must give free of charge; which licence it names was not checked.)

### 6.6 The credits

`web/src/ui/credits.js:2-12` holds nine entries. For another city:

| Entry | What to do |
|---|---|
| The idea; The map; Trees; Stone, plaster, asphalt, bark | keep word for word |
| The ground | keep if the same sources are used; else the sentence that the new model prescribes |
| Houses that the map lacks | take out Urban Atlas if it was not used; name the right Wikipedia |
| Green | the years of the satellite pictures |
| Trams and buses | the sentence that the company prescribes; today "Data source: BKK Zrt., CC BY 4.0" |
| Letters | the typefaces really used |

The photograph from the air has its credit since the roofs are read from it (`Roofs` in `credits.js`), with links to the source and to the licence: "Based on geospatial data provided by Lechner Knowledge Center, modified by the makers of Pamacs. The original source data are licensed under CC BY 4.0." (The six heights of landmarks from EUBUCCO, ODbL, are named since 2 January 2027.)

The two changed typefaces are called "Pamacs Sign" and "Pamacs Hand", because OFL protects the old names. Their licence texts lie in `web/data/ui/`.

## 7. Other kinds of city: where the sources and fetch scripts reach their limits

| Kind of city | What breaks | Where |
|---|---|---|
| southern or western half of the globe | the names of the GLO-30 tiles have N and E written in; the leaves follow the northern year; the lists "leaf_on" and "leaf_off" must be swapped | `terrain_dem.py:21-22`, `buildings_fetch.py:121`; `season.js:8`; `ground_green.py:25-29` |
| other latitude, other time zone | sun and stars use the place of Budapest, UTC+1 and summer time from day 88 to 299; the clock of the player is asked for Budapest | `atmosphere.js:169-170`, `sky.js:345-346`, `day.js:54` |
| traffic on the left | the map does not say it street by street; it is a fact of the country. Signs, lights, stops and lanes assume the right | `objects_traffic.py:3`, `:126`, `:467`; `transit_road.py:4`; `traffic_ways.py:59`; see document 06 |
| another script | the list of letters is Latin. Arabic and Devanagari join their letters, which pictures of single letters cannot do (inferred) | `names_glyphs.py:32-34`, `pack_ui.py:29-35` |
| sea coast | the map draws the sea only as a line (`natural=coastline`). The line is read as an edge of the ground; nothing fills a sea. Ready areas of water: https://osmdata.openstreetmap.de/data/water-polygons.html (reachable; not tried) | `terrain_osm.py:24` |
| no river | the steps for ground and water stop (read in the code, not tried) | `terrain_water.py:22`, `terrain_lines.py:38`; see document 04, 5.1 and 7 |
| towers over 60 m | the satellite laser takes only heights from 4 to 60 m. Towers need the tag `height`, or a number looked up one by one | `buildings_laser.py:112` |
| roofs or ground higher than 655 m above the sea, ground below it | heights are packed as whole centimetres above the sea in 16 bits, from 0 to 655.35 m. Outside this the build stops with "value out of the 16 bit range". A base height must then be taken off everywhere: NEW, medium | `packlib.py:24`, `:236-240`; `pack_buildings.py:125`; `pack_ground.py:287` |
| poor map | outlines by Microsoft fill missing houses; with few known storeys the estimate has little to learn from | `buildings_extra.py`, `buildings_guess.py` |
| no timetable | no lines, or lines with assumed intervals | 3.4 |
| warm or snowy climate | clothes and leaves are curves for Budapest; snow is one of the kinds of weather and may have to go | `people_wear.js:19-20`, `season.js:8`, `day.js:59` |

## 8. What another city needs

Effort for one agent, without the time of downloads: small is under an hour, medium one to four hours, large more. Files without a folder are in `pipeline/`.

| Part | Where | Budapest | Mark | What to do | Effort |
|---|---|---|---|---|---|
| Folders RAW and BUILD | `common.py:16-17`; also written out in `pack_all.sh:20-21`, `facades_ref/rebuild.sh:8`, `far_landuse.py:79`, `tools/serve.mjs:12`, `tools/release.mjs:15` and tests | `/home/user/budapest-raw`, `-build` | KEEP | leave the names in a new container; nobody sees them | none |
| Map extract | `common.py:20` | `bp.osm.pbf` | VALUE | 3.1 | small |
| Borders, choice of districts | `common.py:25`, `:57`, `RAW/districts.pkl` | thirteen districts | VALUE | `districts.py`; adapt the test of the name | small |
| Projection | `common.py:22` | 47.4979, 19.0402 | VALUE | line printed by `districts.py` | small |
| User agent | `common.py:27` | `data-fetch/1.0` | KEEP | neutral on purpose: it must not name the game or a person | small |
| Ground model, worldwide | `terrain_dem.py:20-28` | window and two tiles | VALUE | window, names of tiles | small |
| Ground model, national | `terrain_dem.py:23-28`, `terrain_base.py:206` | none is free | NEW | search first; then a reader for its files | medium |
| Satellite laser | `terrain_laser_fetch.py:26`, `:29` | box, 12 tracks | VALUE | 3.2; not needed beside a national scan, except as a check | small |
| Known heights for the check | `check_stage1.py:34-40` | hills, squares | VALUE | ten points with a source | small |
| Boxes and tiles of the house sources | `buildings_fetch.py:17`, `:21`, `:130` | | VALUE | box, tiles, newest release of Overture; take out the sources of 2.2 | small |
| Substitute for Urban Atlas | `buildings_fetch.py:19-20`, `buildings_guess.py` | heights of 2012 | NEW | the empty raster of section 5 first; then try GHS-BUILT-H | medium |
| List of heights and years | no script | none found | NEW | search; join it by place | medium |
| Crowns of trees | `objects_fetch.py:15-19` | | KEEP | | none |
| Satellite pictures for the green | `ground_green.py:25-29` | nine scenes | VALUE | 3.6 | small |
| Timetable | `transit_base.py:12`, `:17`; `transit_gtfs.py:14-16`, `:58-60` | BKK, 13 January 2027 | VALUE; NEW if `feedcheck.py` finds gaps | 3.4 | small to medium |
| Photographs from the air | `ortho.py:30-37` and the function `sheet` | server of Lechner | NEW | other server, other map sheets | medium |
| Surfaces, sounds | `materials.py`, `trees/bark.py` | | KEEP | add local paving | none |
| Typefaces and letters | `names_glyphs.py:28-35`, `pack_ui.py:29-35` | Latin | KEEP; NEW for another script | accents of the language into the list | small; large for another script |
| Photographs to look at | `facades_ref/selection.py`, `landmarks_ref/photos.py`, `transit_refs.py` | lists of streets, sights, vehicles | VALUE | new lists; the reading itself is in document 05 | medium |
| Articles on sights | `landmarks_ref/articles.py` | 292 titles | VALUE | list from 3.10 | small |
| Leaves and clothes | `web/src/core/season.js:8`, `web/src/world/people_wear.js:19-20` | continental climate | VALUE | days and means of the city | small |
| Sun, stars, clock | `web/src/render/atmosphere.js:169-170`, `web/src/render/sky.js:345-346`, `web/src/ui/day.js:54` | | VALUE | place, time zone, summer time | small |
| Credits | `web/src/ui/credits.js:2-12` | nine entries | VALUE | 6.6 | small |
| Notice for the packed data | no file | missing | NEW | 6.4; ask the person | small |
| Law of the country | no file | Hungary | NEW | three questions of 6.5 | small |
