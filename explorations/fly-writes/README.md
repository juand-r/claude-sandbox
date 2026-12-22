# fly-writes

Can the wiring of a fruit fly's brain, left exactly as published, support written
language? Letters go in as odours; only a linear readout is trained. Scrambled
brains are the controls. Work in progress: see `PLAN.md`.

Data (not in git): the four `fafb_*.csv.gz` files of Zenodo record 23427197 go in
`data/`. The text is Project Gutenberg #10 (Genesis and Exodus); its path is `TEXT`
in `run.py`.

    g++ -O3 -march=native -fopenmp -shared -fPIC -o step.so step.cpp
    python build.py; python baselines.py; ./grid.sh
