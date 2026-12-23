"""Step 4: choose candidate photographs for each landmark and draw numbered contact sheets to pick from.

Reads  BUILD/landmarks/categories.json (crawl.py) and subcats.json (sub-categories chosen by hand)
Writes BUILD/landmarks/candidates/<key>.json and BUILD/preview/landmarks/cand_<key>.jpg
Usage: candidates.py [key ...]
"""
import io
import json
import re
import sys
import urllib.parse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
import polite
from catalog import LANDMARKS

CATS = common.BUILD / "landmarks" / "categories.json"
OUT = common.BUILD / "landmarks" / "candidates"
SHEETS = common.BUILD / "preview" / "landmarks"
THUMBS = polite.CACHE / "thumbs"
HOW_MANY = {"A": 40, "B": 30, "C": 20}
MIN_WIDTH = 1000                                # below this there is no useful 1024 px picture
CELL_W, CELL_H, COLUMNS = 200, 150, 8
UNWANTED = re.compile(
    r"fortepan|postcard|képeslap|\bmap\b|térkép|alaprajz|floor ?plan|\blogo\b|interior|inside|belső|\b1[5-8]\d\d\b|\b19[0-7]\d\b|"
    r"engraving|metszet|stamp|bélyeg|painting|festmény|plaque|emléktábla|\bbust\b|drawing|rajz|carte|archiv|"
    r"\bmenu|food|coin|érme|wedding|protest|tüntet|portrait|conference|konferen|WMHU|wikitábor|\.(svg|pdf|tif|tiff|gif|webm|ogv)$", re.I)


def pick(key):
    cats = json.loads(CATS.read_text())
    tier, _, _, names = LANDMARKS[key]
    want = HOW_MANY[tier]
    pools, seen = [], set()
    for name in names:
        pool = []
        for f in cats.get(name, {"files": []})["files"]:
            if f["name"] in seen or f["w"] < MIN_WIDTH or UNWANTED.search(f["name"]):
                continue
            seen.add(f["name"])
            pool.append(dict(f, cat=name))
        if pool:
            pools.append(pool)
    # Give every category a fair share, then spread evenly over each category's alphabetical list.
    chosen = []
    pools.sort(key=len)
    for i, pool in enumerate(pools):
        share = (want - len(chosen)) // (len(pools) - i)
        n = min(share, len(pool))
        chosen += [pool[int((j + 0.5) * len(pool) / n)] for j in range(n)]
    return chosen


def thumb_url(f, width):
    name = f["base"].rsplit("/", 1)[1]
    return "%s/%dpx-%s" % (f["base"], width, name + (".jpg" if name.lower().endswith((".tif", ".tiff")) else ""))


def thumb(f, width=250):
    THUMBS.mkdir(parents=True, exist_ok=True)
    p = THUMBS / (urllib.parse.unquote(f["base"].rsplit("/", 1)[1])[-120:].replace("/", "_") + ".%d.jpg" % width)
    if not p.exists():
        p.write_bytes(polite.fetch(thumb_url(f, width), "media"))
    return Image.open(io.BytesIO(p.read_bytes())).convert("RGB")


def sheet(items, path, cell=(CELL_W, CELL_H), columns=COLUMNS, width=250, label=lambda i, f: str(i)):
    rows = -(-len(items) // columns)
    im = Image.new("RGB", (columns * cell[0], rows * cell[1]), (30, 30, 30))
    d = ImageDraw.Draw(im)
    font = ImageFont.load_default(18)
    for i, f in enumerate(items):
        t = thumb(f, width)
        t.thumbnail((cell[0] - 4, cell[1] - 4))
        x, y = (i % columns) * cell[0], (i // columns) * cell[1]
        im.paste(t, (x + 2, y + 2))
        s = label(i, f)
        d.rectangle([x + 2, y + 2, x + 6 + 11 * len(s), y + 22], fill=(0, 0, 0))
        d.text((x + 4, y + 1), s, fill=(255, 255, 0), font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, quality=80)


def main(keys):
    OUT.mkdir(parents=True, exist_ok=True)
    for key in keys:
        p = OUT / (key + ".json")
        s = SHEETS / ("cand_%s.jpg" % key)
        if s.exists():
            continue
        items = json.loads(p.read_text()) if p.exists() else pick(key)
        p.write_text(json.dumps(items, ensure_ascii=False, indent=0))
        good = []
        for f in items:
            try:
                thumb(f)
                good.append(f)
            except (polite.NotFound, OSError) as err:
                print("dropped", key, f["name"], err, flush=True)
        p.write_text(json.dumps(good, ensure_ascii=False, indent=0))
        sheet(good, s)
        print(key, len(good), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(LANDMARKS))
