# Experiment 1 report: cross-entropy over a ball around the predicted embedding

DRAFT, written while runs are still going. Sections marked PENDING will be filled in.

## Summary

PENDING (written last).

## 1. Question

The user's idea (docs/IDEAS.md, 1b): treat the final hidden vector as a predicted embedding, take the
vocabulary entries nearest to it, and compute cross-entropy only over those. Possibly add a regression
term that pulls the hidden vector toward the target word's embedding. The question for this
experiment: do such losses give a better language model from the same amount of training data than
ordinary cross-entropy?

"Better" is measured one way throughout: full-softmax cross-entropy (CE) on held-out text, in nats
per token. Lower is better. A model that puts probability 1 on the right word scores 0; uniform
guessing over the 8,192-word vocabulary scores ln 8192 = 9.01; a unigram model (word frequencies
only, no context) scores 7.21 on test when estimated from 2M training tokens.

## 2. Setup

Models. GPT-style transformers with 4 layers and a context of 128 tokens. Input and output embeddings
are tied, so the "embedding of the next word" and the output word vector are the same vector. The
output layer scores word w as s * cos(h, e_w): the cosine between the final hidden vector h and the
word's embedding e_w, times a learned scale s. Every condition uses this same head, so conditions
differ only in their training loss. Most runs have width 128 (0.79M parameters outside the embedding
table, 1.86M in total).

Conditions (k = 64, lam = 1 unless stated):

| Name | Training loss |
|---|---|
| full | ordinary cross-entropy over all 8,192 words |
| ball | cross-entropy over the k words with the highest scores, plus the target if it is not among them |
| ballfix16 | ball, with the scale frozen at 16 instead of learned |
| ball_reg | ball + lam * (1 - cos(h, e_target)) |
| reg | 1 - cos(h, e_target) alone |
| full_reg | full + lam * (1 - cos(h, e_target)) |
| X_ub | condition X with a fixed log-unigram offset added to every word's score |

The "ball" is the k nearest words by cosine, not a fixed radius: a fixed count is easier to batch.
Always adding the target makes the loss defined when the target is outside the ball.

Data. WikiText-103, tokenized with a byte-level BPE vocabulary of 8,192 trained once on 100M
characters of the training split. Training budgets are prefixes of the training split: 0.5M and 2M
tokens.

Protocol. Each step samples 32 random windows of 128 tokens from the budget, so small budgets are
seen for several epochs. Every 100 steps, CE is measured on the first 65,536 validation tokens;
training stops after 5 evaluations without improvement or at 4,000 steps (8 epochs of the 2M budget).
The best checkpoint is evaluated on the full test split (325,044 tokens).

Scale refit. All reported CE values use the scale s refitted on validation data, one scalar per
model; the learned-scale value is also kept. The refit is needed because the ball losses push the
learned scale to values that are badly wrong for full-softmax prediction (Section 4.1), and because
`reg` never trains the scale at all. Without it, the comparison would measure the scale, not what the
model learned.

Compute. One CPU machine with 4 cores, no GPU. Four single-threaded runs at a time, about 2-3 seconds
per step. This is why the models and budgets are small.

## 3. Results at 2M training tokens

Test CE (nats per token, refitted scale; lower is better). Width 128 unless stated.

| Condition | Test CE | Best step | Note |
|---|---|---|---|
| full, width 256 | 4.806 | 4000 (cap) | still improving at the cap |
| full, width 128 | PENDING | | |
| full, width 64 | 5.227 | 4000 (cap) | still improving at the cap |
| ballfix16 | 6.906 | 4000 (cap) | |
| ball_reg | 6.892 | 3900 | |
| unigram model | 7.210 | - | reference, no context |
| ball | 7.224 | 3700 | worse than unigram |
| reg | 7.551 | 100 | collapsed after step 100 (Section 5.1) |

PENDING: full_reg (lam 0.1, 1), full_ub, k sweep (k = 256, 1024), learning-curve figure.

Observation: every loss that uses the ball ends about 2 nats behind ordinary cross-entropy at the
same width, and at or barely below the unigram model. Since the full-CE runs were still improving at
the 4,000-step cap, the true gap is, if anything, larger.

## 4. Why the ball losses fail

### 4.1 The ball loss drives the scale down

Observation. In the first launch of stage 2, after 200 steps, the learned scale of the ball runs had
fallen from 10 to about 4.5, while ordinary cross-entropy had raised it to about 15. With the learned
scale, the ball models' full-softmax validation CE was 8.46, close to uniform (9.01).

Explanation (derived from the loss). When the target is outside the ball, all k candidates score
higher than it. The derivative of the ball loss with respect to the scale is then
E_p[cos] - cos_target > 0, so lowering the scale always lowers the loss, down to ln(k+1) at scale 0.
The target is in the top 64 for only 28% of positions at step 100 and 45-52% at the end of
training, so this pressure is always present. Ordinary cross-entropy has thousands of easy negatives that reward a large scale; the
ball has none.

Test. Freezing the scale at 16 (ballfix16) removes the pressure. It helps, but not much:
ballfix16 reaches 6.906 against 7.224 for ball. So the shrinking scale is a symptom, not the main
cause of the gap.

### 4.2 Word frequency is not the main cause

Hypothesis. Cross-entropy learns word frequencies by pushing rare words down everywhere. The ball
never sees most words, so it might never learn frequencies. The ball runs' early CE, worse than the
unigram model, fits this.

Test. Add a fixed log-unigram offset to every word's score (estimated from the same training prefix)
to both ball and full, and compare. If frequency were the problem, the offset would close most of
the gap.

Observation. At step 700 of the 2M budget (validation slice, refitted scale): ball with offset 7.11,
full with offset 5.39, ball without offset 7.42. The offset closes about 0.3 of a roughly 2-nat
gap. The ball-with-offset model's refitted scale was only 0.5-1.2: the best
full-softmax predictor nearly ignores its learned scores and falls back on the unigram offset. At its
own learned scale its CE was 8.0-8.3, worse than the offset alone. That run was stopped at step 700
to free a core (it has no test number).

Interpretation. Frequency is part of the story but not most of it.

### 4.3 The ball model knows nothing outside its neighbourhood

Hypothesis. The ball loss only ever pushes down the k words currently nearest the hidden vector. The
other ~8,100 words never receive a gradient as negatives, so their scores are never put in any useful
order. Full cross-entropy must order the whole vocabulary.

Test 1: probability placement. analyze_tail.py measures, for the 0.5M-budget checkpoints, where each
model puts its probability (first 65,536 validation tokens, refitted scale):

| | full | ball (k = 64) |
|---|---|---|
| CE | 5.51 | 7.28 |
| probability mass outside the top 64 | 0.43 | 0.77 |
| target among the top 64 | 0.60 | 0.45 |
| median rank of the target | 20 | 143 |
| mean probability of the target | 0.070 | 0.075 |
| median per-token loss | 5.21 | 8.83 |
| tokens with loss below 1 nat (confident hits) | 5.4% | 7.8% |
| tokens with loss between 8 and 10 nats (about uniform, 9.01) | 13.7% | 66.0% |

Figure: docs/figs/exp1_500k_losshist.png (per-token loss histograms).

Observation. The ball model is bimodal. It has more confident hits than full cross-entropy, and its
mean probability on the target is slightly higher. But for two thirds of tokens its loss is close to
that of a uniform guess. Full cross-entropy spreads its losses across the whole range.

Interpretation. Inside its neighbourhood, the ball model ranks words at least as sharply as the full
model. Outside it, all words sit at about the same score, so whenever the target is not among the
model's few candidates, the model is close to uniform. Mean probability hides this; cross-entropy,
which averages log probabilities, does not.

Test 2: ball size. Test CE at the 2M budget (refitted scale):

| Ball size k | Test CE | Gap to full (4.974) |
|---|---|---|
| 64 | 7.224 | 2.25 |
| 256 | 5.746 | 0.77 |
| 1024 | 5.063 | 0.09 |
| 8192 (full) | 4.974 | 0 |

Figure: docs/figs/exp1_2000k_ksweep.png. The gap shrinks steadily as the ball grows. With k = 1024
(an eighth of the vocabulary) the ball loss is within 0.09 nats of full cross-entropy, so most of the
damage comes from leaving out the bulk of the vocabulary, as the hypothesis predicts.

## 5. The regression term

### 5.1 Regression alone collapses

Prediction (made before the run, docs/IDEAS.md and chat): with learned embeddings, pulling the hidden
vector toward the target embedding is minimized by mapping everything to one direction.

Observation. The cosine between hidden vector and target embedding went 0.64 (step 100), 0.96 (step
200), 0.999 (step 500). Validation CE rose from 7.52 to 8.87, near uniform. Early stopping kept the
step-100 checkpoint: test CE 7.551, worse than the unigram model.

### 5.2 Regression added to cross-entropy

Test CE at 2M tokens, width 128. Runs with the same seed share the initialization and the order of
training batches, so each row is a paired comparison.

| Seed | full | full_reg, lam = 1 | difference |
|---|---|---|---|
| 0 | 4.974 | 4.927 | -0.047 |
| 1 | 4.970 | 4.923 | -0.047 |
| 2 | 4.964 | 4.921 | -0.043 |

Seed-to-seed spread of full: 4.964 to 4.974 (0.010). With lam = 0.1 (seed 0): 4.970, a difference of
-0.004, within that spread.

Observation. With lam = 1 the regression term lowers test CE by 0.043-0.047 nats in all three paired
seeds (mean 0.046), several times the seed-to-seed spread of full. The learning curves cross:
full_reg is behind early (by 0.06-0.08 nats around 2M tokens seen) and ahead from about 8M tokens seen
(step 2,000) on, in all three seeds (Figure docs/figs/exp1_2000k_fullvariants.png). At the 4,000-step
cap the gap is still widening, so the 0.046 may understate what longer training would give.

Geometry (analyze_geometry.py, paired seed-1 runs, first 65,536 validation tokens):

| | full | full_reg, lam = 1 |
|---|---|---|
| mean cos(h, e_target) | 0.134 | 0.390 |
| mean cos(h, e_top-scoring word) | 0.233 | 0.536 |
| mean pairwise cos between word embeddings | 0.355 | 0.020 |

The first row is partly by construction: the regression term trains exactly that quantity. The third
row is not: full cross-entropy concentrates the embeddings in a narrow cone (mean cosine 0.36), while
the regression term spreads them out almost evenly (0.02).

Nearest neighbours of probe words (" king", " January", " river", " played", " three", " French",
" quickly", " album") look about equally sensible for both models at 2M tokens, for example
"quickly": rapidly, slowly, gradually, subsequently, completely (full) and rapidly, gradually,
slowly, completely, subsequently (full_reg). An earlier comparison that seemed to favour full_reg
compared a 2M-token full_reg model with a 0.5M-token full model; the difference there came from the
amount of data. This probe is small and qualitative; it shows no interpretability gain in the
embedding neighbourhoods.

Interpretation (not tested). The regression term may act as a regularizer that keeps the embedding
table spread out; why that would lower CE late in training, and why it costs early, is not known from
these runs.

### 5.3 Regression added to the ball

ball_reg (6.892) is slightly better than ball (7.224) and equal to ballfix16 (6.906). Its embeddings
became nearly parallel: the mean pairwise cosine between word embeddings is 0.87, against 0.05-0.39
for the other conditions. PENDING: interpretation.

## 6. Data efficiency: 0.5M vs 2M tokens

Test CE (refitted scale), width 128, seed 0. PENDING: remaining 0.5M runs.

| Condition | 0.5M tokens | 2M tokens |
|---|---|---|
| full | 5.645 | 4.974 |
| ball (k = 64) | 7.394 | 7.224 |
| ballfix16 | 7.169 | 6.906 |
| ball_reg | PENDING | 6.892 |
| ball, k = 1024 | PENDING | 5.063 |
| full_reg, lam = 1 | PENDING | 4.927 |

Observation. Ordinary cross-entropy trained on 0.5M tokens beats every k = 64 ball variant trained on
four times as much data, by 1.2 nats or more. In data-efficiency terms the k = 64 ball losses are not
just worse; more data barely helps them (7.39 to 7.22 for ball from 0.5M to 2M tokens, against 5.65
to 4.97 for full).

## 7. What this means for the lexical-retrieval idea

Everything in this section is interpretation, not measurement.

The ball loss throws away most of the negatives. Each training token then carries less information
about the vocabulary: full cross-entropy sends a gradient to every word's score at every step, while
the ball sends it to 65 of 8,192. The experiment says the model needs that information to put the
vocabulary in a useful order, and that restricting the output to a neighbourhood, even one chosen by
the model itself, costs far more than it could save. For the user's data-efficiency goal this rules
out the output-level ball as a training loss at this scale.

The ball model's neighbourhoods are sharp: it has more confident hits than full cross-entropy. So the
geometric picture behind the idea, a predicted point and a neighbourhood of candidate words, is
something the model can learn. What it cannot do, when trained only on neighbourhoods, is place the
rest of the vocabulary.

For idea 1 (attention over the vocabulary inside every layer) the result does not transfer directly.
A per-layer read from the vocabulary table does not have to produce a calibrated distribution over all
words. But one practical version would make that attention cheap by attending only to the top k
vocabulary entries, and then the same blindness could appear: entries outside the top k get no
gradient. Recommendation: build the per-layer version with dense attention over the whole vocabulary
first, and only sparsify after measuring what sparsity loses.

PENDING: the regression term (Section 5.2) after the paired seeds.

## 8. Limitations

- Small models (0.2M-3.2M non-embedding parameters), small budgets, one dataset, one tokenizer.
- One seed for most conditions; seed noise is estimated from PENDING extra seeds of full at 2M.
- k and lam were not tuned. The scale learning rate (x10) was chosen on a 600-step check of full CE.
- 2M runs hit the 4,000-step cap while full CE was still improving.
- "Ball" is the top-k by score, not a fixed radius in embedding space.

## 9. Reproduction

See README.md. Run list: jobs_queue3.txt (earlier lists and every change of plan are in
docs/EXP1_ball_loss_plan.md). Results: runs/<name>/result.json and log.jsonl.
