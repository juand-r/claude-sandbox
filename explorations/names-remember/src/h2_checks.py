"""Could H2 be an artefact? Drop register entries that cite the name as evidence, and look at how later finds were made."""
import json
import re

import numpy as np
import pandas as pd
import shapely
from shapely import STRtree

import names
from analyze_names import compare, neighbour_sets
from common import RESULTS

BY_NAME = re.compile(r"place-?\s?name|townland name|name of the townland|townland is (?:called|named)|name (?:suggests|implies|indicates|may refer|refers|derives)"
                     r"|(?:suggested|implied|indicated) by the (?:name|townland)|field name|\blios\b|\br[aá]th\b[^.]{0,40}(?:meaning|irish)", re.I)
# entries that lean on antiquarian surveys, name books, letters or local tradition, whether or not for the name
BY_SURVEY = re.compile(r"\bPower\b[^.]{0,40}\d{4}|name ?books?|\bOSNB\b|\bOSL\b|O.?S\.? letters|ordnance survey letters|O.Donovan|\bJoyce\b|\bWestropp\b"
                       r"|local(?:ly)? (?:tradition|known|called)|known (?:locally )?as", re.I)
CREDIT = re.compile(r"(?:compiled|revised|uploaded|updated) by:?.{0,120}?(?=date|$)|details?\s+(?:kindly\s+)?(?:provided|supplied) by[^.]{0,80}", re.I | re.S)
BY_AIR = re.compile(r"aerial photo|air photo|orthophoto|google earth|crop-?\s?mark|digital ?globe|osaerial|cucap|gsiap|geophysic|excavat|lidar", re.I)


def main():
    t, pairs, d, geom = names.load()
    ring = d[d.ring & (d.LOCATION_STATUS == "Located") & (d.drawn == "off")]
    # modern compilers named Denis Power or Edmond O'Donovan are not the old surveys of the same surnames
    note = ring.WEB_NOTES.fillna("").str.replace(CREDIT, " ", regex=True)
    by_name, by_air, by_survey = (note.str.contains(p) for p in (BY_NAME, BY_AIR, BY_SURVEY))
    blank = (t.rings_on == 0).values & (t.rings_unknown == 0).values
    tree = STRtree(geom)

    def outcome(keep):
        q = ring[keep]
        i = tree.query(shapely.points(q.E.values, q.N.values), predicate="within")[1]
        return np.bincount(i, minlength=len(t)) > 0
    res = {"records found after the maps": int(len(ring)), "mention a name": int(by_name.sum()), "mention air photo, geophysics, excavation or lidar": int(by_air.sum()),
           "mention an old survey, name book or local tradition": int(by_survey.sum())}
    for k, keep in {"all": np.ones(len(ring), bool), "without records that mention a name": ~by_name.values,
                    "only air photo, geophysics, excavation or lidar, no name mentioned": (by_air & ~by_name).values,
                    "no name, old survey, name book or local tradition mentioned": (~by_name & ~by_survey).values,
                    "air photo, geophysics, excavation or lidar, and none of those": (by_air & ~by_name & ~by_survey).values}.items():
        res[k] = compare(t, pairs, blank, outcome(keep))
    # which counties carry the test? A set informs it only if some but not all of its townlands have a late find.
    idx, sets = neighbour_sets(t, pairs, blank)
    y = outcome(np.ones(len(ring), bool))[idx]
    q = pd.DataFrame({"set": sets, "y": y}).groupby("set").y.agg(["min", "max"])
    use = q.index[(q["max"] == 1) & (q["min"] == 0)]
    res["informative sets by county"] = t.COUNTY.values[use].tolist() and pd.Series(t.COUNTY.values[use]).value_counts().to_dict()
    (RESULTS / "h2_checks.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, {a: round(b, 4) if isinstance(b, float) else b for a, b in v.items()} if isinstance(v, dict) else v)
    for s in note[by_name].sample(6, random_state=0):
        m = BY_NAME.search(s)
        print("  ...", s[max(0, m.start() - 90):m.end() + 60].replace("\n", " "))


if __name__ == "__main__":
    main()
