"""python feedcheck.py timetable.zip    does this timetable (GTFS) hold what pipeline/transit_gtfs.py needs?"""
import collections, csv, io, sys, zipfile
z = zipfile.ZipFile(sys.argv[1]); names = set(z.namelist())
rows = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig"))
NEED = {"stops.txt": "stop_id stop_name stop_lat stop_lon", "routes.txt": "route_id route_short_name route_type route_color", "trips.txt": "route_id trip_id service_id trip_headsign direction_id block_id shape_id",
        "stop_times.txt": "trip_id arrival_time departure_time stop_id stop_sequence shape_dist_traveled", "shapes.txt": "shape_id shape_pt_sequence shape_pt_lat shape_pt_lon shape_dist_traveled", "calendar_dates.txt": "service_id date exception_type"}
for n, cols in NEED.items(): print(f"{n:<20}", "MISSING" if n not in names else "columns missing: " + (" ".join(sorted(set(cols.split()) - set(rows(n).fieldnames))) or "none"))
for n in ("agency.txt", "feed_info.txt"): print(n, next(rows(n), {}) if n in names else "MISSING")
days = collections.Counter(r["date"] for r in rows("calendar_dates.txt") if r["exception_type"] == "1") if "calendar_dates.txt" in names else {}
print("days named one by one in calendar_dates.txt:", len(days), min(days, default="-"), max(days, default="-"), "| weekly rules in calendar.txt:", sum(1 for _ in rows("calendar.txt")) if "calendar.txt" in names else 0)
kind = {r["route_id"]: r["route_type"] for r in rows("routes.txt")}; trips = list(rows("trips.txt"))
print("lines by kind of vehicle:", dict(collections.Counter(kind.values()))); print("trips:", len(trips), " with a drawn way:", sum(bool(t.get("shape_id")) for t in trips), " with a block (which vehicle runs next):", sum(bool(t.get("block_id")) for t in trips))
