"""Colour groups of further houses whose fronts were not rectified: the middle of the 960 px picture instead of a measured wall area.

Takes the houses of labels.py with the colour letters that plaster.py has too few of, prints the four largest colour groups and draws a
sheet, from which the group that is the wall is chosen by eye (table WALLS in palettes.py).

usage: plaster_more.py      writes plaster_more.json and sheets/plaster_more_<k>.jpg
"""
import json

import cv2
import numpy as np
from skimage.color import rgb2lab

import colours as K
import commons as C
import labels as L
import plaster as P

WANTED = dict(P=9, R=9, N=6, U=5, O=9, Y=9, K=9, L=4, T=7, D=6, B=8, C=8, W=6, G=6)
TILE = 14        # pixels


def groups(bgr):
    """Largest groups of smooth tiles in the middle of the picture, scaled so that the pale trim has the albedo of white paint."""
    h, w = bgr.shape[:2]
    a = bgr[int(.12 * h):int(.68 * h), int(.18 * w):int(.82 * w), ::-1] / 255.0
    lab, lin = rgb2lab(a), K.to_linear(a)
    H, W = a.shape[0] // TILE, a.shape[1] // TILE
    cut = lambda x: x[:H * TILE, :W * TILE].reshape(H, TILE, W, TILE, 3).swapaxes(1, 2).reshape(H * W, -1, 3)
    t, tl = cut(lab), cut(lin)
    med, sd = np.median(t, 1), t.std(1)
    sky = (med[:, 2] < -9) | ((med[:, 0] > 93) & (np.abs(med[:, 2]) < 6))
    plant = (med[:, 1] < -6) & (med[:, 2] > 12)
    keep = (sd[:, 0] < 6) & (med[:, 0] > 28) & ~sky & ~plant
    m, ml = med[keep], np.median(tl, 1)[keep]
    pale = (np.hypot(lab[..., 1], lab[..., 2]) < 14) & (lab[..., 0] < 99)
    lim = np.percentile(lab[..., 0][pale], 97)
    white = np.median(lin[pale & (lab[..., 0] >= lim)], axis=0)
    gain = K.WHITE / K.luminance(white)
    return P.cluster(m, ml, gain), white * gain


def main():
    rows, left, out, cells = L.rows(), dict(WANTED), [], []
    for r in rows:
        c = r["label"][-1]
        if r["label"] == "x" or left.get(c, 0) <= 0 or r["label"][0] in "ol":
            continue
        path = C.fetch(r["photo"], 960)
        if path is None:
            continue
        im = cv2.imread(str(path))
        g, white = groups(im)
        if len(g) == 0:
            continue
        left[c] -= 1
        out.append(dict(id=f"m{len(out)}", label=r["label"], cat=r["cat"], osm=r["osm"], photo=r["photo"], colours=g,
                        white=rgb2lab(K.to_srgb(white)[None, None])[0, 0].round(1).tolist()))
        print(out[-1]["id"], r["label"], r["cat"][:40], out[-1]["white"], " ".join(f"{h} {q:.2f}" for h, q in g), flush=True)
        k = min(216 / im.shape[1], 190 / im.shape[0])
        im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        cell = np.full((236, 220, 3), 255, np.uint8)
        cell[:im.shape[0], :im.shape[1]] = im
        for j, (h, q) in enumerate(g):
            cell[194:222, 2 + 54 * j:52 + 54 * j] = [int(h[p:p + 2], 16) for p in (5, 3, 1)]
        cv2.putText(cell, f"{out[-1]['id']} {r['label']}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 255), 1, cv2.LINE_AA)
        cells.append(cell)
    (C.HERE / "plaster_more.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
    for k in range(0, len(cells), 56):
        part = cells[k:k + 56]
        part += [np.full_like(cells[0], 255)] * (-len(part) % 8)
        cv2.imwrite(str(C.HERE / "sheets" / f"plaster_more_{k // 56}.jpg"), np.concatenate([np.concatenate(part[i:i + 8], 1) for i in range(0, len(part), 8)], 0))


if __name__ == "__main__":
    main()
