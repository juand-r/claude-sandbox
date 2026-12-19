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
- Baseline: must be a transformer of matched size, since transformers already copy from context.

## 2. (more ideas to come from the user)
