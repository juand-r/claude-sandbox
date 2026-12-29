# 03 Sources: what was used, how to find the same for another city, and what the law allows

This chapter says where every byte of Budapest came from, how to get the same for another city, and which rules bind what is published. All facts were looked up on 28 and 29 December 2026, in the code of the repository, in the log of the work, or on the web. "Inferred" marks a conclusion of mine that no test confirms.

Words used here:

| Word | Meaning |
|---|---|
| RAW | the folder of downloads, `/home/user/budapest-raw`, 8.0 GB, not in the repository (`pipeline/common.py:16`) |
| BUILD | the folder of half-finished results, `/home/user/budapest-build`, not in the repository (`pipeline/common.py:17`) |
| the map | OpenStreetMap, the free map of the world that volunteers draw; every thing in it carries tags such as `building=yes` |
| extract | a file with the map of one area, ending in `.osm.pbf` |
| the area, or core | the districts in which one can skate; for Budapest thirteen districts, 228 km2 (`common.py:25`) |
| backdrop | the ring of 3 km round the area that is only seen (`common.py:26`) |
| timetable | a GTFS file: a zip of tables with stops, lines, trips and times, the usual form in which transport companies publish |
| bare earth | heights of the ground without houses and trees |

Marks: KEEP works for any city as it is. VALUE means change a number, a name or a table. NEW means it has to be researched or written anew.

The detailed histories stand in [docs/sources/](../sources/) (one file for each subject). This chapter gives the essence and what those files do not say.

## 0. Order of work

1. Run the script of section 1. It shows in seconds which hosts can be reached.
2. Settle with the person: the area, the rule about photographs, and accounts or keys (section 6). Everything else can be decided without them.
3. Get the map, cut it, write the borders of the districts (section 3.1). This gives the projection and the box for all other downloads.
4. Run the survey (section 4). It tells within an hour what the map knows, and so how much has to be estimated or modelled.
5. Look for the three things that decide how true the city becomes, in this order: a national laser scan or height model, a list of house heights or years from the city, and the timetable (sections 3.2, 3.3, 3.5).
6. Change the constants of the fetch scripts (section 8) and start them. All downloads that are really needed came to about 2 GB for Budapest, without the surface pictures and the photographs.
7. Write down for each file: address, date, licence, the wording of the credit. Do it on the day of the download. Two licences of Budapest could later only be read with difficulty, because the pages had moved or needed a browser.

## 1. The hosts that must be reachable

A container in the cloud often lets only some addresses through. Test them before planning anything. Save the script as `hosts.sh` and run `bash hosts.sh`. It asks 29 hosts for a hundred bytes each and is done in 6 to 9 seconds. Replace the three `city` lines by those of the new city.

```bash
#!/bin/bash
# hosts.sh   asks every host for a few bytes, 12 at once.  200 or 206 = good; 000 = blocked by the network; 403, 404, 429 = the address or the manners are wrong
A="budapest-game-data/1.0"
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
help|WorldCover (check of the ground)|https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N45E018_Map.tif
help|picture models|https://huggingface.co/api/models?limit=1
other|Geofabrik (map extracts)|https://download.geofabrik.de/europe/hungary-latest.osm.pbf.md5
other|OSM France (map extracts)|https://download.openstreetmap.fr/extracts/europe/
other|Overpass (questions to the map)|https://overpass-api.de/api/status
other|OpenTopography (laser scans)|https://portal.opentopography.org/
LIST
```

How to read the result:

- 200 or 206: good.
- 000: the network of the container blocks the host. Only the person can open it, in the settings of the environment. Send one message with the complete list at the start, not one for each host.
- 403 or 404: the host answers, but the address is wrong or the service refuses. Look at the address first.
- 429: too many questions from this address. Containers share addresses, so Wikimedia and Hugging Face give this even for the first question. It is not a block. Wait and repeat.

On 28 and 29 December 2026 all `must` lines were good. These were not, and this is what replaced them:

| Host | Wanted for | State | Replaced by |
|---|---|---|---|
| download.geofabrik.de | extract of the country | blocked (000) | BBBike, which cuts 238 cities ready to use |
| overpass-api.de | questions to the map | blocked (000) | osmium and pyosmium on the local extract; faster and repeatable |
| data.opentopography.org | laser scans | blocked (000); the portal page answers | nothing; there is no free scan of Budapest |
| image.discomap.eea.europa.eu | Urban Atlas heights | gave the file on 22 December, 403 for every address on 28 and 29 December | nothing yet; see 3.3 |
| api.eubucco.com, service of GlobalBuildingAtlas | house heights | 403 and 404 on 22 December | the plain files at s3.eubucco.com and data.source.coop |
| Commons programming interface (`/w/api.php`) | search of photographs | robots.txt forbids `/w/`, and 429 | the normal pages under `/wiki/`, and QLever for lists (section 5) |

## 2. All sources that were used

Sizes are those on disk in RAW. "By hand" means that no script in the repository fetches it; the command stands in section 5. Scripts are in `pipeline/`. The third column gives the licence and the time of the data.

### 2.1 What the game is built from

| What for | Address | Licence; date of the data | Size | Fetched by | Read by | Another city |
|---|---|---|---|---|---|---|
| Street map: everything with a place | download.bbbike.org/osm/bbbike/Budapest/Budapest.osm.pbf | ODbL 1.0; state of 19 Dec 2026 | 59 MB, cut to 48 MB | by hand | `buildings_osm.py`, `ground_osm.py`, `objects_osm.py`, `terrain_osm.py`, `transit_osm.py`, `pack_map.py`, `audio_places.py`, `game/osm.py`, `landmarks_ref/osm_features.py`, `facades_ref/osm_houses.py`, `osm_streets.py` | VALUE: other file (3.1) |
| Borders of the districts | from the map | ODbL | 92 KB | by hand; use `districts.py` in 3.1 | `common.py:50` | VALUE |
| Timetable of BKK | go.bkk.hu/api/static/v1/public-gtfs/budapest_gtfs.zip | CC BY 4.0; valid 21 Dec 2026 to 1 Feb 2027 | 69 MB | by hand | `transit_base.py:12`, `transit_gtfs.py`, `objects_check.py:23` | VALUE and some NEW (3.5) |
| Bare earth, 30 m: GEDTM30 v1.2 | s3.opengeohub.org | CC BY 4.0; 2006 to 2015 | 12 MB window | `terrain_dem.py` | `terrain_base.py` | VALUE: window; the file covers 85 N to 65 S |
| Heights with houses, 30 m: Copernicus GLO-30 | copernicus-dem-30m.s3.amazonaws.com | free with credit; 2011 to 2015 | 34 MB | `terrain_dem.py`, `buildings_fetch.py` | comparison, `terrain_dem.py`, far hills | VALUE: names of the tiles |
| Sea level against ellipsoid: EGM2008 | cdn.proj.org/us_nga_egm08_25.tif | public domain | 8 KB window | `terrain_dem.py` | `terrain_laser.py` | KEEP |
| Laser heights: ICESat-2 ATL08 and ATL03 v7 | openaltimetry.earthdatacloud.nasa.gov | NASA, free, cite NASA and NSIDC; 2018 to 2026 | 120 MB | `terrain_laser_fetch.py atl08`, then `atl03` | `terrain_laser.py`, `buildings_laser.py` | VALUE: box and tracks (3.2) |
| Houses the map lacks: Overture 2026-12-16.0, outlines by Microsoft | s3://overturemaps-us-west-2 | ODbL | 49 MB | `buildings_fetch.py` | `buildings_extra.py`, `buildings_sources.py` | VALUE: box, release |
| House heights, 10 m, Urban Atlas 2012 | image.discomap.eea.europa.eu | free with credit | 19 MB | `buildings_fetch.py`; refuses now | `buildings_sources.py`, `buildings_extra.py`, `buildings_guess.py` | Europe only; else NEW |
| House heights, 90 m: WSF3D V02 | download.geoservice.dlr.de | CC BY 4.0 | 432 KB window | `buildings_fetch.py` | `buildings_guess.py` | VALUE: box; 84 N to 56 S |
| Crowns of trees, 0.8 m: canopy height v2 of Meta and WRI | dataforgood-fb-data.s3.amazonaws.com | CC BY 4.0 | 102 MB, 4 tiles | `objects_fetch.py` | `objects_canopy.py`, `objects_crowns.py`, `buildings_extra.py` | KEEP: finds its tiles itself |
| What is green: Sentinel-2, 9 scenes of tile 34TCT | earth-search.aws.element84.com | free with credit; 2025 and 2026 | 44 MB result | `ground_green.py` | `ground_sides.py`, `ground_partition.py`, `audio_places.py` | VALUE: list of scenes (3.6) |
| Roof colours and courtyards: photographs from the air 2016 (0.4 m) and 2025 (2.5 m) | inspire.lechnerkozpont.hu | CC BY 4.0 | 1.4 GB and 47 MB | `ortho.py fetch` | `roofs_lean.py`, `roofs_look.py` | NEW: other service in each country (3.8) |
| Surfaces (asphalt, plaster, stone, bark) | api.polyhaven.com, ambientcg.com | CC0 | 3.3 GB and 15 MB | `materials.py`, `trees/bark.py` | texture scripts | KEEP |
| Letters of signs and shops | github.com/google/fonts | OFL 1.1 | 16 MB | by hand; `pack_ui.py --files` for the two fonts of the menus | `names_glyphs.py`, `props/signs.py`, `rooms/prints.py` | KEEP for Latin letters, else NEW (3.12) |

### 2.2 Loaded for comparison only: do not load these again

| Source | Licence | Size | Why not |
|---|---|---|---|
| EUBUCCO v0.2 (s3.eubucco.com) | ODbL | 44 MB | in Budapest it repeats OpenStreetMap and Urban Atlas; only 6 heights of landmarks came from it |
| GlobalBuildingAtlas LoD1 (data.source.coop) | CC BY-NC 4.0 | 39 MB | the best ready-made heights, but the licence forbids commercial use |
| 3D-GloBFP (figshare.com) | CC BY 4.0 | 518 MB | its heights had no relation to the true ones |
| ESA WorldCover 2021 (`ground_check.py cover`) | CC BY 4.0 | 452 KB | a check of the ground, not needed for the build |

`buildings_fetch.py` without a filter loads the first three as well, about 600 MB. Take them out of its list.

### 2.3 Looked at, or read for facts, never copied

| What for | Address | Licence | Size | Fetched by | Another city |
|---|---|---|---|---|---|
| Photographs of house fronts, landmarks, vehicles | commons.wikimedia.org | each picture its own | 1.4 GB: fronts 454 MB, landmarks 753 MB, vehicles 32 MB, known quarter 185 MB | `facades_ref/crawl.py`, `landmarks_ref/photos.py`, `transit.py --photos`; the known quarter by hand | VALUE: lists of streets and categories |
| Street photographs | api.kartaview.org | CC BY-SA, credit "Grab and KartaView Contributors" | in the above | by hand | KEEP |
| Facts on 292 landmarks | Wikipedia, Wikidata | CC BY-SA 4.0 and CC0; numbers and dates only | | `landmarks_ref/articles.py`, `game/wiki.py`, `transit_web.py` | VALUE: titles, language |
| Bridges | album of the Danube Commission (PDF) | not checked; numbers only | | `landmarks_ref/drawings.py` | NEW |
| Limits of building heights, geoid, survey points | decree 74/2014 and others | documents of the state | 1 MB | by hand | NEW |
| Loudness of real sounds | bigsoundbank.com, zenodo.org/records/4060432 (FSD50K), Commons | measured only; no recording is in the game | not kept | by hand | KEEP: the sounds are computed |

Each folder of photographs has a `list.tsv` with title, file, date, maker and licence. Keep that habit: without it a picture may not even be shown to the person in a report.

### 2.4 Where the existing documents are out of date

- [houses.md](../sources/houses.md) describes Urban Atlas as a source; its address refuses since 28 December 2026.
- [facades.md](../sources/facades.md) says that the scripts for the photographs of house fronts lie only in RAW. They are in `pipeline/facades_ref/`, and that copy is the newer one. But `commons.py:18` finds its folders only when the scripts lie in `RAW/ref/facades/scripts`. Copy them there first.
- [known_quarter.md](../sources/known_quarter.md) gives the photograph from the air of 2016 cells of 0.2 m. They are 0.4 m, as [aerial.md](../sources/aerial.md) says.
- No document says how `districts.pkl` was made, or that six districts are missing in it.

## 3. How to find each thing for a new city

Four small helpers lie beside this chapter: [survey.py](survey.py), [districts.py](districts.py), [feeds.py](feeds.py), [feedcheck.py](feedcheck.py). They need the Python packages of `pipeline/requirements.txt`. `$RAW` is the folder of downloads, `$PY` its Python, `$RAW/venv/bin/python`.

### 3.1 The street map, the borders, the box

1. Look for the city at BBBike. It cuts 238 cities, among them Porto, Vancouver, Sydney, Tokyo, Moscow and Cairo: `curl -s -A budapest-game-data/1.0 https://download.bbbike.org/osm/bbbike/ | grep -oE 'href="[A-Z][A-Za-z]+/"'`. The file is `https://download.bbbike.org/osm/bbbike/<City>/<City>.osm.pbf`.
2. If it is not there, take the country from `https://download.openstreetmap.fr/extracts/` (not every country: Hungary is missing), or ask the person to open download.geofabrik.de.
3. Read the borders from the whole extract, choose the districts, then cut:

```bash
osmium tags-filter -O -o borders.osm.pbf Porto.osm.pbf r/boundary=administrative
$PY districts.py borders.osm.pbf 7 $RAW/districts.pkl '^Porto$'      # 7 = admin_level of the borders, then the names to play in
osmium extract -b <box printed by districts.py> --strategy=smart -O -o $RAW/bp.osm.pbf Porto.osm.pbf
```

`districts.py` writes the file that `common.py:50` reads. It also prints the line `PROJ` for `common.py:22`, the area, the number of pieces, the number of regions of 1024 m, and the box for the cut (the area, 3 km of backdrop, 0.5 km to spare). For Budapest it takes 5 seconds and prints 23 districts, 228.1 km2 in 1 piece, 277 regions and the box `18.875,47.395,19.27,47.645`. The box really used is a little wider: `18.86,47.385,19.28,47.655`.

The level of the borders differs from country to country. In Budapest 8 is the city, 9 the district, 10 the quarter. In Porto 7 is the town and 8 the parish. The survey prints all levels with examples.

What went wrong, and what can go wrong:

- The borders of Budapest were read from a first cut that was too small. Six of the 23 districts are missing in `districts.pkl` to this day, so streets there have no name plates (`objects_names.py:245`). Always read the borders from the uncut file.
- `common.core()` (`common.py:54-57`) keeps only the outer line of the united districts. That fills holes, which was wanted for an island that belongs to no district. An area in several pieces has no single outer line and will fail there (inferred from the code). `districts.py` must print "1 pieces".
- `CORE_DISTRICTS` (`common.py:25`) compares the first word of the name, "IX." of "IX. kerület". Names of another form need another test in line 57.

### 3.2 Heights of the ground

Budapest has no free laser scan. It got a worldwide model of the bare earth (GEDTM30), corrected with laser points of the satellite ICESat-2. Usual error on open ground: 0.80 m, against 1.29 m for GEDTM30 alone and 2.07 m for GLO-30 ([terrain.md](../sources/terrain.md)).

1. Look for a national laser scan or height model with cells of 1 to 5 m. This search is worth half a day: a scan makes slopes, steps and embankments true and gives the height of every house as well. Amazon keeps a register of open data, one line for each set:

```bash
curl -s https://s3.amazonaws.com/registry.opendata.aws/roda/ndjson/index.ndjson | grep -iE '"Name": ?"[^"]*(lidar|elevation|aerial|ortho|imagery)' |
  python3 -c "import json,sys; [print(d['Name'],'|',' '.join(str(d.get('License','')).split())[:90]) for d in map(json.loads,sys.stdin)]"
```

   On 28 December 2026 it held, with free licences, scans or models of the USA (3DEP, public domain), Canada, New Zealand, Scotland, several prefectures of Japan (CC BY 4.0), São Paulo, and a collection of European countries (bucket `open-lidar-data`, licence differs from set to set). Many countries have their own server and are not in it. Search the web for "<country> lidar open data licence".
2. A new raster enters at `SOURCES` in `terrain_dem.py:23-28` and is used at `terrain_base.py:206`, where `gedtm30` is named. The laser of the satellite then serves only as a check.
3. If there is none, do as in Budapest. Change `WINDOW` (`terrain_dem.py:20`), the names of the GLO-30 tiles (lines 21, 22, 26), and box and tracks in `terrain_laser_fetch.py:26` and `:29`.
4. The tracks of the satellite come from this question. Ask with the box of the city widened by about 0.7 degrees to the west and east, because the satellite often looks a few kilometres aside. For Budapest the narrow box gives 4 tracks; the wide one gives 14, and all 12 that were used are among them.

```bash
curl -s "https://openaltimetry.earthdatacloud.nasa.gov/data/api/icesat2/getTracks?minx=18.2&miny=47.2&maxx=19.95&maxy=47.84&outputFormat=json"
```

How to judge: `terrain_check.py` keeps some passes of the satellite back and compares. That works anywhere. `check_stage1.py:34-40` compares with known heights of Budapest; put in ten summits, squares and stations of the new city. Farther than 150 m from a laser point the ground is no better than GEDTM30.

### 3.3 Heights and years of the houses

This decides more than anything else whether the city looks true. In Budapest three of four heights are estimates:

| Where the height comes from | Houses of the area (102,707) |
|---|---|
| tag `height` in the map | 1,581 |
| number of storeys in the map | 19,911 |
| laser of the satellite | 4,277 |
| estimate | 76,938 (75 %) |

Half of the estimates are within 1.7 m, nine of ten within 4.8 m ([houses.md](../sources/houses.md)).

Search in this order:

1. A list or a 3D model of the city with storeys, heights or years. Search for "<city> 3D city model open data" and "<city> building age open data", and look at the open data page of the city. Nothing of this kind was found for Budapest.
2. A laser scan (3.2): height of the roof minus height of the ground.
3. The map. The survey tells the share.
4. The estimate of `buildings_guess.py`. It learns from the known houses of the same city, so the method is KEEP. It reads two rasters: WSF3D, which exists worldwide, and Urban Atlas, which exists only in Europe and refuses at present. A worldwide substitute is GHS-BUILT-H (average height in a cell, 2018, CC BY 4.0, bucket `jrc-ghsl` in the register of 3.2). It has not been tried.

How much is lost without Urban Atlas is not known. The training prints its error on houses it has not seen, so the loss shows at once.

Years: only 2,865 houses of the area had one from the map, Wikipedia or a photograph. The rest are guessed from place, form and neighbours; the period was right for 74 of 100 tested houses. A worldwide help is GHS-AGE (same bucket, CC BY 4.0). It tells in which period from 1975 to 2020 half of the built surface of a cell stood. It separates old quarters from new estates, but says nothing about the time before 1975. Not tried either.

### 3.4 The timetable

1. The list of the Mobility Database had 4,801 timetables from 98 countries on 28 December 2026, 4,609 of them without a key. The second command prints those that cover a point, the smallest area first:

```bash
curl -sS -o feeds.csv https://files.mobilitydatabase.org/feeds_v2.csv
python3 feeds.py 19.04 47.50        # longitude, latitude; first line: BKK, active, with the address that was used
```

2. Look at the open data page of the city as well. For Porto the list has both companies of the town, but as "inactive" and "deprecated", with a link to the page of the city.
3. Test the file: `python3 feedcheck.py timetable.zip` (2 seconds for Budapest). It names missing tables and columns, the days, the lines by kind of vehicle, and how many trips have a drawn way. Budapest: 322,675 trips, all with a drawn way, 44 days named one by one.
4. Enter file and day in `transit_base.py:12` and `:17`. The day must be an ordinary working day inside the validity.

Where other timetables differ:

- `transit_gtfs.py:58-60` takes the day only from `calendar_dates.txt`. If `feedcheck.py` shows weekly rules in `calendar.txt`, this query finds too little or nothing. NEW, small.
- Kinds of vehicle are numbers in `transit_gtfs.py:15`: 0 tram, 3 bus, 11 trolleybus, 109 suburban railway. Line 14 names the cogwheel railway of Budapest.
- Trips without a drawn way (`shapes.txt`) must be led along the tracks and streets of the map. NEW, medium.
- No timetable at all: the map often has the lines as relations with `route=tram` or `route=bus` and their stops, but no times. The intervals must then be assumed. NEW, medium (inferred).

### 3.5 Shops, street furniture, addresses

All of it comes from the map, and there is no second source in the pipeline. The survey shows how much there is. Overture has a theme "places" with a permissive licence (CDLA 2.0), which could fill gaps; not tried.

### 3.6 Trees and green

- `objects_fetch.py` finds the tiles of crown heights by itself. Tiles were found for Sydney, Lima, Tokyo, Moscow and Cairo too. The raster lies up to 5 m beside the map; `objects_crowns.py` shifts it.
- `ground_green.py:25-29` lists nine pictures of the satellite Sentinel-2: six with leaves, three without. This prints clear ones for another place. For Porto it found six with less than 1 % clouds:

```bash
curl -s https://earth-search.aws.element84.com/v1/search -H 'Content-Type: application/json' -d '{"collections":["sentinel-2-c1-l2a"],
 "intersects":{"type":"Point","coordinates":[-8.61,41.15]},"datetime":"2026-05-01T00:00:00Z/2026-08-31T23:59:59Z",
 "query":{"eo:cloud_cover":{"lt":3}},"limit":30}' | python3 -c "import json,sys; [print(f['id'], f['properties']['eo:cloud_cover']) for f in json.load(sys.stdin)['features']]"
```

   Take pictures of one tile only (the part `T29TNF` of the name). A city on the edge of a tile needs two; the script does not join them (inferred).
- Many cities publish a register of their trees. Read its licence first. That of Budapest had none and was not used.

### 3.7 Photographs to look at

They serve to learn how houses, signs and vehicles look. Section 6 says what may be done with them.

- Wikimedia Commons is the best source. The command in section 5 lists all photographs with a place. Budapest has 62,016. In the middle (1.6 km round the centre) 69 % of the addresses have one within 30 m; in the whole city only 16 %.
- Most pictures show sights. Of 100 random ones five to ten show an ordinary house front.
- Porto, the box of the inner town: 11,845 under CC BY 2.0, 5,225 CC BY-SA 2.0, 2,876 CC BY-SA 4.0, 1,067 CC BY 4.0, 733 CC BY 3.0, 627 CC0.
- KartaView has pictures from cars. Of 240 addresses in Budapest 57 % had one within 30 m. Without an account it allows 100 questions an hour.
- Mapillary needs an account and a key of the person. Ask for it at the start. Panoramax had 26,008 pictures of Budapest (CC BY-SA 4.0).

More numbers: [photographs.md](../sources/photographs.md), [facades.md](../sources/facades.md).

### 3.8 Photographs from the air

They gave the colours of the roofs and the shape of courtyards ([aerial.md](../sources/aerial.md)). `ortho.py` is written for one Hungarian server and its map sheets, so this is NEW. Search the register of 3.2 and "<country> orthophoto open data licence". Accept only public domain, CC0, CC BY or an equal licence. Cells of 0.4 m were enough for roof colours. A second source is OpenAerialMap (CC BY 4.0, worldwide, with large gaps).

### 3.9 Surfaces and sounds

Surfaces come from Poly Haven and ambientCG, both CC0; `materials.py` holds the list. KEEP. Add local paving if it differs. All sounds are computed by the program; real recordings were only measured. KEEP. (The music of the trailer uses the free sound font of MuseScore, MIT licence, see the README.)

### 3.10 Sights

This question to a copy of Wikidata lists what lies in the box, sorted by the number of Wikipedia editions that have an article. It answers in about a second. Save it as `sights.rq`, change the four limits, and send it with the command of section 5 to `https://qlever.dev/api/wikidata`:

```sparql
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wikibase: <http://wikiba.se/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX geof: <http://www.opengis.net/def/function/geosparql/>
SELECT ?item ?name ?articles (SAMPLE(?h) AS ?height) (SAMPLE(?c) AS ?place) WHERE {
  ?item wdt:P625 ?c . ?item wikibase:sitelinks ?articles . FILTER(?articles > 11)
  ?item rdfs:label ?name . FILTER(LANG(?name) = "en")
  OPTIONAL { ?item wdt:P2048 ?h }
  FILTER(geof:latitude(?c) > 47.41 && geof:latitude(?c) < 47.61 && geof:longitude(?c) > 18.92 && geof:longitude(?c) < 19.22) }
GROUP BY ?item ?name ?articles ORDER BY DESC(?articles) LIMIT 60
```

For Budapest it gives the Parliament (57), Buda Castle (48), the Chain Bridge and Heroes' Square (46), St. Stephen's Basilica (42), the Opera (40) and so on, mixed with states, treaties and sports events, which are struck out by hand. Heights are rare: three of 60 had one. Then `landmarks_ref/articles.py` reads the articles; its list of titles is VALUE.

### 3.11 Climate

Three places hold it: the leaves in `web/src/core/season.js:8` (out by the end of April, gone by late November), the clothes of people in `web/src/world/people_wear.js:19-20` (a curve from -0.5 degrees in January to 22 in July), and sun and stars (section 7). Monthly means stand in the Wikipedia article of most large cities.

### 3.12 Letters

Eight typefaces make the shop signs, two the menus and street signs. All have the licence OFL 1.1. The commands are in section 5. The list of letters is Latin (`names_glyphs.py:32-34`). The same collection has families for Japanese, Chinese, Thai, Arabic and Devanagari (`notosansjp`, `notosanssc`, `notosansthai`, `notonaskharabic`, `notosansdevanagari`; the addresses answered on 29 December 2026).

## 4. The survey of the first hour

[survey.py](survey.py) counts what the map knows about the houses, streets and things of a city. It needs only the extract and takes 50 seconds for each of the two cities below.

```bash
$PY -I survey.py Porto.osm.pbf                    # whole file: prints the levels of borders with examples
$PY -I survey.py Porto.osm.pbf 7 '^Porto$'        # only inside the borders of level 7 whose name matches
$PY -I survey.py bp.osm.pbf 9 '^(I|II|III|V|VI|VII|VIII|IX|X|XI|XII|XIII|XIV)\. '      # Budapest, the thirteen districts
```

"Big" means a ground plan of 200 m2 and more; these houses make the look of a street. All numbers are of 28 and 29 December 2026.

| What the map holds | Budapest, 228.1 km2 | Porto, 41.5 km2 | What follows from it |
|---|---|---|---|
| houses | 98,371 (431 for each km2) | 43,724 (1,054) | time of the build, size of the data |
| ground built over | 14 % | 24 % | |
| big houses | 42,101 | 11,215 | |
| with storeys or height | 22.1 % (big ones 34.4 %) | 19.6 % (21.8 %) | teachers for the estimate of heights (3.3) |
| with a height in metres | 1.1 % | 0.7 % | towers have to be looked up one by one |
| with a roof shape | 10.0 % | 26.4 % | the rest comes from rules |
| with a year | 2.3 % | 0.3 % | styles need another source of years |
| kind of house known | 41.2 % | 24.3 % | |
| house number drawn on the house | 47.4 % | 5.4 % | in Porto the numbers are single points and must be joined to houses by place |
| addresses, all | 357 for each km2 | 243 | |
| half of the houses edited since | April 2021 | September 2023 | how fresh the map is |
| building parts | 1,624 | 908 | landmarks that somebody modelled |
| single trees | 97 for each km2 | 298 | |
| street lamps | 66 for each km2 | 7 | few: lamps must be set by rule |
| shops; places to eat | 46; 19 for each km2 | 74; 46 | |
| crossings | 32 for each km2 | 89 | |
| streets for cars | 2,092 km | 610 km | |
| of these with surface; sidewalk; lanes; name | 90; 57; 39; 98 % | 80; 32; 50; 97 % | widths and sidewalks that are not in the map are estimated |
| tram track | 268 km | 12 km | |
| steps | 62 km | 14 km | |
| coastline | none | 1.6 km | see section 7 |
| water | 6.8 km2 | 1.7 km2 | |

How to read it (our judgement, not a tested limit):

- A city near these numbers can be built with the same pipeline and a similar result. Porto is such a city.
- With storeys for fewer than about 5 % of the big houses the estimate has too few teachers. Then search harder for a scan or a list of the city (3.2, 3.3) before anything else.
- With surface and sidewalk for fewer than a third of the streets the ground needs more rules, and looking at photographs from the air.
- The line "letters of the street names" shows whether the typefaces will do (3.12).

A second test shows how many houses the map lacks: `buildings_fetch.py`, then `buildings_extra.py`. In the wider area of Budapest 10,904 outlines by Microsoft had no house in the map. About half of a sample were pools, terraces and lorries; 3,047 were kept.

## 5. The commands that no script holds

```bash
RAW=/home/user/budapest-raw; REPO=<this repository>/explorations/budapest-skate; A="budapest-game-data/1.0"; mkdir -p $RAW; cd $RAW
apt-get install -y osmium-tool gdal-bin libcgal-dev libgmp-dev libmpfr-dev
python3 -m venv venv && venv/bin/pip install -r $REPO/pipeline/requirements.txt                              # 827 MB
curl -sS --retry 3 --retry-all-errors -C - -L -A "$A" -o budapest_bbbike.osm.pbf https://download.bbbike.org/osm/bbbike/Budapest/Budapest.osm.pbf   # 62 MB, 4 s
osmium extract -b 18.86,47.385,19.28,47.655 --strategy=smart --overwrite -o bp.osm.pbf budapest_bbbike.osm.pbf              # 50 MB
curl -sS -L -A "$A" -o bkk_gtfs.zip https://go.bkk.hu/api/static/v1/public-gtfs/budapest_gtfs.zip                          # 72 MB, 6 s
```

`districts.pkl` came from a small program that was thrown away; `districts.py` makes the same (the 17 borders of the old file came out identical).

The typefaces. Run this in `$RAW/fonts`. On 29 December 2026 it gave exactly the files that were used:

```bash
G=https://raw.githubusercontent.com/google/fonts/main/ofl
get() { curl -g -f -sS -A budapest-game-data/1.0 -o "$2" "$G/$1" || echo "failed: $1"; sleep 0.3; }
mkdir -p names
for w in SemiBold Bold Medium; do get barlow/Barlow-$w.ttf Barlow-$w.ttf; done
for w in Bold SemiBold; do get barlowcondensed/BarlowCondensed-$w.ttf BarlowCondensed-$w.ttf; done
get abrilfatface/AbrilFatface-Regular.ttf AbrilFatface-Regular.ttf; get barlow/OFL.txt barlow_OFL.txt; get abrilfatface/OFL.txt abrilfatface_OFL.txt
while read -r folder file name; do get "$folder/$file" "names/$name.ttf"; get "$folder/OFL.txt" "names/${folder}_OFL.txt"; done <<'LIST'
archivo Archivo%5Bwdth,wght%5D.ttf Archivo
oswald Oswald%5Bwght%5D.ttf Oswald
playfairdisplay PlayfairDisplay%5Bwght%5D.ttf PlayfairDisplay
lobster Lobster-Regular.ttf Lobster
archivoblack ArchivoBlack-Regular.ttf ArchivoBlack
limelight Limelight-Regular.ttf Limelight
notoemoji NotoEmoji%5Bwght%5D.ttf NotoEmoji
besley Besley%5Bwght%5D.ttf Besley
LIST
```

The scripts that fetch the rest, in a sensible order. All keep what they have, so they can be started again:

```bash
cd $REPO/pipeline; PY=$RAW/venv/bin/python
$PY terrain_dem.py
$PY terrain_laser_fetch.py atl08 500; $PY terrain_laser_fetch.py atl03 500      # 500 = seconds; repeat both until they say "complete"
$PY buildings_fetch.py; $PY objects_fetch.py; $PY ground_green.py               # first take EUBUCCO, GBA and GloBFP out of buildings_fetch.py
$PY materials.py; $PY trees/bark.py; $PY pack_ui.py --files
$PY landmarks_ref/run.py; bash facades_ref/rebuild.sh fetch; $PY transit.py --photos                   # pictures to look at
$PY ortho.py fetch                                                              # last: 1.4 GB, stops when the disk is nearly full
```

All photographs of Commons in a box, with licence. QLever is a free copy of the data of Commons and Wikidata. It allows an address 600 seconds of computing time an hour; when that is used up the answer is a text with "Please retry in 42s". CC0 is `Q6938433`, CC BY 4.0 `Q20007257`, CC BY 3.0 `Q14947546`, CC BY 2.0 `Q19125117`, CC BY-SA 4.0 `Q18199165`, CC BY-SA 3.0 `Q14946043`, CC BY-SA 2.0 `Q19068220`.

```bash
cat > files.rq <<'Q'
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX schema: <http://schema.org/>
PREFIX geof: <http://www.opengis.net/def/function/geosparql/>
SELECT ?file ?url ?place ?licence ?date WHERE {
  ?file wdt:P1259 ?place . ?file schema:url ?url . ?file wdt:P275 ?licence . OPTIONAL { ?file wdt:P571 ?date }
  FILTER(geof:latitude(?place) > 41.13 && geof:latitude(?place) < 41.19 && geof:longitude(?place) > -8.70 && geof:longitude(?place) < -8.55) }
Q
curl -s -m 110 -A "$A" -H "Accept: text/tab-separated-values" --data-urlencode "query@files.rq" https://qlever.dev/api/wikimedia-commons -o files.tsv
```

KartaView, pictures round a point, at most 100 questions an hour: `https://api.kartaview.org/2.0/photo/?lat=47.4979&lng=19.0700&radius=60&itemsPerPage=150&page=1`. The answer gives place, direction (`heading`), date (`shotDate`) and three sizes (`fileurlProc`, `fileurlLTh`, `fileurlTh`).

Not kept anywhere: the small programs that loaded 185 MB of photographs of the quarter that the person knows well. Their result has the same form as that of `facades_ref/crawl.py`, which can do the same for any list of streets (inferred).

## 6. Licences, photographs, credits

This is a record of how the rules were read and kept. It is not legal advice.

### 6.1 Which licence allows what

| Licence | Into the game? | What it asks | Met with |
|---|---|---|---|
| CC0, public domain | yes | nothing; we give credit all the same | surfaces, a few photographs |
| CC BY | yes | maker, licence, link, note that it was changed | timetable, GEDTM30, WSF3D, crowns, photographs from the air |
| ODbL 1.0 | yes | notice; a data file made from it stays under ODbL (6.4) | the map, outlines by Microsoft |
| Copernicus, NASA | yes | the wording of the credit is prescribed | GLO-30, Sentinel-2, Urban Atlas, ICESat-2 |
| OFL 1.1 | yes | licence text beside the font; a changed font needs a new name | all typefaces |
| CC BY-SA | facts yes, pictures only to look at | what is made from it must carry the same licence | Wikipedia, most photographs, KartaView, Panoramax |
| CC BY-NC | no | no commercial use | GlobalBuildingAtlas |
| none stated | no | without a licence nothing is allowed | register of trees of Budapest |

### 6.2 Photographs: what was agreed with the person on 28 December 2026

- Into the game only CC0, public domain, or CC BY with credit.
- To look at, any free licence, CC BY-SA too. Looking means that the picture lies open beside the design, as a painter would use it. Nothing is copied, traced or cut out, and no texture is made from it.
- Newest first. For houses, shops and streets nothing older than 2016 (one exception: housing estates of 2015). Landmarks may be older.
- Never Google Maps and Street View, Apple Look Around or Bing. Their terms forbid it.
- Sites whose robots.txt shuts out AI programs by name were not read: Unsplash, Pexels, Pixabay, rawpixel, StockSnap, PublicDomainPictures, OpenGameArt and datashare.ed.ac.uk (state of December 2026). A person can download from them by hand.

These are decisions of the person. Ask again for a new city, together with the oldest year.

### 6.3 Manners

- Every request carries `USER_AGENT` (`common.py:27`). It names the project and says nothing about the person. Change the name of the city in it.
- Pauses: Commons 2.0 s between pages and 0.8 s between pictures, 10 s for the photographs from the air, 0.3 s for the laser. Obey the header `Retry-After`.
- Take thumbnails of 960 or 500 pixels, not the originals.

### 6.4 The Open Database License of the map

Read on 28 December 2026 at https://opendatacommons.org/licenses/odbl/1-0/. Two cases matter:

- What the player sees is a "Produced Work". It needs only the notice that the data come from OpenStreetMap under this licence (4.3).
- A data file made from the map is a "Derivative Database". If it is published, it must be under ODbL as well (4.4), and everybody must be able to get the file or the method by which it was made, free, over the internet (4.6).

How it was handled: the notice stands in `credits.js:4` and on the page with the map (`map_page.js:35`). [map.md](../sources/map.md) calls the map files a derived database and offers the scripts.

What is missing: the licence of the repository is MIT for everything, and neither the README nor the published game says that the packed data are under ODbL. For a new city add one sentence to the credits and to the README, for example: "The data files made from OpenStreetMap are available under the Open Database License 1.0; the programs that made them are at <address>." The second half is true only if the repository is public. Otherwise the data must be offered in another way. This is a question for the person.

### 6.5 The law of the country

For Hungary three things were looked up in the text of the laws. Ask the same three for another country:

1. May buildings and works of art in public places be shown? (Hungary: Act LXXVI of 1999, section 68, yes.) Commons has a page with the rule of each country: https://commons.wikimedia.org/wiki/Commons:Freedom_of_panorama.
2. Is there a special rule for one building or symbol? (Hungary: pictures of the Parliament, Act XXXVI of 2012, sections 27/D to 27/I.)
3. Which data of the state are free? (Hungary: Act XLVI of 2012, section 6/A. In the EU, regulation 2023/138 lists data sets of high value that states must give free of charge; which licence it names was not checked.)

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

Two credits are missing today. The photograph from the air needs one from the day on which roofs or courtyards made from it are published: "Based on geospatial data provided by Lechner Knowledge Center, modified by the makers of Pamacs. The original source data are licensed under CC BY 4.0." The heights of six landmarks came from EUBUCCO (ODbL).

The two changed typefaces are called "Pamacs Sign" and "Pamacs Hand", because OFL protects the old names. Their licence texts lie in `web/data/ui/`.

## 7. Other kinds of city: where the sources and fetch scripts reach their limits

| Kind of city | What breaks | Where |
|---|---|---|
| southern or western half of the globe | the names of the GLO-30 tiles have N and E written in; the leaves follow the northern year; the lists "leaf_on" and "leaf_off" must be swapped | `terrain_dem.py:21-22`, `buildings_fetch.py:121`; `season.js:8`; `ground_green.py:25-29` |
| other latitude, other time zone | sun and stars use the place of Budapest, UTC+1 and summer time from day 88 to 299; the clock of the player is asked for Budapest | `atmosphere.js:169-170`, `sky.js:345-346`, `day.js:54` |
| beyond 65 degrees south, 85 north | GEDTM30 ends | `terrain_dem.py:24` |
| traffic on the left | the map does not say it street by street; it is a fact of the country. Signs, lights, stops and lanes assume the right | `objects_traffic.py:3`, `:126`, `:467`; `transit_road.py:4`; `traffic_ways.py:59`; see chapter 06 |
| another script | the list of letters is Latin. Arabic and Devanagari join their letters, which pictures of single letters cannot do (inferred) | `names_glyphs.py:32-34`, `pack_ui.py:29-35` |
| sea coast | the map draws the sea only as a line (`natural=coastline`). The line is read as an edge of the ground; nothing fills a sea. Ready areas of water: https://osmdata.openstreetmap.de/data/water-polygons.html (reachable; not tried) | `terrain_osm.py:24` |
| no river | the level of the Danube at one gauge is a constant; how the water steps behave without a river was not tested | `terrain_water.py:22` |
| towers over 60 m | the satellite laser takes only heights from 4 to 60 m. Towers need the tag `height`, or a number looked up one by one | `buildings_laser.py:112` |
| roofs or ground higher than 655 m above the sea | heights are packed as whole centimetres above the sea in 16 bits, up to 655.35 m. The build stops with "value out of the 16 bit range". A base height would have to be taken off everywhere: NEW, medium | `packlib.py:24`, `:236-240`; `pack_buildings.py:129`; `pack_ground.py:287` |
| poor map | outlines by Microsoft fill missing houses; with few known storeys the estimate has little to learn from | `buildings_extra.py`, `buildings_guess.py` |
| no timetable | no lines, or lines with assumed intervals | 3.4 |
| warm or snowy climate | clothes and leaves are curves for Budapest; there is no snow in them | `people_wear.js:19-20`, `season.js:8` |

## 8. What another city needs

Effort: small is under an hour for one agent, medium one to four hours, large more. Time for downloads is not counted. Files without a folder are in `pipeline/`.

| Part | Where | Budapest | Mark | What to do | Effort |
|---|---|---|---|---|---|
| Reachable hosts | section 1 | three were blocked | KEEP | run the script, ask the person once for all blocked hosts | small |
| Folders RAW and BUILD | `common.py:16-17`; also written out in `pack_all.sh:20-21`, `facades_ref/rebuild.sh:8`, `far_landuse.py:79`, `tools/serve.mjs:12`, `tools/release.mjs:15` and tests | `/home/user/budapest-raw`, `-build` | KEEP | leave the names as they are in a new container; it saves work and nobody sees them | none |
| Map extract | `common.py:20` | `bp.osm.pbf` | VALUE | 3.1 | small |
| Borders, choice of districts | `common.py:25`, `:57`, `RAW/districts.pkl` | thirteen districts | VALUE | `districts.py`; adapt the test of the name | small |
| Projection | `common.py:22` | 47.4979, 19.0402 | VALUE | line printed by `districts.py` | small |
| User agent | `common.py:27` | `budapest-game-data/1.0` | VALUE | name of the city | small |
| Ground model, worldwide | `terrain_dem.py:20-28` | window and two tiles | VALUE | window, names of tiles | small |
| Ground model, national | `terrain_dem.py:23-28`, `terrain_base.py:206` | none is free | NEW | search first; then a reader for its files | medium |
| Satellite laser | `terrain_laser_fetch.py:26`, `:29` | box, 12 tracks | VALUE | 3.2; not needed beside a national scan, except as a check | small |
| Known heights for the check | `check_stage1.py:34-40` | hills, squares | VALUE | ten points with a source | small |
| Boxes and tiles of the house sources | `buildings_fetch.py:17`, `:21`, `:121` | | VALUE | box, newest release of Overture, tiles; take out the three sources of 2.2 | small |
| Substitute for Urban Atlas | `buildings_fetch.py:19-20`, `buildings_guess.py` | heights of 2012 | NEW | try GHS-BUILT-H, look at the printed error | medium |
| Heights and years from the city | no script | none found | NEW | search half an hour; if there is a list, join it by place | medium |
| Crowns of trees | `objects_fetch.py:15-19` | | KEEP | | none |
| Satellite pictures for the green | `ground_green.py:25-29` | nine scenes | VALUE | 3.6 | small |
| Check of the ground | `ground_check.py:23-24` | tile N45E018 | VALUE | name of the tile | small |
| Timetable | `transit_base.py:12`, `:17`; `transit_gtfs.py:14-16`, `:58-60` | BKK, 13 January 2027 | VALUE; NEW if `feedcheck.py` finds gaps | 3.4 | small to medium |
| Photographs from the air | `ortho.py:30-37` and the function `sheet` | server of Lechner | NEW | other server, other map sheets | medium |
| Surfaces | `materials.py`, `trees/bark.py` | | KEEP | add local paving | none |
| Typefaces and letters | `names_glyphs.py:28-35`, `pack_ui.py:29-35` | Latin | KEEP; NEW for another script | accents of the language into the list | small; large for another script |
| Photographs to look at | `facades_ref/selection.py`, `landmarks_ref/photos.py`, `transit_refs.py` | lists of streets, sights, vehicles | VALUE | new lists; the reading itself is in chapter 05 | medium |
| Articles on sights | `landmarks_ref/articles.py` | 292 titles | VALUE | list from 3.10 | small |
| Leaves and clothes | `web/src/core/season.js:8`, `web/src/world/people_wear.js:19-20` | continental climate | VALUE | days and means of the city | small |
| Sun, stars, clock | `web/src/render/atmosphere.js:169-170`, `web/src/render/sky.js:345-346`, `web/src/ui/day.js:54` | | VALUE | place, time zone, summer time | small |
| Credits | `web/src/ui/credits.js:2-12` | nine entries | VALUE | 6.6 | small |
| Notice for the packed data | no file | missing | NEW | 6.4; ask the person | small |
| Law of the country | no file | Hungary | NEW | three questions of 6.5 | small |
