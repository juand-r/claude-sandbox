#!/usr/bin/env bash
# Train the four folds side by side, one core each, then score each held-out quarter of the country.
set -euo pipefail
cd "$(dirname "$0")/.."
for f in 0 1 2 3; do ./venv/bin/python src/detector.py train $f 1 > data/detector/train$f.log 2>&1 & done
wait
for f in 0 1 2 3; do ./venv/bin/python src/detector.py scan $f 1 > data/detector/scan$f.log 2>&1 & done
wait
tail -n 2 data/detector/train?.log data/detector/scan?.log
