"""The houses of the best known streets as seen on the pictures (houses_seen.txt), their own wall colours, and the colours of parked cars.

usage: features.py      measures the wall colour of every house in the list and writes own_colours.json (some minutes on a busy machine)
"""
import json
from functools import cache

import commons as C
import palettes as PAL

OWN = C.HERE / "own_colours.json"
STREETS = {"Andrássy út", "Szent István körút", "Teréz körút", "Erzsébet körút", "József körút", "Ferenc körút", "Váci utca", "Belgrád rakpart", "Bem rakpart", "Apáczai Csere János utca", "Úri utca", "Tárnok utca", "Fortuna utca", "Országház utca", "Szentháromság utca",
           "Bartók Béla út", "Rákóczi út", "Pozsonyi út", "Szent István park", "Károly körút", "Múzeum körút", "Vámház körút"}
CARS = dict(colours=[["#17181a", .22, "black"], ["#4b4e52", .17, "dark grey"], ["#a9adb0", .19, "silver"], ["#e6e6e3", .19, "white"], ["#1f3a5f", .10, "dark blue"], ["#8c1f22", .06, "red"], ["#5d86a8", .03, "light blue"], ["#5a4634", .01, "brown"], ["#2f4f3c", .02, "green"], ["#e0b400", .01, "yellow, taxis"]],
            kinds={"hatchback": .42, "estate": .20, "SUV": .20, "saloon": .11, "van": .07}, how="estimated")


def seen():
    """[street, number, label, storeys, features] of houses_seen.txt"""
    out = []
    for line in (C.HERE / "scripts" / "houses_seen.txt").read_text().splitlines():
        if line and line[0] != "#":
            street, no, label, storeys, text = line.split("|")
            out.append((street, no, label, None if storeys == "-" else int(storeys), text))
    return out


def measure():
    import labels as L
    have = json.loads(OWN.read_text()) if OWN.exists() else {}
    photo = {(q["street"], q["number"]): q["photo"] for q in json.loads((C.HERE / "land.json").read_text())}
    for street, no, label, *_ in seen():
        key = f"{street} {no}|{label[1]}"
        if key not in have:
            have[key] = L.swatch(photo[street, no], label[1])
            part = OWN.with_suffix(".part")
            part.write_text(json.dumps(have, ensure_ascii=False, indent=0))
            part.replace(OWN)                      # whole or not at all: build_json.py may read at the same time
    print(len(have), "houses,", sum(v is not None for v in have.values()), "with a wall colour of their own")


@cache
def _own():
    return json.loads(OWN.read_text())


def own_colour(street, no, letter):
    """Wall colour measured on the picture of this house, or None."""
    h = _own().get(f"{street} {no}|{letter}")
    return PAL.calibrated(h) if h else None


if __name__ == "__main__":
    measure()
