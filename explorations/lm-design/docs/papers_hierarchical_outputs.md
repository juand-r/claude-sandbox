# Hierarchical and class-based output layers: reading notes

Notes for EXP2 (hierarchical head). One entry per paper. "Paper says" is what the text says, with
locations. "Mine" is my reading of how it bears on our experiments; treat it as inference.

All PDFs were downloaded on 20 Dec 2026 and converted with pdftotext. Copies are in the session scratchpad
(not committed).

## 1. Goodman 2001, classes for maximum entropy

Joshua Goodman. Classes for Fast Maximum Entropy Training. ICASSP 2001. https://arxiv.org/abs/cs/0108006

Read: full text, all sections.

Paper says:
- Factor P(w | h) = P(class(w) | h) · P(w | class(w), h). Any deterministic class function gives a proper
  distribution. The point is speed: two normalizations over about sqrt(V) outcomes each, instead of one
  over V (Section 2).
- Classes come from a top-down splitting algorithm that minimizes entropy loss. Two-level splits used
  about 60-250 classes (Section 4).
- Speedups up to a factor of 35 over unigram caching (Figure 1, Section 4).
- Interpolated with a trigram, the class-factored model had 1% to 5% lower perplexity than the unfactored
  maximum entropy model interpolated with the same trigram (Section 4).

Mine: the perplexity gain is for interpolated models and comes with maxent training details we do not
share. It does not tell us whether factoring helps a neural model on its own.

## 2. Morin & Bengio 2005, hierarchical NPLM

Frederic Morin, Yoshua Bengio. Hierarchical Probabilistic Neural Network Language Model. AISTATS 2005.
https://proceedings.mlr.press/r5/morin05a.html

Read: full text, all sections.

Paper says:
- A binary tree over words. Each word is a sequence of binary decisions, each decision is a sigmoid of the
  shared network with a learned node embedding (Sections 3-4).
- The tree comes from WordNet IS-A, made binary by k-means on TF-IDF vectors (Sections 5-6).
- Brown corpus, 10k words, 900k training tokens. Test perplexity: hierarchical 220.7, original neural net
  195.3, importance sampling 192.6, class-based n-gram 249.1, interpolated trigram 268.7 (Table 3).
- Speedup 258x in training and 193x at test (Tables 1-2).

Mine: the hierarchy cost about 13% in perplexity here. This is the classic result that a fixed tree hurts.

## 3. Mnih & Hinton 2008, hierarchical log-bilinear model

Andriy Mnih, Geoffrey Hinton. A Scalable Hierarchical Distributed Language Model. NIPS 2008.
https://papers.nips.cc/paper/2008/hash/1e056d2b0ebd5c878c550da6ac5d3724-Abstract.html

Read: full text, all sections and the appendix.

Paper says:
- Same binary-tree factorization as Morin & Bengio, with the log-bilinear model computing each decision
  (Section 4). A word may appear at several leaves; its probability is the sum over its codes (Eq. 5).
- Tree building is bootstrapped: train with a random tree, represent each word by the average predicted
  feature vector of the contexts preceding it, then recursively split with a 2-component Gaussian mixture
  (Section 5). Three splitting rules: BALANCED, ADAPTIVE (assign to the more responsible component), and
  ADAPTIVE(eps) (assign to both components when both responsibilities are within eps of 0.5).
- APNews, 14M training words, vocabulary 17,964. A random tree is much worse than a learned one:
  perplexity 151.2 vs 131.3 at 100 dimensions (Table 2).
- Test perplexity (Table 3): BALANCED 131.3, ADAPTIVE 127.0, ADAPTIVE(0.4) 123.3, 2x overcomplete 115.7,
  4x overcomplete 112.1. The non-hierarchical LBL gets 117.0 and KN5 gets 123.2.
- Only trees in which words occur more than once beat the flat model (Section 7). The most-replicated
  words were rare, hard-to-cluster words, not words with several senses.
- They suggest rebuilding the tree periodically from the model's current features during training
  (Section 7). They did not do it.

Mine:
- This is the only paper in this set where a hierarchy beats the flat model. It needed soft (multiple)
  membership and a tree learned from the model's own representations.
- Both points match the user's suggestion that categories be "dynamic" with "soft versions". Our
  hier_kmeans run (classes from the full model's embeddings) is the hard, one-level version of their
  bootstrapping. Our hier_dynamic run is a version of their untried periodic rebuild.
- The 4x tree has about 7 times the tree parameters of the single tree (Table 1), so the gain may be partly
  capacity.

## 4. Mikolov et al. 2011, extensions of the RNN LM

Tomáš Mikolov, Stefan Kombrink, Lukáš Burget, Jan Černocký, Sanjeev Khudanpur. Extensions of Recurrent
Neural Network Language Model. ICASSP 2011.
https://fit.vut.cz/research/group/speech/public/publi/2011/mikolov_icassp2011_5528.pdf

Read: full text, all sections.

Paper says:
- Classes by frequency binning: sort words by frequency and cut into bins of equal unigram mass
  (Section 4.1).
- Penn Treebank, 10k vocabulary, 200 hidden units. Perplexity with 100 classes is 136; full softmax is 123
  (Table 3). More classes come closer to full: 2000 classes give 128, 8000 give 124.
- About 15x speedup at a small cost in accuracy (Section 4.1).

Mine: this is the closest analogue of our hier_freq run (90 classes, equal mass). It predicts that
hier_freq will be about 10% worse in perplexity than full, which is about 0.1 nats.

## 5. Grave et al. 2017, adaptive softmax

Édouard Grave, Armand Joulin, Moustapha Cissé, David Grangier, Hervé Jégou. Efficient softmax
approximation for GPUs. ICML 2017. https://arxiv.org/abs/1609.04309

Read: full text, all sections.

Paper says:
- Hierarchical softmax with frequency binning loses around 5-10% in perplexity (Sections 2 and 4.2,
  citing Mikolov et al. 2011).
- Text8, after 5 epochs (Table 1): full softmax 144, HSM with frequency bins 166, HSM with Brown-cluster
  bins 155 (Section 5).
- The fix: keep a shortlist of frequent words directly in the root softmax, next to a few cluster tokens
  for the rare words, and give rare clusters smaller capacity (Sections 4 and 6).

Mine: the shortlist means the frequent words, which carry most of the probability mass, are never split
from their competitors. A one-level hierarchy without a shortlist forces a hard decision exactly where
the model is least certain. This is my explanation; the paper motivates the shortlist by speed and
accuracy, not by this argument.

## Summary across papers (mine)

Fixed hierarchies cost perplexity in every paper here: 13% (Morin), 10% (Mikolov, 100 classes), 15%
(Grave, frequency bins). Similarity-based classes cost less (Grave: 155 vs 166). Only Mnih & Hinton beat
the flat model, with learned and overlapping trees. None of these papers studies data efficiency; their
motive is speed.

## Search log for this cluster

The searches that found these papers are recorded in papers_sparse_outputs.md ("Search and reading log").
Not yet read: Chen, Grangier & Auli 2016 (differentiated softmax), Schwenk 2007 (shortlists), Brown et al.
1992 (class-based n-grams). Found through the references of the papers above.
