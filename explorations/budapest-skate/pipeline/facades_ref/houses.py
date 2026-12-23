"""Houses with their own category on Wikimedia Commons: address, matching OSM building, file list -> houses.json.

usage: houses.py            all groups below (pages are cached)
"""
import json
import pickle
import re
from collections import defaultdict

import commons as C

DISTRICTS = ["I", "II", "III", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV"]
# categories whose sub-categories are single houses, most visited streets first
GROUPS = [
    "Buildings on Andrássy Avenue", "Szent István körút", "Teréz Boulevard monument building complex",
    "Erzsébet Boulevard monument building complex", "József Boulevard monument building complex",
    "Ferenc Boulevard monument building complex", "Váci utca", "Belgrád rakpart", "Bem rakpart", "Buildings in Úri utca",
    "Tárnok utca", "Fortuna utca", "Országház utca", "Bartók Béla út", "Rákóczi út", "Pozsonyi út, Budapest",
    "Szent István park", "Károly körút", "Múzeum körút", "Vámház körút (even side)", "Vámház körút (odd side)",
    "Margit körút (Budapest)"] + [f"Buildings in Budapest District {d}" for d in DISTRICTS]
WORDS = [(r"\b(Blvd\.?|Boulevard|boulevard)", "körút"), (r"\b(Street|street|St\.?|st\.?)(?=[ ,\d]|$)", "utca"),
         (r"\b(Rd\.?|Road|road)(?=[ ,\d]|$)", "út"), (r"\b(Square|square)", "tér"), (r"\b(Avenue)", "út"),
         (r"\bquay", "rakpart")]
ADDRESS = re.compile(r"^(?P<s>[^\d(]+?),? (?P<n>\d+(?:[-–/]\d+)?(?: ?/?[A-Da-d](?![a-zé-ű]))?)\b")
ENGLISH = re.compile(r"^(?P<n>\d+(?:-\d+)?) (?P<s>[A-ZÁÉÍÓÖŐÚÜŰ][^\d,(]+?(?:Street|Square|Road|Boulevard))")
DOWNTOWN = {"Kossuth Lajos utca", "Petőfi Sándor utca"}   # names that exist in several districts are not matched blindly


def address(cat):
    """(street, number) as OpenStreetMap writes them, or None."""
    m = ENGLISH.match(cat) or ADDRESS.match(cat)
    if not m:
        return None
    s = m["s"]
    for pat, word in WORDS:
        s = re.sub(pat, word, s)
    s = re.sub(r"\s+", " ", s).strip(" ,.")
    if not re.search(r"(utca|út|tér|tere|körút|rakpart|sor|köz|fasor|park|sétány|lépcső|körönd|Oktogon|udvar|útja)$", s):
        return None
    return s, m["n"].replace("–", "-").replace(" ", "")


def numbers(n):
    """'25-27' -> {'25-27', '25', '27'}; '11B' -> {'11b', '11/b'}"""
    n = n.lower()
    out = {n}
    m = re.match(r"^(\d+)-(\d+)$", n)
    if m:
        out |= {m[1], m[2]}
    m = re.match(r"^(\d+)/?([a-d])$", n)
    if m:
        out |= {m[1] + m[2], m[1] + "/" + m[2]}
    return out


def osm_index():
    with open(C.CACHE / "osm_houses.pkl", "rb") as f:
        houses = pickle.load(f)
    index = defaultdict(list)
    for h in houses:
        for s, n in h["addresses"]:
            for k in numbers(n.replace(" ", "")):
                index[s.lower(), k].append(h)
    return index


def match(addr, index):
    """Largest OSM building with this address."""
    if addr is None:
        return None
    found = [h for k in numbers(addr[1]) for h in index.get((addr[0].lower(), k), [])]
    return max(found, key=lambda h: h["geom"].area) if found else None


def main():
    index = osm_index()
    out, seen = [], set()
    for g in GROUPS:
        subs, _ = C.category(g, max_pages=5)
        n = 0
        for cat in subs:
            if cat in seen:
                continue
            seen.add(cat)
            a = address(cat)
            if a is None and g.startswith("Buildings in Budapest District"):
                continue
            h = match(a, index)
            _, files = C.category(cat, max_pages=1)
            n += 1
            out.append(dict(cat=cat, group=g, address=a, osm=h and h["id"], files=files,
                            levels=h and h["tags"].get("building:levels"), colour=h and h["tags"].get("building:colour")))
        print(g, n, "houses,", sum(bool(o["osm"]) for o in out if o["group"] == g), "matched", flush=True)
        (C.HERE / "houses.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
