"""Did blind raters and readers open anything besides their own folder? Lists every tool call that did.

    python src/audit_agents.py RUN_ID [RUN_ID ...]
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from ratings import journal_of

QUIET = {"StructuredOutput", "ToolSearch"}


def calls(transcript):
    """(tool name, input) of every tool call in one agent's transcript."""
    for line in open(transcript):
        c = json.loads(line).get("message", {}).get("content")
        for x in c if isinstance(c, list) else []:
            if x.get("type") == "tool_use":
                yield x["name"], x["input"]


def outside(tool, args, folder):
    """True if the call touches anything but the agent's folder."""
    if tool in QUIET:
        return False
    text = json.dumps(args)
    paths = re.findall(r"(?<![\w.])/[\w./-]+", text)
    return tool not in ("Read", "Glob", "Bash") or not paths or any(not p.startswith(folder) for p in paths if p != "/dev/null") \
        or bool(re.search(r"python|curl|wget|\.\.", text))


def main(runs):
    seen, bad = Counter(), []
    for run in runs:
        j = journal_of(run)
        for line in open(j):
            r = json.loads(line)
            if r["type"] != "started":
                continue
            f = j.parent / f"agent-{r['agentId']}.jsonl"
            prompt = f.open().readline()
            folder = re.search(r"/tmp/[\w./-]+?/(?:blind|vet|sheets|calib)\w*/\w+", prompt)
            folder = folder[0] if folder else "/nowhere"
            for tool, args in calls(f):
                seen[tool] += 1
                if outside(tool, args, folder):
                    bad.append((run, r["label"], tool, json.dumps(args)[:300]))
    print("tool calls:", dict(seen))
    print(len(bad), "calls to look at")
    for b in bad:
        print("  ", *b)


if __name__ == "__main__":
    main(sys.argv[1:])
