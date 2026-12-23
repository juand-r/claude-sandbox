"""Public transport: builds BUILD/transit.pkl and BUILD/rails.pkl from RAW.   python transit.py [--fresh] [--photos]

Every step keeps its result in BUILD/cache/transit, so a second run takes seconds. --fresh forgets these results.
--photos also downloads the reference photographs. Method, sources and file formats: docs/sources/transit.md.
"""
import sys

import transit_check
import transit_extra
import transit_gtfs
import transit_net
import transit_osm
import transit_pack
import transit_paths
import transit_preview
import transit_rails
import transit_refs
import transit_runs
import transit_vehicles
from transit_base import BUILD, save_pickle


def results():
    """The contents of transit.pkl. header and body go to the browser; everything else is for the other pipeline steps."""
    header, body = transit_pack.build()
    day = transit_runs.load()
    paths = [dict(kind=p["kind"], xy=p["xy"], s=p["s"], levels=[(a / transit_pack.CM, b / transit_pack.CM, kind, layer)
                                                                 for a, b, kind, layer in transit_pack._levels(p, day["way_tags"])])
             for p in day["paths"]]
    patterns = [dict(line=p["ref"], mode=p["mode"], dir=p["dir"], head=p["head"], path=p["path"], points=p["points"],
                     stops=p["stops"], side=p["side"], with_passengers=p["source"] is not None) for p in day["patterns"]]
    drawn = {(p["mode"], p["line"]) for p in patterns}
    line_types = {m: {line: t for line, t in x.items() if (m, line) in drawn} for m, x in transit_vehicles.LINES.items()}
    used = {s for p in patterns for s in p["stops"] if s is not None}
    stops = {k: dict(name=day["stops"][k]["name"], e=float(day["stops"][k]["e"]), n=float(day["stops"][k]["n"])) for k in used}
    return dict(header=header, body=body, paths=paths, patterns=patterns, stops=stops, types=transit_vehicles.TYPES,
                line_types=line_types, taxi=transit_vehicles.TAXI, metro=transit_extra.metro(),
                standing_trains=transit_extra.standing_trains(), feed=transit_gtfs.feed_info())


def main():
    fresh = "--fresh" in sys.argv
    transit_vehicles.test()
    transit_gtfs.load(fresh)
    transit_osm.rails(fresh)
    transit_osm.roads(fresh)
    transit_osm.walls(fresh)
    transit_net.rail_network(fresh)
    transit_paths.load(fresh)
    transit_runs.load(fresh)
    rails = transit_rails.load(fresh)
    save_pickle(BUILD / "rails.pkl", rails)
    data = results()
    save_pickle(BUILD / "transit.pkl", data)
    transit_preview.overhead_places(rails)
    transit_preview.line_map(data["paths"], [p for p in data["patterns"] if p["with_passengers"]])
    transit_check.main()
    if "--photos" in sys.argv:
        transit_refs.collect()


if __name__ == "__main__":
    main()
