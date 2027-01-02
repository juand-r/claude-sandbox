"""Lists of the houses with a photograph for the designers (round 6, docs/handover/round6/design_houses.md).

    cd <game>/pipeline; <python> ../docs/handover/round6/scripts/designer_lists.py <out folder>          writes list_1.json .. list_7.json and list_later.json
    ... designer_lists.py <out folder> fetch                                                         loads the photographs that these lists name (Wikimedia Commons, one a second)

list_1 to list_7: every house that was read from a photograph in which its front can be seen, in seven neighbourhoods of about the same number, without buildings that are
models and without houses that another owner of this round has designed already.  First the streets that most visitors pass.
A building of several parts (ids "<building>/<part>") stands in the list with its largest part as id; "parts" names the others.
list_later: the houses that were read in an earlier round from older photographs, if there is a photograph of 2016 or later.
"""
import collections
import csv
import json
import pathlib
import subprocess
import sys
from urllib.parse import unquote

import numpy as np
import shapely

sys.path[:0] = [".", "facades_ref"]
import common
import commons
import packlib as P

S = pathlib.Path("/tmp/claude-0/s/116568036333/scratchpad")
READ = S / "v6"
sys.path.insert(0, str(READ / "read"))
sys.path.insert(0, str(common.REPO / "docs/handover/readings"))
import described
import orders

PICTURES = READ / "read/pics"                                      # cache of commons.py with the pictures of the readers
WIDTH = 1280
OWNERS = ["round6b-known-quarter", "round6b-known-city", "round6b-known-lipot", "round6b-known-buda"]      # branches whose owners designed houses with the photographs open
BUDA = {"I.", "II.", "III.", "XI.", "XII.", "XXII."}
LISTS = 7                                                           # neighbourhoods
PART = 80                                                           # m2 of floor: smaller parts of a building are left out
NEWEST, PHOTOS = 2016, 3                                            # oldest year, most photographs of one house
# Streets that most visitors of the city walk through or skate along, and sights from which the other houses are ranked (east, north of the map come from the addresses in them)
FAMOUS = """Andrássy út|Oktogon|Kodály körönd|Hősök tere|Nagymező utca|Liszt Ferenc tér|Jókai tér|Jókai utca|Teréz körút|Erzsébet körút|József körút|Ferenc körút|Szent István körút|Blaha Lujza tér|Rákóczi út|Kossuth Lajos utca|Ferenciek tere|
Váci utca|Vörösmarty tér|Deák Ferenc utca|Deák Ferenc tér|Károly körút|Múzeum körút|Kálvin tér|Vámház körút|Fővám tér|Ráday utca|Astoria|Király utca|Dob utca|Wesselényi utca|Dohány utca|Kazinczy utca|Klauzál tér|Gozsdu udvar|Madách Imre tér|
Madách Imre út|Bajcsy-Zsilinszky út|Erzsébet tér|Szent István tér|Zrínyi utca|Október 6. utca|Széchenyi István tér|József Attila utca|Szabadság tér|Kossuth Lajos tér|Alkotmány utca|Falk Miksa utca|Nyugati tér|Belgrád rakpart|Apáczai Csere János utca|
Párizsi utca|Petőfi Sándor utca|Haris köz|Szervita tér|Városház utca|Irányi utca|Március 15. tér|Piarista köz|Dorottya utca|Arany János utca|Hercegprímás utca|Bródy Sándor utca|Mikszáth Kálmán tér|Krúdy Gyula utca|Baross utca|Üllői út|Baross tér|
Úri utca|Országház utca|Tárnok utca|Fortuna utca|Táncsics Mihály utca|Szentháromság tér|Szentháromság utca|Hess András tér|Dísz tér|Kapisztrán tér|Bécsi kapu tér|Tóth Árpád sétány|Fő utca|Batthyány tér|Bem József tér|Bem rakpart|Ybl Miklós tér|
Lánchíd utca|Clark Ádám tér|Margit körút|Széll Kálmán tér|Krisztina körút|Attila út|Szent Gellért tér|Gellért tér|Bartók Béla út|Móricz Zsigmond körtér|Döbrentei tér|Szent Gellért rakpart|Műegyetem rakpart|Fő tér|Városligeti fasor|Dózsa György út""".replace("\n", "").split("|")


def readings():
    """id -> (entry of the list of the readers, letters, storeys, sureness, words); the second reading from newer photographs wins"""
    out, photos = {}, collections.defaultdict(dict)
    for folder, batches in (("read", range(6)), ("read26", [6])):
        houses = json.loads((READ / folder / "list.json").read_text())
        for h in houses:
            photos[h["id"]] |= {t.replace("_", " "): y for t, y in h["photos"]}
        for k in batches:
            rows, bad = orders.read(READ / folder / f"out_{k}.tsv")
            if bad:
                raise SystemExit(f"{folder}/out_{k}.tsv: {bad[:3]}")
            out |= {houses[i]["id"]: (houses[i], *r) for i, r in rows.items() if i < len(houses)}
    return out, photos


def taken():
    """Houses that have been designed or are models: id -> who"""
    show = lambda branch: {f["osm"]: f for f in json.loads(subprocess.run(["git", "show", f"{branch}:explorations/budapest-skate/docs/facades.json"], capture_output=True, check=True, cwd=common.REPO).stdout)["landmark_facades"]}
    base, out = show("HEAD"), {}
    for branch in OWNERS:
        out |= {k: branch for k, f in show(branch).items() if f != base.get(k)}
    for f in [*(common.DATA / "landmarks").glob("*.json"), *(S / "r6b/known").glob("*/models/*.json")]:
        d = json.loads(f.read_text())
        out |= {k: f"model {f.stem}" for k in (d.get("place") or {}).get("replaces", [])}
    return out


def places():
    """title -> where the photographer stood [x, z], compass direction or None, maker, licences"""
    out = {}
    maker, licence = described.commons()
    with open(READ / "cc0/commons.tsv", encoding="utf8") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if not r["lon"]:
                continue
            e, n = common.to_local(float(r["lon"]), float(r["lat"]))
            out[r["title"].replace("_", " ")] = ([round(float(e), 1), round(-float(n), 1)], round(float(r["heading"])) if r["heading"] else None)
    return out, maker, licence


def parts_of(bs):
    """id of a building that the map divides into parts -> ids of the parts, the largest first"""
    out = collections.defaultdict(list)
    for i, b in bs.items():
        if "/" in i:
            out[i.split("/")[0]].append((-b["poly"].area * b["levels"], i))
    return {k: [i for a, i in sorted(v) if a < -PART] for k, v in out.items()}


def split(xy, parts):
    """Equal groups that hang together: cuts the longer side again and again."""
    if parts == 1:
        return [np.arange(len(xy))]
    a = parts // 2; side = int(np.ptp(xy[:, 1]) > np.ptp(xy[:, 0])); order = np.argsort(xy[:, side], kind="stable"); cut = round(len(xy) * a / parts)
    return [order[part[q]] for part, n in ((np.arange(cut), a), (np.arange(cut, len(xy)), parts - a)) for q in split(xy[order[part]], n)]


def ranked(houses):
    """Famous streets first, in the order of FAMOUS; then the other streets, the one with most houses first."""
    street = lambda h: h["address"].rstrip("0123456789/abcdefgh-–,; ").strip()
    count = collections.Counter(street(h) for h in houses)
    number = lambda h: int("0" + "".join(c for c in h["address"][len(street(h)):].split("-")[0] if c.isdigit()))
    rank = {s: i for i, s in enumerate(FAMOUS)}
    return sorted(houses, key=lambda h: (rank.get(street(h), len(rank)), -count[street(h)], street(h), number(h)))


def main(out):
    bs, read, photos = {b["id"]: b for b in P.load("buildings.pkl")}, *readings()
    gone, (place, maker, licence) = taken(), places()
    west = shapely.union_all([g for n, g in common.districts() if n.split()[0] in BUDA])

    def entry(i, pictures, words):
        b = bs[i]; p = b["poly"].representative_point()
        shots = []
        for t, y in sorted(pictures.items(), key=lambda q: -int(q[1])):
            if int(y) >= NEWEST and len(shots) < PHOTOS:
                at, heading = place.get(t, (None, None))
                shots.append(dict(file=str(PICTURES / f"small{WIDTH}" / f"{commons.key(t)}.jpg"), title=t, year=int(y), maker=maker.get(t, ""), licence=licence.get(t, ""), camera=at, heading=heading))
        return dict(id=i, address=" ".join(str(v) for v in (b["street"], b["number"]) if v) or words.get("address") or "", xy=[round(p.x, 1), round(-p.y, 1)], photos=shots, storeys_in_map=b["levels"], style_in_game=b["style"], **words)

    houses, no_photo, left, parts = [], [], collections.Counter(), parts_of(bs)
    for whole, (h, label, storeys, sure, words) in read.items():
        i, *others = [whole] if whole in bs else parts.get(whole) or [whole]
        why = "no front on the photograph" if label == "x" else "not in the city any more" if i not in bs else "model" if bs[i]["landmark"] or str(gone.get(whole, "")).startswith("model") else gone.get(whole)
        if why:
            left[why] += 1; continue
        e = entry(i, photos[whole], dict(described=dict(letters=label, storeys=storeys, sure=int(sure), words=words), **(dict(parts=others) if others else {})))
        (houses if e["photos"] else no_photo).append(e)
    xy, east = np.array([h["xy"] for h in houses]), ~shapely.contains_xy(west, *np.array([[h["xy"][0], -h["xy"][1]] for h in houses]).T)
    groups, buda = [], round(LISTS * np.mean(~east))
    print(f"{len(houses)} houses, {np.sum(~east)} of them in Buda")
    for buda, parts in ((True, buda), (False, LISTS - buda)):
        k = np.flatnonzero(east != buda); groups += [[houses[q] for q in k[g]] for g in split(xy[k], parts)]
    groups.sort(key=lambda g: -sum(any(h["address"].startswith(s) for s in FAMOUS[:60]) for h in g))
    out.mkdir(parents=True, exist_ok=True)
    for n, g in enumerate(groups, 1):
        g = ranked(g); (out / f"list_{n}.json").write_text(json.dumps(g, ensure_ascii=False, indent=1) + "\n")
        print(f"list_{n}: {len(g)} houses, {sum(len(h['photos']) for h in g)} photographs, around {np.median([h['xy'] for h in g], 0).round()}; first {[h['address'] for h in g[:4]]}")
    print("left out:", dict(left), "; without a photograph of", NEWEST, "or later:", len(no_photo))
    later(out, bs, {h["id"] for h in houses}, gone, entry)


def later(out, bs, done, gone, entry):
    """The houses of seen_colours.txt (earlier rounds) that are in none of the seven lists.  choose.py of the readers knows which photographs belong to them."""
    space = {}
    exec((READ / "read/choose.py").read_text().split("out = []; parts = 0")[0], space)
    found, old = [], 0
    for line in (common.REPO / "pipeline/facades_ref/seen_colours.txt").read_text().splitlines():
        i, letters = (line.split("|") + [""])[:2]
        if line.startswith("#") or i in done or i not in bs or bs[i]["landmark"] or i in gone:
            continue
        pictures = {t.replace("_", " "): y for _, t, y in space["best"](i)[0]} if i in space["cand"] and i in space["houses"] else {}
        e = entry(i, pictures, dict(described=dict(letters=letters, storeys="-", sure=1, words="")))
        if e["photos"]: found.append(e)
        else: old += 1
    found = ranked(found); (out / "list_later.json").write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n")
    print(f"list_later: {len(found)} houses, {sum(len(h['photos']) for h in found)} photographs; {old} houses without one of {NEWEST} or later")


def fetch(out):
    commons.CACHE = PICTURES
    lists = [json.loads((out / f"list_{n}.json").read_text()) for n in range(1, 8)] + [json.loads((out / "list_later.json").read_text())]
    todo = [p for l in lists for rank in range(PHOTOS) for h in l for p in h["photos"][rank:rank + 1]]
    for n, p in enumerate(todo):
        if not pathlib.Path(p["file"]).exists():
            commons.fetch(p["title"], WIDTH)
        if n % 100 == 0: print(n, "of", len(todo), flush=True)


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1])
    fetch(folder) if sys.argv[2:] == ["fetch"] else main(folder)
