"""Build web/index.html from the page parts in web/parts/ and the trained machines.

One HTML part and one script per section, so that each can be edited on its own. The data are
put in place of the markers /*..._JSON*/: the exports of the machines (experiments/
export_machine.py; the XOR machine is results/xor), the first test image of each digit, and
small digits for the section that learns in the browser. The numbers of the comparison tables come
from results/ through docs/fill.py.

  python web/build.py --reader reader_main --painter painter_main --writer writer_main
"""
import argparse
import base64
import html
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "docs")]
from fill import fill
from orrery.data import load_mnist

PARTS = ROOT / "web" / "parts"
HTML_PARTS = ["head", "xor", "reader", "painter", "writer", "learn", "numbers", "foot"]
SCRIPT_PARTS = ["flight", "common", "xor", "reader", "painter", "writer", "learn"]
TITLE = "Gravity reads, draws and writes"
SEARCH = ("An interactive page with machines that compute only by gravity. Moons fall through a handwritten digit and "
          "the highest swarm names it; heavy bodies fling stars into the shape of a digit, like a generative image "
          "model; the constellations of the last letters choose the next one, like a small language model. A demo "
          "shows them learning by flying backwards, a physical form of backpropagation. Orbits in 3-D, like a "
          "planetarium for neural networks.")
LEDE = ("Four machines whose only computation is Newton's law of gravitation. An input sets the starting state, the "
        "bodies fall freely for a fixed time, and the answer is read off where they end up. Their training also "
        "comes from gravity: every gradient was found by flying the system backwards.")
# the reader that learns in the browser: small digits, few moons
LEARN = {"side": 14, "moons": 6, "eps": 1.0, "dt": 0.1, "steps": 30, "lr": 0.1, "lr_log": 0.03, "batch": 32,
         "test_every": 640}
LEARN_TRAIN, LEARN_HELD = 2000, 500


def b64(a):
    return base64.b64encode(a.tobytes()).decode()


def small_digits(x, y):
    """The first LEARN_TRAIN and the last LEARN_HELD training images, averaged over 2 x 2 pixels, 4 bits each."""
    keep = np.r_[0:LEARN_TRAIN, len(x) - LEARN_HELD:len(x)]
    s = LEARN["side"]
    small = np.rint(x[keep].reshape(-1, s, 2, s, 2).mean((2, 4)) / 255 * 15).astype(np.uint8).reshape(len(keep), -1)
    return {**LEARN, "b64": b64(small[:, ::2] << 4 | small[:, 1::2]), "labels": b64(y[keep].astype(np.uint8))}


def table(caption, head, rows):
    cell = lambda i, x: f'<td{" class=n" if i else ""}>{html.escape(str(x))}</td>'
    body = "".join(f'<tr{" class=ours" if ours else ""}>' + "".join(cell(i, x) for i, x in enumerate(r)) + "</tr>"
                   for ours, *r in rows)
    top = "".join(f'<th{" class=n" if i else ""}>{h}</th>' for i, h in enumerate(head))
    return f'<div class="scroll"><table><caption>{caption}</caption><thead><tr>{top}</tr></thead><tbody>{body}</tbody></table></div>'


def main():
    p = argparse.ArgumentParser()
    for k in ("reader", "painter", "writer"):
        p.add_argument(f"--{k}", required=True, help="name of a run in the results directory")
    p.add_argument("--xor", default="xor")
    p.add_argument("--results", type=Path, default=ROOT / "results")
    p.add_argument("--no_tables", action="store_true", help="leave out the comparison tables (web/tables.json)")
    p.add_argument("--out", type=Path, default=ROOT / "web" / "index.html")
    args = p.parse_args()
    x, y, xte, yte = load_mnist("mnist")
    first = [int(np.flatnonzero(yte == c)[0]) for c in range(10)]
    data = {"LEARN": small_digits(x, y),
            "EXAMPLES": [{"label": c, "b64": b64(xte[i].astype(np.uint8))} for c, i in enumerate(first)]}
    for k in ("xor", "reader", "painter", "writer"):
        machine = json.loads((args.results / getattr(args, k) / "export.json").read_text())
        assert machine["machine"] == k, (k, machine["machine"])
        machine.pop("reference")
        data[k.upper()] = machine
    tables = [] if args.no_tables else json.loads(fill((ROOT / "web" / "tables.json").read_text()))
    page = "".join((PARTS / f"{n}.html").read_text() for n in HTML_PARTS)
    page = page.replace("%%TABLES%%", "".join(table(**t) for t in tables))
    page = page.replace("%%TITLE%%", TITLE).replace("%%SEARCH%%", html.escape(SEARCH)).replace("%%LEDE%%", html.escape(LEDE, quote=False))
    for n in SCRIPT_PARTS:
        page += f"<script>\n{(PARTS / (n + '.js')).read_text()}</script>\n"
    page += "</body>\n</html>\n"
    for k, v in data.items():
        marker = f"/*{k}_JSON*/"
        assert page.count(marker) == 1, (marker, page.count(marker))
        page = page.replace(marker, json.dumps(v, separators=(",", ":")))
    assert "%%" not in page and "_JSON*/" not in page
    args.out.write_text(page)
    print(f"{args.out}: {len(page.encode()) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
