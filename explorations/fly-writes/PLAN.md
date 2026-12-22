# Plan: teaching a fruit fly's brain to write

Started 2026-12-22 17:25 (Austin). Check-in: 2026-12-23 17:00.

## Question
Take the published wiring of an adult fly brain (FlyWire/FAFB), fix every
connection, feed it text, and train only a linear readout to predict the next
letter. How well does it write, and does the evolved wiring help or hurt
compared with scrambled brains?

## Design
- Input: each letter is an odour, a fixed pattern over olfactory sensory neurons.
- Dynamics: leaky rate units; sign from the predicted neurotransmitter.
- Readout: softmax regression, from descending neurons and from larger samples.
- Controls, all with the same tuning budget:
  1. partners shuffled, keeping every neuron's in- and out-degree
  2. synapse counts shuffled over the true wiring
  3. random graph with the same number of connections
  4. no brain: n-gram models, and a readout from the input alone
- Hyperparameters are chosen on validation text; the test text is used once.
- Several seeds each; report spread, not only means.

## Prior art (searched 2026-12-22)
Fly connectomes as reservoirs exist for time series, power forecasts, and a game.
No language task found; two searches only. Read the closest papers in full
before writing the report.

## Steps
- [x] Data downloaded (Zenodo 23427197, CC-BY 4.0)
- [ ] Signed connection matrix, checked against the raw table
- [ ] Simulator; stable, non-trivial activity; memory test
- [ ] Baselines
- [ ] Brain and controls
- [ ] Writing samples; page; PDF report
