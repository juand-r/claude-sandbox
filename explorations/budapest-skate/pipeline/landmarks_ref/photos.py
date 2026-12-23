"""Step 5: download the chosen photographs with author and licence.

Reads  selection.json (this directory): {key: [{"file", "title", "w", "h", "base", "view"}]}, written by pick() below
Writes RAW/ref/landmarks/<key>/NN.jpg and RAW/ref/landmarks/<key>/photos.json
Usage:
  photos.py pick <key> "12=main front; 4=from the river; 7"     choose from the numbered contact sheet
  photos.py drop <key> "3, 5"                                   remove by number in the final folder
  photos.py get [key ...]                                       download what is missing (all keys by default)
  photos.py meta [key ...]                                      ask for author, licence, address, position (slow, can run beside get)
  photos.py describe [key ...]                                  the same, then write them into photos.json (after get)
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
from candidates import OUT as CANDIDATES, thumb_url

SELECTION = Path(__file__).resolve().parent / "selection.json"
REF = common.RAW / "ref" / "landmarks"
META = common.BUILD / "landmarks" / "photo_meta.json"
SIZES = (1280, 960)          # standard Wikimedia thumbnail widths, largest first
API = "https://commons.wikimedia.org/w/api.php"
BATCH = 50


def load():
    return json.loads(SELECTION.read_text()) if SELECTION.exists() else {}


def free_name(entries):
    """First number that no picture of this landmark has; numbers of dropped pictures may be used again."""
    used = {f.get("file") for f in entries}
    return next("%02d.jpg" % i for i in range(1, 100) if "%02d.jpg" % i not in used)


def save(sel):
    SELECTION.write_text(json.dumps(sel, ensure_ascii=False, indent=1))


def pick(key, text):
    cand = json.loads((CANDIDATES / (key + ".json")).read_text())
    sel = load()
    have = {f["title"] for f in sel.get(key, [])}
    for part in text.split(";"):
        num, _, view = part.strip().partition("=")
        f = cand[int(num)]
        if f["name"] in have:
            continue
        have.add(f["name"])
        entries = sel.setdefault(key, [])
        entries.append({"file": free_name(entries), "title": f["name"], "w": f["w"], "h": f["h"], "base": f["base"], "view": view.strip()})
    save(sel)
    print(key, len(sel[key]), "chosen")


def drop(key, text):
    sel = load()
    gone = {"%02d.jpg" % int(x) for x in text.split(",")}
    sel[key] = [f for f in sel[key] if f["file"] not in gone]
    save(sel)


def plain(value):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", value or ""))).strip()


def metadata(titles):
    """title -> author, licence ... for at most BATCH titles in one request."""
    q = {"action": "query", "format": "json", "formatversion": "2", "prop": "imageinfo", "iiprop": "url|size|extmetadata",
         "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl|DateTimeOriginal|GPSLatitude|GPSLongitude|Credit",
         "titles": "|".join("File:" + t for t in titles)}
    data = json.loads(polite.cached(API + "?" + urllib.parse.urlencode(q), "api", ".json"))["query"]
    renamed = {n["to"]: n["from"] for n in data.get("normalized", [])}
    out = {}
    for p in data["pages"]:
        title = renamed.get(p["title"], p["title"])[len("File:"):]
        if "imageinfo" not in p:
            print("no metadata:", title)
            continue
        info = p["imageinfo"][0]
        m = {k: plain(str(v["value"])) for k, v in info.get("extmetadata", {}).items()}
        out[title] = {"author": m.get("Artist") or m.get("Credit") or "unknown", "licence": m.get("LicenseShortName", "see page"),
                      "licence_url": m.get("LicenseUrl", ""), "taken": m.get("DateTimeOriginal", ""), "page": info["descriptionurl"],
                      "lat": m.get("GPSLatitude"), "lon": m.get("GPSLongitude")}
    return out


def read_listing(key):
    path = REF / key / "photos.json"
    return json.loads(path.read_text()) if path.exists() else []


def write_listing(key, rows):
    (REF / key / "photos.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))


def get(keys):
    """Download the chosen pictures that are not there yet, delete those no longer chosen."""
    sel = load()
    for key in keys:
        folder = REF / key
        folder.mkdir(parents=True, exist_ok=True)
        old = {f["file"]: f["title"] for f in read_listing(key)}
        rows = []
        for f in sel.get(key, []):
            path = folder / f["file"]
            if old.get(f["file"], f["title"]) != f["title"]:
                path.unlink()                       # the number now belongs to another picture
            if not path.exists():
                width = next((s for s in SIZES if f["w"] > s), None)
                url = thumb_url(f, width) if width else "https://upload.wikimedia.org/wikipedia/commons/" + "/".join(
                    f["base"].split("/")[-3:])
                path.write_bytes(polite.fetch(url, "media"))
            rows.append({"file": f["file"], "title": f["title"], "view": f["view"]})
        for name in set(old) - {r["file"] for r in rows}:
            (folder / name).unlink(missing_ok=True)
        write_listing(key, rows)
        print(key, len(rows), "photographs", flush=True)


def fetch_metadata(keys):
    """Author, licence ... of all chosen pictures. Answers are kept in META, so only new titles are asked for."""
    sel = load()
    meta = json.loads(META.read_text()) if META.exists() else {}
    missing = [f["title"] for k in keys for f in sel.get(k, []) if f["title"] not in meta]
    for i in range(0, len(missing), BATCH):
        meta.update(metadata(missing[i:i + BATCH]))
        META.write_text(json.dumps(meta, ensure_ascii=False, indent=0))
        print("metadata", min(i + BATCH, len(missing)), "of", len(missing), flush=True)
    return meta


def describe(keys):
    meta = fetch_metadata(keys)
    for key in keys:
        write_listing(key, [{**r, **meta[r["title"]]} for r in read_listing(key)])


if __name__ == "__main__":
    command, args = sys.argv[1], sys.argv[2:]
    if command == "pick":
        for key, text in zip(args[::2], args[1::2]):
            pick(key, text)
    elif command == "drop":
        drop(*args)
    elif command == "get":
        get(args or list(load()))
    elif command == "meta":
        fetch_metadata(args or list(load()))
    elif command == "describe":
        describe(args or list(load()))
    else:
        raise SystemExit(__doc__)
