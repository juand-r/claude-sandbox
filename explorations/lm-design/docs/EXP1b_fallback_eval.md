# Experiment 1b: scoring models as "plausible set + crude fallback"

20 December 2026. Evaluation only; no new training. Code: eval_fallback.py (tested in test_lm.py);
per-run results in runs/<name>/fallback.json.

## Why

Experiment 1 scored every model by full-vocabulary cross-entropy. That charges a ball-trained model for
the thousands of words it never claimed to have a view on. The user asked for a fairer version: let a
model commit to a small set of plausible words, and give the rest of the vocabulary a crude fallback.

## Method

At each position the model picks its own plausible set S: the k words with the highest scores. The
target is not used to choose the set. The model then predicts

- p(w) = (1 - eps) * softmax over S of s * cos(h, e_w), if w is in S;
- p(w) = eps * u(w) / (1 - u(S)), otherwise.

Here u is the add-one unigram distribution of the run's training prefix, the same one used for the
unigram baseline. This is a proper distribution over all 8,192 words with no zero probabilities, so its
cross-entropy can be compared with any other model's. A unit test checks that the probabilities sum to
1 and that the streamed per-token loss equals -log p(target).

Two numbers per model and set size are fitted on the first 65,536 validation tokens. eps is the
fraction of positions whose target is outside the set (this is the best eps in closed form). s is the
in-set scale, fitted to minimize cross-entropy on the positions whose target is in the set. Everything
is then measured on the full test split.

The cross-entropy splits into three parts:

- recall: how often the target is in the set;
- CE inside the set: the in-set loss on hits;
- CE of the fallback: -log u(target) + log(1 - u(S)) on misses;

plus the cost of the hit/miss decision itself, -(recall * log(1 - eps) + (1 - recall) * log eps).

## Results

Test CE (nats per token). "Full softmax" is the number from Experiment 1. The 2M-token full model is
seed 1 (seed 0 has no saved checkpoint), while the ball models are seed 0; seed-to-seed spread of the
full model at 2M was 0.01. There is no saved 2M checkpoint of the 64-word ball, so the 64-word
comparison uses the 0.5M runs.

0.5M training tokens:

| model | full softmax | k | recall | CE inside set | CE of fallback | set + fallback |
|---|---|---|---|---|---|---|
| full | 5.645 | 64 | 0.586 | 2.933 | 8.772 | 6.032 |
| full | | 256 | 0.718 | 3.796 | 9.023 | 5.863 |
| full | | 1024 | 0.850 | 4.630 | 9.165 | 5.733 |
| ball (k = 64) | 7.394 | 64 | 0.436 | 2.900 | 8.575 | 6.784 |
| ball (k = 64) | | 256 | 0.534 | 3.986 | 8.656 | 6.853 |
| ball (k = 64) | | 1024 | 0.682 | 5.302 | 8.702 | 7.007 |
| ballfix16 | 7.169 | 64 | 0.484 | 2.872 | 8.606 | 6.525 |
| ballfix16 | | 256 | 0.578 | 3.908 | 8.704 | 6.613 |
| ballfix16 | | 1024 | 0.711 | 5.147 | 8.738 | 6.785 |

2M training tokens:

| model | full softmax | k | recall | CE inside set | CE of fallback | set + fallback |
|---|---|---|---|---|---|---|
| full (seed 1) | 4.970 | 64 | 0.662 | 2.806 | 8.871 | 5.498 |
| full (seed 1) | | 256 | 0.794 | 3.604 | 9.111 | 5.250 |
| full (seed 1) | | 1024 | 0.909 | 4.320 | 9.178 | 5.070 |
| ball, k = 256 | 5.746 | 64 | 0.630 | 2.771 | 8.858 | 5.680 |
| ball, k = 256 | | 256 | 0.736 | 3.551 | 8.974 | 5.563 |
| ball, k = 256 | | 1024 | 0.840 | 4.414 | 8.942 | 5.579 |
| ball, k = 1024 | 5.063 | 64 | 0.659 | 2.799 | 8.897 | 5.518 |
| ball, k = 1024 | | 256 | 0.787 | 3.586 | 9.105 | 5.278 |
| ball, k = 1024 | | 1024 | 0.897 | 4.300 | 9.136 | 5.129 |
| full_reg (seed 1) | 4.923 | 64 | 0.665 | 2.793 | 8.880 | 5.470 |
| full_reg (seed 1) | | 256 | 0.800 | 3.602 | 9.125 | 5.208 |
| full_reg (seed 1) | | 1024 | 0.915 | 4.315 | 9.196 | 5.022 |

## Observations

1. The fairer scoring helps the ball models a lot. The 64-word ball at 0.5M goes from 7.394 to 6.784,
   and the 256-word ball at 2M from 5.746 to 5.563. Full-vocabulary CE was overstating their gap.
2. It does not close the gap. Scored the same way at the same set size, ordinary cross-entropy is still
   ahead: 6.032 against 6.784 (64 words, 0.5M), and 5.250 against 5.563 (256 words, 2M).
3. At the set size a ball model was trained with, it is about as sharp inside the set as the ordinary
   model: in-set CE 2.900 vs 2.933 (64 words, 0.5M), 3.551 vs 3.604 (256 words, 2M), 4.300 vs 4.320
   (1,024 words, 2M). At larger set sizes it is worse inside the set too (5.302 vs 4.630 for the
   64-word ball scored with 1,024 words), since it never learned to order words beyond its own ball.
4. At the training set size, most of the difference is recall. At 0.5M and k = 64, the target is in
   the ball model's own set 44% of the time, against 59% for the ordinary model. At 2M and k = 256 it
   is 74% against 79%.
5. For the ordinary model, the crude fallback is always worse than its own full softmax (5.070 at best
   against 4.970 at 2M). The full model's tail carries real information beyond word frequency.

## Interpretation

The plausible-set picture holds up in one respect: inside a set of the size it was trained with, a
ball model predicts as well as ordinary cross-entropy. What they lack is the ability to put the right word into the set. Ordinary
cross-entropy learns this better, presumably because every token pushes down every wrong word, which
shapes the whole embedding space. That last step is inference, not measured.

For any design built around a small plausible set, the quantity to train for is recall of the set.
In a two-level (class, then word) model, the coarse level is where this would be learned.
