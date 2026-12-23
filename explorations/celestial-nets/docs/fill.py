"""Put measured numbers into the report: replace {{run.key}} or {{run.key:format}} in a markdown
file with the value of key in results/<run>/final.json, and write the result.

  python docs/fill.py docs/report.md docs/build/report_filled.md

{{run/file.key}} reads results/<run>/<file>.json instead. Keys go deeper with dots, and a number
picks an item of a list: {{writer_main/step_check.rows.2.loss:.3f}}. Formats are Python format
specs (e.g. {{reader_main.test_acc:.2%}}). A missing run or key is an error, and so is a
%%PLACEHOLDER%% that is still in the text.
"""
import json
import re
import sys
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"
FIELD = re.compile(r"\{\{([\w-]+)(?:/([\w-]+))?\.([\w.-]+)(?::([^}]*))?\}\}")


def fill(text):
    cache = {}

    def value(match):
        run, file, key, spec = match.groups()
        path = RESULTS / run / f"{file or 'final'}.json"
        if path not in cache:
            cache[path] = json.loads(path.read_text())
        found = cache[path]
        for part in key.split("."):
            found = found[int(part) if isinstance(found, list) else part]
        return format(found, spec or "")

    text = FIELD.sub(value, text)
    left = re.findall(r"%%\w+%%|\{\{.*?\}\}", text)
    if left:
        raise ValueError(f"not filled in: {left}")
    return text


if __name__ == "__main__":
    source, target = map(Path, sys.argv[1:3])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(fill(source.read_text()))
