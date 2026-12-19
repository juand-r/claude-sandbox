# Ideas

## 1. Explicit lexical retrieval (proposed 2026-12-19)

The vocabulary is organized in a structured form. When generating a token the model has two
kinds of attention: one over previous words in context, and one over the vocabulary itself.

User's answers so far:
- Goals: data efficiency first, interpretability second.
- Where lexical attention happens: undecided; "in each layer" is the most interesting option.

Open questions:
- What "structured" vocabulary means: tree, clusters, morphology, learned geometry, semantic fields?
- How the two attentions combine: separate gate (pointer-generator style), one shared softmax
  (sentinel / CopyNet style), or something else.
- Baseline (revised after user's comment): plain transformers at several sizes trained on the same
  data budget; compare against the best of them. Parameter count is not a cost for the user's goal;
  the family of sizes is there so a gain can be attributed to the mechanism rather than to size.
- Earlier baseline idea: a transformer of matched size. My belief that transformers already copy well from context
  is from memory and unverified; it needs a source or an experiment.

### 1b. Two-step retrieval (user, 2026-12-19)

1. Predict an embedding (it need not be exact).
2. Take the vocabulary entries nearest to it (k nearest, or all within a ball of some radius) and do
   the softmax over those only.

Open: output layer only, or also the per-layer vocabulary attention? Embeddings fixed or learned?
Distance: dot product, cosine or L2? What happens when the target is outside the ball in training?

## 2. (more ideas to come from the user)
