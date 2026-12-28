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
4. How much does training everything but the readout (strengths, biases, speeds, input code) add over the frozen brain?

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

Revised 20:13 and 21:30, driver updated 20:25, 21:21 (`night7.sh`, after a machine restart) and 21:29 (`night8.sh`, part 2 to 6,000 steps); times after 21:29 are estimates at about 5.3 s a step:

| when | run |
|---|---|
| 18:00 to 18:20 | two learning-rate tests; readout fixed (normalised, frequency start, own rates) |
| 18:21 to ~21:10 | fly, steps 0 to M = 2000 |
| ~21:10 to ~21:20 | analyses of the fly at M |
| 21:21 to ~00:40 | degree shuffle, steps 0 to M; analyses |
| ~00:40 to ~03:40 | layered shuffle (distances from the inputs kept), steps 0 to M; analyses |
| ~03:40 to ~04:10 | GRU: learning-rate check (2 x 300 steps), then steps 0 to M |
| ~04:10 to ~05:25 | frozen fly, readout only, steps 0 to M |
| ~05:25 to ~06:50 | second seed of the fly and of the degree shuffle, 500 steps each |
| ~06:50 to ~12:45 | fly resumes from M to 6,000; learning rate decays over steps 4,800 to 6,000 |
| ~12:45 to ~13:15 | analyses of the final fly; brain exported for the page |
| ~13:15 to ~13:50 | GRU resumes from M to 6,000 (same schedule); skipped if it would start after 15:30 |
| ~13:50 to ~14:50 | the two unfinished frozen-reservoir grid conditions; skipped after 15:30 |
| 13:15 to 17:00 | report PDF and page, in parallel (light processor use only) |

27 December: the machine had stopped on 23 December at 00:04, during the degree run
(checkpoint at step 1,436). `train.py` now replays the data stream on resume (exact: NOTES,
27 December). `night9.sh` (started 01:44) runs the rest of `night8.sh`'s list in the same order,
with no clock guard. Estimates at 6 s a step for the shuffles: degree done ~02:45, layered
~06:10, GRU tests and GRU ~07:00, frozen ~08:30, second seeds ~10:00, fly to 6,000 ~15:00,
GRU part 2 and the grid after that. The runs progress only while the session is active
(inferred from the stop a few minutes after the pause on 22-23 December).

Drivers: `night.sh` (18:21, replaced at 18:24: its GRU run had no stop at M), `night2.sh`
(replaced 19:21: seed replicates), `night3.sh` and `morning.sh` (replaced 20:06: analyses
between runs), `night4.sh` (replaced 20:12: layered control), `night5.sh` (replaced 20:25:
answer breakdowns after every model), `night6.sh` (killed by a machine restart at 21:19),
`night7.sh` (resumable; started 21:21; replaced 21:29), `night8.sh` (part 2 to 6,000 steps). The fly's
config.json says 11000 steps; part 2 runs with `--steps 6000`. Up to step 2,000 every
schedule is the same flat rate.

## Steps

Status, suggested fixes and next steps as of 28 December 2026: `docs/status_2026-12-28.md`
(the olfactory test, the screens, and what to do next).

- [x] Diagnosis of the failure (`docs/diagnosis.md`) and 300-step screens on identical batches
      (`diag/screens*.sh`): fastlr (eps 1e-16, lr 0.03 for strengths and leaks) -0.53 bits at steps
      210-300; lrio worse; eps neutral; biaslr and leak stopped
- [x] Literature on fly olfaction (`docs/olfaction_lit.md`, verifier and critic in `docs/olfaction_lit_review.md`)
- [x] Olfactory model on the FlyWire wiring (`olfaction/`): calibration against physiology, wiring
      controls, Wang task with FlyNet training
- [ ] Next: screens fastlr + bias calibration, fastlr + sign fix; best recipe to 2,000 steps and Level 1;
      frozen control with a smaller readout rate; olfaction O1-O6 (see the status note)

- [x] Data downloaded (FlyWire FAFB tables, release 783, from the Betancourt et al. deposit,
      Zenodo 23427197, CC BY 4.0; TinyStories V2; synapse positions, Zenodo 10676866, md5 checked)
- [x] Signed connection matrix (`build.py`), checked against the raw table counts
- [x] Frozen-brain experiment (`run.py`, `grid.sh`); cut to two blocks, rest paused
- [x] Training kernels (`flycore.cpp`); gradients checked against PyTorch autograd (`test_model.py`)
- [x] Tasks and held-out split (`tasks.py`), evaluation (`evaluate.py`), training loop (`train.py`)
- [x] GRU control (`gru.py`); output bias now starts at letter frequencies like the fly's
- [x] Learning-rate test (NOTES 18:00-18:20)
- [ ] Main run (part 1 done), controls (running and queued in `night9.sh`, which replaced `night8.sh` on 27 December).
      Done to step 2,000: degree shuffle, layered shuffle, GRU, frozen fly; second seeds of the fly
      and degree shuffle to step 500 (27 December). Running: the fly to step 6,000, then the GRU to
      6,000, then the grid's two missing frozen-reservoir runs.
- [x] Neuron positions (`positions.py`: mean synapse location; 280 neurons have none)
- [x] Browser version of the brain (`web/brain.js`, `web/worker.js`): matches numpy to 3e-6
      in log-probability; float16 weights change log p by at most 3e-3
- [x] Page drafted and created as a private artifact (early brain)
- [x] Brain re-encoded as brain.json (base64), since the server does not serve .bin files
      to public visitors; artifact updated with the step-382 brain
- [x] Page shows the five most likely next characters
- [x] Page: step-2,000 brain with its results and samples (artifact version 1797996191-55ef, 21:23); twin rule fixed (version 1797999751-c8d1, 22:22)
- [ ] Page: the final brain, results of every control
- [x] Prior art read in full (research workflow) -> docs/prior_art.md, docs/prior_art_sources.json
- [x] Layered control (`run.py rewire layered`, tested in `test_rewire.py`)
- [x] Analyses (`analysis.py`: perdoc, compare, activity, ablate, strengths, graph, answers,
      breakdown, signs, readout, group_hops) and report numbers (`report_numbers.py`)
- [x] Analyses no driver runs collected in `by_hand.sh` (fly at step 2,000, graph, signs,
      readout, group_hops)
- [x] Read-only correctness review of the code (workflow 20:27-21:15); findings and fixes in NOTES 20:56, 21:03
- [x] Fact-check of the written report (workflow 21:33-22:03; 53 findings, 50 confirmed and
      fixed, 3 refuted; NOTES 21:53 and after)
- [x] Second fact-check (workflow wiratezy1; 26 findings, 21 confirmed and fixed,
      4 refuted, 1 uncertain; NOTES 22:41-23:00)
- [x] Timing across earlier studies: verified records (docs/prior_timing.json), route counts
      for flyscope and flyasalm (prior_reach.py), discussion "how this fits" with table (NOTES 23:26)
- [ ] Report: methods, introduction, first experiment, distance, learned (step 2,000),
      silencing (step 2,000), strengths (fly, step 2,000) and "how this fits" written; fly against
      the degree shuffle, its latest-character profile, activity and strengths written and
      fact-checked (workflow wp2lrk1d9, 23 findings, all confirmed and applied; 27 December).
      Written since: layered comparison (fact-checked, wnrnxpdxf), GRU and frozen fly, summary,
      discussion "what the results say" (fact-checked, wf_6f312915-058, 25 findings applied), seed
      spread, quality-matched latest-character check (27 December).
      To do: fact-check the seed and quality-check text, final step (fly and GRU at 6,000), final
      revision passes and fact-check, title date, PDF
