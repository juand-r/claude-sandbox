# life-lm: a language model that runs in Conway's Game of Life

A trained character-level language model, compiled into a single Game of Life pattern (rule B3/S23,
nothing else). The model is a recurrent network of 128 binary threshold units with ternary weights
(exactly 64 nonzero per unit), trained on story openings from TinyStories. The pattern has 282,224 live
cells in a 40,998 x 39,343 box. Every signal is a glider; each unit is a block of still-life circuitry
(splitter, Snarks, a 6-stage semi-Snark counter, a bistable switch); weights are gliders in one loop per
unit, thresholds are counter presets. The pattern writes 6 texts side by side; each gets one character per
network step, which takes 362,940 generations.

Status (2026-12-23): complete and verified.
- A run of 109.2 million generations after assembly decoded 3,610 bus frames from the pattern; every one
  equals the exact integer model, and the 1,801 characters written equal the model's own greedy output.
- Three simulators agree where we compared them: lifelib (HashLife, used for everything), our dense C++
  stepper (the N = 8 machine, 79,350 generations) and Golly's bgolly (the saved N = 64 and N = 128 pattern
  files after 1,000,000 generations; N = 64 also after 100,000).
- The language model is weak (46.5% next-character accuracy under teacher forcing; free-running text turns
  into letter salad and then repeats).

The full write-up is `docs/paper/main.pdf`.

## Files
- `data/out/run128/machine.rle.gz`: the pattern (the machine at generation 393,106 of its assembly). Unpack
  it and open it in Golly or any Life program that reads RLE.
- `data/out/run128/text.jsonl`: every character decoded from the pattern, with its generation and the result
  of the check against the exact model. `meta.json`: geometry and timing.
- `data/out/run128/timelapse.mp4`: the whole machine over the 109.2 million generations of the run, with the
  text it writes.
- `data/out/closeup/closeup.mp4`: one unit at the cell level, counting and firing.
- `docs/paper/`: the report (LaTeX source, figures, PDF). `docs/SOURCES.md`: every cited fact, checked, with
  its URL, and the search for earlier work.
- `web/site/index.html`, `web/counter.js`, `web/counter.json`: the viewer page and its counter demo (a real
  six-stage semi-Snark counter run cell by cell in the browser; `src/demo_export.py` writes counter.json).
  To view it locally, put these three files, the two videos and the two posters (`web/site/*.jpg`) in one
  folder and serve it (`python3 -m http.server`); it is also a claude.ai artifact (see docs/PLAN.md).
- Logs of the checks: `data/out/machine_checks.log` (random networks), `data/out/golly64/log.txt` and
  `data/out/golly128/log_run1.txt` (Golly), `data/out/run128.log` (the language-model run).
- `docs/ARCHITECTURE.md`: the machine design. `docs/TRAINING.md`: the model and its training.
  `NOTES.md`: findings, constraints and bugs. `docs/PLAN.md`: the plan with check-offs.

## Code
- `src/lifekit.cpp`, `src/lifekit.py`: dense B3/S23 stepper and pattern helpers (RLE parser, glider finder).
- `src/parts.py`, `src/circuit.py`: glider trajectories and the parts (Snark, splitter, CC semi-Snark,
  bistable switch, eater), placed and measured by simulation.
- `src/unit.py`, `src/machine.py`: one unit (read tap, ROM loop, AND crossing, counter, latch, clock path)
  and the machine geometry (write leg with hairpins, translations per unit).
- `src/compiler.py`: integer model -> pattern (timing, return path, layout checks, assembly), and the decoder.
- `src/hl.py`: lifelib wrapper. `src/run_lm.py`: compile, assemble, run, check every frame, write the text.
- `src/lm.py`: loads an exported model; `src/exact_model.py`: the training code's exact integer model.
- `src/train_bin*.py`: training (see `docs/TRAINING.md`). `src/prep_text.py`: corpus preparation.
- `src/render.py`, `src/timelapse.py`, `src/closeup.py`, `src/figures.py`: pictures and videos.

## Tests
- `tests/unit_check.py`, `tests/write_check.py`, `tests/clock_window.py`: parts of the machine.
- `tests/machine_check.py`: whole machines with random networks, every frame against the exact model.
- `tests/engine_check.py`: dense stepper vs lifelib, cell for cell (N = 8 machine).
- `tests/golly_check.py`: bgolly vs lifelib on a saved machine.rle, plus frames decoded from Golly's result.
- `tests/assembly_check.py`: grouped vs plain assembly. `tests/lm_check.py`: model loader vs the export.
- `tests/demo_check.js` (node): the page's counter demo against the same counter run by the dense stepper
  (`src/demo_export.py`), at 19 checkpoints.

## Setup
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    g++ -O3 -march=native -shared -fPIC -o src/liblifekit.so src/lifekit.cpp
    # optional, for tests/golly_check.py: Golly's command-line program bgolly (Debian/Ubuntu package golly)

## Run
    .venv/bin/python src/run_lm.py --model data/runs/best_N128_F64 --steps 300 --out data/out/run128 --images
    .venv/bin/python tests/golly_check.py data/out/run128 1000000
    .venv/bin/python src/timelapse.py data/out/run128
    .venv/bin/python src/closeup.py --model data/runs/best_N128_F64 --unit 64 --out data/out/closeup

The N = 128 run needs about 6 GB of memory (set `LIFE_MEMORY_MB` to change lifelib's limit); do not run two
N = 128 simulations at once in 16 GB. Assembly takes about 3 minutes; the run of 109.2 million generations
about 18 minutes on one core.
