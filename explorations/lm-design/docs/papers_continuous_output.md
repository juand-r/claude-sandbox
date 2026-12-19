# Continuous-output models: predict the next word's embedding

Context: the user recalled work that trains the last hidden layer to be close to the next word's
embedding with a squared-error loss, and proposed a variant: cross-entropy only over the vocabulary
entries inside a ball around the last hidden vector, possibly combined with a regression loss.

## Search log (2026-12-19)

1. `language model predict next word embedding regression squared error loss instead of cross entropy continuous output` (standard). Found Kumar & Tsvetkov 2019 (1812.04616), "Predictive Latents for Autoregressive Language Models" (2610.28540), Inan et al. 2016 (1611.01462), others off target.
2. `von Mises-Fisher loss sequence to sequence continuous outputs Kumar Tsvetkov` (standard). Confirmed 1812.04616 (ICLR 2019); found follow-up Bhat, Kumar & Tsvetkov D19-5621 ("syn-margin" loss, per the search summary only).

Found but not read: 2610.28540, 1611.01462, D19-5621, de Brebisson & Vincent 2016 (spherical losses,
cited by Kumar & Tsvetkov), Lazaridou et al. 2015 (hubness, cited by Kumar & Tsvetkov).
Not searched: continuous-output language modelling (as opposed to translation), sampled softmax with
nearest-neighbour negatives, truncated softmax.

---

## Kumar & Tsvetkov (2019). Von Mises-Fisher Loss for Training Sequence to Sequence Models with Continuous Outputs. ICLR 2019. arXiv:1812.04616v3

Read: full text, all sections and appendix (15 pages). Table 1 checked against the rendered page 7.
Figures 1-2 (convergence curves) not readable in extraction; captions read.

Paper says:
- Setup (Sec. 3, 4.1): an LSTM seq2seq translation model whose decoder outputs a 300-d vector instead
  of a softmax. Training minimizes a distance between that vector and the pre-trained embedding of the
  reference word. Decoding takes the nearest neighbour in the embedding table (greedy, Sec. 4.3).
- Target embeddings are fixed, pre-trained with word2vec or fasttext on 4B+ English / 2B+ French
  tokens of monolingual data (Sec. 4.1). Optionally the decoder input embeddings are tied to them (Sec. 4.4).
- Losses compared (Sec. 4.2): squared L2, cosine, max-margin with one hard negative, and the proposed
  NLL of a von Mises-Fisher distribution with mean direction and concentration from the output vector,
  plus two regularizers on the output norm (Sec. 3).
- Results, IWSLT16 BLEU fr-en / de-en / en-fr (Table 1):
  - CE word baseline 31.0 / 24.7 / 29.3; CE BPE baseline 31.4 / 25.8 / 31.0.
  - L2 (word2vec, untied) 27.2 / 19.4 / 26.4: lowest of all models.
  - Cosine 29.1 / 21.9 / 26.6.
  - Best: vMF, fasttext, tied 32.1 / 25.1 / 31.7; max-margin, fasttext, tied 32.1 / 25.0 / 31.0.
- The authors attribute L2's poor results to hubness: a few word vectors are nearest neighbours of
  many outputs (Sec. 4.2, 5, from manual error analysis). They also argue L2 assumes a Gaussian output
  distribution, "likely false for embeddings" (Sec. 1).
- Training is up to 2.5x faster in total (Table 3); output layer 0.006x the parameters (Table 4).
- Rare words (Table 5, fr-en unigram F1): words seen once in training, softmax 0.42, BPE 0.50,
  vMF 0.52. The authors hypothesize the gain comes from the embeddings being trained on monolingual
  data where those words are less rare (Sec. 6).
- Errors are often synonyms of the reference; also more fluency errors (Sec. 6).
- Beam search not solved (Appendix 8.3).

Mine:
- This is the closest match I have found to what the user remembered, but it is translation, not
  language modelling, and I cannot be sure it is the paper they had in mind.
- Pure L2 to the next word's embedding did worst in their comparison. Their finding is for fixed
  embeddings, an LSTM decoder and greedy decoding.
- Their rare-word gains are not a data-efficiency result in our sense: the target embeddings were
  trained on billions of extra tokens.
- Embeddings were frozen, so the collapse problem (learned embeddings shrinking to a point under a
  regression loss) did not arise for them. It would for us if embeddings are learned.
