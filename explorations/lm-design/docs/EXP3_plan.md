# Experiment 3: hierarchy as sharing, overlapping classes, and attention over the vocabulary

Started 21 Dec 2026, 03:20 UTC. The user: "Run all of them" (the four options proposed after EXP2).

## Why these four

EXP2 found that every design which cut off gradient to words outside a predicted set lost, and that
factoring the output into class x word cost about 0.04 nats even with gradient on every word. So the
designs here either keep the flat full softmax and put the hierarchy elsewhere (A, B, D), or use the
one hierarchical output that beat a flat model in prior work (C: Mnih & Hinton 2008,
https://papers.nips.cc/paper/2008/hash/1e056d2b0ebd5c878c550da6ac5d3724-Abstract.html, read in full).

## A. Where does the full model lose? (analysis, no training)

Test CE of the full model by training-frequency bucket of the target word, at 0.5M tokens
(s2_full_d128_500k_seed1) and at 2M tokens (s2_full_d128_2000k_seed1). The buckets where four times
more data helps most are where a data-efficiency method has room to gain. Also the share of total CE
from each bucket.

## B. Class-shared embeddings (flat full softmax)

Each word vector is e_w = c_class(w) + r_w, used both as input embedding and output vector (tied, as
now). c: one learned vector per class. r: per-word residual, with its own weight decay. A rare word
then moves with its class-mates. Classes: 90 k-means classes from the trained s2 model's embeddings
(as hier_kmeans).

| Name | Classes | Weight decay on r |
|---|---|---|
| share_kmeans90_wdr0.1 | k-means, 90 | 0.1 (same as all other matrices) |
| share_kmeans90_wdr1 | k-means, 90 | 1.0 |
| share_random90_wdr1 | the k-means classes with words shuffled between them (same class sizes) | 1.0 |

The random control separates "sharing with related words" from "any extra regularization".

## C. Overlapping classes (hierarchical output, each word in two classes)

p(w) = sum over the classes c containing w of p(c) p(w | c). Mnih & Hinton's best single-tree-style
result came from combining two clusterings. Here: two k-means clusterings of the s2 embeddings (seeds 1
and 2), 90 classes each, 180 classes in all; each word belongs to one class of each. Same training and
early-stopping protocol as the EXP2 hierarchies (refitted temperature).

| Name | Classes |
|---|---|
| overlap_kmeans2x | union of two 90-class k-means clusterings |

## D. Attention over the vocabulary inside every layer (the user's Idea 1)

Each block gets a third sublayer: the hidden state queries the whole vocabulary. Keys are the tied
word vectors (projected), values are projected word vectors, and the result is added to the residual
stream. Two forms of the attention distribution:

| Name | Attention over the 8,192 words |
|---|---|
| vattn_flat | one softmax over all words |
| vattn_2level | two-level: softmax over 90 k-means classes (learned class keys), then over the words of each class; a(w) = a(class(w)) a(w | class) |

The two-level form is the user's structured-vocabulary version; the class attention is readable
directly. Both add one vocabulary-sized matrix product per layer, so steps are slower.

## Protocol

As EXP2: 0.5M tokens, width 128, 4 layers, seed 1, 2 threads per run, two runs at a time, early stopping
on refitted validation CE (patience 5 x 100 steps, cap 4,000). Paired baseline: s2_full_d128_500k_seed1,
test CE 5.631. Seed variation at this budget is about 0.014 nats.

## Predictions (written before the runs)

- A: most of the CE, and most of the 0.5M -> 2M gain, comes from mid- and low-frequency words.
- B: kmeans sharing helps rare words a little; overall within +-0.02 of full. Random sharing hurts.
- C: between hier_kmeans (+0.040) and full; I do not expect it to beat full at this scale.
- D: no strong prior. Extra capacity might help a little; the two-level form should be close to flat.

## Order

A first (minutes), then implement and test B, C, D, then queue: B1, B2, B3, C, D1, D2. The shortlist run
from EXP2 (resumed after a container restart at 03:15) runs alongside. ball_rand256 and sparsemax from
EXP2 go after these.

## Log

Times are from `date -u`.

- 03:18 Container had restarted (03:15); no jobs running. Files intact. hier_shortlist500 resumed from its
  step-600 checkpoint. ball_rand256 had no checkpoint yet and will restart from scratch later.
- 03:25 Code for B, C, D in lm.py (SharedEmbedding, overlap_logp with (word, class) codes, VocabAttention flat/2level; generic scatter_logsumexp / grouped_log_softmax / two_level_log_softmax) and train.py (--share_classes, --n_share_classes, --wd_res, --classes kmeans2x, --vattn, --vattn_classes). Tests added and passing: grouped helper equals hier_parts; shared embedding = class + residual and class vectors get gradient; overlap with one code per word equals the hierarchy; overlap is a proper distribution and its loss is -log p; two-level vocabulary attention with one class equals flat; attention weights sum to 1 with empty classes. Note: the new modules consume the global RNG differently at initialization, so these runs share the baseline's data order but not its exact initialization (weaker pairing than EXP2).
- 03:27 A done (analyze_freq.py, docs/analysis_freq.json). Test CE by count of the target word in the first 0.5M training tokens:

| count | share of test tokens | full 0.5M | full 2M | full_reg 0.5M |
|---|---|---|---|---|
| 0 | 0.002 | 13.381 | 6.621 | 14.356 |
| 1-4 | 0.011 | 10.477 | 8.151 | 10.767 |
| 5-19 | 0.101 | 8.596 | 7.765 | 8.575 |
| 20-99 | 0.240 | 7.361 | 6.724 | 7.303 |
| 100-999 | 0.306 | 5.748 | 5.111 | 5.656 |
| >=1000 | 0.339 | 3.191 | 2.641 | 3.142 |
| all | 1 | 5.631 | 4.970 | 5.576 |

  The 0.66-nat gain from 4x data, weighted by token share: count < 20: 0.12; 20-99: 0.15; 100-999: 0.20; >= 1000: 0.19. So most of what more data buys is on words the small model has already seen many times, i.e. better use of context. My prediction (gain concentrated on mid/low-frequency words) was only partly right. Consequence for B: even bringing every word seen < 20 times to its 2M level would gain at most about 0.12 nats. The regression term (full_reg) gains on frequent words and loses on the rarest.
- 03:35 Smoke tests passed for all four configurations. Step times at 2 threads (bench, with one other job running): full 0.83 s, share 0.93 s, overlap 3.58 s, vattn_flat 3.53 s, vattn_2level 5.54 s. Queue jobs_exp3.txt started (MAXJOBS=2 THREADS=2): share_kmeans90_wdr1, share_random90_wdr1, share_kmeans90_wdr0.1, vattn_flat, overlap_kmeans2x, vattn_2level, then EXP2's ball_rand256 and sparsemax. hier_shortlist500 (EXP2) runs in the other slot. Expected total: roughly 8-10 hours of wall time for the EXP3 runs.
- 05:08 Container restarted around 05:06 and killed both jobs. Restarted one runner on jobs_exp3b.txt (hier_shortlist500 followed by the jobs_exp3 list; the old runners are gone, so no double-run). share_kmeans90_wdr1 resumed from step 300, hier_shortlist500 from step 1200.
- 06:41 Second restart. The checkpoint files stopped changing at 05:12, three minutes after my turn ended at 05:09. Inference (not verified against documentation): the container is reclaimed soon after a turn ends, so background jobs die between scheduled check-ins. Fix: stay inside one turn and wait in foreground calls. Resumed: share_kmeans90_wdr1 from step 600, hier_shortlist500 from step 1300.
- 07:24 e3_share_kmeans90_wdr1 finished. Best step 2100, stopped 2600 (same as the baseline). Test CE 5.598 vs 5.631 (-0.033, about twice the seed-0/seed-1 gap of 0.014). Mean pairwise embedding cosine 0.029 vs 0.287 for the baseline.
  Per-bucket test CE (docs/analysis_freq_share_kmeans.json), share minus baseline: count 0: +2.64; 1-4: +0.16; 5-19: +0.05; 20-99: -0.004; 100-999: -0.077; >=1000: -0.063.
  Observation: the gain is on frequent words, and rare words get worse. This is the opposite of what class sharing was meant to do (let rare words borrow from their class). Inference: the gain comes from something else, perhaps the reparametrization or the weight decay on the residual spreading the embeddings out. The random-class control (running now) tests this: if it gains the same, k-means structure is not the cause.
- 07:31 (EXP2 leftover) e2_hier_shortlist500 finished: best step 2200, test CE 5.707 (+0.076 vs 5.631), worse than hier_freq (+0.037). Class split (runs/e2_hier_shortlist500_500k_seed1/hier_split.json): class CE 4.256 vs 4.224 for the full softmax with the same classes imposed; within-class CE 1.451 vs 1.407. Both levels lose a little; neither explains the gap alone.
- 08:15 All three class-shared embedding runs are done (test CE at refitted scale; baseline 5.631, best step 2100):

  | run | best step | test CE | vs baseline | mean pairwise emb cos |
  |---|---|---|---|---|
  | share_kmeans90_wdr1 | 2100 | 5.598 | -0.033 | 0.029 |
  | share_random90_wdr1 | 2200 | 5.660 | +0.029 | 0.033 |
  | share_kmeans90_wdr0.1 | 2200 | 5.603 | -0.028 | 0.056 |

  Per bucket (docs/analysis_freq_share.json; supersedes analysis_freq_share_kmeans.json, which was deleted as a duplicate subset): k-means beats random classes in every frequency bucket. Against the baseline, all share variants are worse on words seen fewer than 20 times and better on words seen 100-999 times (-0.08/-0.03/-0.09). On words seen >= 1000 times, wdr1 gains 0.06 and wdr0.1 gains nothing.
  Interpretation: the k-means structure itself helps (k-means vs random: 0.062, about 4x the seed gap of 0.014), so the gain does not come from the reparametrization alone. The help does not reach the rare words it was designed for. One guess (not tested): words the baseline rarely saw stayed near their random initialization, so k-means on the baseline's embeddings groups them into junk classes, and sharing a junk class vector does them no good.
  Caveat: one seed. The two k-means runs share seed 1, so their agreement is not independent evidence. Plan: after the queue, run share_kmeans90_wdr1 at seed 0 (baseline seed 0: 5.645).
- 08:20 Checked the junk-class guess. In share_kmeans90_wdr1's classes, class 7 has 519 words, 96% of them seen fewer than 5 times (median count 0); it holds 499 of the 1,030 words with count < 5. Class 57 (249 words) is 70% rare. So most rare words share one or two "rare word" classes instead of a class of semantically similar frequent words. This supports the first half of the guess (k-means on the baseline puts rare words together). It does not show that this is why they get worse. A fix to try later: assign each rare word by its context or co-occurrence instead of its embedding. Not run; not requested.
- 11:33 e3_vattn_flat finished: best step 2200 (stopped 2700), test CE 5.634 (+0.003 vs 5.631; no effect). Every frequency bucket is within 0.02 of the baseline except the two smallest (docs/analysis_freq_vattn_flat.json).
  What the vocabulary attention does (analyze_vattn.py, runs/e3_vattn_flat_500k_seed1/vattn_analysis.json; first 8,192 test tokens):

  | layer | entropy (nats) | exp(entropy) | mass on target | target is top-1 | CE change when this layer's vocab attention is removed |
  |---|---|---|---|---|---|
  | 0 | 7.33 | 1522 | 0.003 | 0.032 | +0.002 |
  | 1 | 7.58 | 1955 | 0.005 | 0.015 | +0.008 |
  | 2 | 7.44 | 1701 | 0.004 | 0.039 | +0.005 |
  | 3 | 7.38 | 1604 | 0.005 | 0.016 | +0.006 |

  (Uniform attention over 8,192 words would have entropy 9.01.) The top attended words are the same frequent function words (" and", ",", " in", " of", " @-@", " to") at every example position in layers 1-3, whatever the context. Interpretation: the sublayer learned close to a fixed read of a few frequent words, close to a constant bias, and the network barely relies on it. It does not retrieve candidate next words: the target gets 0.3-0.5% of the mass.
- 12:47 e3_overlap_kmeans2x finished: best step 2200 (stopped 2700), test CE 5.656 at fitted temperature 0.736. That is +0.025 vs the baseline and -0.015 vs the single-clustering hierarchy hier_kmeans (5.671); the -0.015 is about the seed gap (0.014), so not distinguishable on one seed. Training took 14,675 s (4.1 h), vs about 2,000 s for the baseline.
  How it uses the two clusterings (analyze_overlap.py, runs/e3_overlap_kmeans2x_500k_seed1/overlap_analysis.json; first 65,536 test tokens, on which its CE is 5.552):
  - The class step gives 0.498 of its mass to clustering A's classes, so the two routes get equal weight on average.
  - The share of the target's probability that comes via route A averages 0.49. Route A carries more than 90% of it at 13% of positions; route B carries more than 90% at 15%. At the other 72% both routes contribute.
  - Through one route alone, -log p_A(y) = 6.80 and -log p_B(y) = 6.69. If the routes were redundant copies, each would be about CE + log 2 = 6.24, so the routes are partly complementary.
  Interpretation: the model behaves like an equal mixture of two hierarchies rather than picking one clustering. Mixing gains a little over one hierarchy but does not close the gap to the full softmax.
- 12:51 Queued a seed-0 repeat of share_kmeans90_wdr1 (jobs_exp3_seed0.txt, separate runner, disjoint job). Its classes come from k-means on the seed-0 baseline s2_full_d128_500k (test CE 5.645), so the repeat is independent of seed 1 in both training and classes. Compare against 5.645.
- 13:55 (EXP2 leftover) e2_ball_rand256 finished: ball loss (k = 64 nearest words, plus the target) plus 256 uniformly random words per position. Best step 2100, test CE at refitted full-softmax scale 5.843 (+0.212 vs 5.631). For reference, the plain ball with k = 64 scored 7.394 in EXP1 (seed 0; seed-0 baseline 5.645). So a small random sample of tail words removes about 88% of the ball's gap: from +1.75 to +0.21 nats. Set + fallback scoring (runs/e2_ball_rand256_500k_seed1/fallback.json): 6.074 / 5.966 / 5.891 at k = 64 / 256 / 1024. post_exp2.sh also filled in the missing fallback tables for full_cls_kmeans_lam1 and switch1000_ball (switch1000's checkpoint is from step 1000, before the switch; see EXP2 log).
- 14:06 Correction to the 08:15 entry. I wrote that all share variants are worse on words seen fewer than 20 times. That is wrong for share_kmeans90_wdr0.1: it is 0.031 better on words seen 5-19 times (8.565 vs 8.596) and worse only on words seen 0-4 times (1.3% of tokens). share_kmeans90_wdr1 and share_random90_wdr1 are worse on all three buckets below 20. Added fig_exp3.py (docs/figs/exp3_delta.png, docs/figs/exp3_share_buckets.png).
- 14:38 (EXP2 leftover) e2_sparsemax finished: best step 900 (stopped 1400). Support + fallback (runs/e2_sparsemax_500k_seed1/support.json): at the trained scale the support averages 238 words (median 233, 90th percentile 458), recall 0.571, test CE 6.486; at a refitted temperature (t = 0.79) 180 words, recall 0.543, 6.475. Softmax at a refitted scale: 7.774. Against the full model's own top 256 + fallback (recall 0.718, 5.845), sparsemax's support is a worse plausible set of about the same size. Worse than 1.5-entmax (6.06), as expected from sparsemax being the sparser end of the entmax family. Caveat, shared with the EXP2 entmax run: early stopping used softmax-refit CE, which is not the metric these models are judged on, so the stopping point may be early.
- 14:38 The seed-0 repeat e3_share_kmeans90_wdr1_500k_seed0 has started (one slot; vattn_2level in the other).
- 15:38 Seed-0 repeat finished. e3_share_kmeans90_wdr1_500k_seed0 (classes from k-means on the seed-0 baseline s2_full_d128_500k): best step 3100 (stopped 3600), test CE 5.6045 vs 5.6445 for the seed-0 baseline (-0.040). Seed 1 gave -0.033. The gain replicates. Unlike seed 1 (best step 2100, same as its baseline), the seed-0 run reached its best step 1,000 steps later than its baseline.
  Per bucket vs the seed-0 baseline (docs/analysis_freq_share_seed0.json): count 0: +3.54; 1-4: +0.18; 5-19: +0.07; 20-99: -0.02; 100-999: -0.105; >=1000: -0.06. Same pattern as seed 1.
  Rare-word class, seed-0 classes: one class of 473 words is 96% words seen < 5 times and holds 456 of the 1,030 such words; the next two classes hold 200 and 59. Same as seed 1.
- 16:44 e3_vattn_2level finished: best step 2100 (stopped 2600), test CE 5.631 (+0.000). Training 17,091 s (4.7 h).
  analyze_vattn.py (now also reports context MI = H(mean attention) - mean H(attention), the mutual information in nats between position and attended word; 0 if the attention is the same at every position):
  flat, layers 0-3: context MI 0.131 / 0.119 / 0.065 / 0.047; two-level: 0.017 / 0.064 / 0.047 / 0.022. The attention entropy itself is 5.7-7.6 nats, so the attention barely depends on context.
  Two-level, per layer: effective words 308 / 1675 / 1347 / 1561; class entropy 2.86 / 3.90 / 3.87 / 3.95 (uniform over 90 classes: 4.50); CE change when removed -0.000 / +0.007 / +0.006 / +0.009.
  Classes it favours (runs/e3_vattn_2level_500k_seed1/class_attention_top.txt; mean class attention on 8,192 test tokens): in layers 1-3 the top class is punctuation and function words ("," "." "of" "and" "in" "to"; 9-16% of the class attention), then determiners ("the" "a" "his"), single capital letters that start names ("S" "F" "C"; "M" "L" "St"), and auxiliaries and pronouns ("was" "that" "is"). Layer 0 favours a class of common nouns ("god" "city" "life" "history") and one of prepositions and conjunctions. The top 3 classes take 21-28% of the class attention.
  Interpretation: the class step is readable (its favourite classes have clear contents) but it reads the same classes everywhere, so it does not show context-dependent retrieval.
- 16:46 All EXP3 runs done. Report written: docs/EXP3_report.md and .pdf. README updated.
- 17:58 Follow-up asked by the user (where does the sharing gain come from?). Test: --share_classes self. The run matches the seed-1 baseline exactly until --share_at (same init via a plain build and RNG restore; class vectors frozen at zero), then k-means on its own current embeddings sets the classes, each vector is rewritten as class mean + residual (unchanged at the switch; tested), and weight decay 1.0 on the residual starts. Runs: share_at 500 and 1000 (jobs_exp3_self.txt). Check: validation CE at steps 100 and 200 equals the baseline's to 7 digits. If the gain survives, transfer from a separately trained model is not needed; if it vanishes, the gain was mostly that transfer.
- 18:44 Self-built classes, seed 1 (baseline 5.631; classes from the trained baseline gave 5.598):
  share_at 500: best step 2200, test CE 5.598 (-0.033), mean cosine 0.047.
  share_at 1000: best step 2200, test CE 5.606 (-0.026), mean cosine 0.104.
  Per bucket, share_at 500 (docs/analysis_freq_share_self.json): same pattern as with transferred classes. Words seen 0-19 times worse, 20-99 -0.04, 100-999 -0.09, >=1000 -0.03.
  Conclusion: the gain does not need classes from a separately trained model. Classes the model builds from its own embeddings at step 500 (validation CE about 5.76 then) give the same gain. Explanation 1 (transfer) is ruled out as the main source, on one seed. Explanations 2 (pooled gradient) and 3 (regularization toward the class mean) remain; this run does not separate them.
- 18:46 Mechanism test, user approved (jobs_exp3_mech.txt; all self-built classes at step 500, seed 1). New option --share_mode. frozen + wd_res 1: class vectors set to the class means and never trained; the decay pulls each word toward its fixed class mean (regularization, no pooled gradient). learn + wd_res 0: class vectors trained, no decay on residuals (pooled gradient, no pull). none + wd_res 0: control for the latter, a plain model whose embedding decay drops from 0.1 to 0 at step 500. Reference: learn + wd_res 1 gave 5.598.
- 20:17 Mechanism test results (seed 1, self-built classes at step 500; baseline 5.631):

  | run | class vectors | decay on residual | best step | test CE | vs baseline |
  |---|---|---|---|---|---|
  | self_at500 (reference) | trained | 1.0 | 2200 | 5.598 | -0.033 |
  | learn_wdr0 (pooled gradient only) | trained | 0 | 2200 | 5.597 | -0.034 |
  | frozen_wdr1 (pull only) | fixed at class means | 1.0 | 2900 | 5.608 | -0.024 |
  | none_wdr0 (control for learn_wdr0) | none | 0 | 2100 | 5.629 | -0.002 |

  Interpretation: trained class vectors give the whole gain without any decay toward them, and dropping the embedding decay alone does nothing. The pull toward fixed class means also helps, by less, and the two do not add up. So the main ingredient is a learned vector shared by the words of a class. One seed; -0.024 vs -0.034 is under one seed gap apart.
