"""The reference photographs of every style, chosen by eye from the contact sheets.

Downloads each picture 960 px wide into img/, reads author, licence and date from its Commons page, adds street address and OSM id
where they are known, and writes photos.json and one contact sheet for each style into BUILD/preview/facades/photos_<style>_<k>.jpg.

usage: selection.py fetch | sheets
"""
import json
import sys

import cv2
import numpy as np

import commons as C
import houses as H
import labels as L

OUT = C.HERE / "photos.json"
PREVIEW = C.HERE.parents[2] / "budapest-build" / "preview" / "facades"
# style -> [(contact sheet, picture numbers)]; "=x" takes the houses labelled x in labels.py
PICK = {
    "eclectic": [("st_andrassy", [1, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16]), ("st_terez", [4, 5, 6, 8, 10, 11, 14, 16]),
                 ("st_erzs", [3, 7, 17, 19, 21, 26]), ("st_jozsef", [2, 4, 5, 6, 7, 8]), ("st_ferenc", [2, 3, 5, 7, 9, 10, 12])],
    "secession": [("sty_secession", [0, 1, 2, 4, 5, 10, 14, 15, 16, 19, 20, 21, 22, 26, 28, 34, 38, 41, 43, 47, 48, 49, 57, 58, 59, 60, 62, 63, 64, 65])],
    "baroque": [("sty_baroque", [0, 1, 3, 4, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 18, 21, 22, 23, 24, 25, 27, 28, 29, 30, 31, 32, 33, 35, 36, 38])],
    "modern30": [("sty_modern30", [2, 13, 16, 17, 18, 20, 23, 24, 26, 30, 31, 32, 33, 34, 36, 37, 38, 39, 44, 52, 54, 56]), ("st_bartok", [4, 10, 12, 14, 16, 23])],
    "socreal": [("sty_socreal", [2, 5, 8, 9, 19, 20, 25, 26, 27, 28, 34, 39, 40, 44, 50, 51]), ("sty_house2", [16, 17])],
    "slab60": [("sty_slab60", [0, 1, 3, 8, 9, 10, 11, 20, 35, 47]), ("=f", None)],
    "panel": [("sty_panel", [2, 3, 4, 5, 6, 8, 10, 13, 14, 15, 16, 17, 20, 21, 22, 23, 24, 25, 27, 29, 31, 35, 36, 37, 38, 46, 47, 48, 49, 50, 51, 52, 53, 54])],
    "new_res": [("sty_new_res", [0, 3, 5, 6, 8, 10, 14, 15, 19, 21, 30]), ("sty_panel", [9, 34]), ("sty_house2", [38]), ("=r", None)],
    "new_office": [("sty_new_office", [0, 1, 3, 4, 5, 8, 11, 12, 15, 20, 21, 22, 23, 25, 26, 28, 29, 30, 31, 35, 36, 39, 41, 45, 55])],
    "villa": [("sty_villa", [0, 1, 2, 6, 13, 15, 18, 19, 22, 23, 28, 30, 33, 36, 37, 38, 39, 43, 44, 45, 46, 48, 50, 53, 54, 55, 57, 60, 61, 62])],
    "house": [("sty_house", [0, 1, 2, 3, 5, 6, 9, 12, 43, 47, 52]), ("sty_house2", [1, 2, 5, 6, 23, 24, 47, 48, 52, 57])],
    "industrial_brick": [("sty_industrial_brick", [5, 8, 9, 10, 11, 12, 13, 14, 15, 17, 28, 29, 32, 33, 34, 37, 52, 54, 60, 61]),
                         ("sty_industrial_shed", [0, 10, 12, 13, 32, 33, 43])],
    "industrial_shed": [("sty_industrial_shed", [4, 5, 7, 15, 20, 22, 23, 34, 40, 41, 44, 46, 47, 50, 51]), ("sty_industrial_brick", [22, 25, 35, 46, 47, 56])],
    "shed": [("sty_shed", None)],
    "church": [("sty_church", [1, 2, 4, 7, 8, 10, 12, 17, 18, 20, 21, 22, 24, 25, 29, 30, 34, 35, 37, 40, 43, 45, 48, 49, 50])],
    "palace": [("sty_palace", [0, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 22, 24, 25, 26, 27, 31, 32, 34, 37, 41, 43, 44, 45, 47, 48])],
    "box": [("sty_box", [0, 2, 3, 4, 5, 6, 7, 8, 12, 13, 14, 15, 22, 23, 25, 32, 33, 35, 36, 39, 40, 42, 49, 50, 57, 61])],
    "glasshouse": [("sty_glasshouse", [17, 32, 45, 52, 53, 54, 55, 56])],
}


def chosen(style):
    names = []
    for name, idx in PICK[style]:
        if name[0] == "=":
            names += [r["photo"] for r in L.rows() if r["label"][0] == name[1]]
            continue
        lines = (C.HERE / "sheets" / f"{name}.txt").read_text().splitlines()
        rows = {l.split("\t")[0]: l.split("\t")[-1] for l in lines if l.strip()}
        names += [rows[str(i)] for i in (idx if idx is not None else rows)]
    return list(dict.fromkeys(names))


def fetch():
    known = {f: h for h in json.loads((C.HERE / "houses.json").read_text()) for f in h["files"]}
    out = json.loads(OUT.read_text()) if OUT.exists() else []
    have = {(p["style"], p["title"]) for p in out}
    for style in PICK:
        for n in chosen(style):
            if (style, n) in have:
                continue
            path = C.fetch(n, 960)
            if path is None:
                print("  no picture:", n, flush=True)
                continue
            h = known.get(n)
            out.append(dict(style=style, title=n, file=f"img/{path.name}", page="https://commons.wikimedia.org/wiki/File:" + n.replace(" ", "_"),
                            address=" ".join(map(str, h["address"])) if h and h["address"] else None,
                            osm=h["osm"] if h else None, **{k: v for k, v in C.info(n).items() if k not in ("title", "page")}))
            OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
        print(style, sum(p["style"] == style for p in out), flush=True)


def sheets():
    PREVIEW.mkdir(parents=True, exist_ok=True)
    photos = json.loads(OUT.read_text())
    for style in PICK:
        cells = []
        for p in (p for p in photos if p["style"] == style):
            im = cv2.imread(str(C.HERE / p["file"]))
            k = min(316 / im.shape[1], 236 / im.shape[0])
            im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            c = np.full((258, 320, 3), 255, np.uint8)
            c[20:20 + im.shape[0], 2:2 + im.shape[1]] = im
            cv2.putText(c, f"{len(cells)} {(p['address'] or p['title'])[:38]}".encode("ascii", "replace").decode(), (3, 14), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 0, 0), 1, cv2.LINE_AA)
            cells.append(c)
        for k in range(0, len(cells), 30):
            part = cells[k:k + 30]
            part += [np.full_like(cells[0], 255)] * (-len(part) % 6)
            cv2.imwrite(str(PREVIEW / f"photos_{style}_{k // 30}.jpg"), np.concatenate([np.concatenate(part[i:i + 6], 1) for i in range(0, len(part), 6)], 0))
        print(style, len(cells))


if __name__ == "__main__":
    {"fetch": fetch, "sheets": sheets}[sys.argv[1]]()
