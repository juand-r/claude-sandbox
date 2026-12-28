"""get.py <key> <width> <title> ...: loads pictures of Commons into /home/user/budapest-raw/ref/known/<key>/ and notes title, maker, licence, date in list.tsv there.  For looking only."""
import re, sys, time
from pathlib import Path
P = "/home/user/claude-sandbox/.claude/worktrees/wf_662a60c9-bd3-2/explorations/budapest-skate/pipeline"
sys.path[:0] = [P, P + "/facades_ref"]
import commons, requests
key, width, titles = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
D = Path("/home/user/budapest-raw/ref/known") / key
D.mkdir(parents=True, exist_ok=True)
L = D / "list.tsv"
have = dict(l.split("\t")[:2] for l in L.read_text(encoding="utf8").splitlines()) if L.exists() else {}
for t in titles:
    if t in have and (D / have[t]).exists():
        print("have", have[t], t); continue
    n = f"{len(have) + 1:02d}_" + re.sub(r"[^A-Za-z0-9]+", "_", t.rsplit(".", 1)[0])[:44] + ".jpg"
    data = None
    for w in (width, 1280, 960, 500):
        if w > width: continue
        try:
            data = commons._get(commons.thumb_url(t, w), "img").content; break
        except requests.HTTPError as e:
            print("  ", w, e.response.status_code)
    if data is None:
        data = commons._get(commons.original_url(t), "img").content
    (D / n).write_bytes(data)
    i = commons.info(t)
    have[t] = n
    with open(L, "a", encoding="utf8") as f:
        f.write("\t".join(str(x) for x in (t, n, i["date"], i["author"], i["licence"], i["lat"], i["lon"])) + "\n")
    print(n, "|", i["date"], "|", i["author"], "|", i["licence"], "|", t)
