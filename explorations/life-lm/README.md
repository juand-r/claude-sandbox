# life-lm: a language model that runs in Conway's Game of Life

A trained character-level language model, compiled into a single Game of Life pattern (rule B3/S23). The
model is a recurrent network of 128 binary threshold units with weights -1, 0 or +1 (exactly 64 nonzero per
unit), trained on story openings from TinyStories. The pattern has 282,224 live cells in a 40,998 x 39,343
box. Every signal is a glider. Each unit is a circuit of still lifes: splitters, Snarks, a 6-stage counter of
semi-Snarks, and a bistable switch as a one-bit latch. The weights are gliders in one loop per unit, and the
thresholds are the starting values of the counters. The pattern runs 6 computations side by side, each from
the network's state after its own prompt; each writes one character per network step, which takes 362,940
generations.

Two steps happen outside the pattern: the states after the prompts are computed on an ordinary computer, and
the decoder that reads the bus takes the majority of the 5 copies of each character bit.

Status (2026-12-23): complete and verified.
- In a run of 109.2 million generations after assembly we checked bus frames 3 to 3,612, 3,610 in all. Every
  one carries the state of the integer model (the network computed on an ordinary computer) or its complement,
  and the 1,801 characters equal the model's own output.
- The check can fail: leaving out any one of the 161 gliders of the N = 8 machine makes it fail
  (`tests/fault_check.py`).
- Two other simulators agree with lifelib (HashLife, used for the long run) where we compared them: our dense
  C++ stepper on the N = 8 machine over 79,350 generations, and Golly's bgolly on the saved N = 64 and N = 128
  pattern files after 1,000,000 generations (N = 64 also after 100,000).
- The language model is weak. It predicts 46.5% of characters under teacher forcing, less than a table of the
  most frequent next character after the last two characters (55.9%). When it runs on its own output, the text
  breaks down into letters and word fragments and then repeats.

The full write-up is `docs/paper/main.pdf`.

## Try it in Golly
`golly/b14/` holds the machine and a Golly script that reads its text as it runs:
1. Open `golly/b14/machine.rle` in Golly (tested with Golly 3.3) and leave it at generation 0.
2. Run `golly/b14/life_lm.lua` (File > Run Script). It asks how many characters each of the 6 stories should
   get, then runs the pattern with HashLife. After every 65,536 generations it reads the bus, checks every frame
   against the network (which it computes itself from `machine_data.lua`), and stops with an error if one
   differs. The stories appear in the status bar and in `golly_text.txt` next to the pattern.

In our test Golly managed about 2,500 generations per second, so each character takes about two and a half
minutes; all 6 stories advance together. To make such a folder for another trained model:

    .venv/bin/python src/make_golly.py data/runs/MODEL.npz golly/NAME

The compiler builds only networks of the machine's form: every unit is on or off; weights are -1, 0 or +1;
every unit has exactly F nonzero weights, with F = 8, 32 or 64; a unit turns on when its weighted sum reaches
its threshold; all units update at once; N is a multiple of 4; and the first 5R units hold R copies of the
5-bit code of the current character. `make_golly.py` names every rule a model breaks.
`tests/golly_reader_check.py` runs the script in Golly under a virtual display.

## Files
- `data/out/run128/machine.rle.gz`: the pattern (the machine at generation 393,106 of its assembly). Unpack
  it and open it in Golly or any Life program that reads RLE.
- `data/out/run128/text.jsonl`: every character decoded from the pattern, with its generation and the result
  of the check against the integer model. `meta.json`: geometry and timing.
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
- `src/unit.py`, `src/machine.py`: one unit (read splitter, ROM loop, ROM crossing, counter, latch,
  clock path) and the machine geometry (write leg with hairpins, translations per unit).
- `src/compiler.py`: integer model -> pattern (timing, return path, layout checks, assembly), and the decoder.
- `src/hl.py`: lifelib wrapper. `src/run_lm.py`: compile, assemble, run, check every frame, write the text.
- `src/lm.py`: loads an exported model; `src/exact_model.py`: the training code's implementation of the integer model.
- `src/train_bin*.py`: training (see `docs/TRAINING.md`). `src/prep_text.py`: corpus preparation.
- `src/render.py`, `src/timelapse.py`, `src/closeup.py`, `src/figures.py`: pictures and videos.

## Tests
- `tests/unit_check.py`, `tests/write_check.py`, `tests/clock_window.py`: parts of the machine.
- `tests/machine_check.py`: whole machines with random networks, every frame against the integer model.
- `tests/fault_check.py`: can the frame check fail? Leaves out each of the 161 gliders of the N = 8 machine in turn
  (weights, boot frames, bus source, clock); every fault must be noticed. Log: `data/out/fault_check.log`.
- `tests/decoder_check.py`: removes, swaps or shifts single gliders on the output leg; the decoder must notice each.
- `tests/engine_check.py`: dense stepper vs lifelib, cell for cell (N = 8 machine).
- `tests/golly_check.py`: bgolly vs lifelib on a saved machine.rle, plus frames decoded from Golly's result.
- `tests/assembly_check.py`: grouped vs plain assembly. `tests/lm_check.py`: model loader vs the export.
- `tests/paper_facts.py`: recomputes the smaller numbers the report quotes (cycles, texts, corpus counts,
  population, speed); output in `data/out/paper_facts.log`.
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

lifelib fills memory up to a limit before it frees any: 8 GB by default, `LIFE_MEMORY_MB` changes it. The long
run reached 8.4 GB. Do not run two N = 128 simulations with the default limit at once in 16 GB. Assembly takes
about 3 minutes and the run of 109.2 million generations about 18 minutes.
