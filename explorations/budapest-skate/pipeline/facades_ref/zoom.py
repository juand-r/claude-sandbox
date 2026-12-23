"""Enlarged pieces of a rectified facade in metres, for reading depths off the visible window reveals.

usage: zoom.py <out> <short>:<D>:<u>,<v>:<width m>x<height m> ...     (u, v = centre of the piece)

The grid lines are 0.1 m apart, the strong ones 0.5 m.
"""
import json
import sys

import cv2
import numpy as np

import commons as C
import rectify as R
import view as V


def piece(short, d, u, v, w, h, ppm=170):
    note = json.loads((V.VIEWS / "views.json").read_text())[short]
    f = R.Facade(note["photo"])
    u0, v0, u1, v1 = u - w / 2 / d, v - h / 2 / d, u + w / 2 / d, v + h / 2 / d
    im = f.warp(u0, v0, u1, v1, ppm * d)
    im = R.grid(im, 0, 0, ppm, 0.1, label=5)
    cv2.putText(im, f"{short} u {u:.3f} v {v:.3f}", (30, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(im, f"{short} u {u:.3f} v {v:.3f}", (30, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    return im


def main():
    out, ims = sys.argv[1], []
    for a in sys.argv[2:]:
        short, d, at, size = a.split(":")
        ims.append(piece(short, float(d), *map(float, at.split(",")), *map(float, size.split("x"))))
    h = max(i.shape[0] for i in ims)
    ims = [np.pad(i, ((0, h - i.shape[0]), (0, 6), (0, 0)), constant_values=255) for i in ims]
    cv2.imwrite(out, np.concatenate(ims, 1), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == "__main__":
    main()
