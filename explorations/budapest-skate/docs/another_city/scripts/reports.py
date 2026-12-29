"""Writes the final reports of a run of helpers as text files, one for each helper, so that they can be kept in git.

    python3 reports.py <folder of the run, with journal.jsonl> <out folder>

The folder is ~/.claude/projects/<project>/<session>/subagents/workflows/<run>/.
"""
import json
import sys
import textwrap
from pathlib import Path


def fold(text, first="", rest=""):
    return textwrap.fill(str(text), 200, initial_indent=first, subsequent_indent=rest, break_long_words=False, break_on_hyphens=False)


def lines(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k.upper().replace("_", " ")
            for x in v if isinstance(v, list) else [v]:
                if isinstance(x, dict):
                    for i, (a, b) in enumerate(x.items()):
                        yield fold(f"{a}: {json.dumps(b, ensure_ascii=False) if isinstance(b, (list, dict)) else b}", "  " if i else "- ", "  ")
                else:
                    yield fold(x, *(("- ", "  ") if isinstance(v, list) else ("", "")))
            yield ""
    else:
        yield str(value)


if len(sys.argv) != 3:
    sys.exit(__doc__)
run, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for k, line in enumerate(open(run / "journal.jsonl", encoding="utf8")):
    d = json.loads(line)
    if d.get("type") == "result":
        f = out / f"{d.get('label') or d.get('agentId') or k}.txt".replace(":", "_").replace("/", "_")
        f.write_text("\n".join(lines(d["result"])).rstrip() + "\n", encoding="utf8")
        print(f.name, f.stat().st_size, "bytes")
