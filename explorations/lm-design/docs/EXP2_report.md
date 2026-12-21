# Experiment 2: hierarchical outputs, sparse outputs, and softer versions of the ball

CPU pilot, 20-21 December 2026. DRAFT: results are filled in as runs finish.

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

(to be filled in)

### 4.2 Sparse outputs: 1.5-entmax

Observation. The 1.5-entmax model is far behind the full softmax however it is scored (Table 2).

Table 2. Test cross-entropy (nats per token) of the entmax model and the paired full-softmax model.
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
