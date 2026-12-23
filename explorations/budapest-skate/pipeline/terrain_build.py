"""Rebuild the terrain from RAW: python terrain_build.py [name of the first step]

Downloads are kept in RAW/terrain, results in BUILD/terrain_cache, so a later start can begin at any step. About 12 minutes
of processor time without the downloads. Every step runs by itself as well, see the head of its file.
The step "roads" needs the list of bridges in BUILD/ground_cache/decks.pkl, which ground_decks.py makes without the terrain.

TERRAIN_STAGE in the environment names another folder for the results from the step "known" on, so that a new terrain can be looked at before it
replaces the one in BUILD.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
STEPS = [("dem", "terrain_dem.py"),
         ("laser_fetch", "terrain_laser_fetch.py", "atl08"),
         ("photons_fetch", "terrain_laser_fetch.py", "atl03"),
         ("osm", "terrain_osm.py"),
         ("masks", "terrain_masks.py"),
         ("edges", "terrain_lines.py"),
         ("laser1", "terrain_laser.py", "1"),
         ("base1", "terrain_base.py", "1"),
         ("laser2", "terrain_laser.py", "2"),
         ("base2", "terrain_base.py", "2"),
         ("water", "terrain_water.py"),
         ("known", "terrain_known.py"),
         ("roads", "terrain_roads.py"),
         ("grid", "terrain_grid.py"),
         ("strips", "terrain_strips.py"),
         ("check", "terrain_check.py", "all"),
         ("preview", "terrain_preview.py")]


def main():
    names = [s[0] for s in STEPS]
    first = names.index(sys.argv[1]) if len(sys.argv) > 1 else 0
    env = {**os.environ, "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2"}
    for name, script, *args in STEPS[first:]:
        t0 = time.time()
        subprocess.run([sys.executable, str(HERE / script), *args], env=env, check=True)
        print(f"== {name}: {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
