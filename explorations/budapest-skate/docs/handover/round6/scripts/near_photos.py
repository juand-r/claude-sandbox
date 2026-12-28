"""Free photographs on Wikimedia Commons of a building of the game, newest first.

    cd <game>/pipeline; /home/user/budapest-raw/venv/bin/python $S/bin/near_photos.py <id of the map> [metres=60] [words=synagogue,zsinag]

Two sources: titles that name street and number of the house (all years known), and photographs whose camera stood within so many metres (their titles must
hold one of the words, if words are given).  Columns: year, metres from the outline to the camera, licence, title.  Load one with
    import sys; sys.path.insert(0, "facades_ref"); import commons; path = commons.fetch(title, 960)
"""
import csv, pickle, re, sys, collections
sys.path.insert(0, ".")
import numpy as np, shapely
import common, packlib as P
CC0 = "/tmp/claude-0/s/116568036333/scratchpad/v6/cc0/"
LIC = {"Q18199165": "CC BY-SA 4.0", "Q14946043": "CC BY-SA 3.0", "Q50829104": "GFDL", "Q6938433": "CC0", "Q20007257": "CC BY 4.0", "Q14947546": "CC BY 3.0", "Q19125117": "CC BY 2.0", "Q19068220": "CC BY-SA 2.0", "Q18810333": "CC BY 2.5", "Q19113751": "CC BY-SA 2.5",
       "Q19652": "public domain", "Q98592850": "public domain", "Q7257361": "public domain"}


def rows():
    with open(CC0 + "commons.tsv", encoding="utf8") as f:
        yield from csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)


def main(ids, metres=60.0, words=()):
    bs = {b["id"]: b for b in P.load("buildings.pkl") if b["id"] in ids}
    g19, titles = pickle.load(open(CC0 + "g19.pkl", "rb")), pickle.load(open(CC0 + "titles.pkl", "rb"))[1]
    R = list(rows())
    lon, lat = np.array([float(r["lon"] or 0) for r in R]), np.array([float(r["lat"] or 0) for r in R])
    e, n = common.to_local(lon, lat)
    by_title = {r["title"]: r for r in R}
    for i in ids:
        b = bs.get(i)
        if b is None:
            print(f"== {i}: no such building"); continue
        d = shapely.distance(b["poly"], shapely.points(e, n)); out = {}
        for k in np.flatnonzero(d < metres):
            t = R[k]["title"]
            if not words or any(w.lower() in t.lower() for w in words):
                out[t] = (R[k]["date"][:4], f"{d[k]:3.0f} m", R[k]["licence (Wikidata)"], R[k]["heading"])
        for t in [*g19.get(i, []), *titles.get(i, [])]:
            r = by_title.get(t); y = (r["date"][:4] if r else "") or (re.findall(r"\b(20\d\d|19\d\d)\b", t) or [""])[-1]
            out[t] = (y, "named", r["licence (Wikidata)"] if r else "", r["heading"] if r else "")
        print(f"== {i} {b['name'] or ''} {b['street']} {b['number']}: {len(out)} photographs, {sum(v[0] >= '2016' for v in out.values())} from 2016 on")
        for t, (y, m, l, h) in sorted(out.items(), key=lambda x: (x[1][0], x[1][1] == "named"), reverse=True)[:SHOW]:
            print(f"  {y or '????'} {m} {' '.join(LIC.get(q, q) for q in l.split())} {'looks ' + h if h else ''} | {t}")


SHOW = 14
if __name__ == "__main__":
    ids, kw = [], {}
    for a in sys.argv[1:]:
        if a.startswith("metres="): kw["metres"] = float(a[7:])
        elif a.startswith("words="): kw["words"] = tuple(a[6:].split(","))
        elif a.startswith("show="): SHOW = int(a[5:])
        else: ids.append(a)
    main(ids, **kw)
