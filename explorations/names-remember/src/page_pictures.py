"""Pictures for the page's game "is there a fort in this field?": recorded forts and random spots from the vetting, never a candidate.

    python src/page_pictures.py        # data/atlas/fields.webp (one sprite) and data/atlas/fields.json
"""
import json

import numpy as np
import pandas as pd
from PIL import Image

import blind_images as B
from common import CELL, DATA, PRIVATE
from ground import Ground
from vet_sheets import SIDE_M

OUT = DATA / "atlas"
SIZE = 280             # pixels of one picture
EACH = 30              # recorded forts and as many random spots
COLUMNS = 10


def picture(survey, e, n):
    left, top = CELL * round((e - SIDE_M / 2) / CELL), CELL * round((n + SIDE_M / 2) / CELL)
    im, m = B.relief(survey, left, top, SIDE_M, SIDE_M, "tint")
    return Image.fromarray((np.clip(np.where(m[..., None], im, B.BLANK), 0, 1) * 255).astype("uint8")).resize((SIZE, SIZE), Image.LANCZOS), m.mean()


def main():
    g = Ground()
    v = pd.read_csv(PRIVATE / "vetted.csv")
    v = v[v.group.isin(["recorded", "random"]) & (v.raters == 3)].reset_index(drop=True)
    v["county"] = g.t.COUNTY.values[np.maximum(g.townland_at(v.E.values, v.N.values), 0)]
    rng, rows, tiles = np.random.default_rng(5), [], []
    for group in ("recorded", "random"):
        k = v[v.group == group]
        n = 0
        for i in rng.permutation(k.index):
            r = v.loc[i]
            im, full = picture(r.survey, r.E, r.N)
            if full < 0.98:
                continue
            rows.append({"fort": group == "recorded", "gone": bool(r.gone == True), "county": r.county.title(), "raters": int(round(r.rating))})
            tiles.append(im)
            n += 1
            if n == EACH:
                break
    sprite = Image.new("RGB", (COLUMNS * SIZE, -(-len(tiles) // COLUMNS) * SIZE), (200, 200, 200))
    for i, im in enumerate(tiles):
        sprite.paste(im, (i % COLUMNS * SIZE, i // COLUMNS * SIZE))
    sprite.save(OUT / "fields.webp", quality=82, method=6)
    (OUT / "fields.json").write_text(json.dumps({"columns": COLUMNS, "count": len(rows), "metres": SIDE_M, "fields": rows}, ensure_ascii=False))
    print(len(rows), "pictures,", (OUT / "fields.webp").stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
