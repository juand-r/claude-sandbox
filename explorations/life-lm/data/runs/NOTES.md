# Working notes: binary threshold LM training (session started 2026-12-22 23:05 UTC)

Constraints: <= 2 CPU threads total, ~3 h wall clock, write only data/runs/, src/train_bin*.py,
src/exact_model.py, docs/TRAINING.md.

## Plan
- [x] src/exact_model.py: numpy exact model (load npz, TF accuracy on the full val split as one continuous
      stream from x(0) = [code('\n'), h0], greedy generation). Later: R copies, prompt_state / run_free.
- [x] src/train_bin.py: exact forward (ternary top-F W, clamped integer thresholds, binary units),
      surrogate backward, stateful truncated BPTT, cosine LR, export npz + json, cross-check with exact_model.
- [x] Diagnostic: float-weight / continuous-unit ceiling of this exact architecture (output is ONE threshold
      layer of [current char bits, hidden], hidden lags the char by one step). d1 0.536, d2 0.497.
- [x] Main runs N=128 F=64; then N=64; F=32 (all done; see docs/TRAINING.md section 4).
- [x] Code-table search with a cheap proxy (src/train_bin_codes.py): data/runs/code_opt.json.
- [x] Redundant char code (main session's idea): R=5 at N=128 (b14), R=3/R=5 at N=64 (b15, b16).
- [x] Exports best_N*_F*[_R1|_R5].npz/json with boot states for the Life machine (src/train_bin_export.py).
- [x] docs/TRAINING.md with table, commands, samples.
- [ ] Not done: R=3 at N=128, R=5 at N=64/F=64 (cancelled), copies on the input side only, >1 seed.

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
- 00:18 (clock check: I had over-estimated elapsed time by ~1 h; plan re-made with ~1h45m left).
- b6 (N64 F32 code): 0.2947. b9 (+noise 0.5): 0.2795, raw model erratic -> noise does not help.
- b7 (N64 F64 = dense +-1, code): 0.2138; raw accuracy very erratic (0.05-0.21), EMA stable ~0.21.
- b5 (N128 F64 code, 20k): 0.3491 (kept at 19k) vs b2 (default code) 0.3284. Mean of last 5 evals 0.330 vs 0.308.
- r1 (restart b5, lr 1e-3, EMA 0.999): EMA 0.36 at 1k (better than b5), raw drops to 0.26-0.34; EMA ~0.35.
- r2 (restart b6, lr 1e-3): 0.3026.
- b10 (N64 F32 tau 0.5): ahead of b6 at 4-7k, not at 10-15k; final 0.2835 -> no gain.
- Added --sel tail: select checkpoints on the last 300k chars of the train split (held out), not on val.
- Running: r4 (restart b5, lr 3e-4, EMA 0.9995, sel tail), then b11 (fresh 36k, EMA 0.9995, sel tail).
- 00:50 main session suggested a redundant char code (R copies per bit, majority decode). Implemented --R
  (train_bin.py, exact_model.py; unit 5j+k = copy j of bit k). Checked: torch eval == exact_model for random
  R=3/R=5 models; R=1 regression on b6.npz unchanged (293874).
- r4 stopped at 17k (kept ckpt = EMA at 2k, tail fast 0.3621). b11 stopped at 16k (R=1; superseded by R=5).
- b14 (N128 F64 R5 code, 20k): fast 0.276 at 1k, 0.326 at 2k (b5: 0.179, 0.220) -> big gain.
- Queue: b15 (N64 F32 R3), b16 (N64 F32 R5), 15k updates each (same budget as b6).
- b14 done: val 0.4646 (463333/997181), kept at 10k (raw), sel tail; torch == exact_model. b5 under the same
  budget: 0.3491. Largest gain of the session.
- b15 (N64 F32 R3): 0.3546 (kept 14k). b16 (N64 F32 R5): 0.3378 (kept 12k). b6 (R1, same budget): 0.2947.
  At N=64, R=5 gives up too many hidden units (39 left vs 49 for R=3).
- 01:05 main session asked for boot states: train_bin_export.py now writes x0, the rules for x(0), teacher
  forcing and decoding, char_unit_indices, and 12 prompts with state_after_prompt + 300-char greedy continuation.
  exact_model.py got prompt_state() / run_free() (generate() unchanged in output).
- Exports (all re-checked against the run json): best_N128_F64 (b14, R5) 0.4646; best_N128_F64_R1 (r1) 0.3646;
  best_N128_F32 (b3) 0.3191; best_N64_F32 (b15, R3) 0.3546; best_N64_F32_R5 (b16) 0.3378; best_N64_F32_R1 (r2)
  0.3026; best_N64_F64 (b7) 0.2138.
- Selection bias of r1 (chosen on the 64 val chunks): inside the chunks 0.3634, outside 0.3650 -> none measurable.
- Mechanism of the R gain (src/train_bin_analysis.py copies): b14 single copies 0.373-0.439, majority 0.4646.
  So most of the gain is in the network (single copy >> b5's 0.349), the vote adds ~2.5 points. Confound not
  separated: 5x more output supervision with R=5. Copies are often not unanimous (TF and free running).
- Free-running generation ends in exact state cycles within ~110 steps (b14 lengths 34/143/189; r1 14/31).
- 01:2x main session: no further requests; finish docs + notes and stop. No more training.

## Reflection
- Went well: exact forward in training (torch == exact_model on every export, no clamping), the custom
  recurrence (4x faster), the code-table proxy, and the redundant code (largest gain).
- Went badly: I misjudged the clock by ~1 h once (00:18), and two long runs (r4, b11) were stopped unfinished to
  free slots. Lesson: check `date` before every planning decision, and plan with run lengths that fit the
  remaining time instead of starting long runs and killing them.
- Early runs selected checkpoints on val; --sel tail should have been the default from the start.
