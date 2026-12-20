# Experiment 1: cross-entropy over a ball around the predicted embedding

CPU pilot, 19-20 December 2026. All results here are final. Two 0.5M-token runs (ball_reg, and ball
with k = 1,024) were lost to a container restart before their test evaluation (Section 7).

## Summary

The idea under test: treat the final hidden vector of a language model as a predicted word embedding,
and compute the training loss only over the vocabulary entries nearest to it (the "ball"). A
regression term that pulls the hidden vector toward the target word's embedding was tried alone and in
combination. The goal was data efficiency.

1. The ball loss does not work at this scale. With the 64 nearest words, test cross-entropy is about
   2 nats worse than ordinary cross-entropy at the same model size and data, and no better than a
   unigram model that ignores context. Ordinary cross-entropy trained on 0.5M tokens beats every
   64-word ball variant trained on 2M tokens.
2. The ball model never learns to order the words outside its neighbourhood. Inside it, the model is
   sharp; for two thirds of tokens it is about as uncertain as a uniform guess. Growing the ball
   closes the gap steadily; with 1,024 words it is 0.09 nats behind. Two other explanations were
   tested and account for only a small part of the gap: the shrinking softmax scale, and missing
   word-frequency information.
3. The regression term alone collapses all hidden states and embeddings toward one direction, as
   predicted before the run.
4. The regression term added to ordinary cross-entropy (weight 1) lowers test cross-entropy by
   0.043-0.047 nats in three out of three paired seeds at 2M tokens. The gain is small, consistent,
   and was still growing when training stopped. The term also spreads the word embeddings out almost
   evenly. At 0.5M tokens the gain is 0.055-0.071 nats in two paired seeds at the refitted scale; at the
   learned scale it holds in one seed and not the other.
   This is the one positive result and the natural candidate for a larger run.

Scope: 4-layer models with 0.2M-3.2M parameters outside the embedding table, WikiText-103, budgets
of 0.5M and 2M tokens, one seed for most conditions. Nothing here says what happens at larger scale.

## 1. Question

The idea (docs/IDEAS.md, item 1b) came from the user: predict an embedding, take the vocabulary
entries near it, and do the softmax over those only. The user asked what happens when the target is
not in the ball, and whether to combine cross-entropy with a squared-error (regression) loss.

The question for this experiment: does any of these losses give a better language model from the
same amount of training data than ordinary cross-entropy?

"Better" means one thing throughout: full-softmax cross-entropy (CE) on held-out text, in nats per
token. Lower is better. For orientation, uniform guessing over the 8,192-word vocabulary scores
ln 8192 = 9.01. A unigram model (word frequencies, no context) scores 7.21 on test when estimated
from 2M training tokens, and 7.25 from 0.5M.

## 2. Setup

Model. A GPT-style transformer with 4 layers and a context of 128 tokens. Width is 128 unless
stated, which gives 0.79M parameters outside the embedding table and 1.86M in total. Input and output
embeddings are tied, so "the embedding of the next word" and "the output vector of the next word" are
the same vector.

Output head. The model scores word w as s * cos(h, e_w): the cosine between the final hidden vector h
and the word's embedding e_w, times a learned scale s. Every condition uses this head, so conditions
differ only in their training loss. A 600-step check found this head no worse than the usual
dot-product head: CE 5.56-5.57 for three cosine variants against 5.74 for the dot product
(runs/chk_*).

Conditions:

| Name | Training loss |
|---|---|
| full | ordinary cross-entropy over all 8,192 words |
| ball | cross-entropy over the 64 highest-scoring words, plus the target if it is not among them |
| ball_k256, ball_k1024 | the same with 256 or 1,024 words |
| ballfix16 | ball, with the scale frozen at 16 instead of learned |
| ball_reg | ball + 1.0 * (1 - cos(h, e_target)) |
| reg | 1 - cos(h, e_target) alone |
| full_reg | full + 1.0 * (1 - cos(h, e_target)); full_reg_lam0.1 uses weight 0.1 |
| full_ub, ball_ub | full or ball, with a fixed offset log p_unigram(w) added to every word's score |

The "ball" is the k highest-scoring words. For the cosine head these are the k nearest words by
angle. A fixed count is easier to batch than a fixed radius. Always including the target keeps the
loss defined when the target is outside the ball. The regression term uses cosine rather than squared
distance, so that it measures the same geometry as the output scores.

Data. WikiText-103, tokenized with a byte-level BPE vocabulary of 8,192 types, trained once on the
first 100M characters of the training split. Training budgets are prefixes of the training split.

Protocol. Each step uses 32 random windows of 128 tokens from the budget, so small budgets are seen
for many epochs. Every 100 steps, CE is measured on the first 65,536 validation tokens. Training stops
after 5 evaluations without improvement, or at 4,000 steps (8 epochs of the 2M budget). The best
checkpoint is evaluated on the full test split (325,044 tokens). Runs with the same seed share the
initialization and the order of training batches.

Scale refit. Every reported CE uses the scale s refitted on validation data: one scalar per model,
the same treatment for every loss. Without the refit, the comparison would mostly measure the scale.
The ball losses push the learned scale to values that are badly wrong for full-softmax prediction
(Section 4.1), and reg never trains the scale at all. For ordinary cross-entropy the refit lowers
test CE by 0.01-0.06 nats at 2M tokens, and by 0.25 nats at 0.5M, where the model overfits and the
learned scale is too confident.

Compute. One machine with 4 CPU cores and no GPU. Four single-threaded runs at a time, at 2-3 seconds
per step. This is why everything is small.

## 3. The ball loss fails

Test CE, width 128, seed 0:

| Condition | 0.5M tokens | 2M tokens |
|---|---|---|
| full | 5.645 | 4.974 |
| ball (k = 64) | 7.394 | 7.224 |
| ballfix16 | 7.169 | 6.906 |
| ball_reg | not finished (see note) | 6.892 |
| reg | 7.598 | 7.551 |
| unigram model (reference) | 7.246 | 7.210 |

Note. The 0.5M ball_reg run was killed by a container restart at step 3,800 of 4,000, before its test
evaluation. Its best CE on the validation slice was 6.702, against best values of 7.065 for ballfix16 and 7.282 for
ball on the same slice.

![Validation CE during training at the 2M-token budget. The 64-word ball losses level off near the unigram line, ordinary cross-entropy keeps improving, and reg collapses after 100 steps.](figs/exp1_2000k_main.png)

Observation. At 2M tokens, every 64-word ball variant ends 1.9-2.3 nats behind ordinary
cross-entropy, at or barely below the unigram model. At 0.5M tokens the gap is 1.5-1.8 nats.

Observation. More data hardly helps the ball. From 0.5M to 2M tokens, ball improves by 0.17 nats and
full by 0.67. Ordinary cross-entropy on 0.5M tokens (5.645) beats every 64-word ball variant on 2M
tokens (the best is 6.892).

Caveat. The 2M runs with ordinary cross-entropy were still improving at the 4,000-step cap, so the gap
at that budget is, if anything, understated.

## 4. Why the ball fails

Three explanations were tested in turn. The first two account for a small part of the gap; the third
accounts for most of it.

### 4.1 The shrinking scale: a symptom

Observation. In the first 200 steps of the ball runs, the learned scale fell from 10 to about 4.5,
while ordinary cross-entropy raised it to about 15. With the learned scale, the ball models'
full-softmax validation CE was 8.46, close to uniform.

Explanation, derived from the loss. When the target is outside the ball, all candidates score higher
than it. The derivative of the ball loss with respect to the scale is then E_p[cos] - cos_target,
which is positive, so a smaller scale always lowers the loss, down to ln 65 at scale 0. The target is
in the top 64 for only 28% of positions at step 100 and for 45-52% at the end of training, so this
pressure never goes away. Ordinary cross-entropy has thousands of easy negatives that reward a large
scale.

Test. Freezing the scale at 16 (ballfix16) removes the pressure. It helps a little: 6.906 against
7.224 at 2M tokens. The gap to full stays at 1.9 nats.

### 4.2 Word frequency: a small part

Hypothesis. Ordinary cross-entropy learns word frequencies by pushing rare words down everywhere. The
ball never sees most words, so it might not learn frequencies. The ball runs' early CE, worse than
the unigram model, fits this.

Test. Add the log-unigram offset, estimated from the same training prefix, to both ball and full. If
frequency were the problem, the offset would close most of the gap.

Observation. At step 700 of the 2M budget (validation slice, refitted scale): ball with the offset
scored 7.11, ball without it 7.42, and full with the offset 5.39. The offset closes about 0.3 of a
2-nat gap.

A further detail. The refitted scale of the ball-with-offset model was only 0.5-1.2. In other words,
the best full-softmax predictor nearly ignores the model's own scores and falls back on the offset.
This run was stopped at step 700 to free a CPU core, so it has no test number.

### 4.3 The ball model knows nothing outside its neighbourhood

Hypothesis. The ball loss only pushes down the k words currently nearest the hidden vector. The other
8,100 or so words never get a gradient as negatives, so their scores are never put in any useful
order.

Test 1: where the probability goes. analyze_tail.py measures this for the 0.5M checkpoints, on the
validation slice at the refitted scale:

| | full | ball (k = 64) |
|---|---|---|
| CE | 5.51 | 7.28 |
| probability mass outside the top 64 | 0.43 | 0.77 |
| target among the top 64 | 0.60 | 0.45 |
| median rank of the target | 20 | 143 |
| mean probability of the target | 0.070 | 0.075 |
| median per-token loss | 5.21 | 8.83 |
| tokens with loss below 1 nat | 5.4% | 7.8% |
| tokens with loss between 8 and 10 nats (uniform is 9.01) | 13.7% | 66.0% |

![Per-token loss histograms at the 0.5M budget. The ball model is bimodal: a spike of confident hits near 0 and a large mass near the uniform level.](figs/exp1_500k_losshist.png)

Observation. The ball model is bimodal. It has more confident hits than ordinary cross-entropy and a
slightly higher mean probability on the target. But for two thirds of tokens its loss is about that
of a uniform guess. Mean probability hides this; cross-entropy, which averages log probabilities,
does not.

Test 2: the size of the ball. Test CE at 2M tokens:

| Ball size k | Test CE | Gap to full (4.974) |
|---|---|---|
| 64 | 7.224 | 2.25 |
| 256 | 5.746 | 0.77 |
| 1,024 | 5.063 | 0.09 |

![Validation CE for ball sizes 64, 256 and 1,024 against ordinary cross-entropy, 2M tokens. The curves approach full cross-entropy as the ball grows.](figs/exp1_2000k_ksweep.png)

Observation. The gap shrinks steadily as the ball grows. With an eighth of the vocabulary in the
ball, the loss is within 0.09 nats of ordinary cross-entropy.

Interpretation. Inside its neighbourhood, the ball model ranks words as sharply as the full model.
Outside it, all words sit at about the same score, so whenever the target is not among the few
candidates, the model is close to uniform. Both tests point the same way.

## 5. The regression term

### 5.1 Alone, it collapses

Prediction, made before the run: with learned embeddings, pulling the hidden vector toward the target
embedding is minimized by mapping every hidden vector and every embedding to one direction.

Observation. At 2M tokens, the mean cosine between hidden vector and target embedding went from 0.64
at step 100 to 0.96 at step 200 and 0.999 at step 500. Meanwhile validation CE rose from 7.52 to 8.87,
near uniform. Early stopping kept the step-100 checkpoint (test 7.551). The same happened at 0.5M
tokens (cosine 0.65 to 0.999; test 7.598).

### 5.2 Added to cross-entropy, it helps slightly

Test CE at 2M tokens, as paired comparisons:

| Seed | full | full_reg (weight 1) | difference |
|---|---|---|---|
| 0 | 4.974 | 4.927 | -0.047 |
| 1 | 4.970 | 4.923 | -0.047 |
| 2 | 4.964 | 4.921 | -0.043 |

Observation. With weight 1, the regression term lowers test CE by 0.043-0.047 nats in all three
seeds. The seed-to-seed spread of full is 0.010. The result does not depend on the refit: at the
learned scale the differences are -0.047, -0.046 and -0.044.

Observation. The learning curves have the same shape in every seed. full_reg is behind by 0.06-0.08
nats early, crosses zero after about 8M tokens seen (step 2,000), and is still pulling ahead at the
4,000-step cap.

Two smaller variants, seed 0 only. With weight 0.1 the difference is -0.004, inside the seed spread.
The log-unigram offset on ordinary cross-entropy (full_ub) gives -0.022.

![Validation CE of each variant minus ordinary cross-entropy with the same seed, 2M tokens. The three weight-1 seeds cross zero together near step 2,000.](figs/exp1_2000k_fullvariants.png)

At 0.5M tokens, test CE. Seed 0 has a third run with the log-unigram offset (full_ub). The seed-1
pair was rerun after a container restart with 2 CPU threads per run instead of 1; both runs of the
pair used the same setting.

| | full, seed 0 | full_reg, seed 0 | full_ub, seed 0 | full, seed 1 | full_reg, seed 1 |
|---|---|---|---|---|---|
| test CE, refitted scale | 5.645 | 5.574 | 5.569 | 5.631 | 5.576 |
| test CE, learned scale | 5.896 | 5.909 | 5.914 | 5.889 | 5.811 |
| best step | 2,100 | 3,600 | 2,600 | 2,100 | 2,200 |
| mean pairwise cos between word embeddings | 0.284 | 0.033 | 0.143 | 0.287 | 0.037 |

Observation. At the refitted scale, full_reg beats full by 0.071 (seed 0) and 0.055 (seed 1), a
little more than at 2M tokens.

Observation. At the learned scale the two seeds disagree: -0.078 for seed 1, +0.013 for seed 0. All
models are overconfident at this budget; their learned-scale CE is 0.23-0.35 nats worse than the
refitted one. So the 0.5M comparison depends on the refit more than the 2M one does.

Observation. In seed 0, full_reg kept improving on validation until step 3,600, against 2,100 for
full. In seed 1 both stopped at about the same point (2,200 and 2,100). The delayed-overfitting
reading that seed 0 suggested does not hold up in seed 1.

Geometry. analyze_geometry.py compares the paired seed-1 runs at 2M tokens on the validation slice:

| | full | full_reg |
|---|---|---|
| mean cos(h, e_target) | 0.134 | 0.390 |
| mean cos(h, e of the top-scoring word) | 0.233 | 0.536 |
| mean pairwise cos between word embeddings | 0.355 | 0.020 |

The first row is partly by construction, since the regression term trains exactly that quantity. The
third row is not. Ordinary cross-entropy packs the embeddings into a narrow cone (mean cosine 0.36),
while the regression term spreads them out almost evenly (0.02).

Nearest neighbours of eight probe words look about equally sensible for both models. For example,
for " quickly": rapidly, slowly, gradually, subsequently, completely (full) and rapidly, gradually,
slowly, completely, subsequently (full_reg). This small qualitative probe shows no interpretability
gain in the embedding neighbourhoods. An earlier comparison that seemed to favour full_reg had set a
2M-token full_reg model against a 0.5M-token full model; the difference came from the data.

Alternative explanations a skeptic would raise. None was tested.

- The term may act as a generic regularizer on the embedding table. Any regularizer that spreads the
  embeddings might do as well.
- The gain may depend on the cosine head. It was not tried with a dot-product head.
- Three seeds of one model size on one dataset is a narrow base for a 1% effect.

### 5.3 Added to the ball

At 2M tokens, ball_reg (6.892) is no better than ballfix16 (6.906). Its embeddings became nearly
parallel, with a mean pairwise cosine of 0.87. Inferred explanation: with the ball, nothing pushes
most words apart, and the regression term pulls them together.

## 6. What this means for the lexical-retrieval idea

This section is interpretation, not measurement.

The ball loss throws away most of the negatives. Ordinary cross-entropy sends a gradient to every
word's score at every step; the 64-word ball sends it to at most 65 of 8,192. The experiment says the
model needs that information to order the vocabulary. Restricting the loss to a neighbourhood, even
one the model chose itself, costs far more data than it could save. At this scale, and with these
settings, the output-level ball is not a useful training loss for data efficiency.

The geometric picture behind the idea survives in one sense. The ball model learns sharp
neighbourhoods, with more confident hits than ordinary cross-entropy. What it cannot do, trained only
on neighbourhoods, is place the rest of the vocabulary.

For idea 1 (attention over the vocabulary inside every layer) the result does not transfer directly.
A per-layer read from the vocabulary does not have to produce a calibrated distribution over all
words. But a cheap version would attend only to the top k vocabulary entries, and then the same
blindness could appear: entries outside the top k would get no gradient. Recommendation: build the
per-layer version with dense attention over the whole vocabulary first, and sparsify only after
measuring what sparsity loses.

The regression term is the part of the user's suggestion that helped. Added to ordinary
cross-entropy, it gives a small, consistent gain and a very different embedding geometry. Whether the
gain grows, shrinks or vanishes with scale is the first thing to find out on a GPU.

## 7. Limitations

- Small models and budgets, one dataset (WikiText-103), one tokenizer (BPE, 8,192 types).
- One seed for most conditions. full vs full_reg has three paired seeds at 2M and two at 0.5M.
- Ball size and regression weight were barely tuned: k in {64, 256, 1,024}, weight in {0.1, 1}.
- The 2M runs hit the 4,000-step cap while ordinary cross-entropy and full_reg were still improving.
- "Ball" means the top k by score, not a fixed radius.
- The unigram-offset ball run was stopped early and has only validation numbers.
- A container restart killed four 0.5M runs (ball_reg, ball with k = 1,024, and a seed-1 pair);
  their partial logs are in trash/killed_by_restart/. The seed-1 pair was rerun.
- All reported CE uses a scale refitted on validation data (one scalar per model).

## 8. Suggested next steps on a GPU

These are suggestions, not yet approved.

1. Scale the full vs full_reg comparison: widths 256-512, 6-8 layers, budgets of 2M, 8M and 32M
   tokens, regression weights 0.3, 1 and 3, three seeds each, and no step cap below convergence. The
   question is whether the 0.046-nat gain holds, grows or disappears.
2. Controls for the alternatives in Section 5.2: an embedding-spreading regularizer without the
   regression term, and full_reg with the dot-product head.
3. Then idea 1 proper, dense attention over the vocabulary inside each layer, which this experiment
   did not test. Its design needs the user's approval first.

train.py runs on a GPU with --device cuda, the default when one is available. Larger --batch values
will be needed for speed. The GPU path has not been run, since no GPU was available here.

## 9. Reproduction

See README.md. The job lists used are run_stage2.sh, jobs_stage3.txt and jobs_queue2-6.txt; each
superseded the last, and run_queue.sh skips runs that already exist. Every change of plan is logged
with its reason in docs/EXP1_ball_loss_plan.md. Per-run results are in runs/<name>/result.json and
log.jsonl. Figures come from fig_exp1.py and fig_losshist.py; analyses from analyze_tail.py and
analyze_geometry.py.

## Appendix: mistakes during the run

- The first scale-refit routine (plain Newton steps) diverged for the ball models and reported a
  scale of 144 with CE 36. It was replaced by a safeguarded Newton method and tested against a grid
  search on a synthetic case that reproduces the failure (test_lm.py). No reported number uses the
  old routine.
- Stage 2 was restarted twice in its first half hour: once after the scale finding, once after the
  refit bug. All reported runs come from the final launch or later.
- A draft of this report gave the ball value at step 700 as 7.47; the logged value is 7.42 (7.47 was
  at step 600). The fraction of the gap closed by the unigram offset was corrected from 0.4 to 0.3.
