# life-lm: a character-level language model that runs inside Conway's Game of Life

Goal: compile a small binary recurrent network, trained on TinyStories-style story openings,
into a single Game of Life pattern built from gliders and stable circuitry. Each machine cycle the
pattern computes one step of the network and emits one character.

Status: work in progress (components verified; machine assembly in progress). See docs/PLAN.md,
docs/ARCHITECTURE.md and NOTES.md.

## Layout
- src/lifekit.py, src/lifekit.cpp: small dense B3/S23 stepper (build: see below) and pattern helpers.
- src/parts.py, src/circuit.py: glider trajectories, circuit parts (Snark, splitter, CC semi-Snark
  counter, bistable switch latch, eater), placement and measurement by simulation.
- src/train*.py, src/exact_model.py: training of the binary threshold network and its exact
  integer reference model.
- data/lexicon_parts.json: part diagrams extracted from the Life Lexicon; data/snarks.json: pruned Snarks.

## Setup
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    g++ -O3 -march=native -shared -fPIC -o src/liblifekit.so src/lifekit.cpp
