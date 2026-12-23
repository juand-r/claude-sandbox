"""Reads the BKK timetable: patterns (line, direction, stop sequence, shape) and trips of one weekday."""
import csv
import io
import zipfile
from collections import defaultdict

import duckdb
import numpy as np

from common import to_local
from transit_base import (CACHE, GTFS, MODE_BUS, MODE_COG, MODE_HEV, MODE_TRAM, MODE_TROLLEY, WEEKDAY, cached)

TABLES = ("calendar_dates", "routes", "stops", "trips", "stop_times", "shapes", "pathways")
COG_ROUTE = "3600"  # line 60, the cogwheel railway, is listed among the trams
ROUTE_MODE = {"0": MODE_TRAM, "11": MODE_TROLLEY, "109": MODE_HEV, "3": MODE_BUS}
NIGHT_REF = 900  # bus lines from 900 up run at night


def _parquet():
    """Convert the zipped CSV tables to parquet once: the later queries take seconds instead of minutes."""
    folder = CACHE / "gtfs"
    folder.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("set threads=2; set memory_limit='2GB'")
    with zipfile.ZipFile(GTFS) as z:
        for t in TABLES:
            out = folder / f"{t}.parquet"
            if out.exists():
                continue
            txt = folder / f"{t}.txt"
            with z.open(f"{t}.txt") as src, open(txt, "wb") as dst:
                while chunk := src.read(1 << 22):
                    dst.write(chunk)
            con.execute(f"""copy (select * from read_csv('{txt}', all_varchar=true, header=true, delim=',',
                            quote='"', escape='"')) to '{out}' (format parquet)""")
            txt.unlink()
    return con, folder


def seconds(hms):
    h, m, s = hms.split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)


def _build():
    con, folder = _parquet()
    q = lambda sql: con.execute(sql.replace("$", str(folder) + "/")).fetchall()

    routes = {}
    for rid, ref, desc, typ, color, text, agency in q(
            """select route_id, route_short_name, route_desc, route_type, route_color, route_text_color, agency_id
               from '$routes.parquet'"""):
        if typ in ROUTE_MODE:
            mode = MODE_COG if rid == COG_ROUTE else ROUTE_MODE[typ]
            routes[rid] = dict(route_id=rid, ref=ref, desc=desc, mode=mode, color="#" + color.lower(),
                               text_color="#" + text.lower(), agency=agency)

    con.execute(f"""create temp table day as
        select t.* from '{folder}/trips.parquet' t join '{folder}/calendar_dates.parquet' c using (service_id)
        where c.date = '{WEEKDAY}' and c.exception_type = '1'""")
    trips = {tid: dict(route=rid, dir=int(d), head=head, block=block, shape=shape, wheelchair=wc == "1")
             for tid, rid, d, head, block, shape, wc in q(
                 "select trip_id, route_id, direction_id, trip_headsign, block_id, shape_id, wheelchair_accessible from day")
             if rid in routes}

    calls = defaultdict(list)
    for tid, stop, arr, dep, dist in q("""
            select trip_id, stop_id, arrival_time, departure_time, shape_dist_traveled::double
            from '$stop_times.parquet' where trip_id in (select trip_id from day)
            order by trip_id, stop_sequence::int"""):
        if tid in trips:
            calls[tid].append((stop, seconds(arr), seconds(dep), dist))

    patterns = {}
    for tid, t in trips.items():
        c = calls[tid]
        key = (t["route"], t["dir"], t["shape"], tuple(x[0] for x in c))
        p = patterns.setdefault(key, dict(route=t["route"], dir=t["dir"], shape=t["shape"], stops=list(key[3]),
                                          dist=[x[3] for x in c], heads=defaultdict(int), trips=[]))
        p["heads"][t["head"]] += 1
        p["trips"].append((c[0][2], tid, t["block"], t["wheelchair"],
                           np.array([x[1] for x in c], np.int32), np.array([x[2] for x in c], np.int32)))
    out = []
    for p in patterns.values():
        p["trips"].sort(key=lambda x: (x[0], x[1]))
        p["head"] = max(p.pop("heads").items(), key=lambda kv: kv[1])[0]
        out.append(p)
    out.sort(key=lambda p: (p["route"], p["dir"], -len(p["trips"])))
    for i, p in enumerate(out):
        p["id"] = i

    used_shapes = {p["shape"] for p in out}
    shapes = defaultdict(list)
    for sid, lat, lon in q("""select shape_id, shape_pt_lat::double, shape_pt_lon::double from '$shapes.parquet'
                              order by shape_id, shape_pt_sequence::int"""):
        if sid in used_shapes:
            shapes[sid].append((lon, lat))
    shapes = {k: np.column_stack(to_local(*np.array(v).T)) for k, v in shapes.items()}

    stops = {}
    for sid, name, lat, lon, code, kind, parent in q(
            "select stop_id, stop_name, stop_lat::double, stop_lon::double, stop_code, location_type, parent_station from '$stops.parquet'"):
        e, n = to_local(lon, lat)
        stops[sid] = dict(name=name, e=e, n=n, code=code, kind=int(kind or 0), parent=parent)

    metro = [dict(ref=ref, stop=stop, color="#" + color.lower()) for ref, stop, color in q(
        """select distinct r.route_short_name, s.stop_id, r.route_color
           from day t join '$routes.parquet' r using (route_id) join '$stop_times.parquet' s using (trip_id)
           where r.route_type = '1' order by 1, 2""")]
    return dict(routes=routes, patterns=out, shapes=shapes, stops=stops, metro=metro, weekday=WEEKDAY)


def load(force=False):
    return cached("gtfs", _build, force)


def is_night(route):
    ref = "".join(c for c in route["ref"] if c.isdigit())
    return route["mode"] == MODE_BUS and ref != "" and int(ref) >= NIGHT_REF


def feed_info():
    with zipfile.ZipFile(GTFS) as z:
        return next(csv.DictReader(io.TextIOWrapper(z.open("feed_info.txt"), "utf-8-sig")))


if __name__ == "__main__":
    g = load(force=True)
    print(len(g["routes"]), "routes", len(g["patterns"]), "patterns", len(g["shapes"]), "shapes")
