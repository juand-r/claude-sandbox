"""What has to be uploaded.   python3 pub.py <release folder> <manifest of the published version or none>  -> writes <release>.up.json: {"remove": [...], "batches": [[{as, path}, ...], ...]}
python3 pub.py <release folder> --batch N   prints the arguments "files" of batch N (and "remove" for the first)
python3 pub.py <release folder> --done <manifest>   notes the release as published"""
import hashlib, json, os, sys
rel = sys.argv[1].rstrip("/")
def sums():
    out = {}
    for d, _, fs in os.walk(rel):
        for f in fs:
            p = os.path.join(d, f); out[os.path.relpath(p, rel)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out
if sys.argv[2] == "--batch":
    u = json.load(open(rel + ".up.json")); n = int(sys.argv[3]); print(json.dumps({"files": u["batches"][n], **({"remove": u["remove"]} if n == 0 and u["remove"] else {})}, separators=(",", ":")))
elif sys.argv[2] == "--done":
    json.dump(sums(), open(sys.argv[3], "w")); print("noted")
else:
    now, old = sums(), json.load(open(sys.argv[2])) if sys.argv[2] != "none" else {}
    new = sorted((p for p in now if old.get(p) != now[p]), key=lambda p: (p.startswith("data"), p)); batches, size = [[]], 0
    for p in new:
        n = os.path.getsize(f"{rel}/{p}")
        if len(batches[-1]) >= 110 or size + n > 60 * 2 ** 20: batches.append([]); size = 0
        batches[-1].append({"as": p, "path": f"{rel}/{p}"}); size += n
    json.dump({"remove": sorted(set(old) - set(now)), "batches": batches}, open(rel + ".up.json", "w")); print(len(now), "files,", len(new), "to send in", len(batches), "batches,", len(set(old) - set(now)), "to remove")
