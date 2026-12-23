"""Rebuilds the landmark reference from RAW with one command: run.py          (about 20 minutes on a busy machine, when the pictures are already there)

Not in here: crawl.py and candidates.py. They were used once to find photographs. What was chosen by hand is stored in selection.json,
facts/, measured.txt, colours.txt, sites.py and division.txt.
Needs buildings.pkl and the terrain of the game (BUILD) and the satellite laser files (RAW/terrain/icesat2) of the other steps.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = (["osm_features.py"], ["articles.py"], ["drawings.py"], ["photos.py", "get"], ["photos.py", "describe"], ["laser.py"], ["build.py", "pictures"], ["check.py"])

for step in STEPS:
    print("==", *step, flush=True)
    subprocess.run([sys.executable, str(HERE / step[0]), *step[1:]], check=True)
