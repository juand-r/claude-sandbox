"""What a helper did last, when it is silent and you wonder whether it still works.

    python3 last_words.py <log of the helper: agent-....jsonl> [how many] [characters of each]

The logs lie beside the log of the session: ~/.claude/projects/<project>/<session>/subagents/ (helpers of a run in workflows/<run>/).  Reads only the last 3 MB.
"""
import json
import os
import sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
path, n, wide = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6, int(sys.argv[3]) if len(sys.argv) > 3 else 420
size, out = os.path.getsize(path), []
with open(path, "rb") as f:
    f.seek(max(0, size - 3_000_000))
    lines = f.read().decode("utf8", "replace").split("\n")
for line in lines[1:] if size > 3_000_000 else lines:
    if not line.startswith("{"):
        continue
    d = json.loads(line)
    content = d.get("message", {}).get("content")
    if d.get("type") != "assistant" or not isinstance(content, list):
        continue
    for c in content:
        if c.get("type") == "text" and c["text"].strip():
            out.append((d.get("timestamp", "")[11:19], "SAYS", c["text"]))
        elif c.get("type") == "tool_use":
            out.append((d.get("timestamp", "")[11:19], c["name"], c["input"].get("description") or c["input"].get("summary") or json.dumps(c["input"])))
for when, what, text in out[-n:]:
    print(when, what, " ".join(text.split())[:wide])
