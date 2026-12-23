"""The rules as files for the browser: districts.json, respect.json and missions.json in web/data/game/ (read by web/src/game/mission_data.js).

    python pack_game.py             checks every task first and writes nothing when one of them cannot be played
    python pack_game.py --only X    the same, but only the parts of the check that belong to these tasks (while writing them)

Needs BUILD/game/osm.pkl (game/osm.py), districts.json (game/districts.py) and respect.json (game/respect.py).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "game"))
import check
import districts
import places as P
import tasks

OUT = P.MAIN.parent / "web" / "data" / "game"


def write(name, data):
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (OUT / name).write_text(text)
    print(f"{name}: {len(data)} entries, {len(text.encode()) / 1024:.0f} kB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=())
    problems = check.everything(ap.parse_args().only)
    if problems:
        sys.exit(f"{problems} problems: nothing written")
    todo = tasks.build()
    towns = json.loads((P.HERE / "districts.json").read_text())
    for d in towns:
        d["tasks"] = [t["id"] for t in todo if t["district"] == d["roman"]]
        d["view"] = districts.view(d["roman"])
        d["name"], d["color"] = districts.DISTRICTS[d["roman"]]
    OUT.mkdir(parents=True, exist_ok=True)
    write("districts.json", towns)
    write("respect.json", json.loads((P.HERE / "respect.json").read_text()))
    write("missions.json", todo)


if __name__ == "__main__":
    main()
