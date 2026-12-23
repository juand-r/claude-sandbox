#!/bin/sh
# Numbers, charts and the PDF of the report. Needs build/ and results/.
set -e
cd "$(dirname "$0")/../.."
node docs/report/numbers.mjs
.venv/bin/python docs/report/figures.py
cd docs/report
for pass in 1 2; do                                            # the second pass knows the numbers of the sections
    pdflatex -interaction=nonstopmode -halt-on-error report.tex > ../../build/report.txt || { grep -A5 "^!" ../../build/report.txt; exit 1; }
done
rm -f report.out report.aux report.log                        # made by LaTeX
