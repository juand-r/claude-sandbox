# Working notes: binary threshold LM training (session started 2026-12-22 23:05 UTC)

Constraints: <= 2 CPU threads total, ~3 h wall clock, write only data/runs/, src/train_bin*.py,
src/exact_model.py, docs/TRAINING.md.

## Plan
- [ ] src/exact_model.py: numpy exact model (load npz, TF accuracy on the full val split as one continuous
      stream from x(0) = [code('\n'), h0], greedy generation).
- [ ] src/train_bin.py: exact forward (ternary top-F W, clamped integer thresholds, binary units),
      surrogate backward, stateful truncated BPTT, cosine LR, export npz + json, cross-check with exact_model.
- [ ] Diagnostic: float-weight / continuous-unit ceiling of this exact architecture (output is ONE threshold
      layer of [current char bits, hidden], hidden lags the char by one step).
- [ ] Main runs N=128 F=64; then N=64; F=32 if time.
- [ ] Code-table search with a cheap proxy (src/train_bin_codes.py) if time.
- [ ] docs/TRAINING.md with table, commands, samples.

## Observations / decisions
- Architecture note: prediction of c(t+1) is a single threshold layer of x(t) = [bits c(t), h(t)], and h(t) is
  computed from x(t-1), so the current char enters the prediction only linearly. A float reference with a
  two-layer path (GRU, tanh RNN) is therefore not the ceiling for this model class.

## Log
- 23:13 train_bin.py works; torch hard-model full-val eval == exact_model.py eval (smoke test, 84878/997181).
  Custom autograd Function for the recurrence (checked against autograd): 200 -> 50 ms/step (N=128, B=128, T=128, 1 thread).
- d1 float W + sigmoid units (dense, N=128): fast_acc 0.536 at 6k steps -> rough ceiling of this model class.
- b1 ternary F=64, tau=2: 0.10 (2k), 0.16 (4k), then loss rose, 0.12 (6k): unstable. Killed.
  Estimate: per-step BPTT gain ~ sqrt(F) * rms(sigmoid'(u/tau)/tau) with u ~ N(0, ~5.7^2): ~0.6 for tau=2,
  ~0.86 for tau=1 -> tau=2 loses temporal credit assignment quickly.
- b2 ternary F=64, tau=1: 0.12 (2k), 0.21 (4k), 0.26 (6k).
- d2 float W + binary step units (STE tau=1): 0.41 (1k), 0.47 (2k), 0.49 (3k) -> binary UNITS are not the
  bottleneck; the ternary/F-sparse WEIGHTS are. Note the char bits can move a ternary row's sum by at most +-5
  while the 59 hidden inputs move it by up to +-59.
- Next: two-stage (d2 -> project to ternary top-F, ramp blend 0->1, STE fine-tune).
- b2 (ternary F=64, tau=1, 20k): full val 0.3284 (best ckpt step 18k), torch == exact_model. fast_acc swings
  0.26-0.33 between evals while the train loss is flat -> fragile under weight flips. Start state does not matter
  (any h, 128 burn-in gives the same accuracy; continuous stream from x(0) 0.3276 on 200k chars).
- s1 (two-stage: d2 float -> project top-F, blend 0->1 over 3k steps, then STE): 0.46 at lam=0.33, 0.32 at
  lam=0.67, 0.18 at lam=1, recovered to 0.28 (full val 0.2845). Not better than direct STE. d2's hidden rows
  use char weights 4.6x the hidden weights; ternary rows cannot.
- b3 (ternary F=32, N=128, 15k): best 0.318 (12k), full val 0.3191. Similar to F=64.
- Code search (src/train_bin_codes.py): proxy 0.462 (default) -> 0.561 (data/runs/code_opt.json).
- b5 (= b2 with code_opt): 0.179 at 1k, 0.22 at 2k (b2: ~0.10, 0.12) -> code table helps, at least early.
- Added EMA of latents (--ema): evaluation and checkpoint use the EMA latents (training unchanged).
