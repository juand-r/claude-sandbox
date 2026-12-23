"""Contact sheets for vetting detections: 12 coded places per sheet, each drawn twice.

Three kinds of place are mixed at random and never labelled: detections, recorded forts
that the detector also found (hidden positives), and random spots (hidden negatives).
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

import blind_images as B
import grid
from common import CELL, PRIVATE
from render import FONT

SIDE_M = 140
PANEL = 230           # pixels
COLS, ROWS = 3, 4
PAD = 8
HEAD = 20


def panel_pair(survey, e, n):
    """Tint and grey pictures of one spot, centred on the grid cell nearest to it."""
    left, top = CELL * round((e - SIDE_M / 2) / CELL), CELL * round((n + SIDE_M / 2) / CELL)
    out = []
    for style in ("tint", "grey"):
        im, m = B.relief(survey, left, top, SIDE_M, SIDE_M, style)
        im = np.where(m[..., None], im, B.BLANK) if im is not None else np.full((SIDE_M, SIDE_M, 3), B.BLANK)
        out.append(Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8")).resize((PANEL, PANEL), Image.LANCZOS))
    return out


def sheet(job):
    path, items = job
    w, h = 2 * PANEL + 2 + PAD, PANEL + HEAD + PAD
    im = Image.new("RGB", (COLS * w, ROWS * h), (255, 255, 255))
    d, f = ImageDraw.Draw(im), ImageFont.truetype(FONT, 14)
    for k, (code, s, e, n) in enumerate(items):
        x, y = (k % COLS) * w, (k // COLS) * h
        d.text((x + 4, y + 2), code, fill=0, font=f)
        a, b = panel_pair(s, e, n)
        im.paste(a, (x, y + HEAD)); im.paste(b, (x + PANEL + 2, y + HEAD))
    im.save(path, compress_level=4)
    return path.name


def build(items, out, raters, sheets_per_batch, instructions, seed=0, prefix="v"):
    """items: table with code, survey, E, N. Every rater gets the places in a different order."""
    jobs, batches = [], []
    per = COLS * ROWS
    for r in range(raters):
        o = items.iloc[np.random.default_rng(seed + r).permutation(len(items))]
        rows = list(zip(o.code, o.survey, o.E, o.N))
        sheets = [rows[i:i + per] for i in range(0, len(rows), per)]
        for b, part in enumerate(np.array_split(np.arange(len(sheets)), int(np.ceil(len(sheets) / sheets_per_batch)))):
            d = Path(out) / f"{prefix}{r + 1}_{b + 1}"
            d.mkdir(parents=True)
            (d / "instructions.md").write_text(instructions)
            jobs += [(d / f"sheet_{i + 1:03d}.png", sheets[i]) for i in part]
            batches.append({"folder": str(d), "rater": f"{prefix}{r + 1}", "sheets": len(part), "n": sum(len(sheets[i]) for i in part)})
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(sheet, jobs, chunksize=2))
    return batches
