# fly-writes

Can the wiring of a fruit fly's brain, left exactly as published, support written
language? Letters go in as odours; only a linear readout is trained. Scrambled
brains are the controls. Work in progress: see `PLAN.md`.

Data (not in git): the four `fafb_*.csv.gz` files of Zenodo record 23427197 go in
`data/`. The text is Genesis and Exodus from Project Gutenberg #10 (King James
Bible), also not in git; `TEXT` in `run.py` expects it here:

    mkdir -p ../life-lm/train/data
    curl -o ../life-lm/train/data/pg10.txt https://www.gutenberg.org/cache/epub/10/pg10.txt

Then:

    g++ -O3 -march=native -fopenmp -shared -fPIC -o step.so step.cpp
    python build.py; python baselines.py; ./grid.sh
