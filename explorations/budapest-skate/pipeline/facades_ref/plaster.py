"""Clean colour samples of measured facades: smooth tiles of the rectified picture inside the wall area.

For each facade: the wall area (uL..uR, cornice..top of the ground floor) is cut into tiles of about 0.2 m. Tiles without
structure are kept and grouped by colour. White reference: the brightest 1.5 % of the pale pixels in the wall area (window
frames), albedo 0.78. The camera's white balance is kept; the Lab colour of the white reference and of the asphalt are printed, so
that a colour cast can be seen.

usage: plaster.py [short ...]      writes plaster.json and sheets/plaster_<k>.jpg
"""
import json
import sys

import cv2
import numpy as np
from skimage.color import rgb2lab

import colours as K
import commons as C
import measures as M
import rectify as R

VIEWS = json.loads((C.HERE / "views" / "views.json").read_text())
NAMES = {"fo5": "fo4", "fo7": "fo6", "fo13": "fo12", "fo19": "fo21", "or11": "or13", "or7": "or9", "or8": "or16"}      # table -> view
# further facades: short name of the view, style, distance in m, wall area in u, v
MORE = {"va45": ("new_office", 22.2, (-.22, -.78, .36, .15)), "v34": ("villa", 21.9, (-.52, -.30, .41, .24)), "v7": ("villa", 18.4, (-.40, -.40, .40, .15)),
        "vn47": ("villa", 17.9, (-.60, -.33, .05, .17)), "vr1": ("villa", 15.2, (-.60, -.33, .27, .07)), "v31": ("villa", 20., (-.62, -.32, .40, .15)),
        "r34": ("new_res", 19.2, (-.66, -.50, .22, -.05)), "runi": ("new_res", 14.3, (-.40, -.92, .45, -.20)), "viva": ("new_res", 27.9, (-.60, -.42, .60, -.06)),
        "rkas": ("new_res", 40., (-1.9, -.70, -1.1, -.10)), "rcor": ("new_res", 25., (-.80, -.55, .25, -.12)),
        "po11z": ("slab60", 25.6, (-1.36, -.50, -.41, -.02)), "ul124z": ("socreal", 17.5, (.44, -.85, 1.6, -.10)), "bb124": ("socreal", 25., (.70, -.65, 1.4, -.05)),
        "wa": ("socreal", 20., (-.35, -.50, .50, .10)), "reme": ("panel", 25., (-.55, -.40, .45, .15)), "nepf": ("panel", 23.4, (-.55, -.42, .35, -.15)),
        "lajosz": ("panel", 35.2, (-1.88, -.58, -1.16, .15)), "madz": ("panel", 45., (.25, -.52, 1.7, -.02)), "kapo": ("panel", 50., (.40, -.50, 1.15, -.02)),
        "of191": ("new_office", 51., (-.50, -.34, .45, .0)), "of172": ("new_office", 34.9, (-.38, -.47, .55, .0)), "of81": ("new_office", 22.5, (-.25, -.68, .40, -.22)),
        "etele": ("new_office", 60., (.45, -.30, 2.1, .0)), "h6": ("house", 25., (-1.52, -.48, -.62, .0)), "h58": ("house", 15., (-.44, -.02, .55, .16)),
        "vf6": ("villa", 20.9, (-.42, -.16, .42, .10)), "v126": ("villa", 25., (-.25, -.30, .35, .12))}
TILE = 0.2            # m
PPU = 700
MAX_TILES = 900     # tiles used to look for the most frequent colour (the pairwise distances would need gigabytes for all of them)


def area(short):
    """(view name, style, distance, wall area)"""
    if short in MORE:
        s, d, a = MORE[short]
        return short, s, d, a
    r = next(f for f in M.FACADES if f[0] == short)
    ul, ur = r[5]
    first = min((q for q in r[9] if q[0] != "g"), key=lambda q: q[0])
    top = r[7][0] if r[7][0] is not None else r[9][-1][2] - 0.02
    return NAMES.get(short, short), r[1], r[4] / (ur - ul), (ul, top, ur, first[1] + 0.03)


def cluster(m, ml, gain):
    """Up to four groups of tiles of like colour [(hex, share)], the largest first. m: Lab, ml: linear RGB of the tiles."""
    groups, free = [], np.ones(len(m), bool)
    while free.sum() > max(4, 0.06 * len(m)) and len(groups) < 4:
        some = m[free][::1 + free.sum() // MAX_TILES]
        dist = np.linalg.norm((some[:, None] - some[None]) / [2, 1, 1], axis=2)
        c = some[np.argmax((dist < 5).sum(1))]
        near = free & (np.linalg.norm((m - c) / [2, 1, 1], axis=1) < 6)
        for _ in range(2):
            c = np.median(m[near], 0)
            near = free & (np.linalg.norm((m - c) / [2, 1, 1], axis=1) < 6)
            if not near.any():
                return groups
        groups.append((K.hexcode(np.median(ml[near], 0) * gain), round(float(near.sum() / len(m)), 2)))
        free &= ~near
    return groups


def sample(short):
    view, style, d, (u0, v0, u1, v1) = area(short)
    f = R.Facade(VIEWS[view]["photo"])
    ppu = min(PPU, 1400 / (u1 - u0))
    bgr = f.warp(u0, v0, u1, v1, ppu)
    rgb = bgr[:, :, ::-1] / 255.0
    valid = bgr.min(2) < 254
    lab, lin = rgb2lab(rgb), K.to_linear(rgb)
    n = max(4, int(round(TILE / d * ppu)))
    H, W = lab.shape[0] // n, lab.shape[1] // n
    t = lab[:H * n, :W * n].reshape(H, n, W, n, 3).swapaxes(1, 2).reshape(H * W, n * n, 3)
    tl = lin[:H * n, :W * n].reshape(H, n, W, n, 3).swapaxes(1, 2).reshape(H * W, n * n, 3)
    ok = valid[:H * n, :W * n].reshape(H, n, W, n).swapaxes(1, 2).reshape(H * W, n * n).all(1)
    med, sd = np.median(t, 1), t.std(1)
    bright = np.percentile(lab[valid][:, 0], 88)
    plant = (med[:, 1] < -6) & (med[:, 2] > 12)
    sky = med[:, 2] < -14
    keep = ok & (sd[:, 0] < 4.5) & (med[:, 0] > 0.45 * bright) & ~plant & ~sky
    if keep.sum() < 8:
        raise ValueError(f"{short}: only {keep.sum()} smooth tiles")
    m, ml = med[keep], np.median(tl, 1)[keep]
    pale = valid & (np.hypot(lab[..., 1], lab[..., 2]) < 15)
    lim = np.percentile(lab[..., 0][pale], 98.5)
    white = np.median(lin[pale & (lab[..., 0] >= lim)], axis=0)
    gain = K.WHITE / K.luminance(white)
    groups = cluster(m, ml, gain)
    road = cv2.imread(str(C.IMG / (C.key(VIEWS[view]["photo"]) + ".jpg")))
    rl = rgb2lab(road[int(.88 * len(road)):, :, ::-1] / 255.0).reshape(-1, 3)
    rl = rl[(np.hypot(rl[:, 1], rl[:, 2]) < 18) & (rl[:, 0] > 20) & (rl[:, 0] < 85)]
    white_lab = rgb2lab(K.to_srgb(white * gain)[None, None])[0, 0].round(1).tolist()
    return dict(id=short, style=style, photo=VIEWS[view]["photo"], colours=groups, tiles=int(keep.sum()), white=white_lab,
                road=np.median(rl, 0).round(1).tolist() if len(rl) > 2000 else None), bgr


def main(names):
    out, cells = [], []
    for s in names or [f[0] for f in M.FACADES] + list(MORE):
        try:
            r, im = sample(s)
        except ValueError as err:
            print(err)
            continue
        out.append(r)
        print(f"{s:7s}{r['style']:12s} tiles {r['tiles']:5d} white {r['white']} road {r['road']}", " ".join(f"{h} {q:.2f}" for h, q in r["colours"]), flush=True)
        k = min(290 / im.shape[1], 190 / im.shape[0])
        im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        c = np.full((250, 300, 3), 255, np.uint8)
        c[:im.shape[0], :im.shape[1]] = im
        for j, (h, q) in enumerate(r["colours"]):
            c[194:230, 4 + 72 * j:72 + 72 * j] = [int(h[p:p + 2], 16) for p in (5, 3, 1)]
            cv2.putText(c, f"{q:.2f}", (8 + 72 * j, 245), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 0, 0), 1, cv2.LINE_AA)
        cv2.putText(c, s, (4, 186), cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 0, 255), 1, cv2.LINE_AA)
        cells.append(c)
    for k in range(0, len(cells), 24):
        part = cells[k:k + 24]
        part += [np.full((250, 300, 3), 255, np.uint8)] * (-len(part) % 6)
        cv2.imwrite(str(C.HERE / "sheets" / f"plaster_{k // 24}.jpg"), np.concatenate([np.concatenate(part[i:i + 6], 1) for i in range(0, len(part), 6)], 0))
    if not names:
        (C.HERE / "plaster.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main(sys.argv[1:])
