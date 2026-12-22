"""Shared paths, constants and small helpers."""
from pathlib import Path
import json
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"          # downloaded and derived data, not in git
RESULTS = ROOT / "results"    # small aggregate outputs, in git
PRIVATE = ROOT / "private"    # anything that locates an unrecorded site, never in git

USER_AGENT = "placename-lidar-research/0.1 (non-commercial research script)"
CELL = 2.0                    # metres, common grid resolution
TILE = 2000                   # metres, side of a grid tile
NODATA_CM = -2147483648       # heights are stored as int32 centimetres
ITM = 2157                    # Irish Transverse Mercator

LIDAR_SERVICE = "https://gsi.geodata.gov.ie/server/rest/services/Lidar/IE_GSI_LiDAR_Coverage_{}_IE26_ITM/FeatureServer/{}"
# survey key -> (service name, layer id); order = download order
SURVEYS = {
    "TII": ("TII", 0),
    "NASC": ("OPW_NASC", 3),
    "OPW": ("OPW", 3),
    "GSI": ("GSI_DCHG_DP", 0),
    "GSI2": ("GSI_Phase2", 12),
    "WH": ("WH_CoCo", 0),
    "CORK": ("OPW_Cork", 2),
}


def request(url, timeout=60):
    return urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=timeout)


def get_json(url, tries=3, timeout=60):
    """Fetch JSON, retrying transient failures; raises after the last try."""
    for k in range(tries):
        try:
            return json.load(request(url, timeout))
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(2 * (k + 1))


def arcgis_features(layer_url, geometry=True, out_sr=ITM, page=2000, fields="*"):
    """All features of an ArcGIS layer, paged."""
    out, off = [], 0
    while True:
        q = get_json(f"{layer_url}/query?where=1%3D1&outFields={fields}&orderByFields=OBJECTID"
                     f"&returnGeometry={'true' if geometry else 'false'}&outSR={out_sr}"
                     f"&resultOffset={off}&resultRecordCount={page}&f=json")
        if "error" in q:
            raise RuntimeError(f"{layer_url}: {q['error']}")
        feats = q.get("features", [])
        out += feats
        off += len(feats)
        if not feats or not q.get("exceededTransferLimit"):
            return out
