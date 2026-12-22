#!/bin/sh
# NAME.md -> NAME.tex -> NAME.pdf. usage: build.sh [NAME ...], default: report HANDOFF
# (needs pandoc and a LaTeX installation: texlive-latex-recommended, -latex-extra, -fonts-recommended, lmodern)
set -e
cd "$(dirname "$0")"
for n in ${@:-report HANDOFF}; do
  pandoc $n.md -s -o $n.tex -V documentclass=article -V geometry:margin=2.6cm -V fontsize=11pt -V colorlinks=true -V linkcolor=black -V urlcolor=blue \
    -V header-includes='\usepackage{microtype}\usepackage{float}\floatplacement{figure}{H}\usepackage[font=small,labelfont=bf]{caption}\setlength{\parskip}{6pt}\usepackage{etoolbox,needspace}\BeforeBeginEnvironment{longtable}{\Needspace*{15\baselineskip}}\sloppy'
  pdflatex -interaction=nonstopmode -halt-on-error $n.tex > /dev/null
  pdflatex -interaction=nonstopmode -halt-on-error $n.tex > /dev/null
  rm -f $n.aux $n.log $n.out
done
