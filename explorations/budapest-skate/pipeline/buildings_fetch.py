"""Step 0 of the building model: download the outside sources into RAW/buildings (each file once).

ICESat-2 photons are fetched by terrain_laser_fetch.py (owner: terrain) into RAW/terrain/icesat2 and only read here.
Usage: python buildings_fetch.py
"""
import json
import os
import subprocess
import zipfile

import duckdb
import requests

import common

DIR = common.RAW / "buildings"
LON0, LAT0, LON1, LAT1 = 18.87, 47.39, 19.28, 47.645     # core and outer ring

UA_SERVICE = "https://image.discomap.eea.europa.eu/arcgis/rest/services/UrbanAtlas/UA_BuildingHeights_2012_10m/ImageServer"
UA_BOX, UA_CELL = (4987000, 2738500, 5018700, 2768600), 10             # EPSG:3035
OVERTURE = "s3://overturemaps-us-west-2/release/2026-12-16.0/theme=buildings/type=building/*"
EUBUCCO = "https://s3.eubucco.com/eubucco/v0.2/buildings/parquet/nuts_id=HU11/HU11.parquet"
GBA = "https://data.source.coop/tge-labs/globalbuildingatlas-lod1/e015_n50_e020_n45.parquet"
GLOBFP = {"963": "https://ndownloader.figshare.com/files/54032762", "969": "https://ndownloader.figshare.com/files/54032840"}
GLO30 = "https://copernicus-dem-30m.s3.amazonaws.com/{0}/{0}.tif"
WSF3D = "https://download.geoservice.dlr.de/WSF3D/files/global/WSF3D_V02_BuildingHeight.tif"

session = requests.Session()
session.headers["User-Agent"] = common.USER_AGENT


def get(url, path, **params):
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(path.suffix + ".part")
    with session.get(url, params=params, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(part, "wb") as f:
            for block in r.iter_content(1 << 20):
                f.write(block)
    part.rename(path)
    print("downloaded", path.name, path.stat().st_size, flush=True)
    return path


def urban_atlas():
    """Building height classes of 2012 on a 10 m grid, measured in stereo satellite pictures."""
    path = DIR / "ua" / "ua_bh2012_10m_3035.tif"
    if not path.exists():
        w, h = (UA_BOX[2] - UA_BOX[0]) // UA_CELL, (UA_BOX[3] - UA_BOX[1]) // UA_CELL
        r = session.get(UA_SERVICE + "/exportImage", timeout=300, params=dict(
            bbox=",".join(map(str, UA_BOX)), bboxSR=3035, imageSR=3035, size=f"{w},{h}", format="tiff", pixelType="U16",
            interpolation="RSP_NearestNeighbor", f="json"))
        r.raise_for_status()
        get(json.loads(r.text)["href"], path)
    return path


def _duck():
    c = duckdb.connect()
    c.sql("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET threads=2; SET memory_limit='2GB'")
    if os.environ.get("HTTPS_PROXY"):
        c.sql(f"SET http_proxy='{os.environ['HTTPS_PROXY'].replace('http://', '')}'")
    return c


def _cut(url, path, columns, secret=False):
    """Copy the rows of a remote parquet file that lie in the area."""
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    c = _duck()
    if secret:
        c.sql("CREATE SECRET s (TYPE s3, PROVIDER config, KEY_ID '', SECRET '', REGION 'us-west-2')")
    c.sql(f"""COPY (SELECT {columns}, ST_AsWKB(geometry) wkb FROM read_parquet('{url}')
              WHERE bbox.xmin BETWEEN {LON0} AND {LON1} AND bbox.ymin BETWEEN {LAT0} AND {LAT1})
              TO '{path}' (FORMAT parquet, COMPRESSION zstd)""")
    print("downloaded", path.name, path.stat().st_size, flush=True)
    return path


def overture():
    return _cut(OVERTURE, DIR / "overture" / "buildings.parquet", "* EXCLUDE (geometry)", secret=True)


def eubucco():
    return get(EUBUCCO, DIR / "eubucco" / "HU11.parquet")


def gba():
    """GlobalBuildingAtlas heights. Licence CC BY-NC: used only for comparison, never in the result."""
    return _cut(GBA, DIR / "gba" / "gba_lod1_budapest.parquet", "source, id, height, var, region")


def globfp():
    out = []
    for name, url in GLOBFP.items():
        z = get(url, DIR / "globfp" / f"{name}.zip")
        folder = DIR / "globfp" / f"t{name}"
        if not folder.exists():
            zipfile.ZipFile(z).extractall(folder)
        out += sorted(folder.glob("*.shp"))
    return out


def _window(url, path, extra=()):
    """Cut the area out of a remote GeoTIFF without downloading all of it."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "GDAL_HTTP_PROXY": os.environ.get("HTTPS_PROXY", ""), "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
               "GDAL_HTTP_USERAGENT": common.USER_AGENT}
        subprocess.run(["gdal_translate", "-q", *extra, "-projwin", str(LON0 - .02), str(LAT1 + .015), str(LON1 + .02), str(LAT0 - .02),
                        "/vsicurl/" + url, str(path)], check=True, env=env)
        print("downloaded", path.name, path.stat().st_size, flush=True)
    return path


def glo30():
    """Copernicus GLO-30 surface model (radar, 2011-2015), two tiles."""
    return [_window(GLO30.format(f"Copernicus_DSM_COG_10_N47_00_E0{e}_00_DEM"), DIR / "glo30" / f"glo30_0{e}.tif") for e in (18, 19)]


def wsf3d():
    """World Settlement Footprint 3D: mean building height on a 90 m grid."""
    return _window(WSF3D, DIR / "wsf3d" / "height.tif")


if __name__ == "__main__":
    for step in (urban_atlas, overture, eubucco, gba, globfp, glo30, wsf3d):
        print(step.__name__, step(), flush=True)
