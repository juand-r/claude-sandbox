"""Test folder with new near files for a few regions, everything else as links to web/data.
    python near_test.py <folder> rx,rn ..."""
import sys
from pathlib import Path

import common
import container
import pack
import packlib as P

out = Path(sys.argv[1]) / "city"
out.mkdir(parents=True, exist_ok=True)
for f in common.DATA.iterdir():
    if f.name != "city" and not (out.parent / f.name).exists():
        (out.parent / f.name).symlink_to(f)
for f in (common.DATA / "city").iterdir():
    if not (out / f.name).exists():
        (out / f.name).symlink_to(f)
parts = sorted(d.name for d in P.PACK.iterdir() if d.is_dir() and d.name in pack.NEAR)
for a in sys.argv[2:]:
    rx, rn = map(int, a.split(","))
    f = out / f"n_{rx}_{rn}.bin"
    f.unlink(missing_ok=True)
    size, _ = container.write(f, *pack.join(parts, rx, rn))
    print(f"{f}: {size / 1024:.0f} KB, parts {', '.join(parts)}")
