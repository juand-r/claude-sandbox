# Experiment 2: hierarchy, sparse outputs, and softer versions of the ball

Started 20 Dec 2026, 21:07 UTC, for a 6-hour CPU window (the user: "please test out all these ideas").

## Ideas under test

From the chat of 20 Dec:

1. Hierarchy (the user): predict a coarse category first, then the word inside it. Partitions could be
   fixed, or dynamic, or soft. The user's version gives the fine signal only when the coarse guess was
   right.
2. Sparse output distributions: sparsemax and 1.5-entmax losses (papers read, docs/papers_sparse_outputs.md).
3. Softer versions of the ball (proposed by me, the user was unsure): blend of full and ball losses,
   and a hard switch from full to ball. Also ball plus random negatives.

## Common protocol

- 0.5M training tokens (the data-efficiency regime), width 128, 4 layers, seed 1, 2 CPU threads per run,
  two runs at a time. Paired baselines with the same seed and threads exist:
  s2_full_d128_500k_seed1 (test CE 5.631) and s3_full_reg_lam1_d128_500k_seed1 (5.576).
- Early stopping as in Experiment 1 (patience 5 evaluations of 100 steps, cap 4,000 steps).
- Metric: full-vocabulary test CE for every model that defines a proper distribution over all words
  (the hierarchy does). For sparse-output models, which give exact zeros, two numbers: full softmax with
  a refitted scale, and the set + fallback score of eval_fallback.py with the model's own support as
  the set.
- Temperature refit for the hierarchy: one multiplier on both levels' logits, fitted on validation at
  the end (early stopping uses the learned scales, unlike Experiment 1; noted as a protocol difference).

## Conditions, in priority order

| Name | What | Question |
|---|---|---|
| hier_freq | two levels, 90 classes (about sqrt of 8,192) by equal unigram mass, loss = class CE + word-in-class CE | does an exact class factorization help with little data? |
| entmax15 | 1.5-entmax loss on the cosine head | does a sparse output loss help language modelling? |
| hier_freq_gated | as hier_freq, word-in-class CE only when the predicted class was right | the user's gating |
| sparsemax | sparsemax loss | more sparsity |
| hier_kmeans | 90 classes from spherical k-means on the embeddings of the trained 0.5M full model (same data) | does a semantic partition help? |
| hier_dynamic | each word belongs to the class whose learned vector is nearest; reassigned every 100 steps | dynamic partition |
| full_ball_blend | 0.5 full + 0.5 ball (k = 64) | softer ball |
| switch | full until step 1,000, then ball (k = 64) | warm start, then ball |
| ball_rand | ball (k = 64) plus 256 random words per position | does a little gradient on the tail fix the ball? |
| full_cls_kmeans_lam1 | added 00:00 (mine, after the split analysis). Flat full softmax, plus lam = 1 times -log of the softmax mass of the target's k-means class (classes as in hier_kmeans). A soft form of the user's "feedback on whether the category was right" that keeps the full softmax. Equivalent to weighting the class part of the CE by 2. | does extra coarse-level signal help with little data? |
| hier_shortlist500 | added 22:00. The 500 most frequent words (61.5% of training mass) get a class each in the root softmax; the other 7,692 words go into 50 frequency bins | is the hard class decision among frequent words what costs the hierarchy? (adaptive-softmax shortlist, Grave et al. 2017) |

Any condition that beats full at 0.5M gets a second seed.

## Infrastructure first

- train.py: resumable checkpoint at every evaluation (a container restart killed four runs on
  20 Dec), with a test that resuming gives the same result as running straight through.

## Log

Times are UTC and approximate (read from the clock at nearby commands).

- 21:07 plan written.
- 21:40 code done and tested (test_lm.py: hierarchy is a proper distribution, equals full softmax with one class, loss = -log p; full_ball interpolates; ball_rand with whole vocab = full; class maps; resume gives identical results). Smoke-tested all conditions. Hierarchy temperature fit reduced to 25 golden-section steps on 65,536 validation tokens (40 steps on all of validation was too slow). Queue jobs_exp2.txt started with MAXJOBS=2 THREADS=2.
- Read for this experiment (links in docs/papers_sparse_outputs.md): Goodman 2001, Mikolov et al. 2011, Grave et al. 2017. Prior evidence: frequency-binned two-level softmax costs some perplexity (Mikolov Table 3: 136 vs 123 at 100 classes on Penn; Grave Table 1: 166 vs 144 on Text8), similarity-based classes cost less. Prediction for hier_freq: slightly worse than full.
- 22:00 entmax took 3.6 s/step with a full sort over 8,192 words. Switched to the package's exact top-k (k = 128, it doubles k when the support is larger); killed and resumed from step 200. Still about 3 s/step.
- 22:00 Read Morin & Bengio 2005 and Mnih & Hinton 2008 in full; notes for all five hierarchy papers in docs/papers_hierarchical_outputs.md. Mnih & Hinton is the only one where a hierarchy beats the flat model, and it needed words at several leaves and a tree built from the model's own features.
- 22:00 eval_support.py: support + fallback score for entmax/sparsemax models (the model's own support is the set, temperature and eps fitted on validation). Tested (proper distribution, loss = -log q).
- 22:05 Added hier_shortlist500. Reordered the remaining queue by priority into jobs_exp2b.txt (kmeans, gated, shortlist, dynamic, full_ball, switch, ball_rand, sparsemax); the old queue runner was stopped, its running jobs kept. Sparsemax went last: entmax already tests sparse outputs and sparsemax would be as slow.
- 22:05 Progress: hier_freq trails full by 0.16 nats at step 700 (validation slice); entmax trails by about 1 nat at step 300 (softmax-refit metric).
- 22:32 hier_freq finished: test CE 5.720 at the fitted temperature (t = 0.71), full is 5.631, so +0.089. Best step 1200, against 2100 for full.
- 22:35 Protocol error found and fixed. Hierarchy runs early-stopped on CE at the learned scales, while the full baseline early-stops on CE at a refitted scale. The full model's learned-scale CE also peaks near step 1200 (5.688) while its refitted CE keeps improving to step 2100, so the hierarchy was probably stopped too early. Fix: at each evaluation the hierarchy now fits its temperature on the same 16,384 validation tokens the cosine head uses (golden section, 13 steps, log t to about 0.01), and early-stops on CE at that temperature. Test added (sampled data at t = 2: 13-step and 25-step fits agree within 0.01 in log t, fitted t = 1.90). The old hier_freq run is kept as runs/e2_hier_freq_eslearned_500k_seed1 (its result.json still says the old name). The kmeans run had just started under the old protocol; it was killed and its partial run moved to trash/old_protocol. New queue jobs_exp2c.txt: kmeans, freq (rerun), gated, shortlist, dynamic, full_ball, switch, ball_rand, sparsemax.
- 22:45 analyze_hier.py (tested: imposing the hierarchy's own classes recovers its two levels). On the old-protocol hier_freq: class CE 3.709 vs 3.647 for the full softmax with the same classes imposed; within-class CE 2.011 vs 1.984. Totals reproduce the result files (5.720, 5.631). So 0.062 of the 0.089 loss is in choosing the class. Hypothesis (mine): a frequency bin is a set of unrelated words, and one class vector cannot represent their summed mass as well as the sum over the words' own vectors does. Prediction: k-means classes close much of the class-level gap.
- 23:00 entmax15 finished: best step 1100; softmax-refit test CE 6.701 (+1.07 vs full). Learned scale fell to 3.5 (full: 35), embeddings nearly orthogonal on average (mean pairwise cos 0.014 vs 0.29).
- 23:40 eval_support.py on entmax15 (first attempt with a 25-step fit on 65k tokens took over 28 min under CPU contention; killed, refit reduced to 13 steps on 16,384 tokens, as early stopping does). Support + fallback test CE 6.066 at t = 1 and 6.062 at the fitted t = 1.11. Support is large: mean 816 words, median 667, 90th percentile 1,836, recall 0.765. For comparison the seed-0 full model's own top-1,024 set has recall 0.850 and set + fallback CE 5.733 (EXP1b). Running eval_fallback on the paired seed-1 full model for a paired comparison.
- 23:45 Paired seed-1 full model, set + fallback: k = 64: recall 0.587, 6.009; k = 256: 0.718, 5.845; k = 1,024: 0.848, in-set CE 4.599, 5.719. Entmax's own support (mean 1,024 words at fitted t): recall 0.790, in-set CE 4.694, 6.062. The softmax model's top-256 set already beats entmax's learned support.
- 23:55 hier_kmeans and the rerun of hier_freq (new protocol) track 0.07-0.08 nats behind full on the validation slice at matched steps.
- 00:00 Added loss full_cls (lm.py class_marginal_logp; tests: matches brute force, lam = 0 equals full). The auxiliary class map is a plain attribute set by train.py, so the model config stays flat and evaluation is the usual cosine-head path. Smoke-tested. Queue restarted as jobs_exp2d.txt (gated, shortlist, dynamic, full_ball, switch, full_cls_kmeans, ball_rand, sparsemax); kmeans and freq keep running under the old runner and were left out of the new file so they are not launched twice. Sparsemax is unlikely to finish in the window.
- 00:35 hier_kmeans still improving at step 3400 (5.552), likely runs to the 4,000-step cap. Queue reordered to put the user's own ideas first: jobs_exp2e.txt (gated, dynamic, shortlist, full_cls_kmeans, full_ball, switch, ball_rand, sparsemax). About four more runs fit in the window; the rest keep running after the report.
- 00:55 hier_kmeans finished: test CE 5.671 (+0.040 vs full), best step 3400 of 3,900. Split: class CE 2.961 vs 2.933 (+0.028), within-class 2.710 vs 2.698 (+0.012); top-class accuracy 0.337 vs 0.336.
- 01:20 hier_freq (new protocol) finished: test CE 5.668 (+0.037), best step 3800, stopped by the 4,000-step cap (so it may not have converged). Split: class 3.667 vs 3.647 (+0.020), within-class 2.001 vs 1.984 (+0.017). Under the old protocol the same configuration gave +0.089: more than half of that gap was the early-stopping protocol. With the fair protocol k-means classes do no better than frequency bins, so my hypothesis that the class level is the weak point, and that semantic classes fix it, is NOT supported; the 0.062 class-level gap of the old run was mostly undertraining.
- 01:25 hier_freq_gated stopped by hand at step 1000 (val 6.434 vs 5.651 for ungated at the same step; the gap shrank from 0.94 at step 300 to 0.78 at step 1000). Its ckpt_last.pt is kept, so it can be resumed. Reason: it would need about two more hours, the conclusion is clear, and the slot lets the fast full-softmax variants finish inside the window. New queue jobs_exp2f.txt: full_cls_kmeans, full_ball, switch, shortlist, ball_rand, sparsemax. hier_dynamic keeps running.
- 01:41 hier_dynamic stopped by hand at step 800 (resumable): validation 5.884, 0.19-0.48 nats behind fixed frequency bins at steps 500-800, with large jumps at reassignments (largest class swings between about 900 and 2,600 words; 89-90 of the 90 classes stay non-empty). It would need about 1.8 more hours; stopped so that full_ball and switch (the user's warm-start questions) finish in the window. Queue jobs_exp2f.txt continues.
- 02:39 full_cls_kmeans_lam1 finished: 5.633 (+0.002), best step 3300. full_ball_lam0.5 finished: 5.693 (+0.062), best step 1200. switch1000_ball and hier_shortlist500 running past the window. Report written (docs/EXP2_report.md, .pdf).
- 02:52 switch1000_ball: identical to full until step 1000 (5.575), then 6.020, 6.168, 6.269, 6.347 at steps 1100-1400; added to the report. Window ends; queue left running (switch tail, shortlist, then ball_rand, sparsemax).
