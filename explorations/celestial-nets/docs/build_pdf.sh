#!/bin/bash
# Build docs/build/report.pdf from docs/report.md plus docs/runs.md (Appendix B, regenerated
# from results/ by experiments/summarize_runs.py). Needs pandoc and pdflatex.
set -euo pipefail
cd "$(dirname "$0")"
../.venv/bin/python ../experiments/summarize_runs.py > /dev/null
mkdir -p build
pandoc report.md runs.md -o build/report.pdf --pdf-engine=pdflatex \
  -V geometry:margin=1in -V fontsize=11pt -V fontfamily=mathpazo \
  -V colorlinks=true -V linkcolor=blue -V urlcolor=blue \
  --highlight-style=kate -H pdf_header.tex --resource-path=.   # kate: no italics
echo "wrote docs/build/report.pdf ($(pdfinfo build/report.pdf | awk '/Pages/ {print $2}') pages)"
