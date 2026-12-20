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

Any condition that beats full at 0.5M gets a second seed.

## Infrastructure first

- train.py: resumable checkpoint at every evaluation (a container restart killed four runs on
  20 Dec), with a test that resuming gives the same result as running straight through.

## Log

- 21:07 plan written.
- 21:40 code done and tested (test_lm.py: hierarchy is a proper distribution, equals full softmax with one class, loss = -log p; full_ball interpolates; ball_rand with whole vocab = full; class maps; resume gives identical results). Smoke-tested all conditions. Hierarchy temperature fit reduced to 25 golden-section steps on 65,536 validation tokens (40 steps on all of validation was too slow). Queue jobs_exp2.txt started with MAXJOBS=2 THREADS=2.
- Read for this experiment (links in docs/papers_sparse_outputs.md): Goodman 2001, Mikolov et al. 2011, Grave et al. 2017. Prior evidence: frequency-binned two-level softmax costs some perplexity (Mikolov Table 3: 136 vs 123 at 100 classes on Penn; Grave Table 1: 166 vs 144 on Text8), similarity-based classes cost less. Prediction for hier_freq: slightly worse than full.
