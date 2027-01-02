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

The data files that these steps make from OpenStreetMap are available under the Open Database License 1.0 (https://opendatacommons.org/licenses/odbl/1-0/), not under the licence of the code.

On an empty machine this order is not enough: seven things have to be there first. They are listed, with commands, in `docs/another_city/04_pipeline.md`, section 3.1.

All of it is made by Python scripts from open data. Raw data lie in `/home/user/budapest-raw`, results of the first stage in `/home/user/budapest-build`
(both in `pipeline/common.py`). Use a virtual environment with `pipeline/requirements.txt`. Three small C++ programs have to be built once with g++; the first line of `pipeline/kit/meshtool.cpp`, `pipeline/cpp/farboxes.cpp` and `pipeline/cpp/groundmesh.cpp` says how. The files between the steps are described in `docs/CONTRACT.md`,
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
| 9 | `python pack_pieces.py`, `python people/make.py`, `python pack_ui.py` | pieces of the house fronts, people, files of the interface; again only when they change |
| 10 | `bash pack_all.sh` | everything else that the game loads, in the right order: 35 steps, named in the script with what needs what |

Steps 2 and 4 need each other: `terrain_roads.py` finds the heights of the ways, the ground step makes footways that are steeper than 35 % into stairs, and the exact strips and even pavements read the
finished ground. So after a change of the heights of the ways: `python terrain_roads.py`; delete `ground_cache/roads.pkl` in the build folder and run `python ground.py` (it makes this file and
everything after it again, and those regions that changed); `python terrain_grid.py`, `python terrain_strips.py`; then `bash pack_all.sh` from its first step.

The packed regions and landmarks go to `web2/` in the build folder, everything else to `web/data/`.
`node tools/release.mjs <folder>` then copies the game with all its data into one folder that any static web server can serve (version 5.1: 236.6 MB in 462 files).

## Where to read on

- `docs/HANDOVER.md`: where the work stopped and how to go on
- `docs/PLAN.md`: what was asked, the decisions, how far it is
- `docs/ENGINE.md`: how a picture is made, how the parts of the game talk to each other, the format of the files
- `docs/another_city/README.md`: how all this was made, and how to make the same game for another city
- `docs/reference.md`: what Dan Luu's game does, measured
- `docs/CONTRACT.md`: coordinates and the files between the steps

## Trailer

The trailer is filmed from the real game, frame by frame. The film itself is not in the repository.

```
node tools/trailer.mjs shots                  # films the shots of tools/trailer_shots.mjs (--stills 3: a few pictures of each)
node tools/trailer_cards.mjs cards            # the last card
python tools/trailer_score.py score.wav       # the music: our own tune, played by a sampled orchestra
python tools/trailer_cut.py shots cards score.wav trailer.mp4
```

The music needs `apt-get install fluidsynth musescore-general-soundfont-lossless`. The samples are under the MIT licence, in parts CC0 or in the
public domain. The score is written in beats (100 a minute, 18 pictures each), and every cut of the film lies on a beat.
