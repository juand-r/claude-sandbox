"""Give every rater their own folders of coded pictures, in their own random order, with the instructions.

    python src/rater_batches.py IMAGES OUT RATERS PER_BATCH [PREFIX]

A folder holds nothing but pictures and instructions.md. Parts of one townland stay together.
"""
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

from common import ROOT


def instructions():
    """The text between the two rules in docs/rater_protocol.md."""
    return (ROOT / "docs" / "rater_protocol.md").read_text().split("\n---\n")[1].strip() + "\n"


def build(images, out, raters, per_batch, prefix="r"):
    files = sorted(Path(images).glob("*.png"))
    groups = {}
    for f in files:
        groups.setdefault(re.match(r"[A-Z]\d+", f.stem)[0], []).append(f)
    batches = []
    for r in range(raters):
        rng = np.random.default_rng(100 + r)
        order = [f for g in rng.permutation(sorted(groups)) for f in groups[g]]
        n = int(np.ceil(len(order) / per_batch))
        for b, part in enumerate(np.array_split(np.array(order, object), n)):
            d = Path(out) / f"{prefix}{r + 1}_{b + 1}"
            d.mkdir(parents=True)
            (d / "instructions.md").write_text(instructions())
            for i, f in enumerate(part):
                os.link(f, d / f"{i + 1:03d}_{f.name}")
            batches.append({"folder": str(d), "rater": f"{prefix}{r + 1}", "n": len(part)})
    return batches


if __name__ == "__main__":
    b = build(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), *sys.argv[5:6])
    print(json.dumps(b))
