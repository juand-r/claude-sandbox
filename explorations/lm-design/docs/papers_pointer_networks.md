# Reading notes: pointer networks and copy mechanisms

Purpose: background for idea 1 (explicit lexical retrieval). PDFs were downloaded from arXiv
on 2026-12-19 and extracted with `pdftotext`.

## Search log

1. Direct download of three known papers by arXiv id (1506.03134, 1609.07843, 1704.04368). All returned HTTP 200.
   No keyword search done yet.

2. Direct download of CopyNet, arXiv 1603.06393 (HTTP 200). Read in full; entry at the end of this file.

Not yet read but cited by these papers and relevant:
Gulcehre et al. 2016 (Pointing the Unknown Words, arXiv 1603.08148), Kadlec et al. 2016
(Attention Sum Reader, arXiv 1603.01547).

---

## Vinyals, Fortunato, Jaitly (2015). Pointer Networks. arXiv:1506.03134

Venue: NIPS 2015. Pages: 2692-2700 per Merity et al., 2674-2682 per Gu et al. (CopyNet); unresolved, not checked against the proceedings.

Read: full text, all sections (9 pages).

Paper says:
- Problem (Sec. 1): seq2seq needs a fixed output dictionary. Some problems have outputs that are
  positions in the input, so the dictionary size equals the input length.
- Model (Sec. 2.3): reuse additive attention, u_ij = v^T tanh(W1 e_j + W2 d_i), and use
  softmax(u_i) directly as the output distribution over input positions. The encoder states are not
  blended into a context vector. The attention "points" at an input element.
- Setup (Sec. 4.1): single-layer LSTM, 256 or 512 units, SGD lr 1.0, 1M training pairs, no tuning.
- Convex hull, n=50 (Table 1): accuracy LSTM 1.9%, LSTM+attention 38.9%, Ptr-Net 72.6%.
  A Ptr-Net trained on n=5..50 still gives 99.2% area coverage at n=500, though exact accuracy is 1.3%.
- Delaunay (Sec. 4.3): accuracy 80.7% at n=5, 22.6% at n=10, none exactly correct at n=50.
- TSP (Table 2): near-optimal up to n=20; trained on 5..20 it degrades at n=40 and 50.
  Beam search is constrained to valid tours.
- Origin of the idea (Sec. 4.2): they noticed the attention of the attention-baseline was already
  pointing at the right input, which led to the Ptr-Net.

Mine:
- This is not a language model. The relevant idea is "attention weights as the output distribution".

---

## Merity, Xiong, Bradbury, Socher (2016). Pointer Sentinel Mixture Models. arXiv:1609.07843

Venue: not stated in arXiv v1, which is the version read. See et al. (2017) cite it as NIPS 2016 Workshop on
Multi-class and Multi-label Learning in Extremely Large Label Spaces. Sukhbaatar et al. (2019, ref. [25]) cite it as ICLR 2017;
not checked against the ICLR proceedings.

Read: full text, all sections and supplementary figure captions. The pdftotext output scrambles the
attention-visualization figures; captions were readable.

Paper says:
- Motivation (Sec. 1): an RNN must store a word in its hidden state to reproduce it later. This is
  lossy, especially for rare words.
- Mixture (Eq. 6): p(y) = g p_vocab(y) + (1 - g) p_ptr(y).
- Pointer (Eqs. 2-5): query q = tanh(W h_{N-1} + b); scores z_i = q^T h_i over the last L hidden
  states; p_ptr(w) sums attention over all positions holding word w ("pointer sum attention", from Kadlec et al.).
- Sentinel (Eqs. 7-8): one extra score q^T s, with s a learned vector, is appended to z before the
  softmax. The mass on the sentinel is the gate g. So the pointer and the "use the vocabulary" option
  compete in one softmax. They say this competition was crucial for the best model (Sec. 2.4).
- The gate sees the pointer window contents, not just the RNN state (Sec. 2.5).
- Cost (Sec. 2.7): H^2 + 2H extra parameters. With H = 650 this is 423,800 (about 0.42M). Table 2 lists 20M vs 21M,
  which is rounded; do not read the difference as 1M.
- Training (Sec. 5.1): window L=100; BPTT for L steps, advancing one step at a time.
- PTB test perplexity (Table 2): their zoneout+variational LSTM 80.6 (20M params);
  pointer sentinel-LSTM 70.9 (21M). Gal's large variational LSTM with MC dropout: 73.4 (66M).
- WikiText-2 test perplexity (Table 3): 100.9 baseline vs 80.8 pointer sentinel.
- Rare words (Sec. 6.1 text; Fig. 4 not seen, it did not extract): improvement grows as words get rarer, but frequent
  words also improve.
- Qualitative (Sec. 6.2): pointer used for rare names, but also for units (tons), number scales
  (billion) and partly for "said". Pointer reaches back up to ~97 positions.
- Introduces WikiText-2 and WikiText-103 (Sec. 4).

Mine:
- The sentinel is the closest template to the user's idea: one softmax over [context positions + one
  "lexicon" slot]. The natural generalization is to replace the single slot with all vocabulary
  entries, so context and lexicon compete directly. See notes say CopyNet uses a shared softmax; I
  have not read CopyNet yet.
- The paper's explanation for frequent-word gains (gradient flowing to other occurrences) is offered
  by the authors as a possibility, not tested.

---

## See, Liu, Manning (2017). Get To The Point: Summarization with Pointer-Generator Networks. arXiv:1704.04368

Venue: ACL 2017 is inferred from the acknowledgment thanking "the ACL reviewers"; not checked against the proceedings.

Read: full text, all sections and supplementary examples.

Paper says:
- Task: abstractive summarization on CNN/Daily Mail, non-anonymized (Sec. 4).
- Pointer-generator (Eqs. 8-9): p_gen = sigmoid(w_h·h* + w_s·s_t + w_x·x_t + b), from the context
  vector, decoder state and decoder input. P(w) = p_gen P_vocab(w) + (1 - p_gen) sum of attention on
  source positions holding w. Reuses the encoder attention as the copy distribution.
- Coverage (Eqs. 10-13): running sum of past attention, fed into attention, plus a loss
  sum_i min(a_i, c_i) that penalizes re-attending. Removes repetition.
- Extra parameters: 1153 for the pointer, 512 for coverage, on a 21.5M-parameter baseline (Sec. 5).
- Test ROUGE-1/2/L (Table 1): baseline 50k vocab 31.33/11.81/28.83; pointer-generator
  36.44/15.66/33.42; + coverage 39.53/17.28/36.38; lead-3 40.34/17.70/36.57.
- Training speed (Sec. 5): baseline ~600k iterations (33 epochs); pointer-generator under 230k
  iterations (12.8 epochs), "much quicker progress in the early phases of training".
- p_gen (Sec. 7.2): rises from ~0.30 to ~0.53 in training, but mean 0.17 at test time. It is highest
  at sentence starts, fragment joins and periods.
- The final model copies whole article sentences 35% of the time; reference summaries 1.3%.
- Differences from related work (Sec. 3): explicit p_gen vs CopyNet's shared softmax; recycled
  attention vs separate copy distribution; summing mass over repeated words.

Mine:
- The faster training is the only hint in these three papers bearing on data efficiency. It is a
  convergence-speed observation on a fixed dataset, not a study of varying data size.
- p_gen is a per-token interpretable signal of "copy vs generate".

---

## Gu, Lu, Li, Li (2016). Incorporating Copying Mechanism in Sequence-to-Sequence Learning (CopyNet). arXiv:1603.06393v3

Venue: ACL 2016, according to the reference list of See et al. (2017); not checked against the proceedings.

Read: full text, all sections (10 pages). Figure 3 heatmap not readable in extraction; its caption was.

Paper says:
- Setup (Sec. 3.1): RNN encoder-decoder. Encoder states form a short-term memory M.
- Prediction (Sec. 3.2, Eqs. 4-8): two score functions. Generate-mode scores every vocabulary word,
  psi_g(v_i) = v_i^T W_o s_t (the usual output layer). Copy-mode scores every source position,
  psi_c(x_j) = tanh(h_j^T W_c) s_t. Both are exponentiated and divided by ONE shared normalizer Z
  over vocabulary + source positions. So the two modes compete inside a single softmax; there is no
  separate gate. Probabilities for the same word are summed over its source positions and over both modes.
- Selective read (Sec. 3.3, Eq. 9): the next decoder input includes, besides the embedding of the
  previous output word, a weighted sum of the encoder states at the source positions holding that word,
  weighted by their copy probabilities. The authors argue this lets the model step along a copied span
  ("location <- location + 1", Sec. 3.4).
- Training (Sec. 4): plain negative log-likelihood; no labels for which mode to use. "In most cases
  one mode dominates."
- Synthetic rules (Table 1, accuracy %): e.g. rule x -> xx: Enc-Dec 1.5, RNNSearch 22.3, CopyNet 98.3;
  rule xy -> xy: 0.0, 2.6, 77.5. On x -> (empty), Enc-Dec 100 vs CopyNet 97.3.
- LCSTS summarization (Table 3, ROUGE-1/2/L): best baseline (RNN context, char) 29.9/17.4/27.2;
  CopyNet word-based 35.0/22.3/32.0, with vocabularies of 3k (char) / 10k (word).
- Dialogue (Table 4, top-1 %): on DS-II, where test slot fillers never appear in training,
  RNNSearch 13.5 vs CopyNet 50.5; on DS-I 44.1 vs 61.2.
- Related work (Sec. 6) contrasts the shared softmax with the gating of Gulcehre et al. (2016).
- Cites Vinyals et al. 2015 at NIPS pp. 2674-2682, which disagrees with the pp. 2692-2700 in Merity
  et al.'s reference list. Page numbers unresolved.

Mine:
- CopyNet is the output-layer version of "one softmax over vocabulary entries and context positions",
  which is the competition structure idea 1 would put in every layer. The sentinel model (Merity et al.)
  is the variant where the whole vocabulary is collapsed into one slot.
- The selective read is a mechanism for reading the retrieved item back into the state. That is the
  part the output-layer pointer papers otherwise lack, and the part a per-layer version needs.
- The DS-II result is about generalizing to unseen words in a slot, not about data efficiency in the
  sense of fewer training tokens.

## See et al. (2017), re-check against CopyNet

The See et al. entry above was read in full earlier. Its Sec. 3 says CopyNet "induce[s] competition
through a shared softmax" and uses "two separate distributions". Both statements match CopyNet
Eqs. 5-8 (separate score functions, shared normalizer Z).
