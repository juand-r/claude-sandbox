# Search: has anyone built attention over the vocabulary inside every layer?

Question (from idea 1): is there prior work where each layer of a language model attends, with a
content-based softmax, over the vocabulary entries (the embedding table) in addition to attending
over the context?

Date: 2026-12-19. PDFs downloaded from arXiv / ACL Anthology and extracted with `pdftotext`.

## Search log

The arXiv API and the Semantic Scholar API both refused requests (HTTP 503 "Rate exceeded" and 429),
so all searches went through the WebSearch tool. Its results are a model-written summary of search
hits, so they are leads only. Nothing below is claimed from a search summary.

1. `transformer attention over vocabulary embeddings in every layer language model` (extended). Nothing relevant; generic explainers.
2. `language model each layer attends to token embedding matrix as memory keys values` (extended). Found 2512.25026 (sentence memory, not vocabulary) and a pointer to Geva et al. 2021.
3. `"lexical memory" OR "mental lexicon" transformer layer attention vocabulary lookup data efficiency` (extended). Nothing on architecture; cognitive-science papers and a dictionary-lookup expressivity paper (2503.22076).
4. `persistent memory vectors self-attention "all-attention" Sukhbaatar 2019` (standard). Found 1907.01470.
5. `attention over token embeddings intermediate layers language model "vocabulary" memory arxiv` (extended, academic domains). Found TIDE (2605.06216), Memory Attention (2609.28399), MemoryLLM (2602.00398), inner-lexicon paper (2410.05864).
6. `transformer layers cross-attention to the embedding table lexicon retrieval each layer` (extended, academic domains). Found Emelin et al. 2019 (W19-5211) and Guo & Chen 2025 (2501.00823).
7. `TokenFormer attention between tokens and parameter tokens` (standard). Found 2410.23168.
8. `Engram conditional memory N-gram embedding lookup transformer layers 2026` (extended). Found 2601.07372.
9. `intermediate layer attention over output word embeddings softmax vocabulary read back into hidden state language model` (extended, academic). Found Verma 2024 (2409.10870), deep residual output layers (1905.05513); neither on target.
10. `"vocabulary attention" neural language model layer` (extended). Found 1706.03824 (vocabulary selection for NMT decoding speed); not on target.
11. `language model layer attends over all vocabulary embeddings "lexical" attention sample efficiency small data BabyLM` (extended). Found Relational BabyLM (2026.babylm-main.21).
12. `"embedding" "as keys and values" attention vocabulary memory every transformer layer word-level language modeling` (extended, academic). Re-found Memory Attention, Sukhbaatar, Geva.
13. `"attention over the vocabulary" transformer hidden layers` (extended). Nothing relevant; patents.
14. `feed-forward layer keys values tied to word embedding matrix transformer language model interpretable` (extended, academic). Found Geva 2021, Dar et al. 2023, 2510.22332.

Clusters NOT searched yet: product-key memory and memory layers; Hopfield-network views of attention;
kNN-LM and other datastore retrieval; class-based/hierarchical softmax; models that tie FFN weights
to the embedding matrix; work in other fields under other names (e.g. "dictionary learning layer",
"codebook attention").

Found but NOT read (only search-summary text seen): Engram 2601.07372, TokenFormer 2410.23168,
Geva et al. 2021 (2012.14913), Dar et al. 2023 (2209.02535), MemoryLLM 2602.00398, PlugLM (Cheng et
al. 2023, cited by Guo & Chen), STEM 2601.10639, Bank of Values (He et al. 2026), Per-Layer Embeddings
(Gemma 3n docs), DeepEmbed (RWKV), Verma 2409.10870, DAT (Altabaa & Lafferty 2025),
Gulcehre et al. 2016, Kadlec et al. 2016. (CopyNet has since been read; see papers_pointer_networks.md.)

---

## Guo & Chen (2025). Decoupling Knowledge and Reasoning in Transformers: A Modular Architecture with Generalized Cross-Attention. arXiv:2501.00823v2

Read: full text, all sections (13 pages). Preprint; no venue stated.

Paper says:
- Architecture (Sec. 3.2, Fig. 1b, Eqs. 1-5): a knowledge base E (|E| entries) shared by all layers.
  Each layer replaces its FFN with cross-attention to E: Q = H W_Q, K = E W_K, V = E W_V, with
  layer-specific projections; output added to the residual.
- "Generalized" attention (Sec. 4, Eq. 9): ReLU instead of softmax, plus a per-entry threshold from
  an MLP on E, plus a bias.
- Main claim (Sec. 5): with E static, the projections fold into fixed matrices and the layer equals a
  standard FFN. So under joint training they "expect identical performance".
- No experiments at all. They defer empirical work to future papers on external knowledge bases (Sec. 5.2, 6).
- Related work (Sec. 7): PlugLM shares a KB across layers but with identical keys/values for all layers.

Mine:
- This is the closest design to idea 1 that I found, if E is set to the vocabulary embedding table.
  But E here is a generic learned table, not the vocabulary, and nothing was trained.
- Their equivalence argument applies to idea 1 as well. Attention over a fixed learned table is
  an FFN (with ReLU) or a persistent-memory layer (with softmax, see Sukhbaatar below). What would make
  "attention over the vocabulary" different is tying the table to the token embeddings, so entries
  are identifiable words and share training signal with the input/output embeddings. That is the part
  that needs testing.

---

## Sukhbaatar, Grave, Lample, Jégou, Joulin (2019). Augmenting Self-attention with Persistent Memory. arXiv:1907.01470v1

Read: full text, all sections (11 pages). Preprint ("under review" on v1).

Paper says:
- FFN as attention (Sec. 4.1, Eq. 9): replacing ReLU with softmax and dropping biases makes the FFN
  an attention over d_f fixed key-value pairs.
- All-attention layer (Sec. 4.2, Eqs. 10-13): each layer's attention runs over the context keys/values
  concatenated with N learned, input-independent key-value vectors, in one softmax. The FFN is removed.
  Persistent vectors are per head, not shared across heads.
- Results: enwik8 test bpc 0.98 with 114M params vs 0.98 for adaptive-span transformer at 209M
  (Table 1); text8 1.08 vs 1.07 (Table 2); WikiText-103 test ppl 20.6 vs 24.0 for Transformer-XL
  standard at a comparable size (Table 3).
- Ablation on text8 (Sec. 5.3, Fig. 2 right; figure values not readable in extraction, text only):
  one joint softmax over context + persistent vectors ("all-attn") beats separate softmaxes
  ("attn-split"); splitting heads into context-only and memory-only works poorly; N = 0 performs poorly.
- Cites Merity et al. (pointer sentinel) as ICLR 2017 (reference [25]).

Mine:
- This is "two kinds of attention in every layer" with the second kind over learned slots, not
  vocabulary entries. Its ablation is the most direct evidence on one design choice in idea 1:
  a shared softmax over context and memory beat separate ones, at least on text8 at this scale.

---

## Jaiswal et al. (2026). TIDE: Every Layer Knows the Token Beneath the Context. arXiv:2605.06216v1 (Apple)

Read: full text, all sections and appendices A-M (27 pages). Some figure values unreadable.

Paper says:
- Motivation (Sec. 2): token identity enters once, at the embedding layer. Rare-token embeddings get
  few gradient updates (Eq. 2.1, Table 1). Tokens in similar contexts get near-identical hidden states
  ("contextual collapse", Fig. 2).
- Mechanism (Sec. 3.2, Eqs. 3.3-3.6): K extra embedding tables indexed by the current token id. Each
  layer has a router (softmax over K tables plus a zero "null bank") conditioned on the hidden state;
  the routed vector is added to the residual. Lookup is by index, not by content.
- Results: TIDE beats LLaMA-style baselines at 750M-3B (Table 2); gains largest on rare tokens
  (Fig. 5: 0.704 nats on rarest decile vs 0.068 on most frequent). With 2-4 tables at 100B tokens it
  matches the baseline at 200B tokens (Sec. 4.1, Fig. 8).
- The extra tables add parameters (Fig. 4: e.g. 2.1B extra for K=8 at 1B), stored off-GPU; the
  comparison is matched on VRAM parameters, not total parameters.
- Interpretability (Sec. 4.2, Fig. 10): null-bank weight rises from 0.53 (rarest) to 0.89 (most common).

Mine:
- Not attention over the vocabulary: each position only retrieves its own token's rows. Relevant as
  evidence that re-injecting lexical information at every layer helps rare tokens, but the data-efficiency
  claim is confounded with the extra parameters.

---

## Kang (2026). Memory Attention. arXiv:2609.28399v2

Read: full text, all sections and appendix A (14 pages).

Paper says:
- Mechanism (Sec. 3.1, Eq. 8): values V = K + Norm(E[s]), where E is a per-layer table indexed by the
  token id of each context position. The value projection is removed.
- Background (Sec. 2) lists related token-indexed methods: value embeddings, Per-Layer Embeddings,
  Engram, DeepEmbedAttention, Bank of Values.
- Results (Table 2): small improvements at matched training tokens, with more parameters
  (e.g. MQA 336M vs 526M: WikiText ppl 31.84 vs 29.82). Token efficiency 1.42x and 1.16x at two
  scales (Fig. 2). The author states the results do not separate structure from parameter count (Sec. 1, 4.2).

Mine:
- Same category as TIDE: lookup by the context tokens' own ids, not content-based retrieval from the
  whole vocabulary.

---

## Emelin, Titov, Sennrich (2019). Widening the Representation Bottleneck in Neural Machine Translation with Lexical Shortcuts. WMT 2019, pp. 102-115 (ACL Anthology W19-5211)

Read: full text, all sections and appendix (14 pages). Probing figures not readable in extraction.

Paper says:
- Mechanism (Sec. 2.2, Eqs. 5-12): every self-attention sub-layer gets keys and values built from a
  gated mix of the previous layer's states and the input embeddings of the same positions.
- Results (Tables 1-2): +0.9 BLEU on average over 5 WMT directions; transformer-BASE with shortcuts
  is close to transformer-BIG with under half the parameters (Sec. 3.3).
- Non-lexical shortcuts (layer n to n-2) with the same parameter count help less (Table 4), so the gain
  is not only from extra connections.
- Probing (Sec. 4.1): with shortcuts, hidden layers retain less lexical information, which the
  authors read as freed capacity.
- Gate-less residual version failed to converge (Sec. 2.2). Gate activations showed no clear pattern (A.3).

Mine:
- Again the embeddings of the context tokens, not the whole vocabulary. The probing result and the
  "freed capacity" argument are a useful hypothesis for idea 1.

---

## Brasoveanu, Takmaz, Dotlačil (2026). Relational Attention for Data-Efficient Language Modeling. BabyLM 2026 (ACL Anthology 2026.babylm-main.21)

Read: in part. Main text Sections 1-6 and Limitations read in full. Appendices B-E (configs, extra
tables) and references not read.

Paper says:
- Uses the Dual Attention Transformer: some heads are ordinary ("sensory") self-attention, others
  "relational" heads that route relation vectors and position symbols (Sec. 2).
- At 10M words, DAT beats a standard transformer on BLiMP by about 2.5 points at matched depth, width
  and head count (Sec. 4.2, 6), though the configurations differ in FFN activation, initialization and
  symbol mechanism (Limitations).
- Says architecture-level interventions evaluated on the full BabyLM suite are rare (Sec. 5).

Mine:
- No attention over the vocabulary. Relevant only as a recent example of an architecture change
  tested for data efficiency in BabyLM, and for its evaluation protocol.
