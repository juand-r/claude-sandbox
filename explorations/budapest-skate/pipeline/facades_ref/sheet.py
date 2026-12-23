"""Contact sheets: numbered thumbnails on one page, to look at many photographs at once."""
from PIL import Image, ImageDraw, ImageFont

import commons as C

FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)


def sheet(items, out, cols=5, cell=(390, 300), first=0):
    """items: list of (picture path, label). Writes a JPEG of numbered cells, row by row."""
    w, h = cell
    rows = -(-len(items) // cols)
    page = Image.new("RGB", (cols * w, rows * h), "white")
    d = ImageDraw.Draw(page)
    for i, (path, label) in enumerate(items):
        x, y = (i % cols) * w, (i // cols) * h
        im = Image.open(path).convert("RGB")
        im.thumbnail((w - 4, h - 20), Image.LANCZOS)
        page.paste(im, (x + 2, y + 18))
        d.text((x + 3, y + 1), f"{i + first} {label}"[:w // 7], fill="black", font=FONT)
    out.parent.mkdir(parents=True, exist_ok=True)
    page.save(out, quality=88)
    return out


def sheet_of(names, out, width=C.THUMB, **kw):
    """Contact sheet of Commons files (downloads what is missing)."""
    items = []
    for n in names:
        p = C.fetch(n, width)
        if p is not None:
            items.append((p, n.removesuffix(".jpg").removesuffix(".JPG")))
    return sheet(items, out, **kw), [i[1] for i in items]
