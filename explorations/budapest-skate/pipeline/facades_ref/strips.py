"""Strips of the measured facades, storey by storey, all at the same scale, to compare window types and ornament.

usage: strips.py style [width in m]      writes sheets/strips_<style>.jpg (one row for each facade, storeys from left to right)
"""
import json
import sys

import cv2
import numpy as np

import commons as C
import measures as M
import plaster as P
import rectify as R

SCALE = 62       # pixels for one metre


def main(style, width=5.6):
    rows = []
    for f in M.FACADES:
        if f[1] != style:
            continue
        view, _, d, (u0, v0, u1, v1) = P.area(f[0])
        fac = R.Facade(P.VIEWS[view]["photo"])
        mid = (u0 + u1) / 2 + (0.25 * f[8] if f[8] else 0)
        up = [r for r in f[9] if r[0] != "g"][:4]
        cells = []
        for s, sill, head, _ in up:
            x0, x1 = mid - width / 2 / d, mid + width / 2 / d
            y0, y1 = head - 1.25 / d, sill + 0.95 / d
            im = fac.warp(x0, y0, x1, y1, SCALE * d)
            h = int((2.2 + 2.6) * SCALE)
            c = np.full((h, int(width * SCALE) + 6, 3), 255, np.uint8)
            c[:min(h, im.shape[0]), :im.shape[1]] = im[:h, :im.shape[1]]
            cv2.putText(c, f"{f[0]} {s}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 255), 1, cv2.LINE_AA)
            cells.append(c)
        while len(cells) < 4:
            cells.append(np.full_like(cells[0], 255))
        rows.append(np.concatenate(cells, 1))
    half = -(-len(rows) // 2)
    for k, part in enumerate((rows[:half], rows[half:])):
        cv2.imwrite(str(C.HERE / "sheets" / f"strips_{style}_{k}.jpg"), np.concatenate(part, 0), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == "__main__":
    main(sys.argv[1], *map(float, sys.argv[2:]))
