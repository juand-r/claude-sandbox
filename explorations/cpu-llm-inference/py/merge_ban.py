"""Answers with one token forbidden: the original answers, with those that contained the token replaced by their reruns.
usage: merge_ban.py ORIGINAL.jsonl RERUN.jsonl TOKEN OUT.jsonl      Fails if a needed rerun is missing; originals without a rerun must not contain the token."""
import json, sys
orig, rerun, tok, out = [json.loads(l) for l in open(sys.argv[1])], {r["id"]: r for r in map(json.loads, open(sys.argv[2]))}, int(sys.argv[3]), sys.argv[4]
missing = [r["id"] for r in orig if tok in r["out"] and r["id"] not in rerun]
if missing: sys.exit(f"{len(missing)} answers contain the token and were not rerun")
with open(out, "w") as f:
    for r in orig: f.write(json.dumps(rerun[r["id"]] if tok in r["out"] else r) + "\n")
