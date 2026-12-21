# Experiment 3: class-shared embeddings, overlapping classes, and attention over the vocabulary

CPU pilot, 21 December 2026. All runs are finished. This report also closes the three runs left over
from Experiment 2 (Section 6).

## Summary

Experiment 2 found that a two-level output (predict a class, then a word in it) costs about 0.04 nats
of test cross-entropy (CE) at 0.5M training tokens. This experiment asked whether the hierarchy helps
somewhere else in the model. It tested three designs, plus one analysis, all against the same
full-softmax baseline (test CE 5.631).

1. Class-shared embeddings. Each word vector is the sum of a vector for its class and a word residual,
   with an ordinary flat softmax on top. With k-means classes this gains 0.033 nats on seed 1
   (5.598) and SEED0_RESULT. With random classes of the same sizes it loses 0.029. So the gain comes
   from the grouping of words, not from the change of parameterization. The gain falls on frequent
   words. Rare words, the ones the design was meant to help, get worse.
2. Overlapping classes. Every word belongs to one class in each of two k-means clusterings, and its
   probability is the sum over both routes (Mnih & Hinton 2008). This is 0.015 better than the
   one-clustering hierarchy of Experiment 2, but still 0.025 worse than the flat softmax.
3. Attention over the vocabulary inside every layer (the user's first idea). The flat version changes
   nothing (+0.003). Its attention is spread over about 1,500-2,000 words and reads the same few function
   words whatever the context; removing it from any one layer costs under 0.01 nats. VATTN2_SUMMARY
4. Analysis. Of the 0.66 nats that four times more data buys the baseline, only 0.12 comes from words
   seen fewer than 20 times in the small training set. Most of it comes from words the small model has
   already seen often. This bounds what any rare-word method can gain here.

Class-shared embeddings with k-means classes are the first change in these experiments, other than
the regression term of Experiment 1, that beats the full softmax. The gain is small: about twice the
seed-to-seed gap of the baseline.

![Test CE of each run minus its same-seed baseline](figs/exp3_delta.png)

Figure 1. Test CE difference to the full-softmax baseline of the same seed. Takeaway: only the two
class-shared embedding runs with k-means classes fall clearly below the baseline; random classes,
overlapping classes and the hierarchy fall above it, and flat vocabulary attention sits inside the
seed-to-seed band.

## 1. Question

After Experiment 2 the user asked whether there are other hierarchical designs. I proposed four, and the
user asked to run all of them:

- A. Find where the full model loses, by word frequency, to see how much room a method aimed at rare
  words has.
- B. Use the hierarchy for sharing, not for prediction: words in the same class share part of their
  vector, so that a rare word can learn from its class-mates.
- C. Keep the hierarchical output, but let each word sit in more than one class, as in the one paper
  where a hierarchy beat a flat model.
- D. Give every layer an attention over the vocabulary, flat or two-level (class, then word). This was
  the user's first idea, from the start of the project: make lexical retrieval explicit.

The goal, as before, is data efficiency, so every run uses the smallest training budget (0.5M tokens).

## 2. Prior work behind B and C

- Mnih & Hinton (2008), "A Scalable Hierarchical Distributed Language Model", NIPS,
  https://papers.nips.cc/paper/2008/hash/1e056d2b0ebd5c878c550da6ac5d3724-Abstract.html. Read in full,
  including the appendix; notes in docs/papers_hierarchical_outputs.md. They built binary trees over
  the vocabulary from the model's own learned features and let a word appear at several leaves, its
  probability being the sum over its leaves. On APNews (14M training words) a single tree got test
  perplexity 127.0 and a "2x overcomplete" tree, every word at two leaves, 115.7, against 117.0 for their flat model
  (Table 3). The 127.0 is their best tree without repeated words (ADAPTIVE); going from it to two leaves
  per word is a gain of 0.093 nats. Only trees with repeated words beat the flat model (Section 7).
- For B I did not find a paper that tests exactly this parameterization (class vector plus word
  residual, tied input and output) for data efficiency. I did not search for one specifically, so this
  is not a claim of novelty.

## 3. Setup

As in Experiment 2: a 4-layer transformer, width 128, 128-token context, 8,192-word BPE vocabulary on
WikiText-103, cosine output head with tied embeddings and a learned scale, AdamW. Training data are the
first 0.5M tokens of the training split. Early stopping uses validation CE at a refitted scale
(refitted temperature for hierarchical heads), patience 5 evaluations of 100 steps, at most 4,000
steps. Seed 1 for every run unless stated, so runs share the initialization and the data order.
Baseline: s2_full_d128_500k_seed1, test CE 5.631. The same model with seed 0 scores 5.645, so I take
0.014 nats as a rough guide to seed-to-seed variation. It is one pair of seeds, not a measured
standard deviation.

Test CE is always reported after one scalar is refitted on validation: the logit scale for flat
softmax models, the temperature for hierarchical ones.

### Conditions

| Short name | What it does |
|---|---|
| share_kmeans90_wdr1 | Word vector e_w = c_class(w) + r_w, tied for input and output. c: one learned vector per class, 90 classes from spherical k-means on the embeddings of the trained baseline. r: a per-word residual with weight decay 1.0 (other weights: 0.1). Flat softmax. |
| share_kmeans90_wdr0.1 | The same with weight decay 0.1 on r. |
| share_random90_wdr1 | The k-means classes with words shuffled between them, keeping the class sizes. Control: separates "sharing with related words" from "any reparameterization". |
| share_kmeans90_wdr1, seed 0 | share_kmeans90_wdr1 with seed 0 and classes from k-means on the seed-0 baseline, compared with that baseline (5.645). |
| overlap_kmeans2x | Hierarchical output with 180 classes: two k-means clusterings (k-means seeds 1 and 2) of the baseline's embeddings, 90 classes each. Each word is in one class of each. p(w) = sum over its two classes c of p(c) p(w given c). |
| vattn_flat | Each block gets a third sublayer after self-attention: the hidden state attends over all 8,192 words (keys and values are projections of the tied word vectors) and the result is added to the residual stream. One softmax over the words. |
| vattn_2level | The same, but attention = attention over 90 k-means classes (learned class keys) times attention over the words within each class. |

The class-shared runs add 11,520 parameters (90 class vectors of width 128) to the baseline's 1.86M.
Vocabulary attention adds 264k non-embedding parameters (four sublayers) and makes each step about
four times slower (vattn_2level: nearly seven times). The user said parameter count does not matter
here; I note it only for reproduction.

## 4. Results

### 4.1 Where the full model loses (analysis A)

Observation. Table 1 splits the baseline's test CE by how often the target word occurs in the first
0.5M training tokens, and compares the same model trained on 2M tokens.

Table 1. Test CE (nats per token) by the target word's count in the first 0.5M training tokens.

| Count | Share of test tokens | Full, 0.5M | Full, 2M | Gain from 4x data, weighted by share |
|---|---|---|---|---|
| 0 | 0.002 | 13.38 | 6.62 | 0.01 |
| 1-4 | 0.011 | 10.48 | 8.15 | 0.03 |
| 5-19 | 0.101 | 8.60 | 7.77 | 0.08 |
| 20-99 | 0.240 | 7.36 | 6.72 | 0.15 |
| 100-999 | 0.306 | 5.75 | 5.11 | 0.20 |
| 1000 or more | 0.339 | 3.19 | 2.64 | 0.19 |
| all | 1 | 5.631 | 4.970 | 0.66 |

Observation. Rare words are expensive per token but uncommon. Words seen fewer than 20 times are 11% of
test tokens; together they account for 0.12 of the 0.66 nats that four times more data buys.

Interpretation. Most of what more data buys at this scale is better use of context on words the model
already knows. A method that only helps rare words, even one that brought every word seen fewer than 20
times to its 2M-token level, would gain at most about 0.12 nats. Before the runs I predicted the
opposite (that the gain would sit mostly with mid- and low-frequency words); that prediction was wrong.

### 4.2 Class-shared embeddings (B)

Table 2. Class-shared embeddings. Test CE at the refitted scale. "Mean cosine" is the mean pairwise
cosine between word vectors, a measure of how spread out they are.

| Run | Seed | Best step | Test CE | Baseline, same seed | Difference | Mean cosine |
|---|---|---|---|---|---|---|
| full softmax (baseline) | 1 | 2,100 | 5.631 | - | - | 0.287 |
| share_kmeans90_wdr1 | 1 | 2,100 | 5.598 | 5.631 | -0.033 | 0.029 |
| share_kmeans90_wdr0.1 | 1 | 2,200 | 5.603 | 5.631 | -0.028 | 0.056 |
| share_random90_wdr1 | 1 | 2,200 | 5.660 | 5.631 | +0.029 | 0.033 |
| share_kmeans90_wdr1 | 0 | SEED0_ROW |

Observation. With k-means classes, sharing lowers test CE by about 0.03 nats at either weight decay.
With random classes it raises it by about 0.03. SEED0_OBS

Interpretation. The 0.062-nat gap between k-means and random classes rules out the reparameterization
alone (or the weight decay on the residual, which both runs have) as the cause. Grouping each word with
words the trained baseline places near it is what helps. The mean cosine drops from 0.29 to 0.03-0.06
in all sharing runs, random ones included, so the spreading out of the word vectors is not the cause
either.

![Per-bucket change](figs/exp3_share_buckets.png)

Figure 2. Change in test CE against the baseline, by how often the target word occurs in the training
set. Words seen fewer than 5 times are left out of the figure (1.3% of tokens); Table 3 gives them.
Takeaway: the k-means runs gain on words seen 100 times or more and lose on the rarest words.

Table 3. Test CE by frequency bucket, seed 1 (docs/analysis_freq_share.json).

| Count | Share of tokens | Baseline | k-means, wd(r) 1 | k-means, wd(r) 0.1 | random, wd(r) 1 |
|---|---|---|---|---|---|
| 0 | 0.002 | 13.38 | 16.02 | 15.76 | 16.33 |
| 1-4 | 0.011 | 10.48 | 10.64 | 10.65 | 11.00 |
| 5-19 | 0.101 | 8.60 | 8.64 | 8.57 | 8.74 |
| 20-99 | 0.240 | 7.36 | 7.36 | 7.34 | 7.38 |
| 100-999 | 0.306 | 5.75 | 5.67 | 5.66 | 5.72 |
| 1000 or more | 0.339 | 3.19 | 3.13 | 3.19 | 3.21 |

Observation. k-means classes beat random classes in every bucket. Against the baseline, both k-means
runs gain most on words seen 100-999 times (-0.08 and -0.09). The run with strong decay on the residual
also gains 0.06 on the most frequent words. Words seen 0-4 times get worse in every sharing run.

Interpretation. The design was meant to let rare words borrow from their class. It does not do that
here; its gain comes on frequent words. One reason is visible in the classes themselves. k-means on the
baseline's embeddings puts most rare words into a single class: one class of 519 words is 96% words seen
fewer than 5 times (median count 0) and holds 499 of the 1,030 such words. A rare word therefore shares
its vector with other rare words, not with frequent words of similar meaning, and has nothing useful
to borrow. This explains why rare words gain nothing. I have not tested why they get worse, nor why
frequent words gain.

### 4.3 Overlapping classes (C)

Table 4. Hierarchical outputs. Test CE at the refitted temperature.

| Run | Classes | Best step | Test CE | Difference to baseline |
|---|---|---|---|---|
| hier_kmeans (Experiment 2) | one k-means clustering, 90 classes | 3,400 | 5.671 | +0.040 |
| overlap_kmeans2x | two k-means clusterings, 180 classes, each word in two | 2,200 | 5.656 | +0.025 |
| full softmax | - | 2,100 | 5.631 | 0 |

Observation. The second route gains 0.015 nats over one clustering, about the seed-to-seed gap. Mnih &
Hinton's second route gained 0.093 nats and took them past their flat model. Here the overlapping model
stays 0.025 behind the flat softmax.

How the model uses the two routes (first 65,536 test tokens, analyze_overlap.py):

- The class step gives on average 0.498 of its probability to the classes of the first clustering, so
  the two routes carry equal weight.
- At 72% of positions both routes contribute materially to the target's probability. One route carries
  more than 90% of it at 28% of positions (13% the first, 15% the second).
- Through one route alone, the target's CE is 6.80 and 6.69 nats. If the two routes were identical
  copies, each would be the model's CE plus log 2, about 6.24. They are worse than that, so they
  disagree in useful ways and complement each other.

Interpretation. The model acts as an equal mixture of two hierarchies. Mixing helps a little, but at
this scale it does not close the gap to the flat softmax. Differences from Mnih & Hinton that may
matter: they used 28 times more training data, deep binary trees rather than one level of 90 classes,
and trees built in a bootstrapped way from the model's own context features. I have not tested which of
these matters.

### 4.4 Attention over the vocabulary (D)

Table 5. Vocabulary attention. Test CE at the refitted scale.

| Run | Best step | Test CE | Difference | Training time |
|---|---|---|---|---|
| full softmax | 2,100 | 5.631 | - | 0.6 h |
| vattn_flat | 2,200 | 5.634 | +0.003 | 3.0 h |
| vattn_2level | VATTN2_ROW |

Observation. Flat vocabulary attention changes test CE by less than the seed gap, and no frequency
bucket moves by more than 0.02 except the two smallest (docs/analysis_freq_vattn_flat.json).

What the flat attention does (analyze_vattn.py, first 8,192 test tokens):

Table 6. Flat vocabulary attention, per layer. "Effective words" is exp of the mean entropy; uniform
attention over the vocabulary would give 8,192 (entropy 9.01). "CE change when removed" drops that
layer's vocabulary-attention output and measures test CE on the first 65,536 test tokens.

| Layer | Entropy (nats) | Effective words | Mass on the target word | Target is the top word | CE change when removed |
|---|---|---|---|---|---|
| 0 | 7.33 | 1,522 | 0.0032 | 3.2% | +0.002 |
| 1 | 7.58 | 1,955 | 0.0046 | 1.5% | +0.008 |
| 2 | 7.44 | 1,701 | 0.0043 | 3.9% | +0.005 |
| 3 | 7.38 | 1,604 | 0.0045 | 1.6% | +0.006 |

Observation. In layers 1-3 the most attended words are the same at every example position checked: the
comma, "and", "in", "of", "to" and the hyphen token "@-@", with weights between 0.5% and 8% each. Example: after
"Robert Boulter is an English film , television and theatre actor", layer 2 attends most to "," (0.06),
"and" (0.05), "of" (0.02). The same list appears after "a guest role in the television series Judge
John". The target word gets 0.3-0.5% of the attention on average. That is 26-38 times the uniform share
(1/8,192), which could come from the attention favouring frequent words, since targets are often
frequent; I have not separated the two.

Interpretation. The sublayer did not learn to retrieve candidate words. It learned something close to a
fixed read of a few frequent function words, which acts like a bias added to the residual stream, and
the network barely depends on it. One possible reason, untested: nothing pushes the attention to be
sharp, and with 0.5M tokens the self-attention already does what the vocabulary read would offer.

VATTN2_SECTION

## 5. What this says about the ideas

TODO

## 6. Runs left over from Experiment 2

TODO

## 7. What was not done

TODO

## 8. Reproduction

TODO
