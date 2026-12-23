"""Put measured numbers into the report: replace {{run.key}} or {{run.key:format}} in a markdown
file with the value of key in results/<run>/final.json, and write the result.

  python docs/fill.py docs/report.md docs/build/report_filled.md

Formats are Python format specs (e.g. {{reader_main.test_acc:.2%}}, {{writer_main.val_loss:.3f}},
{{reader_main.params:,}}). A missing run or key is an error, so no number is left unfilled.
"""
import json
import re
import sys
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"
FIELD = re.compile(r"\{\{([A-Za-z0-9_\-]+)\.([A-Za-z0-9_]+)(?::([^}]*))?\}\}")


def fill(text):
    cache = {}

    def value(match):
        run, key, spec = match.groups()
        if run not in cache:
            path = RESULTS / run / "final.json"
            if not path.exists():
                raise FileNotFoundError(f"{path} (needed for {match.group(0)})")
            cache[run] = json.loads(path.read_text())
        if key not in cache[run]:
            raise KeyError(f"{key} is not in {run}/final.json (needed for {match.group(0)})")
        return format(cache[run][key], spec or "")

    return FIELD.sub(value, text)


if __name__ == "__main__":
    source, target = map(Path, sys.argv[1:3])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(fill(source.read_text()))
