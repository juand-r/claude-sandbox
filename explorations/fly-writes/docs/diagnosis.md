# Why the fly network does not solve the problems, and the attempt to fix it

Started 27 December 2026, after the request "You need to figure out why it's not working. Then
make it work." Log of measurements in NOTES.md (entries from 16:04 on). This file holds the plan,
the criteria, and the state of each step.

## What "working" means here

Exact accuracy is a poor first target: even the GRU (the standard recurrent network trained on
the same batches) solved only 12% of sums at step 2,000. The first target is that the network's
answers depend on the parts of the problem that decide them, beyond answer-blind baselines.
Scored by `diag/level1.py` from the greedy answers (`analysis.py answers`) on the existing
held-out sets.

Level 1, "reads the problem" (sums, syllogisms and code all required):

| domain | criterion | best answer-blind rule | fly, step 6,000 | GRU, step 2,000 |
|---|---|---|---|---|
| sums | first digit >= 55% | 42.2% | 40.2% | 79.7% |
| sums | answer length >= 80% | 64.1% | 70.3% | 96.5% |
| sums | 2-digit + 2-digit additions: answer = alpha a + beta b + c with alpha, beta >= 0.5 and R2 >= 0.8 | 0 / 0 / 0 | 0.21 / 0.21 / 0.44 | 1.07 / 0.98 / 0.98 |
| syllogisms | accuracy >= 52% | 42.1% | 41.2% | 53.5% |
| syllogisms | P(Yes after "All") - P(Yes after "No") >= 0.3 | 0 | 0 | 0.71 |
| code | body matches the signature (xs or a, b) in >= 60 of 64 | 41 | 41 | 64 |
| code | first operator matches the comment's first operation in >= 40 of 51 | 23 (always `*`) | 30 | 50 |

Order puzzles are reported (does the answer name someone from the prompt?) but not required.

Level 2, "solves some", per domain: sums without the identity cases at least 10% exact; last digit
at least 30%; syllogisms at least 65%; order puzzles above 45.1%; code at least 10% correct.

Conditions: the wiring (partners, signs, synapse counts) stays exactly as mapped; at most the
fly network's existing budget of 15.4 M characters; every change from the original model is
stated. A claim about the fly's wiring needs the same recipe run on the degree and layered
shuffles: if they pass too, the result is about connectome-shaped rate networks, not the fly.

## Diagnosis (state at 16:04)

From the read-only workflow (four investigators, a synthesis that re-checked their numbers, a
critic) and the Adam census (`diag/adam_census.py`). Details and numbers in NOTES.md.

1. Observation: the fly network's answers follow the format of a problem, not its content. They
   fit a model that sees about the last 2-3 characters, and every problem needs a cue 5-64
   characters back.
2. Observation: it learns about 20 times more slowly per character than the GRU. The GRU learns
   the tasks within the fly's budget (step 6,000: 43% of sums, 43% of puzzles, 55% of code).
3. Observation (Adam census): the connection strengths and the leaks barely train. The neurons'
   biases carry 99.7-99.9% of the squared gradient norm, so they set the global clip. After the
   clip, 92% of strength gradients and 94% of leak gradients are below Adam's eps (1e-8), which
   suppresses their updates. Interpretation: an optimiser setting, not the wiring, freezes 2.7 M
   of the network's parameters. This also confounds the wiring comparison: the fly's strengths
   were more frozen than the degree shuffle's (89% vs 49% below eps at step 2,000).
4. Observation: about 72% of neurons are silent, and only about 25 of 1,303 output neurons
   carry the readout; their tiny rates are amplified about 1,400 times by the readout's
   normalisation.

## The untrained network's memory (forward check, `diag/regime.py`)

With every leak at 0.5 (as in all runs so far), a replaced character is gone from the network's
state after 4-5 characters, before any training: the state moves by 0.002 of its size four
characters later and by 0 after five. Gain 3-4 and a starting bias of 0.01 do not lengthen this.
Leaks drawn log-uniformly from [0.03, 0.5] per tick leave 0.048 after 4 characters and 0.016
after 10; from [0.01, 0.5], 0.050 and 0.020. The tail shows at the output neurons too, at the
price of a weaker immediate response there (0.007 vs 0.028 of their state). Since the leaks
never trained (their gradients were below eps), the trained network kept the starting memory of
4-5 characters, and the problems need 5-64. This makes the leak spread the main candidate fix.

## What the critic added

The workflow's last agent looked for missed causes and weak points. The points that changed the plan:

- The `biaslr` screen is confounded: its gradient norm (up to 16,496) set the global clip and
  pushed every other group further below eps. Its poor result does not count against slower biases.
- The readout's learning rates (1e-2 for the readout and input code, 3e-2 for the readout bias)
  look too high. The frozen-fly control solves a convex problem, yet its training loss rose from
  4.94 bits (step 20) to 5.56 (step 300) as the warm-up raised those rates.
- The sum criteria need 5-6 characters of usable context: the best predictor that sees only the
  last k prompt characters gets the first digit right 44.9% (k = 3), 52.0% (4), 66.0% (5) and
  92.6% (6) of the time. A memory gain from 3 to 4 characters would not show on them.
- Every held-out prompt starts right after a reset, while most training problems follow an
  earlier one. A forward-only control (one solved problem in front) would show whether the
  fly handles that position worse.
- Resuming a checkpoint restores its saved eps and learning-rate scales, so a changed setting is
  silently ignored on resume. All screens therefore start from scratch.
- With eps 1e-16, tiny gradients stored in fp16 become full-size steps. Most strength
  gradients below eps arrive in rare bursts (|m|/sqrt(v) median 0 at step 2,000), so they may
  add noise rather than signal.

## Screens (300 steps, identical batches to runs/fly)

Each changes one thing; compare training bits over steps 200-300 with runs/fly. Scripts
`diag/screens.sh` (first set) and `diag/screens2.sh`.

- [x] `biaslr`: bias learning rate 1e-4 instead of 3e-3. Stopped at step 110: 4.65 vs 4.02 bits.
  Confounded by the clip (above).
- [x] `eps`: Adam eps 1e-16 instead of 1e-8 (unfreeze strengths and leaks). No change in loss at
  step 300: steps 210-300 mean 3.363 vs 3.348 bits (paired difference +0.016 +- 0.016). The
  mechanism did change: 82.6% of strengths moved, middle 80% of changes +-0.0064 (baseline at
  step 2,000: 58.7%, +-0.0026). Whether that helps later is not shown by 300 steps.
- [x] `leak`: starting leaks drawn log-uniformly from [0.03, 0.5] per tick instead of all 0.5.
  Stopped at step 120: ahead at steps 10-30 (4.73 vs 4.94 bits at 30), behind from step 60
  on, with a growing gap (4.45 vs 3.98 at 120). Slow neurons weaken the response to the
  current character, which slows the early learning of letter statistics. A forward check with
  fast inputs and outputs restores that response but loses most of the memory tail, which in
  the untrained network sits mostly in the input-side neurons.
- [ ] `fastlr`: eps 1e-16 plus learning rate 3e-2 (instead of 3e-3) for log-strengths and
  leaks. Reason: a step of 3e-3 in log-strength is a 0.3% change; a GRU weight of typical size
  0.03 changes by about 10% per step of 3e-3, so relative to their size the GRU's weights move
  about 30 times faster. Eps alone was neutral, so this isolates the rate.
- [ ] `lrio`: readout and input-code learning rate 3e-3 instead of 1e-2
- dropped: `eps_biaslr` (both), until the clip question is settled

Then: combine what helps, train to step 2,000, score Level 1, and run the same recipe on the
shuffles.
