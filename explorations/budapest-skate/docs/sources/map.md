# Sources of the town map

`pipeline/pack_map.py` writes `web/data/map/streets.bin` (streets and their names, water, parks, for the small map, the signs and the search) and
`web/data/map/map.bin` (blocks, rails, hills, places, names of districts, for the large map). Nothing else is used.

| Used for | Source | Licence | Date |
|---|---|---|---|
| Streets, names, water, parks, cemeteries, rails, house blocks, places, borders of the districts | © OpenStreetMap contributors, https://www.openstreetmap.org/copyright, as cut by BBBike (https://download.bbbike.org/osm/bbbike/Budapest/) | Open Database License 1.0 | 19 December 2026 |
| Strokes for the hills | the terrain of the game, see the source document of the terrain | see there | |

The credit "Map data © OpenStreetMap contributors" stands on the map itself and in the credits of the menu. The two files are a derived database under
the Open Database License: whoever asks gets the script and may use the files under the same licence.

English names in the search (for example "Heroes' Square") come from the tags `name:en` and `alt_name` of OpenStreetMap.
