"""Step 2: list the files of the Commons categories named in catalog.py (names, sizes, thumbnail addresses).

Reads the category pages once (they stay in RAW/ref/landmarks/_cache) and writes BUILD/landmarks/categories.json:
  {category: {"files": [{"name", "w", "h", "base"}], "subcats": [[name, number of files]]}}
Usage: crawl.py [category ...]      (without arguments: all categories of the catalogue)
"""
import html
import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
import polite
from catalog import LANDMARKS

OUT = common.BUILD / "landmarks" / "categories.json"

BOX = re.compile(r'<li class="gallerybox".*?</li>', re.S)
IMG = re.compile(r'<img [^>]*?src="([^"?]+)[^"]*"[^>]*?data-file-width="(\d+)" data-file-height="(\d+)"', re.S)
LINK = re.compile(r'href="/wiki/File:([^"]+)"')
SUBCAT = re.compile(r'<div class="CategoryTreeItem">.*?<a href="/wiki/Category:([^"]+)".*?</div>', re.S)
COUNT = re.compile(r'([\d,]+) F\)')


def parse(page):
    files, subs = [], []
    for box in BOX.findall(page):
        img, link = IMG.search(box), LINK.search(box)
        if not img or not link:
            continue
        thumb = html.unescape(img.group(1))
        base = thumb.rsplit("/", 1)[0] if "/thumb/" in thumb else thumb
        files.append({"name": urllib.parse.unquote(html.unescape(link.group(1))).replace("_", " "),
                      "w": int(img.group(2)), "h": int(img.group(3)), "base": base})
    for m in SUBCAT.finditer(page):
        n = COUNT.search(m.group(0))
        subs.append([urllib.parse.unquote(html.unescape(m.group(1))).replace("_", " "),
                     int(n.group(1).replace(",", "")) if n else 0])
    return {"files": files, "subcats": subs}


def category(name):
    url = "https://commons.wikimedia.org/wiki/Category:" + urllib.parse.quote(name.replace(" ", "_"))
    return parse(polite.cached(url, "page").decode("utf-8"))


def main(names):
    done = json.loads(OUT.read_text()) if OUT.exists() else {}
    for name in names:
        if name in done:
            continue
        try:
            done[name] = category(name)
            print("%4d files %3d subcats  %s" % (len(done[name]["files"]), len(done[name]["subcats"]), name), flush=True)
        except polite.NotFound:
            print("MISSING  %s" % name, flush=True)
            continue
        OUT.write_text(json.dumps(done, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:] or [c for v in LANDMARKS.values() for c in v[3]])
