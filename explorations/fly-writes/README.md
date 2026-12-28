# fly-writes

The wiring diagram of an adult fruit fly's brain (FlyWire: 139,255 neurons; the 2.7
million neuron pairs joined by at least 5 synapses), used as a recurrent neural
network. Which neurons connect stays exactly as mapped, and every connection keeps a
fixed sign, taken from its neuron's predicted transmitter. Training sets only how strong each connection is (plus each neuron's bias and
leak, an input odour per character delivered to the olfactory receptor neurons, and a
readout from the descending neurons). It is trained on simple stories, arithmetic,
short Python functions and small logic puzzles, and tested on held-out problems (one in
ten, chosen by a hash of the problem; close relatives can appear in training, see the
report's methods).
Controls: the same brain with its wiring shuffled (keeping each neuron's numbers of inputs
and outputs; and a second shuffle that also keeps every neuron's distance from the input),
the brain with everything but the readout frozen, and an ordinary recurrent network (GRU)
of about the same size.

Status: in progress. See `PLAN.md` for the plan and schedule, `NOTES.md` for findings,
`docs/report.tex` for the report and `docs/prior_art.md` for related work.

## Setup

    uv venv .venv && uv pip install -r requirements.txt
    mkdir -p data/tinystories
    # FlyWire FAFB tables, release 783 (connections, classification, transmitters, cell types),
    # from the unmodified copy deposited by Betancourt et al. (Zenodo 23427197, CC BY 4.0), into data/
    for f in fafb_connections fafb_neurotransmitter_types fafb_classification fafb_cell_types; do
      curl -L -o data/$f.csv.gz "https://zenodo.org/api/records/23427197/files/$f.csv.gz/content"; done
    # TinyStories (GPT-4 version): the valid file, and the first 80 MB of the train file
    U=https://huggingface.co/datasets/roneneldan/TinyStories/resolve/main
    curl -L -o data/tinystories/valid.txt $U/TinyStoriesV2-GPT4-valid.txt
    curl -L -r 0-79999999 -o data/tinystories/train_head.txt $U/TinyStoriesV2-GPT4-train.txt
    # King James Bible (Project Gutenberg #10) for the first, frozen-brain experiment; run.py
    # reads Genesis and Exodus from it, at the path TEXT in run.py
    mkdir -p ../life-lm/train/data
    curl -o ../life-lm/train/data/pg10.txt https://www.gutenberg.org/cache/epub/10/pg10.txt
    g++ -O3 -march=native -fopenmp -shared -fPIC -o step.so step.cpp   # kernel of brain.py
    python build.py                       # signed connection matrix -> data/W.npz
    pytest -q test_model.py test_rewire.py

The kernels of the trained network (`flycore.cpp`) compile on first use (g++ with AVX-512
and OpenMP); `step.so`, the kernel of `brain.py`, is built by the g++ line above.
`brain.py` and `run.py` also supply the data loading and the shuffles to `train.py` and
`analysis.py`. Neuron positions (`positions.py`, from the 9.5 GB FlyWire synapse table)
are committed as `results/positions.npz`, so the page and the brain figure need no download.

## Files

| file | what |
|---|---|
| `build.py` | signed synapse-count matrix from the FlyWire tables |
| `flycore.cpp` | forward and backward ticks of the network (AVX-512, OpenMP) |
| `model.py` | `FlyNet`: parameters, training step (backpropagation through time), generation |
| `test_model.py` | gradient check against PyTorch autograd; state carry and reset |
| `tasks.py` | stories, arithmetic, code and logic documents; held-out split by hash |
| `evaluate.py` | bits per character, exact answers, code that runs, story samples |
| `train.py` | training loop, logging, checkpoints; `--wiring degree` for the shuffled brain, `--model gru` for the GRU, `--freeze` for the frozen brain |
| `gru.py` | the GRU control, same interface as FlyNet |
| `run.py`, `grid.sh`, `brain.py`, `probe.py`, `baselines.py` | the first, frozen-brain experiment (readout only, King James text) |
| `test_rewire.py` | the shuffles keep what they claim to keep (degrees, signs, distances) |
| `analysis.py` | analyses of checkpoints: per-document bits, bootstrap comparisons, activity, silencing, strength changes, graph distances, signs, held-out answers and their breakdown |
| `night8.sh`, `night9.sh` | the overnight driver (after `night6.sh` and `night7.sh`; `night9.sh` replaced `night8.sh` after the machine stopped on 23 December; see PLAN.md): controls, second seeds, the rest of the training, and the analyses of each model. `night.sh` started the fly's first 2,000 steps; `night2.sh` to `night5.sh` and `morning.sh` were replaced before they ran anything (see `runs/night.log`). The analyses no driver runs are in `by_hand.sh`: `./by_hand.sh before` (the fly at step 2,000, graph, signs, readout, latest-character) after the fly's first 2,000 steps (the first `train.py` line of `night.sh`, given in the report's appendix; do not run the rest of `night.sh`, which was replaced before it went further) and before `night8.sh`, and `./by_hand.sh after` once `night9.sh` has finished |
| `report_numbers.py`, `plots.py` | the report's numbers, tables and figures, from the logs and `results/` (a few numbers in the text, such as the method's table counts and the first experiment's letter baselines, come from the printed output of `build.py` and `baselines.py`, recorded in NOTES.md) |
| `export_web.py`, `web_results.py`, `web/` | the interactive page: the trained brain in the browser (`brain.js`, `worker.js`), its results; `web/test_brain.js`, `web/test_keys.py`, `web/test_page.js` check it |
| `positions.py` | neuron positions from the FlyWire synapse table (for the page) |
| `bench.py` | training speed |
| `diag/` | diagnosis of the failure: Adam census, Level 1 scoring, position control, regime check, the 300-step screens |
| `olfaction/` | the olfactory model on the FlyWire wiring (see `olfaction/README.md`) |

Run directories (`runs/`) hold `config.json`, `log.jsonl` (training), `eval.jsonl`
(held-out), `samples.txt` and checkpoints; checkpoints are not in git. Analyses write to
`results/analysis/`; the first experiment's results are copied from `results.jsonl` (its
live output) to `results/grid.jsonl`.

To rebuild the report: `python report_numbers.py && python plots.py`, then
`cd docs && pdflatex report && bibtex report && pdflatex report && pdflatex report`.
