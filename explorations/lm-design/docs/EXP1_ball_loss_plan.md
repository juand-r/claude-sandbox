# Experiment 1: cross-entropy over a ball around the predicted embedding (CPU pilot)

Approved by the user on 2026-12-19 ("Run that first experiment").

## Question

Does restricting cross-entropy to the vocabulary entries nearest the final hidden vector, with or without
a regression term pulling the hidden vector toward the target's embedding, give a better language model
from the same amount of training data than ordinary cross-entropy?

## Conditions

All models: GPT-style transformer, tied input/output embeddings, BPE vocabulary of 8,192, context 128.
All four losses share one output head: logits = s * cos(h, e_w), with learned scale s.

| Name | Training loss |
|---|---|
| full | cross-entropy over the full vocabulary |
| ball | cross-entropy over the k = 64 highest-scoring words, plus the target if it is not among them |
| ball_reg | ball + 1.0 * (1 - cos(h, e_target)) |
| reg | 1 - cos(h, e_target) only |
| ballfix16 | ball, with the scale frozen at 16 (added after the first launch, see Change log) |
| full_reg | full + lam * (1 - cos(h, e_target)) (stage 3) |
| *_ub | same loss with a fixed log-unigram logit offset (stage 3) |

"Ball" here is the k nearest words by cosine, not a fixed radius, because fixed k is easier to batch.
A fixed radius is a later variant.

Reference runs:
- full loss with a standard dot-product head (logits = h . e_w), to check that the cosine head is not
  handicapping everything.
- full loss at other model widths, to see what model size buys at each data budget (the baseline family
  the user and I agreed on).

## Data and protocol

- WikiText-103 raw. Training budgets are prefixes of the training split.
- Early stopping on the first 65,536 validation tokens (full-softmax CE; `reg` uses its own objective).
- Report full-softmax CE (nats per token) on the test split, with the best checkpoint.
  Two numbers for cosine-head models: with the learned scale, and with the scale refitted on validation.
  The refit matters for `reg`, whose scale is never trained, and shows whether ball losses leave the
  model badly calibrated over the words outside the ball.
- Diagnostics: fraction of positions whose target is in the top 64; mean pairwise cosine of
  embeddings (collapse check).

## Hardware constraint

No GPU in this container: 4 CPU cores. Measured training speed at width 128, 4 layers: about
3,300 tokens/s per single-threaded run (full loss), about 30% slower with the ball. Four runs go in
parallel. This limits the pilot to models of about 1M non-embedding parameters and budgets of a few
million tokens.

## Stages

1. [x] Head check: cosine head (scale learning rate x1, x10, init scale 30) vs dot head, 600 steps,
   2M budget, width 128. Test CE: 5.570, 5.567, 5.561 (cosine) vs 5.739 (dot). The cosine head is not a
   handicap. Chosen: scale lr x10, init scale 10. Runs: runs/chk_*.
2. [ ] Budgets 0.5M and 2M tokens: the four losses, the dot reference, widths 64 and 256 for full,
   seeds 1 and 2 for full at 2M. Width 128, 4 layers. max_steps 4000, eval every 100 steps, patience 5.
   Script: run_stage2.sh.
   First launch stopped after about 10 minutes (2026-12-19), see "Change log" below.
3. [ ] Stage 3 (queued 2026-12-19 23:40, starts when stage 2 frees cores; jobs_stage3.txt, run_queue.sh).
   User asked me to keep iterating on CPU for 12 hours. Early stage 2 curves show all ball losses far
   behind full CE, so stage 3 asks two questions that are useful whatever stage 2 ends up showing:
   - k sweep: ball with k = 256 and 1024 (learned scale). How does the gap close as the ball grows?
   - full_reg: full CE + lam * (1 - cos(h, e_target)), lam = 0.1 and 1. The user's "combined loss"
     without the ball: does the regression term help or hurt ordinary training?
   - Unigram-bias test (added 2026-12-19 23:50): ball and full with a fixed logit offset
     b_w = log p_unigram(w), estimated (add-one) from the same training prefix.
     Reason: at step 600 of the 2M budget the ball runs are at 7.3-7.5 nats on the early-stopping
     validation slice, worse than a unigram model (7.20 on full validation, computed from the 2M prefix),
     while full CE passes unigram level by step 100. Hypothesis: cross-entropy learns word frequency by
     pushing down rare words everywhere; the ball never sees most words, so it cannot. If the fixed
     bias closes most of the gap between ball and full, the hypothesis holds. Note: with the bias, the
     "ball" (top-k by logit) is no longer purely geometric; frequent words are favoured.
   Both budgets (0.5M, 2M), width 128, seed 0. Order: bias runs, full_reg, k sweep; 2M before 0.5M.
4. [ ] Look at stages 2-3 before spending CPU time on an 8M budget.

## Change log

- Stage 2, first launch. After 200 steps the ball runs had learned scale 4.6 (ball) and 4.1 (ball_reg),
  down from 10, while full CE runs were at 15. Only 35% of targets were in the top 64. Full-softmax
  validation CE with the learned scale was 8.46, near uniform (ln 8192 = 9.01).
  Explanation (derived, not measured separately): when the target is outside the ball, every
  candidate scores above it, so the derivative of the ball loss with respect to the scale,
  E_p[cos] - cos_target, is positive. The loss then always prefers a smaller scale, down to
  ln 65 at scale 0. Full CE has thousands of easy negatives that reward a large scale; the ball has none.
  Consequence: early stopping on learned-scale CE measured calibration, not what the model learned.
  Changes: (1) early stopping for all cosine-head runs now uses CE with the scale refitted on 16,384
  validation tokens (one scalar, same for all losses, including reg); (2) new condition `ballfix16`:
  ball loss with the scale frozen at 16, near where full CE puts it. Runs restarted from scratch.
- Stage 2, second launch, stopped after about 10 minutes. The scale refit was wrong for the ball runs:
  fitted scale 144 with CE 36.3, worse than 8.46 at the learned scale, which a minimizer cannot be.
  Cause: plain Newton steps. From a large starting scale (fits were warm-started from the previous
  fit) the softmax is nearly one-hot, CE'' is near zero, and steps overshoot. Reproduced on synthetic
  data (old fit: s=41, CE 13.75; optimum 4.83). Fix: safeguarded Newton (keeps a bracket around the
  minimum, bisects when a Newton step leaves it), tested against a grid search from five starting
  scales (test_lm.py). Lesson: the head check only exercised full-CE models, which start near the
  optimum; a numerical routine needs a test on the hard case before it is used for decisions.

## Reference points

Unigram model (add-one, from the training prefix), CE in nats/token on validation / test:
0.5M: 7.237 / 7.246; 2M: 7.197 / 7.210; 8M: 7.188 / 7.201. Uniform: ln 8192 = 9.011.

## Known weaknesses (decided in advance)

- k and lambda are not tuned; the baseline has no extra hyperparameters to tune.
- One seed per configuration in the pilot; differences smaller than seed noise cannot be read.
  Seed noise will be estimated with a few repeats of one configuration.
- Small models and small budgets; results may not carry to larger scales.
- 2026-12-20 01:55: rescheduling. The 2M runs hit the 4,000-step cap (full CE was still improving
  slowly at 8 epochs, so 2M full-CE numbers are slightly under-trained; this favours the ball losses,
  not the baseline). Remaining work was about 12 hours of CPU with about 9.5 left in the 12-hour window.
  Dropped: dot-head reference at 2M (the head check already showed the cosine head is not a handicap).
  run_stage2.sh and the stage 3 queue were stopped (running jobs kept) and replaced by one prioritized
  queue, jobs_queue2.txt: unigram-bias and full_reg at 2M first, then the 0.5M runs needed for a
  two-budget comparison, then a second seed, the k sweep and remaining references.
- 2026-12-20 02:25: unigram-bias result and second reorder. s3_ball_ub_d128_2000k was stopped at step
  700 (no test number; it ran on code without checkpoint saving). Its validation-slice CE (refitted
  scale) went 7.159 -> 7.109 over steps 100-700, at unigram level, with a refitted scale of only
  0.5-1.2: the best full-softmax CE comes from nearly ignoring the model's cosine scores. At its
  learned scale (about 6-7) CE was 8.0-8.3. For comparison at step 700: full_ub 5.39, ball
  without bias 7.42 (corrected 03:35; first written as 5.35 and 7.47, values from steps 800 and 600).
  So the bias closes only about 0.3 of a roughly 2-nat gap, and the frequency
  hypothesis is not sufficient. Revised hypothesis: the ball never pushes down the ~8,000 words
  outside the top 64; each can sit just below the 64th candidate, and together they hold much of the
  probability mass. The k sweep (k = 256, 1024) tests this, so it moved ahead of the 0.5M runs.
  New queue file: jobs_queue3.txt.
- 2026-12-20 04:50: full_reg with lam = 1 at 2M was about 0.03 nats ahead of full at equal steps
  (validation slice) after step 2,600, though behind early (5.468 vs 5.416 at step 700). To tell this
  from seed noise, added paired seeds 1 and 2 of full_reg lam = 1 at 2M (same seed = same
  initialization and data order as full with that seed). Low-value 0.5M references (widths 64 and
  256, dot head) moved to the end. New queue file: jobs_queue4.txt.
- 2026-12-20 05:55: about 5.5 h left, about 6 h queued. Moved all four 2M seed runs (full and full_reg lam=1, seeds 1-2) to the front, since they decide whether the full_reg gain is real. New queue: jobs_queue5.txt.
- 2026-12-20 08:35: full_reg lam=1 gain replicated in seed 1 (-0.047, same as seed 0). With about 3 h left and about 1.5 h per 0.5M run, reordered: full_reg lam=1 at 0.5M first, plus a paired seed-1 pair (full, full_reg) at 0.5M; reg at 0.5M moved back (outcome known). New queue: jobs_queue6.txt.
- 2026-12-20 09:05: seed 2 of the full_reg pair finished (-0.043). All 2M results final. docs/EXP1_report.md rewritten from verified result.json values (summary, interpretation, skeptic alternatives, GPU next steps) and rendered to docs/EXP1_report.pdf. Remaining: 0.5M cells (ball_reg, k1024, full_reg lam=1, full_ub, seed-1 pair).
- 2026-12-20 10:30: 0.5M results: full_ub 5.569, full_reg lam=1 5.574 (full 5.645). Gain appears only at the refitted scale; at the learned scale all three are 5.90-5.91. full_reg early-stopped at 3,600 vs 2,100 for full. Report section 5.2 updated.
- 2026-12-20 10:37: the container restarted and killed all four running jobs (s2_ball_reg_d128_500k at step 3,800, best val slice 6.702; s3_ball_k1024_d128_500k at step 2,200, best 5.551; the seed-1 pair at steps 800 and 500). train.py saves only at the end, so nothing could resume. Partial logs moved to trash/killed_by_restart/. With 48 min left, relaunched only the seed-1 pair (full, full_reg lam=1 at 0.5M) directly with --threads 2 each (about 0.76 s/step). The queue (run_queue.sh) was not restarted.
- 2026-12-20 11:20: seed-1 0.5M pair finished: full 5.631, full_reg 5.576 (-0.055 refitted; -0.078 at learned scale, where seed 0 gave +0.013). Both stopped near step 2,100-2,200, so the delayed-overfitting reading from seed 0 does not replicate. Report final; queue not restarted; CPU work for the 12-hour window ends here.
- 2026-12-20 (afternoon): user asked for (1) reading sparsemax and entmax (done, docs/papers_sparse_outputs.md), (2) a hierarchy idea (discussion), (3) a fair set+fallback scoring. Done as eval-only: eval_fallback.py, docs/EXP1b_fallback_eval.md. Ball models gain (7.394 -> 6.784 at 0.5M, k=64) but stay behind ordinary CE scored the same way (6.032); gap is recall of the set.
