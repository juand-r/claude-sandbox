# Training the binary threshold language model for the Life machine

Session 2026-12-22 23:05 to 2026-12-23 ~02:00 UTC, at most 2 CPU threads. Working notes: `data/runs/NOTES.md`.

## 1. Summary

The best exported integer model has N = 128 units and F = 64 nonzero weights per row, uses an optimized
5-bit code table, and predicts the next character with all 5 bits right for
**RESULT_N128 of the 997,181 validation characters** (teacher forcing, one continuous stream, computed by
`src/exact_model.py` from the exported integers). The best N = 64 model (F = 32) reaches RESULT_N64.
With N = 64 and F = 64, where every row is dense +-1, accuracy drops to RESULT_N64F64.

These numbers are well below the float GRU reference (0.83), and the main reason is the model class, not the
training: a float-weight version of exactly this recurrence reaches only about 0.5 (section 5.1). Within the
model class, the largest loss comes from ternary weights with exactly F nonzeros per row; binary hidden units
cost little (section 5.2). Greedy generation from these models is poor: they begin with a garbled
"once upon a time, there was a" and then fall into loops (section 6).

## 2. The model and the metric

Model (exact hardware semantics, implemented literally in `src/exact_model.py`): state x(t) in {0,1}^N; units
0..4 hold bit k of the code of the current character, units 5..N-1 are hidden. All units update at once:

    C_i(t) = #{j: W_ij = +1, x_j(t) = 1} + #{j: W_ij = -1, x_j(t) = 0}
    T_i    = clip(theta_i + I_i, 1, F),   I_i = #{j: W_ij = -1}
    x_i(t+1) = 1  iff  C_i(t) >= T_i                    (equivalently sum_j W_ij x_j(t) >= theta_i)

W_ij in {-1, 0, +1} with exactly F nonzeros in every row. Generation starts at x(0) = [code('\n'), h0] and
feeds the whole new state back; teacher forcing overwrites units 0..4 of each new state with the true character.
A checkpoint holds W (int8), theta (int32), h0 (uint8) and the 30 codes in alphabet order
(`"\n ,.abcdefghijklmnopqrstuvwxyz"`); a code not in the table decodes as '#'.

**Redundant char code (R copies, run b14 only).** Suggested by the main session during this work: each of the
5 char bits is held by R units (R odd). Unit 5j + k is copy j of bit k (j = 0..R-1), so units 0..4 are still
copy 0, and units 5R..N-1 are hidden. Teacher forcing sets all copies to the true bit. The character a state
encodes is read bit by bit as the majority over the R copies; in generation the copies are fed back as
computed, without any correction, since the hardware has no majority step. The units are ordinary units, so
the hardware is unchanged. A ternary row can now give a char bit an effective weight of up to +-R. The
checkpoint stores R (absent means R = 1).

**Metric (the only number called "val acc" below).** The validation split is the first `len // 20` = 997,181
characters of `data/open_k1000.txt`. The exact model is run once over the whole split as one continuous
teacher-forced stream from x(0) = [code('\n'), h0]; the prediction made from x(t) is compared with character t
of the split. A prediction counts as right only if all 5 bits are right, so 997,181 predictions are scored.
"Bit acc" is the fraction of the 5 x 997,181 output bits that are right.

**Monitoring metric ("fast acc").** During training, 64 chunks of 4,096 validation characters, evenly spaced
over the split, are run from h0 in parallel; the first 128 predictions of each chunk are not counted, which
leaves 253,952 scored predictions. It agrees with the val acc to within 0.002 for every exported model (for
example 0.3489 vs 0.3491 for b5). The starting state does not matter after 128 steps: for b2 the accuracy is
0.3283-0.3284 whether the chunks start from h0 or from random states, with 128 or 1,024 burn-in steps.

## 3. Training method (`src/train_bin.py`)

**Forward pass = the exact integer model.** A float latent matrix A defines W = sign(A) on the F entries of
largest |A| in each row and 0 elsewhere, so every row has exactly F nonzeros. theta = round(latent), then
clamped so that T = theta + I lies in [1, F]; this clamped theta is what is exported, so `exact_model.py`
never has to clamp (0 clamped thresholds in all exports). A unit fires iff u = W x - theta + 0.5 > 0, which for
integer sums is the same as W x >= theta; the 0.5 puts the decision boundary midway between two integers.

**Backward pass = surrogate gradients.** A and the threshold latents receive the gradient of the integer
W and theta unchanged (straight-through). A hidden unit's step gets the surrogate derivative
sigmoid'(u/tau)/tau, with tau = 1. The loss is the binary cross-entropy of 0.5 u_k (k = 0..4) against the bits of
the next character. The recurrence is a custom autograd function (one matrix product per step forward and
backward, one large product for the weight gradient), checked against plain autograd to 1e-6.

**Data and optimizer.** Stateful truncated backpropagation through time: 128 parallel streams start at random
offsets in the training split (the remaining 95% of the file); each update processes the next 128 characters
of every stream (16,384 characters), and the binary hidden state is carried over to the next update, so no
burn-in is needed. Adam; learning rate 3e-3 for A and 9e-3 for theta; 300 warm-up updates; cosine decay to 2%
of the peak; gradient-norm clipping at 1.0; one thread per run.

**h0** is not trained: it is the hidden state at the last '\n' of the first 20,000 training characters when the
exact model runs from all zeros, i.e. a real state the network is in after a newline.

**Checkpoint selection.** The checkpoint kept is the evaluation point with the best fast acc. With `--ema`,
the exponential moving average of the latents (decay 0.999) is also turned into a ternary model and evaluated,
and the better of the two is kept. Warm restarts (`--init RUN.pt`) start from a kept checkpoint with a new
warm-up and cosine schedule.

**Export and verification.** The kept checkpoint is exported (W int8, theta int32, h0 uint8, code), and the val
acc is computed twice: by the training code (torch, the same forward pass that training uses) and by
`exact_model.py` (numpy, the literal C >= T formula). The script stops with an error if the two counts differ.
They were equal for every exported run. `src/train_bin_export.py` repeats the check once more when it copies a
run to `data/runs/best_N{N}_F{F}.npz`.

## 4. Results

RESULTS_TABLE

Columns:
- **run**: name of the run; its log, settings and metrics are in `data/runs/<run>.{log,json}`, the latents in
  `<run>.pt`, the exported integer model in `<run>.npz`.
- **N, F**: number of units; nonzero weights per row.
- **code**: `default` = index in the alphabet string; `opt` = the table in `data/runs/code_opt.json` (section 5.5).
- **method**: `STE` = direct ternary training as in section 3; `two-stage` = start from the float-weight model d2,
  project to ternary, blend; `noise 0.5` = Gaussian noise (std 0.5) added to hidden pre-activations in training;
  `EMA` = EMA latents also evaluated; `restart of X` = warm restart from run X's kept checkpoint.
- **updates**: training updates in this run (16,384 characters each); for restarts, the updates of the
  restart only.
- **kept at**: update at which the kept checkpoint was evaluated.
- **fast acc**: monitoring accuracy of the kept checkpoint (253,952 validation predictions).
- **val acc**: teacher-forced exact accuracy of the exported integer model on the full validation split,
  computed by `src/exact_model.py`; **correct** is the count behind it, out of 997,181.
- **bit acc**: fraction of output bits right on the same stream.

Diagnostic float models (not integer models, so not exportable and not evaluated by `exact_model.py`; the
number is the fast acc of the training script):

| run | weights | hidden units | updates | fast acc (best) |
|---|---|---|---|---|
| d1_float_sigmoid | float, dense (128 x 128) | sigmoid(u) | 6,000 | 0.536 |
| d2_float_step | float, dense (128 x 128) | binary, surrogate tau = 1 | 6,000 | 0.497 (at 5,000) |

## 5. What the experiments show

### 5.1 The model class itself limits accuracy far below the GRU

*Observation.* d1 is a float version of exactly this recurrence (dense float weights, sigmoid hidden units,
the same teacher forcing and readout from units 0..4). It reaches a fast acc of 0.536 after 6,000 updates, and
its curve was flattening (0.530 at 4,000). The GRU-128 reference of the earlier work reached 0.83 (reported
there with its own evaluation on 64 windows of 384 characters; not re-run here).

*Interpretation.* The gap is structural. The prediction of c(t+1) is one threshold layer applied to
x(t) = [bits of c(t), h(t)], and h(t) was computed from x(t-1), so it has not seen c(t). The current character
can therefore shift each output unit only linearly; anything nonlinear about c(t) reaches the prediction one
step late (for c(t+2)). A GRU or an RNN with a readout layer has two layers between c(t) and the prediction of
c(t+1). Training longer would raise d1 somewhat, but not by the 30 points that separate it from the GRU.

### 5.2 Binary hidden units cost little; ternary rows with exactly F nonzeros cost a lot

*Observation.* d2 keeps float weights but makes the hidden units binary, trained with the same surrogate as the
exact models: 0.497 against d1's 0.536. Direct ternary training with the same units and default code (b2)
reaches 0.328 after 20,000 updates.

*Observation.* In d2's hidden rows, the 5 character-bit weights have mean magnitude 1.63 against 0.35 for the
weights on hidden inputs (4.6 times larger); in its output rows 0.91 against 0.48. In three of the five output
rows, at least one character-bit weight is not among the 64 largest of its row.

*Interpretation (consistent with the above, not tested directly).* A ternary row cannot weight inputs unequally.
The 5 character bits can move a row's sum by at most 5, while its other F - 5 inputs can move it by up to
F - 5. For the current character to matter, the network must keep the hidden part of a sum close to the
threshold, which a float network does not need to do.

### 5.3 Starting from the float solution does not help

*Observation.* s1 starts from d2, keeps the 64 largest weights of each row with their signs, rescales each row
(a positive row scale does not change a threshold unit), and blends the forward weights from float to ternary
over 3,000 updates: fast acc 0.497 at the start, 0.463 at one third, 0.324 at two thirds, 0.176 when the model
is exactly ternary. Plain STE training then recovers it to 0.283 by update 8,000 (val acc 0.2845), below b2
trained from scratch (0.328).

*Interpretation.* The float solution relies on graded weights (section 5.2) that have no ternary counterpart, so
little of it survives the projection.

### 5.4 Code table

`src/train_bin_codes.py` scores a code table with a counting proxy of the output layer: the next character's
bit k is predicted as [w_k . bits(c_t) + b_k(context) >= 0] with ternary w_k and, for every context
(c_{t-2}, c_{t-1}), the best threshold; the proxy is the fraction of 4 M training characters with all 5 bits
right. Local search by swaps and moves to the two unused codes raised the proxy from 0.462 (default table) to
0.561 (`data/runs/code_opt.json`, 1,500 steps, 9 minutes).

*Observation.* With everything else equal (N = 128, F = 64, 20,000 updates), the optimized table gives val acc
0.3491 (b5) against 0.3284 with the default table (b2). The gap is largest early (fast acc 0.18 vs about 0.10
at 1,000-2,000 updates) and is about 2 points over the last 5 evaluations (means 0.330 vs 0.308).

*Caveat.* One seed per table, and the checkpoint-to-checkpoint swings (section 5.7) are as large as the final
gap, so the size of the gain is not well measured; its sign is consistent over the whole run.

### 5.5 Settings that did not help

| change | runs compared (N = 64, F = 32, optimized code) | val acc |
|---|---|---|
| surrogate width tau = 0.5 instead of 1 | b10 vs b6 | 0.2835 vs 0.2947 |
| Gaussian noise (std 0.5) on hidden pre-activations in training | b9 vs b6 | 0.2795 vs 0.2947 |
| surrogate width tau = 2 instead of 1 (N = 128, F = 64, default code) | b1 vs b2 | stopped at 6,000 updates: fast acc 0.16 at 4,000 then falling, loss rising; b2 0.21 at 4,000 |

With tau = 0.5, b10 was 2-3 points ahead of b6 between 4,000 and 7,000 updates, but not afterwards. With noise,
the deterministic model (what the hardware runs) was erratic during training (fast acc 0.18-0.26 over the last
5,000 updates) while its EMA was steadier.

A rough argument for why tau = 2 fails: for random +-1 rows with half the inputs on, u has a standard deviation
of about 5.7, and the backpropagated signal is multiplied per step by about sqrt(F) times the rms of
sigmoid'(u/tau)/tau, which is about 0.6 for tau = 2 and 0.86 for tau = 1. With tau = 2 the gradient through time
dies out within a few steps. This is an estimate, not a measurement.

### 5.6 N and F

| N | F | best val acc | run |
|---|---|---|---|
TABLE_NF

*Observation.* With N = 64, dense +-1 rows (F = 64 = N, no zero weights) are much worse than F = 32. With
N = 128, F = 32 and F = 64 are close with the default code (0.3191 after 15,000 updates vs 0.3284 after 20,000).
N = 128 is better than N = 64 by about NDIFF points at their best settings.

*Interpretation.* Dense +-1 rows have no zero weights, so every unit depends on every other unit and on all 5
character bits, and every weight change is a sign flip; the deterministic model was correspondingly erratic in
training (b7: fast acc between 0.05 and 0.21 over the last 6,000 updates).

### 5.7 Fragility, weight averaging and restarts

*Observation.* The exact accuracy of the raw latents swings by several points between evaluations 1,000-2,000
updates apart while the training loss stays flat (b2: 0.261 at 16,000, 0.328 at 18,000; b5: 0.321 at 18,000,
0.349 at 19,000, 0.326 at 20,000). The starting state is not the cause (section 2).

*Interpretation.* A few weight flips per update change discrete decisions throughout the recurrent dynamics; the
BCE loss averages over these changes, the all-5-bits accuracy does not. Selecting the best of 10-30 evaluation
points per run is therefore worth a few points, and choosing on the validation split itself would bias the
reported number upwards. Runs marked `sel tail` select on the last 300,000 characters of the training split,
which those runs do not train on (r4 starts from b5, which did), so their val acc is free of this selection
effect.

*Observation.* The ternary model built from the EMA of the latents was worse than the raw latents while the
learning rate was high (b6 at 6,000 updates: 0.175 vs 0.230) and better once it was low (b6 at 15,000: 0.294 vs
0.265). After a warm restart of b5 at learning rate 1e-3 (r1), the raw model first dropped (0.26-0.34) while
the EMA model reached 0.363 after 1,000 updates, higher than any earlier checkpoint.

RESTARTS

### 5.8 What a trained network looks like (b5, first 100,000 validation characters)

*Observation.*
- No hidden unit is constant. Hidden activity is sparse: the median unit is on 6.8% of the time (10th
  percentile 4.1%, 90th percentile 18%, maximum 93%).
- Output decisions are often marginal: for each output unit, 13-28% of its predictions have C - T in {-1, 0},
  so a single input change would flip that bit.
- Output rows use 3 to 5 of the 5 character bits; hidden rows use 4.6 on average.

*Interpretation.* Sparse activity is one way around the weak character input of section 5.2: when few hidden
inputs are on, a row's hidden sum varies over a small range, so the +-1 contributions of the character bits
decide more often. The many marginal output decisions fit the fragility seen in section 5.7.

## 6. Greedy samples (300 characters, `src/exact_model.py --gen 300`)

SAMPLES


## 7. Caveats and open questions

- **One seed per configuration.** Differences of about 2 points between runs are within the swings between
  neighbouring checkpoints of one run (section 5.7), so small differences in the tables are not established.
- **Selection on validation data.** Runs without `sel tail` choose their kept checkpoint on 253,952 validation
  characters, which are part of the 997,181 used for the val acc. SELBIAS
- **Fragility is not understood.** The deterministic model's accuracy changes by up to 15 points between
  evaluations even at learning rates below 1e-4 (r4: raw fast acc 0.18-0.35 in its last 10,000 updates).
  A candidate cause, not tested: with Adam, latents that sit at a rounding or top-F boundary move by about the
  learning rate per update whatever the size of their gradient, so integer thresholds and weights near a
  boundary flip back and forth; with sparse hidden activity a threshold change of 1 can change a unit a lot.
  Hysteresis on flips, or training through the averaged (EMA) latents, would be the next things to try.
- **The float diagnostics** were trained for 6,000 updates only and evaluated with the monitoring metric; they
  bound this model class only roughly.
- **Not tried for lack of time:** distillation from a GRU teacher, other learning rates and batch sizes for
  fresh runs, a code-table proxy with longer contexts, more than one seed.
- **h0** is not trained. It does not affect the val acc measurably (section 2) but it is where generation starts.

## 8. Reproduction

All commands run from `explorations/life-lm` with `./.venv/bin/python` (written `python` below).

Each training run writes `data/runs/<name>.log` (progress), `.pt` (latents of the kept checkpoint),
`.npz` (exported integer model) and `.json` (command, settings, evaluation log, val acc). It ends by computing
the val acc with the training code and with `exact_model.py` and fails if they differ.

```bash
# code table search (about 9 minutes)
python src/train_bin_codes.py --iters 1500 --nchars 4000000 --out data/runs/code_opt.json

# diagnostics (float weights; not exportable)
python src/train_bin.py --name d1_float_sigmoid --N 128 --wq float --unit sigmoid --tau 1 --steps 6000 --eval_every 1000
python src/train_bin.py --name d2_float_step --N 128 --wq float --unit step --tau 1 --steps 6000 --eval_every 1000

# exact models, N = 128
python src/train_bin.py --name b1_n128_f64_tau2 --N 128 --F 64 --steps 20000 --tau 2 --eval_every 2000   # stopped at 6,000
python src/train_bin.py --name b2_n128_f64_tau1 --N 128 --F 64 --steps 20000 --tau 1 --eval_every 2000
python src/train_bin.py --name b3_n128_f32_tau1 --N 128 --F 32 --steps 15000 --tau 1 --eval_every 1500
python src/train_bin.py --name s1_from_d2_blend --N 128 --F 64 --init data/runs/d2_float_step.pt --wq blend --blend 0,0.3 --steps 10000 --tau 1 --lr 2e-3 --eval_every 1000
python src/train_bin.py --name b5_n128_f64_code --N 128 --F 64 --code data/runs/code_opt.json --steps 20000 --tau 1 --eval_every 1000
python src/train_bin.py --name r1_n128_f64_code --N 128 --F 64 --code data/runs/code_opt.json --init data/runs/b5_n128_f64_code.pt --steps 15000 --lr 1e-3 --tau 1 --eval_every 500 --ema 0.999
EXTRA_N128

# exact models, N = 64
python src/train_bin.py --name b6_n64_f32_code --N 64 --F 32 --code data/runs/code_opt.json --steps 15000 --tau 1 --eval_every 1000 --ema 0.999
python src/train_bin.py --name b9_n64_f32_code_noise --N 64 --F 32 --code data/runs/code_opt.json --steps 15000 --tau 1 --noise 0.5 --eval_every 1000 --ema 0.999
python src/train_bin.py --name b10_n64_f32_code_tau05 --N 64 --F 32 --code data/runs/code_opt.json --steps 15000 --tau 0.5 --eval_every 1000 --ema 0.999
python src/train_bin.py --name r2_n64_f32_code --N 64 --F 32 --code data/runs/code_opt.json --init data/runs/b6_n64_f32_code.pt --steps 10000 --lr 1e-3 --tau 1 --eval_every 500 --ema 0.999
python src/train_bin.py --name b7_n64_f64_code --N 64 --F 64 --code data/runs/code_opt.json --steps 15000 --tau 1 --eval_every 1000 --ema 0.999
EXTRA_N64

# publish the best run per (N, F) as data/runs/best_N{N}_F{F}.{npz,json} (re-checks the val acc)
EXPORTS

# evaluate / sample any checkpoint with the exact integer model
python src/exact_model.py data/runs/best_N128_F64.npz --data data/open_k1000.txt     # about 20 s
python src/exact_model.py data/runs/best_N128_F64.npz --gen 300
python src/exact_model.py data/runs/best_N128_F64.npz --gen 300 --prompt "one day, "
```

Each N = 128 run takes about 50-75 ms per update on one thread (about 20-25 minutes for 20,000 updates with
evaluations), an N = 64 run about 20-30 ms. The code gained options during the session (EMA, `--sel`, logging);
the commands above reproduce the runs with the current code. One difference: b6 ran with an earlier EMA rule
that always kept the EMA model; under the current rule (keep the better of raw and EMA) the same checkpoint
(EMA at update 15,000, fast acc 0.2936; best raw 0.2931) is kept.
