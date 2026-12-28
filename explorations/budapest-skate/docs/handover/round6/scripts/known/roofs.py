"""roofs.py <id> <size m> <out.png>: the aerial photograph of 2016 with the outlines of the map (run inside pipeline/)."""
import subprocess, sys
import numpy as np, shapely
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/user/claude-sandbox/.claude/worktrees/wf_662a60c9-bd3-2/explorations/budapest-skate/pipeline")
from kit.site import _osm
ident, size, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
b, _ = _osm()
g = next(x["geom"] for x in b if x["id"] == ident); c = g.centroid
subprocess.run([sys.executable, "ortho.py", "view", str(c.x), str(-c.y), str(size), out], check=True, stdout=subprocess.DEVNULL)
im = Image.open(out).convert("RGB"); h = im.height; im = im.crop((0, 0, h, h)).resize((1000, 1000)); d = ImageDraw.Draw(im); q = 1000 / size
for x in b:
    if x["geom"].distance(c) < size:
        for p in shapely.get_parts(x["geom"]):
            for r in [p.exterior, *p.interiors]:
                d.line([((e - c.x) * q + 500, 500 - (n - c.y) * q) for e, n in np.asarray(r.coords)], fill=(255, 40, 40) if x["id"] == ident else (255, 255, 0), width=2)
im.save(out); print(out, "centre", round(c.x, 1), round(c.y, 1))
