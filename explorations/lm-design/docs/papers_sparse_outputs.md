# Sparse output distributions: sparsemax and entmax

Notes for the "small plausible set" question (chat, 20 Dec 2026). Each entry separates what the paper
says (with location) from my own reading.

## 1. Martins & Astudillo 2016, sparsemax

Reference: André F. T. Martins, Ramón F. Astudillo. From Softmax to Sparsemax: A Sparse Model of
Attention and Multi-Label Classification. ICML 2016. arXiv:1602.02068v2. https://arxiv.org/abs/1602.02068

Read: full text, all sections including appendix A (proofs), from the arXiv PDF (13 pages) via
pdftotext. Figures 1-3 not inspected as images; their captions and the text describing them were read.

Paper says:
- Definition (Sec. 2.1, Eq. 2): sparsemax(z) is the Euclidean projection of the score vector z onto the
  probability simplex. The projection often lands on the boundary, so some probabilities are exactly 0.
- Closed form (Sec. 2.2, Prop. 1, Eq. 3-4): p_i = max(z_i - tau(z), 0), where the threshold tau is set
  so that the p_i sum to 1. Only scores above the threshold get probability. Computable by sorting
  (Alg. 1), O(K log K), or in linear time.
- Shared properties with softmax (Prop. 2): uniform at z = 0, invariant to adding a constant, permutation
  equivariant, monotone. The same zero-temperature limit, but sparsemax reaches a one-hot output at a
  finite scale (Prop. 2.1).
- In the two-class case it is a hard sigmoid (Sec. 2.4, Eq. 6).
- Jacobian (Sec. 2.5, Eq. 11-12) depends only on the support set S(z), not on the probability values.
- Log-likelihood cannot be used (Sec. 3.2): a model that gives the gold label zero probability would give
  the whole training set zero likelihood. A perturbed version (Eq. 18) works but is non-convex.
- Sparsemax loss (Sec. 3.2, Eq. 20) is built so that its gradient is -e_y + sparsemax(z) (Eq. 19), the
  analogue of the softmax/cross-entropy gradient -e_y + softmax(z). It is convex, differentiable,
  non-negative, and zero exactly when the gold score beats every other score by a margin of 1
  (Prop. 3). In the binary case it is the modified Huber loss (Sec. 3.3, Eq. 23).
- Experiments: synthetic label-proportion estimation (Sec. 4.1; sparsemax better once documents exceed
  about 400 words), five multi-label benchmarks (Sec. 4.2, Table 2; the three methods are very similar,
  sparsemax best in 4 of 10 cases), and sparse attention for SNLI (Sec. 4.3, Table 3; test accuracy
  82.20 for sparse attention vs 82.08 for softmax attention, with fewer premise words selected).
  No language-modelling or output-layer experiment over a large vocabulary.
- Conclusion (Sec. 5) suggests sparse distributions could prune a hierarchy if one takes a top-down
  product of distributions along it. Not tested in the paper.

Mine:
- The gradient -e_y + p means a word outside the support (p_j = 0) gets no gradient, while the gold word
  always gets one. That is the same structure as our ball loss: only the candidate set and the target
  are touched. The differences are that the support is chosen by a threshold (its size adapts to the
  context) and that the loss is margin-based, so it stops pushing once the gold word wins by a margin.
- Sparsemax is not invariant to the scale of the scores: the margin is 1 in score units. With our cosine
  head, the learned scale s would set how large the supports are.

## 2. Peters, Niculae & Martins 2019, entmax

Reference: Ben Peters, Vlad Niculae, André F. T. Martins. Sparse Sequence-to-Sequence Models. ACL 2019.
arXiv:1905.05702v2. https://arxiv.org/abs/1905.05702

Read: full text, all sections including appendices A-C (Tsallis entropies, Fenchel-Young losses,
Jacobian proof, the 1.5-entmax algorithm), from the arXiv PDF (17 pages) via pdftotext. Figures 3, 4 and
6 not inspected as images; their captions and the text describing them were read. The numbers in
Tables 1-3 extracted cleanly and are copied below from the extracted text.

Paper says:
- Softmax and sparsemax differ only in the entropy term of a variational problem (Sec. 3.1, Eq. 7-8):
  softmax maximizes p.z + Shannon entropy, sparsemax maximizes p.z + Gini entropy.
- alpha-entmax (Sec. 3.2, Eq. 9-10) uses the Tsallis alpha-entropy, interpolating between softmax
  (alpha = 1) and sparsemax (alpha = 2). It is sparse for every alpha > 1. The loss (Eq. 11) is a
  Fenchel-Young loss (App. A.2). Its gradient is -e_y + p (Eq. 12). It is convex and has a margin of
  1/(alpha - 1): the loss is zero once the gold score beats the rest by that margin.
- Computation (Sec. 3.3): p = [(alpha - 1) z - tau]_+^(1/(alpha-1)) for a unique threshold tau (Eq. 13).
  Bisection works for any alpha (Alg. 1). An exact sort-based algorithm for alpha = 1.5 (Alg. 2) needs
  only the top entries when the support is small. Jacobian in Prop. 1.
- Speed (Sec. 4.2): on DE-EN with a GTX 1080, about 14,500 target words/s for softmax, 13,000 for exact
  1.5-entmax and 10,500 for bisection.
- Morphological inflection (Sec. 4.1, Table 1, CoNLL-SIGMORPHON 2018, multilingual; word accuracy
  averaged over 3 runs; table read from the rendered page, rows grouped by output alpha): with softmax
  attention, the output layer goes from 93.15 (softmax) to 94.36 (1.5-entmax) and 94.59 (sparsemax)
  in the high setting, and from 82.55 to 84.88 and 84.95 in the medium setting. With a softmax output,
  sparser attention lowers high-setting accuracy (93.15, 92.32, 90.98). The best model put all
  probability on one sequence in 81% (high) and 66% (medium) of validation samples.
- Machine translation (Sec. 4.2, Table 2; IWSLT DE-EN, KFTT JA-EN, WMT16 RO-EN, both directions; RNN
  seq2seq, BPE vocabularies of 25k-32k merges; BLEU averaged over 3 runs): 1.5-entmax is best in all six
  directions, e.g. DE->EN 25.70 (softmax), 26.17 (1.5-entmax), 24.69 (sparsemax). Sparsemax is worse
  than softmax in most directions.
- Tuning alpha (Fig. 4, DE-EN validation accuracy): output alpha matters more than attention alpha, with
  a distinct optimum near 1.33 and decline for larger alpha.
- Support size (Table 3, DE-EN validation): the 1.5-entmax output gives nonzero probability to 16.13
  target types on average, sparsemax 7.55, softmax all 17,993.
- Related work (Sec. 5) notes that hierarchical prediction (Morin & Bengio 2005) could be combined with
  sparse losses.
- No perplexity or log-likelihood numbers are reported, only accuracy and BLEU.

Mine:
- This is the closest published version of "a distribution only over plausible words": about 16 words
  out of 18,000 in translation, chosen adaptively by a threshold.
- The training signal has the same shape as the ball loss: gradient only on the support plus the gold
  word. It works for translation, where our ball loss failed for language modelling. Possible reasons,
  all untested: the support adapts in size; the loss is margin-based and stops pushing once the gold word
  is safely ahead; translation is far less uncertain per step than open-ended next-word prediction; and
  BLEU does not penalize the tail, whereas cross-entropy over the vocabulary does.
- Evaluation: since the gold word can get exactly zero probability, entmax models have no finite
  cross-entropy without smoothing. This is the same fairness problem as for the ball model. A fallback
  distribution for words outside the support (as in our planned evaluation) would make them comparable.
- In translation, the task with more uncertainty per step, the best output alpha was near 1.33 (mild
  sparsity) and sparsemax was mostly worse than softmax. In morphology, which has little ambiguity,
  sparsemax output did best. This fits the idea that the right amount of sparsity depends on how
  uncertain the next token is. Open-ended next-word prediction is more uncertain than either task, and
  our k-sweep found that small balls hurt most. This is an analogy across different tasks and setups,
  not evidence.

## Search and reading log

- Downloads: arxiv.org/pdf/1602.02068 and arxiv.org/pdf/1905.05702, both HTTP 200, 20 Dec 2026.
- Related work found in these papers and not read: Blondel, Martins & Niculae 2019 (Fenchel-Young losses,
  AISTATS; the general theory), Niculae & Blondel 2017 (regularized sparse attention), Niculae et al. 2018
  (SparseMAP), Morin & Bengio 2005 (hierarchical probabilistic NNLM).
- Not searched yet: later work applying entmax to language-model outputs and reporting perplexity.

## Hierarchical and class-based output layers

Existence and bibliographic details verified by web search on 20 Dec 2026. Update, same day: Goodman,
Morin & Bengio, Mnih & Hinton, Mikolov et al. and Grave et al. have now been read in full; notes are in
papers_hierarchical_outputs.md. Blondel et al. (Fenchel-Young losses) is still not read.

- Joshua Goodman. Classes for Fast Maximum Entropy Training. ICASSP 2001. https://arxiv.org/abs/cs/0108006
- Frederic Morin, Yoshua Bengio. Hierarchical Probabilistic Neural Network Language Model. AISTATS 2005,
  PMLR R5:246-252. https://proceedings.mlr.press/r5/morin05a.html
- Andriy Mnih, Geoffrey Hinton. A Scalable Hierarchical Distributed Language Model. NIPS 2008 (NeurIPS
  volume 21; I first wrote 2009 in chat, which was wrong).
  https://papers.nips.cc/paper/2008/hash/1e056d2b0ebd5c878c550da6ac5d3724-Abstract.html
- Tomas Mikolov, Stefan Kombrink, Lukas Burget, Jan Cernocky, Sanjeev Khudanpur. Extensions of Recurrent
  Neural Network Language Model. ICASSP 2011, pp. 5528-5531.
  https://fit.vut.cz/research/group/speech/public/publi/2011/mikolov_icassp2011_5528.pdf
- Edouard Grave, Armand Joulin, Moustapha Cisse, David Grangier, Herve Jegou. Efficient softmax
  approximation for GPUs (adaptive softmax). ICML 2017. https://arxiv.org/abs/1609.04309
- Mathieu Blondel, Andre F. T. Martins, Vlad Niculae. Learning with Fenchel-Young Losses. JMLR 21, 2020.
  https://arxiv.org/abs/1901.02324 (the general theory behind sparsemax and entmax losses; cited by the
  entmax paper in its AISTATS 2019 version, https://proceedings.mlr.press/v89/blondel19a.html)
