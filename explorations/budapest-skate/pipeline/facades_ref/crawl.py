"""Reads the category tree of Wikimedia Commons for buildings, building parts and streets of Budapest.

Writes index.json: category -> {"subs": [...], "files": [...]}. Pages are cached, so it can be stopped and
started again.
"""
import json
import sys

import commons as C

DISTRICTS = ["I", "II", "III", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV"]
# root category -> depth of the walk below it
ROOTS = {
    "Architectural elements in Budapest": 1,
    "Buildings on Andrássy Avenue": 1,
    "Boulevards in Budapest": 1,
    "Housing estates in Budapest": 1,
    "Villas in Budapest": 1,
    "Street furniture in Budapest": 1,
    "Bauhaus architecture in Budapest": 1,
    "Modernist architecture in Budapest": 1,
    "Socialist architecture in Budapest": 1,
    "Baroque architecture in Budapest": 1,
    "Eclectic architecture in Budapest": 1,
    "Neo-Renaissance architecture in Budapest": 1,
    "Neoclassical architecture in Budapest": 1,
    "Vernacular architecture in Budapest": 1,
    "Brick buildings in Budapest": 1,
    "Houses in Budapest": 1,
    "Unidentified buildings in Budapest": 0,
    "Corner buildings in Budapest": 0,
    "Buildings in Budapest by condition": 1,
    "Office buildings in Budapest": 1,
    "Industry buildings in Budapest": 1,
    "Shops in Budapest": 1,
    "Shopping malls in Budapest": 0,
    "Art Nouveau architecture in Budapest": 1,
    **{f"Buildings in Budapest District {d}": 0 for d in DISTRICTS},
}


def walk(cat, depth, index):
    if cat in index and index[cat]["depth"] >= depth:
        return
    subs, files = C.category(cat, max_pages=3)
    index[cat] = dict(subs=subs, files=files, depth=depth)
    if depth > 0:
        for s in subs:
            walk(s, depth - 1, index)


def main():
    index = {}
    for root, depth in ROOTS.items():
        try:
            walk(root, depth, index)
        except C.requests.HTTPError as err:
            if err.response.status_code != 404:
                raise
            print("missing category:", root, flush=True)
        print(root, len(index), sum(len(v["files"]) for v in index.values()), flush=True)
        (C.HERE / "index.json").write_text(json.dumps(index, ensure_ascii=False))


if __name__ == "__main__":
    sys.setrecursionlimit(5000)
    main()
