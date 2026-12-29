"""python feeds.py <longitude> <latitude>   timetables (GTFS) whose area holds this point, smallest area first; list: https://files.mobilitydatabase.org/feeds_v2.csv"""
import csv, sys
x, y = map(float, sys.argv[1:3]); out = []
for r in csv.DictReader(open("feeds.csv", encoding="utf-8")):
    try: a, b, c, d = (float(r[f"location.bounding_box.{k}"]) for k in ("minimum_longitude", "minimum_latitude", "maximum_longitude", "maximum_latitude"))
    except ValueError: continue
    if r["data_type"] == "gtfs" and a <= x <= c and b <= y <= d: out.append(((c - a) * (d - b), r["status"], r["provider"], r["urls.direct_download"], "key needed" if r["urls.authentication_type"] not in ("", "0") else "", r["urls.license"]))
for o in sorted(out)[:12]: print(f"{o[0]:8.2f}", *o[1:], sep=" | ")
