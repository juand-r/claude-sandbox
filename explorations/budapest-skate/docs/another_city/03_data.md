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
