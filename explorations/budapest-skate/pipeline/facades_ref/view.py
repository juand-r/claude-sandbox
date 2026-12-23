"""Rectified view of a photograph with a ruler, for reading positions off by eye.

usage: view.py <short name> "<file name on Commons>" [u0,v0,u1,v1] [roi=x0,y0,x1,y1] [f35=mm] [size=1150]

Writes views/<short name>.jpg and notes in views.json how its pixels map to the plane (u, v).
"""
import json
import sys

import cv2

import commons as C
import rectify as R

VIEWS = C.HERE / "views"


def view(short, name, window=None, size=1150, step=None, **kw):
    f = R.Facade(name, **kw)
    u0, v0, u1, v1 = window or f.extent()
    ppu = size / max(u1 - u0, v1 - v0)
    step = step or (0.05 if u1 - u0 > 0.6 else 0.02)
    im = R.grid(f.warp(u0, v0, u1, v1, ppu), u0, v0, ppu, step)
    cv2.imwrite(str(VIEWS / f"{short}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 86])
    db = VIEWS / "views.json"
    d = json.loads(db.read_text()) if db.exists() else {}
    d[short] = dict(photo=name, u0=u0, v0=v0, ppu=ppu, f=f.f, yaw=f.yaw, tilt=f.tilt, skew=f.skew)
    db.write_text(json.dumps(d, ensure_ascii=False, indent=0))
    print(f"{short:10s} ppu {ppu:.0f} yaw {f.yaw:.1f} tilt {f.tilt:.1f} skew {f.skew:.2f} {name}", flush=True)


def main():
    short, name = sys.argv[1:3]
    window, kw = None, {}
    for a in sys.argv[3:]:
        if a.startswith("roi="):
            kw["roi"] = tuple(map(float, a[4:].split(",")))
        elif "=" in a:
            k, v = a.split("=")
            kw[k] = float(v)
        else:
            window = tuple(map(float, a.split(",")))
    view(short, name, window, **kw)


if __name__ == "__main__":
    main()
