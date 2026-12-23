"""Outlines of golf courses, from Overture Maps (OpenStreetMap, ODbL). Their greens look like small ring-forts to the network.

    python src/fetch_golf.py        # data/golf.pkl: polygons in Irish Transverse Mercator
"""
import re

import duckdb
import pandas as pd
import shapely
from pyproj import Transformer

from common import DATA, request

RELEASE = "2026-12-16.0"
BUCKET = "https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/"
WEST, SOUTH, EAST, NORTH = -10.8, 51.3, -5.3, 55.5


def main():
    with request(f"{BUCKET}?list-type=2&prefix=release/{RELEASE}/theme=base/type=land_use/", 60) as r:
        urls = [BUCKET + k for k in re.findall(r"<Key>([^<]+\.parquet)</Key>", r.read().decode())]
    print(len(urls), "files")
    c = duckdb.connect()
    c.sql("install spatial; load spatial; install httpfs; load httpfs")
    d = c.sql(f"""select id, names.primary as name, class, ST_AsWKB(geometry) as wkb from read_parquet({urls})
                  where bbox.xmin < {EAST} and bbox.xmax > {WEST} and bbox.ymin < {NORTH} and bbox.ymax > {SOUTH}
                  and (class = 'golf_course' or subtype = 'golf')""").df()
    to_itm = Transformer.from_crs(4326, 2157, always_xy=True).transform
    g = [shapely.transform(shapely.from_wkb(bytes(w)), to_itm, interleaved=False) for w in d.wkb]
    out = pd.DataFrame({"name": d.name, "kind": d["class"], "geometry": g})
    out.to_pickle(DATA / "golf.pkl")
    print(out.kind.value_counts().to_string())


if __name__ == "__main__":
    main()
