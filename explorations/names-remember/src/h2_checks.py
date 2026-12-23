"""Could H2 be an artefact? Drop register entries that cite the name as evidence, and look at how later finds were made."""
import json
import re

import numpy as np
import shapely
from shapely import STRtree

import names
from analyze_names import compare
from common import RESULTS

BY_NAME = re.compile(r"place-?\s?name|townland name|name of the townland|townland is (?:called|named)|name (?:suggests|implies|indicates|may refer|refers|derives)"
                     r"|(?:suggested|implied|indicated) by the (?:name|townland)|field name|\blios\b|\br[aá]th\b[^.]{0,40}(?:meaning|irish)", re.I)
BY_AIR = re.compile(r"aerial photo|air photo|orthophoto|google earth|crop-?\s?mark|digital ?globe|osaerial|cucap|gsiap|geophysic|excavat|lidar", re.I)


def main():
    t, pairs, d, geom = names.load()
    ring = d[d.ring & (d.LOCATION_STATUS == "Located") & (d.drawn == "off")]
    note = ring.WEB_NOTES.fillna("")
    by_name, by_air = note.str.contains(BY_NAME), note.str.contains(BY_AIR)
    blank = (t.rings_on == 0).values & (t.rings_unknown == 0).values
    tree = STRtree(geom)

    def outcome(keep):
        q = ring[keep]
        i = tree.query(shapely.points(q.E.values, q.N.values), predicate="within")[1]
        return np.bincount(i, minlength=len(t)) > 0
    res = {"records found after the maps": int(len(ring)), "mention a name": int(by_name.sum()), "mention air photo, geophysics, excavation or lidar": int(by_air.sum())}
    for k, keep in {"all": np.ones(len(ring), bool), "without records that mention a name": ~by_name.values,
                    "only air photo, geophysics, excavation or lidar, no name mentioned": (by_air & ~by_name).values}.items():
        res[k] = compare(t, pairs, blank, outcome(keep))
    (RESULTS / "h2_checks.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, {a: round(b, 4) if isinstance(b, float) else b for a, b in v.items()} if isinstance(v, dict) else v)
    for s in note[by_name].sample(6, random_state=0):
        m = BY_NAME.search(s)
        print("  ...", s[max(0, m.start() - 90):m.end() + 60].replace("\n", " "))


if __name__ == "__main__":
    main()
