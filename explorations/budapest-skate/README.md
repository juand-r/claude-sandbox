# Pamacs: skate through Budapest

A browser game. The whole of Budapest inside its inner districts, Buda and Pest, is a pencil drawing. Pamacs, a puli dog on inline skates, turns it into
the real city by doing tricks. There is also a mode for walking or flying through the city at any day, hour and weather.
The idea is Dan Luu's, who made such a game for Vancouver (`docs/reference.md`). The code, the data and the pictures here are new.

## Run it

    node tools/serve.mjs 8080        # then open http://localhost:8080/ in a browser with WebGL 2

There is nothing to install and nothing to build. The game needs the files in `web/data/`. Without them it has to be packed first, see below.

## Look at it without a screen

    node tools/shot.mjs out.png --at "873.3,+1.7,-122.0" --look "262,3" --hour 14      # a place in the city; docs/ENGINE.md lists the options
    node tools/model.mjs landmarks/basilica sheet.png                                  # one model from several sides
    node --test tests/*.test.mjs                                                       # the tests
    python pipeline/where.py "Váci utca"                                                # where a street is, in the form that --at wants

## Make the city again from the sources

All of it is made by Python scripts from open data. Raw data lie in `/home/user/budapest-raw`, results of the first stage in `/home/user/budapest-build`
(both in `pipeline/common.py`). Use a virtual environment with `pipeline/requirements.txt`. The files between the steps are described in `docs/CONTRACT.md`,
the sources and their licences in `docs/sources/`. Run everything in `pipeline/`, in this order:

| Step | Command | Makes |
|---|---|---|
| 1 | `python buildings.py` | houses, walls, roofs |
| 2 | `python terrain_build.py` | height of the ground, water, `terrain_strips.pkl` |
| 3 | `python transit.py` | tracks, wires, the timetable |
| 4 | `python ground.py` | streets, pavements, lawns, markings, kerbs, bridges |
| 5 | `python objects.py` | trees, lamps, benches, cars, shops, signs |
| 6 | `python materials.py`, `python materials_extra.py` | surface textures |
| 7 | the scripts in `landmarks/`, `modules/`, `props/`, `trees/build.py` | models of landmarks, of pieces of house fronts, of street furniture, of trees |
| 8 | `python facade_table.py` | what every house front looks like |
| 9 | `python decks.py`, `python pillars.py` | heights of bridges, their pillars |
| 10 | `python pack_ground.py`, `pack_marks.py`, `pack_buildings.py`, `pack_sky.py`, `pack_library.py`, `pack_props.py`, `pack_pieces.py`, `pack_trees.py` | the parts of each region of 1024 m |
| 11 | `python pack.py all` | `web/city/` in the build folder: the files of the regions |
| 12 | `python pack_far.py`, `pack_lamps.py`, `pack_albedo.py`, `pack_albedo.py base`, `pack_landmarks.py` | the distance, the lamps, the landmarks |

The packers of step 10 (except `pack_trees.py`, which does the whole city in one run) and `pack_albedo.py` take `k/n` as an argument, so that n of them can share the regions, for example `python pack_ground.py 0/3`.
`node tools/release.mjs <folder>` then copies the game with all its data into one folder that any static web server can serve.

## Where to read on

- `docs/HANDOVER.md`: where the work stopped and how to go on
- `docs/PLAN.md`: what was asked, the decisions, how far it is
- `docs/ENGINE.md`: how a picture is made, how the parts of the game talk to each other, the format of the files
- `docs/reference.md`: what Dan Luu's game does, measured
- `docs/CONTRACT.md`: coordinates and the files between the steps
