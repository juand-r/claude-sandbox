#!/usr/bin/env bash
# Score each quarter of the country with the network that never saw it. Resumable: run again after a stop.
set -euo pipefail
cd "$(dirname "$0")/.."
for f in 0 1 2 3; do ./venv/bin/python src/detector.py scan $f 1 >> data/detector/scan$f.log 2>&1 & done
wait
tail -qn 1 data/detector/scan?.log
