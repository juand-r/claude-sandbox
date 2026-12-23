# Training the binary threshold language model for the Life machine

Session 2026-12-22 23:05 to 2026-12-23 ~02:00 UTC, at most 2 CPU threads. Working notes: `data/runs/NOTES.md`.

## 1. Summary

**Best model: run b14, exported as `data/runs/best_N128_F64.npz`.** It has N = 128 units, F = 64 nonzero
weights per row, an optimized 5-bit code table, and a redundant char code: each of the 5 char bits is held by
R = 5 units (an idea from the main session; section 5.3). It predicts the next character with all 5 bits right
for **0.4646 of the validation characters (463,333 of 997,181)**. That is teacher forcing over one continuous
stream, computed by `src/exact_model.py` from the exported integers and equal to the training-time evaluation
of the hard model. Its checkpoint was chosen on held-out training text, so this number carries no selection
bias.

Under the same budget (20,000 updates, same seed and schedule), the same network with R = 1 (run b5) reaches
0.3491. The best R = 1 model, r1 (a warm restart of b5 with weight averaging), reaches 0.3646.

Other published models, all verified the same way (table in section 4):

| file | N | F | R | run | val acc |
|---|---|---|---|---|---|
| `best_N128_F64.npz` (best overall) | 128 | 64 | 5 | b14 | 0.4646 |
| `best_N128_F64_R1.npz` | 128 | 64 | 1 | r1 | 0.3646 |
| `best_N128_F32.npz` | 128 | 32 | 1 | b3 (default code) | 0.3191 |
| `best_N64_F32.npz` (best for N = 64) | 64 | 32 | 3 | b15 | 0.3546 |
| `best_N64_F32_R5.npz` | 64 | 32 | 5 | b16 | 0.3378 |
| `best_N64_F32_R1.npz` | 64 | 32 | 1 | r2 | 0.3026 |
| `best_N64_F64.npz` | 64 | 64 | 1 | b7 | 0.2138 |

All files are in `data/runs/`. Each has a JSON sidecar with the training commands, the metrics, the code table
and char-unit indices, the rules for x(0), teacher forcing and decoding, and 12 boot states: the state after a
teacher-forced prompt plus the 300-character greedy continuation `exact_model.py` computes from it, as
reference outputs for the Life machine.

The limits come mainly from the model class, not from the training. A float-weight version of this recurrence
(R = 1) reaches only about 0.50-0.54 (section 5.1), far below the float GRU reference (0.83). With R = 1, ternary
rows cost a lot, because a char bit can carry weight +-1 at most (section 5.2). The redundant code brings the
ternary model to within about 3 points of the float-weight model with binary hidden units (0.465 vs 0.497; the
float model had only 6,000 updates, so the true gap is probably larger).
Part of that gain comes from the network and part from the majority vote over copies (section 5.3).

Greedy generation is poor at every accuracy reached here (section 6). Prompted with "once upon a time", the
best model continues ", there was a zittl wen w  e a nw ...", which turns into letter salad. Free-running
generation is deterministic on a finite state space; the three models checked (b14, r1, b15) all enter an
exact cycle within 110 characters of the prompt.

## 2. The model and the metric

Model (exact hardware semantics, implemented literally in `src/exact_model.py`): state x(t) in {0,1}^N; units
0..4 hold bit k (k = 0..4) of the code of the current character, units 5..N-1 are hidden (this is for R = 1;
the redundant code below adds char units). All units update at once:

    C_i(t) = #{j: W_ij = +1, x_j(t) = 1} + #{j: W_ij = -1, x_j(t) = 0}
    T_i    = clip(theta_i + I_i, 1, F),   I_i = #{j: W_ij = -1}
    x_i(t+1) = 1  iff  C_i(t) >= T_i                    (equivalently sum_j W_ij x_j(t) >= theta_i)

W_ij in {-1, 0, +1} with exactly F nonzeros in every row. Generation starts at x(0) = [code('\n'), h0] and
feeds the whole new state back; teacher forcing overwrites the char units of each new state with the true
character.
A checkpoint holds W (int8), theta (int32), h0 (uint8) and the 30 codes in alphabet order
(`"\n ,.abcdefghijklmnopqrstuvwxyz"`); a code not in the table decodes as '#'.

**Redundant char code (R copies; runs b14, b15, b16).** Suggested by the main session during this work: each
of the 5 char bits is held by R units (R odd). Unit 5j + k is copy j of bit k (j = 0..R-1), so units 0..4 are
still copy 0, and units 5R..N-1 are hidden. Teacher forcing sets all copies to the true bit, and x(0) holds
code('\n') in all copies. The character a state encodes is read bit by bit as the majority over the R copies;
in generation the copies are fed back as computed, without any correction, since the hardware has no majority
step. The units are ordinary units, so the hardware is unchanged. A ternary row can now give a char bit an
effective weight of up to +-R. The checkpoint stores R (absent means R = 1).

**Metric (the only number called "val acc" below).** The validation split is the first `len // 20` = 997,181
characters of `data/open_k1000.txt`. The exact model is run once over the whole split as one continuous
teacher-forced stream from x(0) = [code('\n'), h0]; the prediction made from x(t) is compared with character t
of the split. A prediction counts as right only if all 5 bits are right, so 997,181 predictions are scored.
"Bit acc" is the fraction of the 5 x 997,181 output bits that are right.

**Monitoring metric ("fast acc").** During training, 64 chunks of 4,096 validation characters, evenly spaced
over the split, are run from h0 in parallel; the first 128 predictions of each chunk are not counted, which
leaves 253,952 scored predictions. It agrees with the val acc to within 0.002 for every exported model (for
example 0.3489 vs 0.3491 for b5). The starting state does not matter after 128 steps: for b2 the accuracy is
0.3283-0.3284 whether the chunks start from h0 or from random states, with 128 or 1,024 burn-in steps. Runs
that select checkpoints on the held-out tail (section 3) compute the same quantity on the last 300,000
characters of the training split instead; for their kept checkpoints it agrees with the val acc to within
0.0005.

## 3. Training method (`src/train_bin.py`)

**Forward pass = the exact integer model.** A float latent matrix A defines W = sign(A) on the F entries of
largest |A| in each row and 0 elsewhere, so every row has exactly F nonzeros. theta = round(latent), then
clamped so that T = theta + I lies in [1, F]; this clamped theta is what is exported, so `exact_model.py`
never has to clamp (0 clamped thresholds in all exports). A unit fires iff u = W x - theta + 0.5 > 0, which for
integer sums is the same as W x >= theta; the 0.5 puts the decision boundary midway between two integers.

**Backward pass = surrogate gradients.** A and the threshold latents receive the gradient of the integer
W and theta unchanged (straight-through). A hidden unit's step gets the surrogate derivative
sigmoid'(u/tau)/tau, with tau = 1. The loss is the binary cross-entropy of 0.5 u_k for every char unit k
(k = 0..5R-1) against the bit that unit should hold for the next character. The recurrence is a custom
autograd function (one matrix product per step forward and backward, one large product for the weight
gradient), checked against plain autograd to 1e-6.

**Data and optimizer.** Stateful truncated backpropagation through time: 128 parallel streams start at random
offsets in the training split (the remaining 95% of the file); each update processes the next 128 characters
of every stream (16,384 characters), and the binary hidden state is carried over to the next update, so no
burn-in is needed. Adam; learning rate 3e-3 for A and 9e-3 for theta; 300 warm-up updates; cosine decay
with a floor at 2% of the peak; gradient-norm clipping at 1.0; one thread per run.

**h0** is not trained: it is the hidden state at the last '\n' of the first 20,000 training characters when the
exact model runs from all zeros, i.e. a real state the network is in after a newline.

**Checkpoint selection.** The checkpoint kept is the evaluation point with the best fast acc. With `--ema`,
the exponential moving average of the latents (decay 0.999) is also turned into a ternary model and evaluated,
and the better of the two is kept. By default the fast acc is computed on the validation chunks; with
`--sel tail` the last 300,000 characters of the training split are removed from training and used instead, so
the validation split is untouched until the final evaluation. Warm restarts (`--init RUN.pt`) start from a kept
checkpoint with a new warm-up and cosine schedule.

**Export and verification.** The kept checkpoint is exported (W int8, theta int32, h0 uint8, code, R), and the val
acc is computed twice: by the training code (torch, the same forward pass that training uses) and by
`exact_model.py` (numpy, the literal C >= T formula). The script stops with an error if the two counts differ.
They were equal for every exported run. `src/train_bin_export.py` repeats the check once more when it copies a
run to `data/runs/best_N{N}_F{F}.npz` (with a suffix such as `_R1` where more than one model per N and F is
published). It also writes the JSON sidecar described in section 1.

## 4. Results

| run | N | F | R | code | method | updates | selected on | kept at | fast acc | val acc | correct | bit acc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| b2_n128_f64_tau1 | 128 | 64 | 1 | default | STE | 20,000 | val | 18,000 | 0.3275 | **0.3284** | 327,449 | 0.7176 |
| b5_n128_f64_code | 128 | 64 | 1 | opt | STE | 20,000 | val | 19,000 | 0.3489 | **0.3491** | 348,124 | 0.7491 |
| r1_n128_f64_code | 128 | 64 | 1 | opt | STE, EMA, lr 1e-3, restart of b5 | 15,000 | val | 1,000 | 0.3633 | **0.3646** | 363,547 | 0.7539 |
| b14_n128_f64_code_R5 | 128 | 64 | 5 | opt | STE, EMA | 20,000 | tail | 10,000 | 0.4650 | **0.4646** | 463,333 | 0.7967 |
| s1_from_d2_blend | 128 | 64 | 1 | default | two-stage from d2 | 10,000 | val | 8,000 | 0.2834 | **0.2845** | 283,677 | 0.6994 |
| b3_n128_f32_tau1 | 128 | 32 | 1 | default | STE | 15,000 | val | 12,000 | 0.3181 | **0.3191** | 318,219 | 0.7184 |
| b6_n64_f32_code | 64 | 32 | 1 | opt | STE, EMA | 15,000 | val | 15,000 | 0.2936 | **0.2947** | 293,874 | 0.7299 |
| b9_n64_f32_code_noise | 64 | 32 | 1 | opt | STE, EMA, noise 0.5 | 15,000 | val | 15,000 | 0.2802 | **0.2795** | 278,692 | 0.7249 |
| b10_n64_f32_code_tau05 | 64 | 32 | 1 | opt | STE, EMA, tau 0.5 | 15,000 | val | 14,000 | 0.2836 | **0.2835** | 282,732 | 0.7265 |
| r2_n64_f32_code | 64 | 32 | 1 | opt | STE, EMA, lr 1e-3, restart of b6 | 10,000 | val | 1,500 | 0.3026 | **0.3026** | 301,767 | 0.7343 |
| b15_n64_f32_code_R3 | 64 | 32 | 3 | opt | STE, EMA | 15,000 | tail | 14,000 | 0.3543 | **0.3546** | 353,559 | 0.7577 |
| b16_n64_f32_code_R5 | 64 | 32 | 5 | opt | STE, EMA | 15,000 | tail | 12,000 | 0.3374 | **0.3378** | 336,876 | 0.7579 |
| b7_n64_f64_code | 64 | 64 | 1 | opt | STE, EMA | 15,000 | val | 13,000 | 0.2135 | **0.2138** | 213,195 | 0.6921 |

Columns:
- **run**: name of the run; its log, settings and metrics are in `data/runs/<run>.{log,json}`, the latents in
  `<run>.pt`, the exported integer model in `<run>.npz`.
- **N, F**: number of units; nonzero weights per row.
- **R**: copies of each char bit (section 2); 1 = the plain 5-unit code.
- **code**: `default` = index in the alphabet string; `opt` = the table in `data/runs/code_opt.json` (section 5.5).
- **method**: `STE` = direct ternary training as in section 3; `two-stage` = start from the float-weight model d2,
  project to ternary, blend; `noise 0.5` = Gaussian noise (std 0.5) added to hidden pre-activations in training;
  `EMA` = EMA latents also evaluated; `restart of X` = warm restart from run X's kept checkpoint;
  `lr 1e-3` = peak learning rate 1e-3 instead of 3e-3.
- **updates**: training updates in this run (16,384 characters each); for restarts, the updates of the
  restart only.
- **selected on**: data used to choose the kept checkpoint: `val` = the 64 fast-acc chunks of the validation
  split; `tail` = the held-out last 300,000 characters of the training split (section 3).
- **kept at**: update at which the kept checkpoint was evaluated.
- **fast acc**: monitoring accuracy of the kept checkpoint, 253,952 predictions on the data named in
  "selected on".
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

*Interpretation (section 5.3 tests a prediction of it).* A ternary row cannot weight inputs unequally.
The 5 character bits can move a row's sum by at most 5, while its other F - 5 inputs can move it by up to
F - 5. For the current character to matter, the network must keep the hidden part of a sum close to the
threshold, which a float network does not need to do.

### 5.3 Test of the mechanism: a redundant char code

*Intervention.* If the +-1 limit on the char bits (section 5.2) holds the ternary model back, letting a row
weight the char bits more should help. With R copies of each char bit (section 2), a row can give a bit an
effective weight of up to +-R. b14 repeats b5 (N = 128, F = 64, optimized code, 20,000 updates, same learning
rates and schedule) with R = 5: 25 char units and 103 hidden units instead of 5 and 123. Two settings
differ, and neither favours b14. Its checkpoint was selected on the held-out tail instead of on validation. The
EMA model was also evaluated, but the kept checkpoint is the raw model, so EMA played no part.

*Observation.* b14 reaches val acc 0.4646 (463,333 correct) against 0.3491 for b5, 11.6 points more; its bit
acc is 0.797 against 0.749. It is ahead from the start:

| updates | 1,000 | 2,000 | 3,000 | 10,000 | mean of the last 5 evaluations |
|---|---|---|---|---|---|
| b5 (R = 1), fast acc on validation | 0.179 | 0.220 | 0.234 | 0.312 | 0.330 |
| b14 (R = 5), fast acc on the held-out tail | 0.276 | 0.326 | 0.380 | 0.465 | 0.460 |

b14 also beats r1, the best R = 1 model (0.3646). r1's kept checkpoint had 21,000 updates in total (b5's 20,000
plus 1,000 after the restart), b14's had 10,000.

*Observation (N = 64, F = 32, b6's budget of 15,000 updates).* R = 3 gives 0.3546 (b15) and R = 5 gives 0.3378
(b16), against 0.2947 for R = 1 (b6) and 0.3026 after b6's warm restart (r2). At N = 64, R = 3 leaves 49 hidden
units and R = 5 leaves 39.

*Mechanism check: one copy against the majority.* Under teacher forcing the hidden trajectory does not depend on
how the output is read. The accuracy of each copy read on its own can therefore be measured on the same stream
(the full validation split, exact-model semantics; `src/train_bin_analysis.py copies`):

| model | majority of the copies | each copy read alone (j = 0, 1, ...) |
|---|---|---|
| b14: N = 128, R = 5 | 0.4646 | 0.4184, 0.4196, 0.3728, 0.4394, 0.4284 |
| b15: N = 64, R = 3 | 0.3546 | 0.3485, 0.3434, 0.3404 |
| b16: N = 64, R = 5 | 0.3378 | 0.3368, 0.3106, 0.3227, 0.3141, 0.3404 |

The copies are far from identical. In b14, at 72% of the teacher-forced steps (full validation split) at
least one bit's 5 copies are not unanimous; the figure is 41% for b15 and 65% for b16.

*Interpretation.* Two effects add up.
- A single copy read alone is already 2.4-9.0 points better than b5 at N = 128, and 1.6-5.4 points better
  than b6 at N = 64. All copies read the same hidden state, so this part of the gain is in the network, not in
  the vote.
- The majority vote adds 2.5 points over the best single copy at N = 128 with R = 5, 0.6 points at N = 64 with
  R = 3, and nothing at N = 64 with R = 5 (0.3 points below its best copy). The vote acts as a fixed second
  threshold layer on top of R different output units, so it relaxes the one-layer limit of section 5.1 a little.

*Alternative explanation.* The single-copy gain fits the stronger char input of section 5.2, but this
experiment does not isolate it. With R = 5 the loss also has 25 output units instead of 5, which gives the
hidden units five times as much supervision. A run with the copies on the input side only would separate the
two effects; it was not done.

*Boundary.* At N = 64, R = 5 is worse than R = 3: giving up 20 of 59 hidden units costs more than the extra
copies gain. At N = 128 only R = 5 was tried.

### 5.4 Starting from the float solution does not help

*Observation.* s1 starts from d2, keeps the 64 largest weights of each row with their signs, rescales each row
(a positive row scale does not change a threshold unit), and blends the forward weights from float to ternary
over 3,000 updates: fast acc 0.497 at the start, 0.463 at one third, 0.324 at two thirds, 0.176 when the model
is exactly ternary. Plain STE training then recovers it to 0.283 by update 8,000 (val acc 0.2845), below b2
trained from scratch (0.328).

*Interpretation.* The float solution relies on graded weights (section 5.2) that have no ternary counterpart, so
little of it survives the projection.

### 5.5 Code table

`src/train_bin_codes.py` scores a code table with a counting proxy of the output layer: the next character's
bit k is predicted as [w_k . bits(c_t) + b_k(context) >= 0] with ternary w_k and, for every context
(c_{t-2}, c_{t-1}), the best threshold; the proxy is the fraction of 4 M training characters with all 5 bits
right. Local search by swaps and moves to the two unused codes raised the proxy from 0.462 (default table) to
0.561 (`data/runs/code_opt.json`, 1,500 steps, 9 minutes).

*Observation.* With everything else equal (N = 128, F = 64, 20,000 updates), the optimized table gives val acc
0.3491 (b5) against 0.3284 with the default table (b2). The gap is largest early (fast acc 0.18 vs about 0.10
at 1,000-2,000 updates) and is about 2 points over the last 5 evaluations (means 0.330 vs 0.308).

*Caveat.* One seed per table, and the checkpoint-to-checkpoint swings (section 5.8) are as large as the final
gap, so the size of the gain is not well measured; its sign is consistent over the whole run.

### 5.6 Settings that did not help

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

### 5.7 N and F

| N | F | R | best val acc | run |
|---|---|---|---|---|
| 128 | 64 | 5 | 0.4646 | b14 |
| 128 | 64 | 1 | 0.3646 | r1 (restart of b5) |
| 128 | 32 | 1 | 0.3191 | b3 (default code, 15,000 updates) |
| 64 | 32 | 3 | 0.3546 | b15 |
| 64 | 32 | 5 | 0.3378 | b16 |
| 64 | 32 | 1 | 0.3026 | r2 (restart of b6) |
| 64 | 64 | 1 | 0.2138 | b7 |

*Observation.* With N = 64, dense +-1 rows (F = 64 = N, no zero weights) are much worse than F = 32. With
N = 128, F = 32 and F = 64 are close with the default code (0.3191 after 15,000 updates vs 0.3284 after 20,000).
At the best F for each N (64 for N = 128, 32 for N = 64), N = 128 is better than N = 64 by about 6 points with
R = 1 (0.3646 vs 0.3026) and by 11 points with the redundant code (0.4646 with R = 5 vs 0.3546 with R = 3).

*Interpretation.* Dense +-1 rows have no zero weights, so every unit depends on every other unit and on all 5
character bits, and every weight change is a sign flip; the deterministic model was correspondingly erratic in
training (b7: fast acc between 0.05 and 0.21 over the last 6,000 updates).

### 5.8 Fragility, weight averaging and restarts

*Observation.* The exact accuracy of the raw latents swings by several points between evaluations 1,000-2,000
updates apart while the training loss stays flat (b2: 0.261 at 16,000, 0.328 at 18,000; b5: 0.321 at 18,000,
0.349 at 19,000, 0.326 at 20,000). The starting state is not the cause (section 2).

*Interpretation.* A few weight flips per update change discrete decisions throughout the recurrent dynamics; the
BCE loss averages over these changes, the all-5-bits accuracy does not. Selecting the best of 10-30 evaluation
points per run is therefore worth a few points, and choosing on the validation split itself could bias the
reported number upwards. Runs selected on the tail choose on the last 300,000 characters of the training split,
which those runs do not train on (r4 starts from b5, which did), so their val acc is free of this selection
effect. For r1, section 7 measures the effect and finds none.

*Observation.* The ternary model built from the EMA of the latents was worse than the raw latents while the
learning rate was high (b6 at 6,000 updates: 0.175 vs 0.230) and better once it was low (b6 at 15,000: 0.294 vs
0.265). After a warm restart of b5 at learning rate 1e-3 (r1), the raw model first dropped (0.26-0.34) while
the EMA model reached 0.363 after 1,000 updates, higher than any earlier checkpoint.

*Observation (restarts).* The warm restarts helped only through the EMA model shortly after the restart:
- r1 (b5 restarted at learning rate 1e-3, EMA 0.999): the kept checkpoint is the EMA model at update 1,000,
  val acc 0.3646 against b5's 0.3491. Later evaluations were lower (raw 0.26-0.34, EMA 0.32-0.35).
- r2 (b6 restarted the same way): kept at update 1,500, val acc 0.3026 against b6's 0.2947.
- r4 (b5 restarted at learning rate 3e-4, EMA 0.9995, selection on the held-out tail): its best was also an
  early EMA model (update 2,000, fast acc 0.362 on the tail); the raw model ranged from 0.18 to 0.35. It was
  stopped at update 17,200 to free a slot for the redundant-code runs and was never exported, so it has no
  val acc.
- b11 (a fresh R = 1 run planned for 36,000 updates, selection on the tail) was stopped at update 16,000 for
  the same reason (fast acc 0.31 on the tail at that point). It was not exported either.

*Interpretation.* Averaging the latents of a converged model with those of a few hundred perturbed updates gives
a better ternary model; continued training at the restart learning rate does not.

### 5.9 What a trained network looks like (b5, first 100,000 validation characters)

*Observation.*
- No hidden unit is constant. Hidden activity is sparse: the median unit is on 6.8% of the time (10th
  percentile 4.1%, 90th percentile 18%, maximum 93%).
- Output decisions are often marginal: for each output unit, 13-28% of its predictions have C - T in {-1, 0},
  so a single input change would flip that bit.
- Output rows use 3 to 5 of the 5 character bits; hidden rows use 4.6 on average.

*Interpretation.* Sparse activity is one way around the weak character input of section 5.2: when few hidden
inputs are on, a row's hidden sum varies over a small range, so the +-1 contributions of the character bits
decide more often. The many marginal output decisions fit the fragility seen in section 5.8.

## 6. Greedy samples (300 characters, `src/exact_model.py --gen 300`)

The strings below are exactly what `exact_model.py` prints (Python string syntax, so a newline shows as `\n`).
Each continues for 300 characters after the prompt. The JSON sidecars hold the continuations for 12 prompts.

1. Best model (b14: N = 128, F = 64, R = 5), from x(0), with no prompt:
   `python src/exact_model.py data/runs/best_N128_F64.npz --gen 300`

   ```
   'enuenujn a wei onna eenw a d wenn o we\nennn a nandw i i  i aonn  aon i ddd l a a d na de i enw d  i a d nan  a io tendw   w e  ament  o  wni se o o  i wann  d dwww e mo ea fe v  i wi   n  non nanme a   ni e i eenw a d wenn o we\nennn a nandw i i  i aonn  aon i ddd l a a d na de i enw d  i a d nan  a '
   ```

2. Best model, prompt "once upon a time":
   `python src/exact_model.py data/runs/best_N128_F64.npz --gen 300 --prompt "once upon a time"`

   ```
   'once upon a time, there was a zittl wen w  e a nw aod dowe  o  enwe  nn en onn  i wam n w   e te cen e w   w onn  i wam n w   e te cen e w   w onn  i wam n w   e te cen e w   w onn  i wam n w   e te cen e w   w onn  i wam n w   e te cen e w   w onn  i wam n w   e te cen e w   w onn  i wam n w   e te cen e w   w onn'
   ```

3. Best N = 64 model (b15: N = 64, F = 32, R = 3), prompt "once upon a time":
   `python src/exact_model.py data/runs/best_N64_F32.npz --gen 300 --prompt "once upon a time"`

   ```
   'once upon a time, ti ei  o  an imed geme danne  a  amvi  anww na  a  a en wa e  a  ann  ew a  amfimo  pe  a  i na  an wan ed den daw  d dend wa e  a  ann  ew a  amfimo  pe  a  i na  an wan ed den daw  d dend wa e  a  ann  ew a  amfimo  pe  a  i na  an wan ed den daw  d dend wa e  a  ann  ew a  amfimo  pe  a  i na  '
   ```

*Observation.* After a prompt the models produce the most common continuation for a few characters
(", there was a" in sample 2), then a mix of frequent letters and spaces with occasional word fragments, and
then repetition. The repetition is exact. Free-running generation is a deterministic map on a finite state
space, so it must end in a cycle. Measured on the full state, from x(0) and from the 12 prompt states of the
export (`src/train_bin_analysis.py cycles`):

| model | steps until the cycle is entered | cycle lengths found |
|---|---|---|
| b14 (N = 128, R = 5) | 14-108 | 34, 143, 189 |
| r1 (N = 128, R = 1) | 5-109 | 14, 31 |
| b15 (N = 64, R = 3) | 4-108 | 55, 67 |

Sample 2, for instance, ends in a repeating 34-character segment.

*Interpretation.* Teacher-forced accuracy below 0.5 is not enough for greedy text: one wrong character changes
the next predictions, and teacher forcing never shows the models their own errors. The redundant-code models
have an extra handicap in free running. Training always gives them unanimous copies as input (teacher forcing
sets all copies), but in free running the computed copies are fed back, and for b14 at least one bit's copies
disagree at 98% of the steps (67% for b15).

## 7. Caveats and open questions

- **One seed per configuration.** Differences of about 2 points between runs are within the swings between
  neighbouring checkpoints of one run (section 5.8), so small differences in the tables are not established.
- **Selection on validation data.** Runs selected on `val` choose their kept checkpoint on 253,952 validation
  characters, which are part of the 997,181 used for the val acc. For r1 the bias is not measurable: its val acc
  is 0.3634 on the 253,952 selection characters and 0.3650 on the other 743,229
  (`src/train_bin_analysis.py selbias`). If the selection had picked a
  checkpoint that happens to suit those characters, the first number would be the higher one. The best model,
  b14, and the N = 64 redundant-code models were selected on the held-out tail and are not affected.
- **Fragility is not understood.** The deterministic model's accuracy changes by up to 11 points between
  neighbouring evaluations even at learning rates below 1e-4 (r4: raw fast acc 0.24, 0.18 and 0.29 at updates
  12,000, 13,000 and 14,000, when its learning rate was about 8e-5).
  A candidate cause, not tested: with Adam, latents that sit at a rounding or top-F boundary move by about the
  learning rate per update whatever the size of their gradient, so integer thresholds and weights near a
  boundary flip back and forth; with sparse hidden activity a threshold change of 1 can change a unit a lot.
  Hysteresis on flips, or training through the averaged (EMA) latents, would be the next things to try.
- **The float diagnostics** were trained for 6,000 updates only and evaluated with the monitoring metric; they
  bound this model class only roughly.
- **The redundant-code result is one seed per setting.** The gain at N = 128 (11.6 points) is still well above
  the swings between neighbouring checkpoints (at most 3.5 points for b5 after update 10,000). b14 is ahead of
  b5 at every evaluation from update 1,000 on, and after update 3,000 its lowest fast acc (0.380) is above b5's
  highest (0.349).
- **Generation with R > 1 feeds back copies that disagree**, which training never shows the network (section 6).
  Training with the copies fed back as computed, or with noise on them, might help generation; not tried.
- **Not tried for lack of time:** R = 3 at N = 128; R = 5 with N = 64, F = 64 (queued, then cancelled); copies on
  the input side only (section 5.3); distillation from a GRU teacher; other learning rates and batch sizes for
  fresh runs; a code-table proxy with longer contexts; more than one seed.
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
python src/train_bin.py --name r4_n128_f64_code_lowlr --N 128 --F 64 --code data/runs/code_opt.json --init data/runs/b5_n128_f64_code.pt --steps 20000 --lr 3e-4 --tau 1 --eval_every 1000 --ema 0.9995 --sel tail   # stopped at 17,200, not exported
python src/train_bin.py --name b11_n128_f64_code_long --N 128 --F 64 --code data/runs/code_opt.json --steps 36000 --tau 1 --eval_every 1000 --ema 0.9995 --sel tail   # stopped at 16,000, not exported
python src/train_bin.py --name b14_n128_f64_code_R5 --N 128 --F 64 --R 5 --code data/runs/code_opt.json --steps 20000 --tau 1 --eval_every 1000 --ema 0.999 --sel tail   # best model

# exact models, N = 64
python src/train_bin.py --name b6_n64_f32_code --N 64 --F 32 --code data/runs/code_opt.json --steps 15000 --tau 1 --eval_every 1000 --ema 0.999
python src/train_bin.py --name b9_n64_f32_code_noise --N 64 --F 32 --code data/runs/code_opt.json --steps 15000 --tau 1 --noise 0.5 --eval_every 1000 --ema 0.999
python src/train_bin.py --name b10_n64_f32_code_tau05 --N 64 --F 32 --code data/runs/code_opt.json --steps 15000 --tau 0.5 --eval_every 1000 --ema 0.999
python src/train_bin.py --name r2_n64_f32_code --N 64 --F 32 --code data/runs/code_opt.json --init data/runs/b6_n64_f32_code.pt --steps 10000 --lr 1e-3 --tau 1 --eval_every 500 --ema 0.999
python src/train_bin.py --name b7_n64_f64_code --N 64 --F 64 --code data/runs/code_opt.json --steps 15000 --tau 1 --eval_every 1000 --ema 0.999
python src/train_bin.py --name b15_n64_f32_code_R3 --N 64 --F 32 --R 3 --code data/runs/code_opt.json --steps 15000 --tau 1 --eval_every 1000 --ema 0.999 --sel tail
python src/train_bin.py --name b16_n64_f32_code_R5 --N 64 --F 32 --R 5 --code data/runs/code_opt.json --steps 15000 --tau 1 --eval_every 1000 --ema 0.999 --sel tail

# publish runs as data/runs/best_N{N}_F{F}[suffix].{npz,json} (re-checks the val acc, writes boot states)
python src/train_bin_export.py b14_n128_f64_code_R5
python src/train_bin_export.py r1_n128_f64_code --chain b5_n128_f64_code --suffix _R1
python src/train_bin_export.py b3_n128_f32_tau1
python src/train_bin_export.py b15_n64_f32_code_R3
python src/train_bin_export.py b16_n64_f32_code_R5 --suffix _R5
python src/train_bin_export.py r2_n64_f32_code --chain b6_n64_f32_code --suffix _R1
python src/train_bin_export.py b7_n64_f64_code

# evaluate / sample any checkpoint with the exact integer model
python src/exact_model.py data/runs/best_N128_F64.npz --data data/open_k1000.txt     # about 30 s
python src/exact_model.py data/runs/best_N128_F64.npz --gen 300
python src/exact_model.py data/runs/best_N128_F64.npz --gen 300 --prompt "one day, "

# analyses quoted in sections 5.3, 6 and 7 (about 1 minute per model and analysis)
python src/train_bin_analysis.py copies data/runs/best_N128_F64.npz data/runs/best_N64_F32.npz data/runs/best_N64_F32_R5.npz
python src/train_bin_analysis.py cycles data/runs/best_N128_F64.npz data/runs/best_N128_F64_R1.npz data/runs/best_N64_F32.npz
python src/train_bin_analysis.py selbias data/runs/best_N128_F64_R1.npz
```

Each N = 128 run takes about 50-75 ms per update on one thread (about 20-25 minutes for 20,000 updates with
evaluations), an N = 64 run about 20-30 ms. The code gained options during the session (EMA, `--sel`, `--R`,
logging); the commands above give each run's settings with the current code, whose defaults keep the earlier
behaviour. Bit-identical reruns were not checked. One difference: b6 ran with an earlier EMA rule
that always kept the EMA model; under the current rule (keep the better of raw and EMA) the same checkpoint
(EMA at update 15,000, fast acc 0.2936; best raw 0.2931) is kept.
