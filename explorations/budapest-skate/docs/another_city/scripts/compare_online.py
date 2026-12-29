"""Is the published version the same as the release?   python3 compare_online.py <release folder> <file with the answer of list_files>"""
import hashlib, json, os, sys
rel, answer = sys.argv[1].rstrip("/"), open(sys.argv[2]).read()
listed, _ = json.JSONDecoder().raw_decode(answer[answer.index("{"):])
online, local = {f["path"]: (f["size"], f["sha256"]) for f in listed["files"]}, {}
for folder, _, names in os.walk(rel):
    for n in names:
        p = os.path.join(folder, n); b = open(p, "rb").read(); local[os.path.relpath(p, rel)] = (len(b), hashlib.sha256(b).hexdigest())
missing, extra, other = sorted(set(local) - set(online)), sorted(set(online) - set(local)), sorted(p for p in set(local) & set(online) if local[p] != online[p])
print(len(local), "files here,", len(online), "online; missing", missing[:20], "extra", extra[:20], "different", other[:20])
print("OK" if not (missing or extra or other) else "DIFFERENT")
