# Plan: teaching a fruit fly's brain to write, add, code and reason

Started 2026-12-22 17:25 (Austin). Report due 2026-12-23 17:00.

## History of the goal

1. 17:25. Frozen brain: take the FlyWire wiring as published, feed letters as odours,
   train only a linear readout (reservoir computing). Running as `grid.sh`.
2. 17:45. The user asked for AGI in 24 hours, with a fallback: "a fruit fly brain that
   can write, reason, write code and solve math problems". AGI is out of reach (said so).
   The fallback is attempted in the narrow, measurable form below.
   A mouse brain was to follow if time allowed. It will not: no whole mouse brain
   connectome exists (two reviews, December 2026; MICrONS is one cubic millimetre).

## Question

Keep the fly's wiring diagram exactly: which neurons connect (139,255 neurons, the
2.7 million pairs with at least 5 synapses) and the sign of each connection (from the
sending neuron's predicted transmitter). Train only how strong each connection is,
plus per-neuron bias and leak, the input (one learned odour per character, delivered
to the 2,281 olfactory receptor neurons) and a readout from the 1,303 descending
neurons. Train on simple stories, arithmetic, short Python functions and small logic
puzzles. Then:

1. How well does it do each, on held-out problems?
2. Does the real wiring learn better than the same brain with its wiring shuffled
   (every neuron keeps its number of inputs and outputs)?
3. How does it compare with an ordinary network of the same size (GRU, 3.4M parameters)?
4. How much does training the connections add over the frozen brain (readout only)?

## Design decisions (and why)

- Rate neurons: y = r/(1+r), r = max(u, 0); leaky integration. Saturating, cheap, and its
  derivative is a function of y, so the backward pass needs no extra storage.
- 3 ticks per character: from the olfactory receptors, 865 of the 1,303 descending
  neurons are within 3 synapses (1,220 within 4), so the current character can reach
  the output before the next is predicted.
- Strengths are exp(theta) times the fixed sign (Dale's law), initialised in proportion
  to synapse count, each neuron's inputs summing to 2.
- Truncated backpropagation through time: 80 characters (240 ticks), batch 32, state
  carried between chunks, reset at the start of each document.
- Held-out tests: one problem in ten, chosen by a fixed hash of the problem, is never
  trained on. Stories for testing come from the separate TinyStories valid file.
- Same data stream, schedule and number of steps for the fly and the shuffled brain.

## Compute budget (4 cores, no GPU; ~4.3 s per training step of 2,560 characters)

| when (approx.) | run |
|---|---|
| 18:15 | learning-rate test (3 x 4 minutes) |
| 18:30 to 21:00 | fly, steps 0 to milestone M (2.5 h) |
| 21:00 to 23:30 | shuffled wiring, steps 0 to M |
| 23:30 to 01:30 | GRU control, same characters as the full fly run |
| 01:30 to 02:15 | frozen fly, readout only, M steps |
| 02:15 to 14:30 | fly resumes from M to the end, learning rate decays at the end |
| 14:30 to 17:00 | final tests, samples, figures, report (PDF), page |

## Steps

- [x] Data downloaded (FlyWire tables: Zenodo 23427197, CC-BY 4.0; TinyStories V2)
- [x] Signed connection matrix (`build.py`), checked against the raw table counts
- [x] Frozen-brain experiment (`run.py`, `grid.sh`)
- [x] Training kernels (`flycore.cpp`); gradients checked against PyTorch autograd (`test_model.py`)
- [x] Tasks and held-out split (`tasks.py`), evaluation (`evaluate.py`), training loop (`train.py`)
- [x] GRU control (`gru.py`)
- [ ] Learning-rate test
- [ ] Main run, controls
- [ ] Prior art read in full (research workflow, running)
- [ ] Report (PDF), interactive page with the brain writing
