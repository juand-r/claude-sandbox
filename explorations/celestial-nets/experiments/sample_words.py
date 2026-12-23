"""Share of the words in each language model's sample (results/<run>/sample.txt, prompt
excluded) that occur in the training part of TinyShakespeare. A crude check of how often a
model invents non-words; one 600-character sample per model, so roughly 115 words each.

  python experiments/sample_words.py lm_softmax lm_grav_rv ...
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPT = "ROMEO:\n"


def main(names):
    text = (ROOT / "data" / "tinyshakespeare.txt").read_text()
    vocab = set(re.findall(r"[a-z]+", text[:int(0.9 * len(text))].lower()))   # training split only
    out = {}
    for name in names:
        p = ROOT / "results" / name / "sample.txt"
        if not p.exists():
            print(f"{name}: no sample.txt")
            continue
        words = re.findall(r"[a-z]+", p.read_text()[len(PROMPT):].lower())
        known = sum(w in vocab for w in words)
        out[name] = {"words": len(words), "known": known, "share_known": known / len(words)}
        print(f"{name}: {known}/{len(words)} words occur in the training text ({known / len(words):.1%})")
    (ROOT / "results" / "sample_words.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
