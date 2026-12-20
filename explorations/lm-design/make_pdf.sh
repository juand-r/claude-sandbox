#!/bin/bash
# Render a markdown report in docs/ to PDF: pandoc -> standalone HTML -> Chromium (Playwright) print.
# Usage: ./make_pdf.sh docs/EXP1_report.md   (writes docs/EXP1_report.pdf)
set -euo pipefail
cd "$(dirname "$0")"
md="$1"; html="${md%.md}.html"; pdf="${md%.md}.pdf"
pandoc "$md" -s --metadata title="$(head -n 1 "$md" | sed 's/^# //')" --css=report.css -o "$html"
node -e "
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + require('path').resolve('$html'));
  await p.pdf({ path: '$pdf', format: 'A4', margin: { top: '18mm', bottom: '18mm', left: '16mm', right: '16mm' } });
  await b.close();
})();"
rm "$html"
echo "wrote $pdf"
