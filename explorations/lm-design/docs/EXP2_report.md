# Experiment 2: hierarchical outputs, sparse outputs, and softer versions of the ball

CPU pilot, 20-21 December 2026. One run (hier_shortlist500) had just started when this was written, and
switch1000_ball was 400 steps past its switch; everything else here is final for this window.

## Summary

The question was whether a language model learns more from little data (0.5M training tokens) if its
output distribution is built around a small set of plausible words, as the user suggested people do.
Three families were tested, all against the same full-softmax baseline with the same seed and data.

1. Hierarchical output (predict a class, then a word within it): about 0.04 nats worse on test,
   with frequency-bin and k-means classes alike. The user's gated version and dynamic classes were far
   worse and were stopped early.
2. 1.5-entmax, which learns a sparse output support: much worse (6.06 nats with its own support plus a
   fallback, against 5.63). Its support averages 800-1,000 words and is a worse plausible set than
   the full-softmax model's own top 256 words.
3. Additions to the full softmax: a class-level auxiliary loss changed nothing (+0.002); mixing in the
   ball loss cost 0.06 nats. Training normally and then switching to the ball loss (the user's
   warm-start idea) made validation CE worse at every evaluation after the switch (+0.45 nats within
   100 steps, +0.81 after 400).

None beat the full softmax. An early hierarchy result (0.09 nats worse) came from an unequal
early-stopping protocol and was corrected (Section 4.1). Section 5 discusses what this means for the
idea.

## 1. Question

Experiment 1 tested a loss that looks only at the 64 words nearest to the predicted embedding (the
"ball"). It failed: the model never learned to rank words outside its neighbourhood, so the true word
was often missing from the set (docs/EXP1_report.md, docs/EXP1b_fallback_eval.md). The idea behind it
came from the user's intuition that people hold a distribution over a small plausible set of words,
not over the whole vocabulary.

This experiment tests three other ways to act on that intuition while keeping a proper probability
distribution over all words.

1. Hierarchy (the user's proposal). First predict a coarse category, then the word inside it. The
   categories may be fixed, built from learned representations, or reassigned during training. In
   the user's version the fine signal is given only when the coarse guess was right.
2. Sparse output distributions. Sparsemax and 1.5-entmax losses produce distributions with exact zeros,
   so the model's own plausible set is learned rather than fixed in size.
3. Softer versions of the ball: a blend of ordinary cross-entropy and the ball loss, ordinary training
   followed by a switch to the ball, and the ball plus random words from the tail.

The goal is data efficiency, so every run uses the smallest training budget from Experiment 1.

## 2. What prior work leads us to expect

The papers below were read in full; notes with page and table locations are in
docs/papers_hierarchical_outputs.md and docs/papers_sparse_outputs.md.

- Fixed two-level class factorizations cost perplexity. With 100 frequency-binned classes on Penn
  Treebank an RNN gets perplexity 136 against 123 for the full softmax (Mikolov et al. 2011, Table 3,
  https://fit.vut.cz/research/group/speech/public/publi/2011/mikolov_icassp2011_5528.pdf). On Text8 a
  frequency-binned hierarchical softmax gets 166 against 144, and Brown-cluster classes get 155 (Grave
  et al. 2017, Table 1, https://arxiv.org/abs/1609.04309). A WordNet-based binary tree gets 220.7
  against 195.3 (Morin & Bengio 2005, Table 3, https://proceedings.mlr.press/r5/morin05a.html).
- The one hierarchy that beats a flat model used trees built from the model's own learned features,
  with words allowed at several leaves (Mnih & Hinton 2008, Table 3: 112.1 against 117.0,
  https://papers.nips.cc/paper/2008/hash/1e056d2b0ebd5c878c550da6ac5d3724-Abstract.html). Single-leaf
  trees did not beat the flat model.
- Adaptive softmax keeps the most frequent words in the root softmax (a shortlist), avoiding the loss
  that frequency binning causes (Grave et al. 2017).
- 1.5-entmax improved translation BLEU over softmax in all six directions tested, with an average
  support of about 16 words out of 17,993 (Peters, Niculae & Martins 2019, https://arxiv.org/abs/1905.05702).
  That paper reports no perplexity, and sparse outputs give infinite cross-entropy whenever the target
  is outside the support.
- None of these papers studies data efficiency. Their motive for hierarchies is speed.

Prediction written before the runs: hier_freq slightly worse than the full softmax, by about 0.1 nats
(10% in perplexity, as in Mikolov et al.).

## 3. Setup

Everything not listed here is as in Experiment 1: a 4-layer transformer, width 128, 128-token context,
8,192-word BPE vocabulary, cosine output head with tied embeddings and a learned scale, AdamW, early
stopping with patience 5 evaluations of 100 steps, at most 4,000 steps.

- Training data: the first 0.5M tokens of the training split. Seed 1 for every run, so all runs share
  the initialization and the data order.
- Paired baselines from Experiment 1 with the same seed, data and thread count:
  s2_full_d128_500k_seed1 (full softmax, test CE 5.631) and s3_full_reg_lam1_d128_500k_seed1
  (full softmax plus regression term, 5.576).
- Test CE is reported after one scalar is refitted on validation: the logit scale for full-softmax
  models (as in Experiment 1), or one temperature multiplying both levels' logits for the hierarchy.

### Conditions

| Short name | What it does |
|---|---|
| hier_freq | Two levels. 90 classes (about the square root of 8,192) of equal unigram mass, frequent words first. Loss = class CE + CE of the word within its class. p(w) = p(class(w)) · p(w within class). |
| hier_freq_gated | As hier_freq, but the within-class CE is added only when the model's top class is the true class (the user's version). |
| hier_kmeans | As hier_freq, with 90 classes from spherical k-means on the embeddings of the trained full model s2. This uses no extra data (s2 saw the same 0.5M tokens) but twice the compute. The new model's own embeddings start from random values, so only the grouping of words carries over. (The class vectors are initialized at the k-means centroids, but those live in s2's embedding space, so this initialization carries no real information.) |
| hier_dynamic | Each word belongs to the class whose learned class vector is nearest to its embedding. The assignment is recomputed every 100 steps. |
| hier_shortlist500 | The 500 most frequent words (61.5% of training tokens) each get their own class, so the root softmax ranks them directly. The other 7,692 words go into 50 frequency bins. 550 classes in all. |
| entmax15 | 1.5-entmax loss on the same logits. |
| sparsemax | Sparsemax loss. |
| full_ball_lam0.5 | 0.5 · full CE + 0.5 · ball CE (ball = 64 nearest words plus the target). |
| switch1000_ball | Full CE for 1,000 steps, then the ball loss. |
| ball_rand256 | Ball loss over the 64 nearest words and the target, plus 256 words drawn uniformly at random for each position (with replacement, so a few may repeat or fall in the ball). |

How the hierarchy computes probabilities: the class logits are s_c · cos(h, v_c) with learned class
vectors v_c and their own learned scale s_c. The word logits within a class are the usual
s · cos(h, e_w), normalized only over the words of that class. Both levels read the same final hidden
vector h. Empty classes get zero probability.

## 4. Results

### 4.1 Hierarchy

Observation. No hierarchy beat the full softmax. The two ungated hierarchies end about 0.04 nats worse
on test (Table 1).

Table 1. Test cross-entropy, nats per token, at the refitted scale (full softmax) or temperature
(hierarchy). Same seed, data and model size throughout. "Best step" is the evaluation with the lowest
validation CE; training stops after 5 evaluations without improvement or at 4,000 steps.

| Run | Test CE | Minus full | Best step |
|---|---|---|---|
| full softmax (s2_full_d128_500k_seed1) | 5.631 | 0 | 2100 |
| hierarchy, frequency bins (hier_freq) | 5.668 | +0.037 | 3800 (cap at 4000) |
| hierarchy, k-means classes (hier_kmeans) | 5.671 | +0.040 | 3400 |
| hierarchy, frequency bins, early-stopped on CE at the learned temperature (old protocol) | 5.720 | +0.089 | 1200 |
| hierarchy, frequency bins, gated (the user's version) | stopped at step 1000: validation 6.434 against 5.651 for ungated hier_freq at the same step | | |
| hierarchy, dynamic classes (reassigned every 100 steps) | stopped at step 800: validation 5.884 against 5.693 for hier_freq at the same step | | |

The gated and dynamic runs were stopped by hand to fit the time window (Section 6); their checkpoints
are kept and they can be resumed. Both were far behind and closing the gap slowly at the point they
were stopped, so I treat them as clear negatives at this scale, not as final numbers.

![](figs/exp2_hier.png)

Figure 1. Validation CE during training (the early-stopping metric: CE on the first 65,536 validation
tokens, refitted at each evaluation). The hierarchies fall behind early and stay about 0.06-0.08 nats
behind, but keep improving for longer than the full softmax.

Observation. The hierarchies keep improving for much longer before they start to overfit: their best
steps are 3,400 and 3,800, against 2,100 for the full softmax. The frequency-bin run was still
improving when the 4,000-step cap stopped it.

Observation. The early-stopping protocol matters a lot. In the first hierarchy run, early stopping used
CE at the learned temperature, while the full baseline uses CE at a refitted scale. That run stopped at
step 1,200 and ended 0.089 nats behind. With the same refitting protocol for both (Section 3), the same
configuration ends 0.037 behind. The learned scale of the full model is also overconfident late in
training: its CE at the learned scale is lowest at step 1,400 and flat from step 1,000 on, while its CE at the refitted scale keeps falling until step 2,100.

Where the hierarchy loses. Any distribution over words can be split exactly into a class term and a
within-class term, -log p(y) = -log p(class of y) - log p(y | its class). Table 2 does this for each
hierarchy and for the full softmax with the same classes imposed afterwards (the class probability is
then the summed softmax probability of the class's words; analyze_hier.py).

Table 2. Test CE split into class and within-class parts (nats per token).

| Classes | Model | Class CE | Within-class CE | Total | Top class correct |
|---|---|---|---|---|---|
| frequency bins | hierarchy | 3.667 | 2.001 | 5.668 | 0.181 |
| frequency bins | full softmax, same classes imposed | 3.647 | 1.984 | 5.631 | 0.182 |
| k-means | hierarchy | 2.961 | 2.710 | 5.671 | 0.337 |
| k-means | full softmax, same classes imposed | 2.933 | 2.698 | 5.631 | 0.336 |

Observation. The hierarchies lose on both levels: 0.020 and 0.017 nats with frequency bins, 0.028 and
0.012 with k-means classes. They pick the top class as often as the full softmax does; they are less
well calibrated about it.

Interpretation.
- At this scale a two-level factorization costs about 0.04 nats (4% in perplexity). That is smaller
  than the 10-15% reported in earlier work (Section 2), but it has the same sign. A model that must
  first commit probability to a class, with one vector per class, is a more constrained version of the
  full softmax, which can express any class probability as a sum over its words.
- Classes built from a trained model's embeddings did no better than frequency bins. I had predicted
  the opposite, from a split of the first (old-protocol) run, in which most of the loss sat at the class
  level. That run was undertrained; with fair early stopping the split is roughly even and the
  prediction fails. One possible reason, untested: the k-means classes come from a model trained on the
  same 0.5M tokens, so they may be too noisy to help.
- Dynamic classes (each word joins the class whose learned vector is nearest, recomputed every 100
  steps) made training unstable. Validation CE jumped by up to 0.3 nats between evaluations, in step
  with reassignments, and the largest class swung between about 900 and 2,600 words. A word that
  changes class loses what its old class vector and within-class competitors had learned. Mnih &
  Hinton suggested rebuilding the tree during training but did not try it; this crude version of the
  idea does not work.
- The gated version, which trains the within-class distribution only when the top class is right
  (about 22% of training positions by the end), is far worse, and the gap closes only slowly (0.94 nats at step 300,
  0.78 at step 1,000). Withholding the fine signal removes most of the training signal for the word
  level, and the coarse feedback does not make up for it.

Caveats. One seed. Seed-to-seed variation of the full model at this budget is about 0.014 nats (seed 0
gives 5.645, seed 1 gives 5.631), so a 0.04 gap is probably real, but the k-means versus frequency-bin
difference (0.003) is not. The frequency-bin run hit the step cap; a higher cap might narrow its gap a
little. The hierarchies also used 1.6-1.8 times as many steps as the full softmax.

### 4.2 Sparse outputs: 1.5-entmax

Observation. The 1.5-entmax model is far behind the full softmax however it is scored (Table 3).

Table 3. Test cross-entropy (nats per token) of the entmax model and the paired full-softmax model.
"Set + fallback" gives probability (1 - eps) to a set of words, distributed inside the set by the
model, and eps to all other words in proportion to their unigram frequency; eps and one temperature are
fitted on validation (eval_support.py, eval_fallback.py). Recall is the fraction of test positions whose
true word is in the set.

| Model | Set | Mean set size | Recall | CE on hits, inside the set | Test CE |
|---|---|---|---|---|---|
| full softmax | all words | 8,192 | 1 | - | 5.631 |
| full softmax | its top 256 | 256 | 0.718 | 3.765 | 5.845 |
| full softmax | its top 1,024 | 1,024 | 0.848 | 4.599 | 5.719 |
| 1.5-entmax | its own support, trained scale | 816 (median 667) | 0.765 | 4.522 | 6.066 |
| 1.5-entmax | its own support, refitted temperature (t = 1.11) | 1,024 (median 887) | 0.790 | 4.694 | 6.062 |
| 1.5-entmax | all words, softmax at a refitted scale | 8,192 | 1 | - | 6.701 |

Observation. The support entmax learns is large and varies a lot from position to position: the
median is 667 words and the 90th percentile 1,836. During training the learned output scale fell from
its initial 10 to about 2.2 by step 300 and ended at 3.5 at the best step, against 35 for the full softmax, and the word embeddings became nearly orthogonal on
average (mean pairwise cosine 0.014, against 0.29).

Interpretation. At matched set size, the support that entmax learns is a worse plausible set than the
top of the softmax model's ranking: at about 1,000 words its recall is lower (0.79 against 0.85) and it
is less sharp inside the set (4.69 against 4.60 nats on hits). The softmax model's top 256 words, a
quarter of the size, already score better overall. So training to put exact zeros on most words did
not produce a better small set; it produced a worse ranking. A likely reason, which I have not tested:
words outside the support get no gradient (the entmax gradient is p - e_y, zero wherever p is zero and
the word is not the target), so, as with the ball loss of Experiment 1, the model learns little about
the words it has already excluded.

Scope. This is one seed, one model size and 0.5M training tokens. The entmax paper reports gains in
translation with 17,993-word vocabularies and large training sets (Peters et al. 2019), and reports no
perplexity, so these results do not contradict it.

### 4.3 Coarse-level feedback without a hierarchy, and a softer ball

Two more runs keep the flat full softmax and add something to its loss.

Table 4. Test cross-entropy, nats per token, at the refitted scale.

| Run | What is added to the full-softmax CE | Test CE | Minus full | Best step |
|---|---|---|---|---|
| full softmax | nothing | 5.631 | 0 | 2100 |
| full_cls_kmeans_lam1 | 1 x (-log of the summed softmax probability of the target's k-means class) | 5.633 | +0.002 | 3300 |
| full_ball_lam0.5 | the loss is 0.5 x full CE + 0.5 x CE over the 64 nearest words and the target | 5.693 | +0.062 | 1200 |

Observation. The class-level auxiliary loss has no effect on test CE (+0.002, well inside the seed
variation of about 0.014). It does delay overfitting: the best step moves from 2,100 to 3,300. This
run is the closest I could make to the user's "feedback on whether the category was right" while
keeping the full softmax, since it adds a coarse-level error signal on every token.

Observation. Mixing in the ball loss at half weight costs 0.062 nats. The target was among the 64
nearest words for about 75% of training positions by the best step.

Interpretation. Extra emphasis on the coarse level neither helps nor hurts, and extra emphasis on the
words near the prediction hurts. Both point the same way as Experiment 1: what makes the full softmax
good is the gradient it sends to every word, including the implausible ones.

Warm start, then switch to the ball (switch1000_ball, the user's question). Full CE for 1,000 steps,
then the ball loss over the 64 nearest words and the target. Until step 1,000 this run is identical to
the full-softmax baseline (same seed; validation 5.575 for both at step 1,000, which also checks the
pairing). After the switch, validation CE gets worse at every evaluation:

| Step | 1000 (switch) | 1100 | 1200 | 1300 | 1400 |
|---|---|---|---|---|---|
| switch1000_ball | 5.575 | 6.020 | 6.168 | 6.269 | 6.347 |
| full softmax | 5.575 | 5.571 | 5.547 | 5.559 | 5.537 |
| target in the 64 nearest words (training) | - | 0.728 | 0.718 | 0.687 | 0.689 |

Observation. A warm start does not rescue the ball loss. The model loses 0.45 nats in the first 100
steps after the switch and keeps losing, and the target falls out of the 64-word set more and more
often. The warm-started model's ranking of the words outside the set decays once they stop getting
gradient, which is the failure mode of Experiment 1 again. Early stopping will select the pre-switch
checkpoint, so this run's final test number will just be the full model at step 1,000; the trajectory
above is the result. (The run was still going when this was written.)

Not finished in the window: hier_shortlist500 (started at 02:40).

## 5. What this says about the ideas

The user's starting intuition was that people hold a distribution over a small plausible set of words,
not over the whole vocabulary. Every way of building that into training that I tried at this scale
either cost cross-entropy or made no difference.

- A two-level hierarchy costs about 0.04 nats, whether the classes are frequency bins or k-means
  clusters. Gating the fine signal on a correct coarse guess, or letting classes move during
  training, costs far more.
- Training with 1.5-entmax, which learns its own sparse support, costs 0.4 nats even when scored on
  its own support, and its support is a worse plausible set than the softmax model's top-k.
- Extra coarse-level feedback added to the full softmax does nothing measurable.
- Softening the ball by mixing it with full CE still costs 0.06 nats, and switching to the ball after a
  warm start degrades a good model steadily.

There is a reading under which the intuition still holds: the trained full-softmax model already
behaves as if it uses a small plausible set. Its own top 256 words contain the true word 72% of the
time, and scoring it as "top 256 plus a crude unigram fallback" loses only 0.21 nats against the full
distribution (Table 3). So a small plausible set seems to be something a good model ends up with, not
a constraint that helps it learn. This is my interpretation; nothing here tests it directly.

The one positive result so far is still the one from Experiment 1: adding the regression term to the
full softmax (s3_full_reg, 5.576, -0.055 nats at this budget).

Recommendation. Do not pursue output-side sparsity or hierarchies further for data efficiency at this
scale. If the hierarchy idea is revisited, the most promising version from the literature is
overlapping classes built from the model's own representations (Mnih & Hinton 2008,
https://papers.nips.cc/paper/2008/hash/1e056d2b0ebd5c878c550da6ac5d3724-Abstract.html), tested at a
larger budget than this one.

## 6. What was not done

- Runs stopped by hand to fit the 6-hour window, with checkpoints kept: hier_freq_gated (step 1,000)
  and hier_dynamic (step 800).
- Running at the time of writing: hier_shortlist500 (the adaptive-softmax shortlist) and the tail of
  switch1000_ball. Queued but not started: ball_rand256 and sparsemax.
- Single seed throughout. Seed-to-seed variation of the full model at this budget is about 0.014 nats.
- Only the 0.5M-token budget and width 128.

## 7. Reproduction

Code and job lists are in explorations/lm-design (README.md lists the files). Results are in
runs/<name>/result.json, log.jsonl, hier_split.json, support.json and fallback.json. The plan and a
timestamped log of every decision, including the protocol fix and the runs stopped by hand, are in
docs/EXP2_plan.md. Tests: python test_lm.py.
