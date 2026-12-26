"""The rules as files for the browser: districts.json, respect.json and missions.json in web/data/game/ (read by web/src/game/mission_data.js).

    python pack_game.py             checks every task first and writes nothing when one of them cannot be played
    python pack_game.py --only X    the same, but only the parts of the check that belong to these tasks (while writing them)
    python pack_game.py --out DIR   writes into another folder; a git worktree must say this, because it reads the data of the main checkout (game/places.py)

Needs BUILD/game/osm.pkl (game/osm.py), districts.json (game/districts.py) and respect.json (game/respect.py).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "game"))
import check
import common
import districts
import places as P
import tasks

OWN = common.REPO / "web" / "data"


def write(out, name, data):
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (out / name).write_text(text)
    print(f"{name}: {len(data)} entries, {len(text.encode()) / 1024:.0f} kB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=())
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if not a.out and common.DATA != OWN:
        sys.exit(f"The data here are those of another checkout ({common.DATA}). Say where to write: --out DIR")
    out = a.out or OWN / "game"
    problems = check.everything(a.only)
    if problems:
        sys.exit(f"{problems} problems: nothing written")
    todo = tasks.build()
    towns = json.loads((P.HERE / "districts.json").read_text())
    for d in towns:
        d["tasks"] = [t["id"] for t in todo if t["district"] == d["roman"]]
        d["view"] = districts.view(d["roman"])
        d["name"], d["color"] = districts.DISTRICTS[d["roman"]]
    out.mkdir(parents=True, exist_ok=True)
    write(out, "districts.json", towns)
    write(out, "respect.json", json.loads((P.HERE / "respect.json").read_text()))
    write(out, "missions.json", todo)


if __name__ == "__main__":
    main()
