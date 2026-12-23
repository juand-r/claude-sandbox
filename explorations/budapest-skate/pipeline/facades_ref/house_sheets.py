"""Numbered sheets of the houses on the best known streets, from which features.py was written by eye.

usage: house_sheets.py      writes sheets/land_<k>.jpg and land.json (number, street, house number, OSM id, photograph)
"""
import json
import re

import cv2
import numpy as np

import commons as C
import features as F
import labels as L

EXTRA = {"Rákóczi út": 20, "Pozsonyi út": 9, "Szent István park": 3, "Bem rakpart": 6, "Bartók Béla út": 6, "Erzsébet körút": 16, "József körút": 20, "Teréz körút": 20, "Szent István körút": 14, "Tárnok utca": 6, "Úri utca": 8, "Károly körút": 2, "Múzeum körút": 2, "Apáczai Csere János utca": 2}
DETAIL = re.compile(r"tor\b|tür|lamp|detail|relief|fenster|gate|door|court|stair|treppe|hof|interior|innen|plaque|tafel|tábla|kapu|udvar|lépcső|statue|skulptur|sculpt|balkon|balcon|erker|mosaic|sign|logo|dach|roof|turm|kupa|room|bar\b|hall|ceiling|window|ablak|portal|atlant|karyat|wappen|giebel|capital|kapitell|inscription|felirat|szob|shop|bolt|étter|caf", re.I)
W, H, COLS, ROWS = 215, 196, 9, 7


def best(h):
    """The file that most probably shows the whole front."""
    street, no = h["address"][0].split()[0], str(h["address"][1])
    def cost(n):
        return (bool(DETAIL.search(n)), not re.search(rf"\b{re.escape(no)}\b", n), street not in n and "Straße" not in n, len(n))
    return min(h["files"], key=cost)


def main():
    out, seen = [], set()
    for r in L.rows():
        a = r["address"]
        if r["label"] == "x" or not a or a[0] not in F.STREETS or (a[0], str(a[1])) in seen:
            continue
        seen.add((a[0], str(a[1])))
        out.append(dict(street=a[0], number=str(a[1]), osm=r["osm"], levels=r["levels"], photo=r["photo"], label=r["label"]))
    left = dict(EXTRA)
    for h in json.loads((C.HERE / "houses.json").read_text()):
        a = h["address"]
        if a and h["files"] and left.get(a[0], 0) > 0 and (a[0], str(a[1])) not in seen:
            seen.add((a[0], str(a[1])))
            left[a[0]] -= 1
            out.append(dict(street=a[0], number=str(a[1]), osm=h["osm"], levels=h["levels"], photo=best(h), label="?"))
    out.sort(key=lambda q: (q["street"], int(re.match(r"\d+", q["number"]).group()), q["number"]))
    cells = []
    for i, q in enumerate(out):
        p = C.CACHE / "small250" / (C.key(q["photo"]) + ".jpg")
        im = cv2.imread(str(p if p.exists() else C.fetch(q["photo"], 250)))
        cell = np.full((H, W, 3), 255, np.uint8)
        k = min((W - 3) / im.shape[1], (H - 16) / im.shape[0])
        im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        cell[15:15 + im.shape[0], :im.shape[1]] = im
        cv2.putText(cell, f"{i} {C.ascii(q['street'])[:11] if hasattr(C, 'ascii') else q['street'].encode('ascii', 'ignore').decode()[:11]} {q['number']} {q['label']} {q['levels'] or '-'}", (1, 11), cv2.FONT_HERSHEY_SIMPLEX, .38, (0, 0, 200), 1, cv2.LINE_AA)
        cells.append(cell)
    n = COLS * ROWS
    for k in range(0, len(cells), n):
        part = cells[k:k + n]
        part += [np.full_like(cells[0], 255)] * (-len(part) % COLS)
        cv2.imwrite(str(C.HERE / "sheets" / f"land_{k // n}.jpg"), np.vstack([np.hstack(part[i:i + COLS]) for i in range(0, len(part), COLS)]))
    (C.HERE / "land.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
    print(len(out), "houses", (len(cells) - 1) // n + 1, "sheets")


if __name__ == "__main__":
    main()
