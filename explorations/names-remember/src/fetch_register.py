"""Download the monument register (points and zones) and the townlands, with version info.

Everything goes to data/register/ and data/townlands/. versions.json records what
was fetched and when the publisher last edited it.
"""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from common import DATA, arcgis_features, get_json, request

NMS = "https://services-eu1.arcgis.com/HyjXgkV6KGMSF3jt/arcgis/rest/services"
LAYERS = {"smr_points": f"{NMS}/SMR/FeatureServer/0", "smr_zones": f"{NMS}/SMRZoneOpenData/FeatureServer/0"}
TOWNLANDS = {
    # Tailte Eireann, National Statutory Boundaries 2019, generalised to 20 m
    "townlands_2019_20m.geojson": "https://data-osi.opendata.arcgis.com/api/download/v1/items/1dc58c98ab004234ad0445e79a0f9af7/geojson?layers=0",
    "placenames_gazetteer.csv": "https://data-osi.opendata.arcgis.com/api/download/v1/items/f055352696d04eaaa2618518342c4ef5/csv?layers=0",
}


def layer(item):
    key, url = item
    meta = get_json(url + "?f=json")
    n = get_json(url + "/query?where=1%3D1&returnCountOnly=true&f=json")["count"]
    page = meta["maxRecordCount"]
    offsets = range(0, n, page)

    def one(off):
        q = get_json(f"{url}/query?where=1%3D1&outFields=*&orderByFields=OBJECTID&returnGeometry=true"
                     f"&outSR=2157&resultOffset={off}&resultRecordCount={page}&f=json", timeout=120)
        if "error" in q:
            raise RuntimeError(q["error"])
        return q["features"]
    with ThreadPoolExecutor(3) as ex:
        feats = [f for chunk in ex.map(one, offsets) for f in chunk]
    if len({f["attributes"]["OBJECTID"] for f in feats}) != n:
        raise RuntimeError(f"{key}: got {len(feats)} features, service says {n}")
    (DATA / "register" / f"{key}.json").write_text(json.dumps(feats))
    edited = datetime.fromtimestamp(meta["editingInfo"]["dataLastEditDate"] / 1000, UTC).isoformat()
    return key, {"url": url, "count": n, "publisher_last_data_edit": edited}


def file(item):
    name, url = item
    for _ in range(20):
        with request(url, 120) as r:
            body = r.read()
            if r.status == 200 and not body.startswith(b'{"message"'):
                (DATA / "townlands" / name).write_bytes(body)
                return name, {"url": url, "bytes": len(body)}
        time.sleep(6)
    raise RuntimeError(f"{name}: publisher still preparing the file")


if __name__ == "__main__":
    for d in ("register", "townlands"):
        (DATA / d).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        a = [ex.submit(layer, i) for i in LAYERS.items()] + [ex.submit(file, i) for i in TOWNLANDS.items()]
        v = dict(x.result() for x in a)
    v["fetched"] = datetime.now(UTC).isoformat()
    (DATA / "versions.json").write_text(json.dumps(v, indent=1))
    print(json.dumps(v, indent=1))
