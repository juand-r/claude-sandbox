# Notes on training Qwen3-0.6B and its drafter

Written on 22 December 2026, after it was decided that a GPU will be available for training. The plan built on these notes is Section 8 of [HANDOFF.md](HANDOFF.md). Nothing has been trained yet.

Of five papers, two were read in full, two in part, and one only as an abstract. One blog post and one model card were read in full. Three more sources are known only from search results or reference lists.

Words used below:

- QAD, quantization-aware distillation: the model is trained while its weights and activations are rounded exactly as they will be in use. The training pulls its predictions towards those of the original, unrounded model.
- KL: the distance between two models' predictions. 0 means identical.
- On-policy distillation (OPD): the rounded model writes its own answers, and a teacher model says at each token what it would have predicted there.
- Drafter: the small second model that proposes the next tokens.

## What the sources say

### 1. LFM3 Technical Report

Liquid AI Team, 2026, arXiv 2612.00514. https://arxiv.org/abs/2612.00514

Read: full text, in part. Of 88 pages: the paragraph on QAD in Section 12 and Table 28.

Paper says:

- Recipe for LFM3-1.7B: teacher and student both start from the published 16-bit weights. The student's forward pass imitates llama.cpp's Q4_0 format in every linear layer, Q6_K in the shared embedding, and rounds activations to 8 bits. Gradients pass the rounding as if it were not there. The loss is KL(teacher, student) over the whole vocabulary, on the supervised tokens of Liquid's own instruction data. 20 billion tokens, AdamW, linear warmup, cosine decay from 1e-5 to 1e-7 (Section 12).
- Result on the average of four tests: Q4_0 without training is 3.9 points below 16 bits, with training 1.4 points. That closes about 64% of the loss. For the vision model LFM3-VL-2B it closes about 83% (Section 12, Table 28).

Mine: this is the 4-bit file that ember uses for LFM3. It is why LFM3 loses so little at 4 bits.

### 2. Quantization-Aware Distillation for 4-Bit On-Device Language Models

Aditya Tadimeti and Anthony Maltsev, NeurIPS 2026 Workshop on On-Device Intelligence. https://neurips.cc/virtual/2026/loc/sydney/179069

Read: abstract only. OpenReview, where the paper is, refuses automated downloads (error 403), and I found no other copy.

Abstract says:

- Models: LFM2.5 with 230M, 350M and 1.2B weights, target format Q4_0, seven tests.
- Training recovers 64.9 to 73.4% of the quality lost, and reduces the KL to the teacher by 40.3 to 53.6%.
- At 350M, ordinary supervised training on the same data, with and without simulated rounding, ends below plain rounding.
- Trained models exported to a similar but different 4-bit format lose 0.9 to 1.6 points of their gain.

Mine: the training must imitate ember's rounding, not llama.cpp's. And every change to ember's rounding has to be decided before the training.

### 3. LFM2.5 Q4_0: Quantization-Aware Distillation for Edge Deployment

Liquid AI, blog, 19 August 2026, changed 27 October 2026. https://www.liquid.ai/blog/qad

Read: in full.

Says: training closed 70.6% of the loss for the 230M model, 73.4% for 350M, 65.5% for 1.2B and 48.4% for 2.6B.

### 4. What Makes Low-Bit Quantization-Aware Training Work for Reasoning LLMs? A Systematic Study

Keyu Lv and others, 2026, arXiv 2601.14888. https://arxiv.org/abs/2601.14888

Read: full text, all sections and appendices, as text extracted from the PDF. The curves in the figures were not looked at.

Paper says:

- 4-bit weights with one scale per 128 inputs lose almost nothing, 3 bits lose much (Section 1).
- KL to the original model is a better training goal than the correct next token: with 3-bit weights the average loss is 8.1 instead of 10.5 points for one model, 9.3 instead of 21.4 for another (Table 1).
- Training that starts from GPTQ weights begins better, converges faster and ends better than training that starts from plain rounding (Section 3.3; Table 8: 56.45 against 55.50 after distillation).
- Training text should come from the same field as the calibration text and the later use. General text as training data did worse than mathematics when the tests were mathematics (Section 3.5).
- Qwen3-0.6B at 3 bits, answers of up to 32,768 tokens: GSM8K 79.00 originally, 23.33 after GPTQ, 67.02 after training (Table 3). This includes a last stage of reinforcement learning.
- Budget with 3-bit weights: 6,000 steps, batch 32, Adam, peak learning rate 1e-6 from GPTQ weights and 2e-5 from plain rounding (Table 6). With weights, activations and cache at 4 bits: 48,000 sequences of 8,192 tokens, learning rate 1e-6 (Appendix A.3).

Mine: the last budget is about 390 million tokens. It is the smallest published one that I found for a comparable task. Ember uses one scale per 512 inputs, four times coarser than theirs, and 8-bit activations, queries, keys and values as well. "4 bits lose almost nothing" therefore does not carry over, and we measured a loss of 11 to 15 points.

### 5. Train Where the Quantized Model Goes: On-Policy Distillation for Low-Bit Reasoning

Yuanteng Chen, Zhilei Liu and others, 2026, arXiv 2609.26708. https://arxiv.org/abs/2609.26708

Read: full text, all sections and appendices, as extracted text. The figures were not looked at.

Paper says:

- Setting: 2.79 and 1.88 bits per weight on average, 8-bit activations (Section 5.1).
- Qwen3-0.6B at 2.79 bits, GSM8K: 41.62 originally, 0 after plain rounding, 32.75 after QAD, 43.14 after OPD as well (Table 2).
- QAD of Qwen3-0.6B: 12,800 steps with 768 sequences of 1,024 tokens, 55 hours on eight GPUs (Appendix A, Table 5). Constant learning rate 2e-5, AdamW with 8-bit states. The type of GPU is not given.
- The probabilities over 151,936 tokens need more than 70 GB at the batch size of the original recipe, so the authors reduced the batch and accumulated gradients (Appendix A).
- OPD: 80 to 140 steps on mathematics, then 80 to 150 on programs; each step 8 questions with 4 or 8 answers each; learning rate 3e-6 (Table 1). For Falcon3-1B it took 11 GPU hours, against 253 for the QAD before it (Table 3).
- The same number of further QAD steps brings far less than OPD (Table 4), and so do two or three times as many (Appendix G, Table 9).
- Qwen3-0.6B is a special case: its own original as teacher adds only 2.8 points on GSM8K at 2.79 bits, Qwen3-1.7B as teacher adds 13.9 (Appendix F, Table 8).

Mine: for Qwen3-0.6B the gain from OPD comes mostly from the stronger teacher. That goes beyond repairing the rounding: it teaches the small model mathematics. Our scores cannot be compared with theirs directly, since prompts and scoring differ (their original model gets 41.62 on GSM8K, ours 65).

### 6. DSpark: Confidence-Scheduled Speculative Decoding with Semi-Autoregressive Generation

Xin Cheng, Xingkai Yu and others, 2026, arXiv 2607.05147. https://arxiv.org/abs/2607.05147

Read: full text, in part, for this purpose: Sections 3.3, 4.1, 4.3.2, parts of 4.3.1 and 4.3.3, and Figure 4 as an image. 33 pages in total.

Paper says:

- Training: the main model stays fixed. The drafter shares its embedding and output layer, also fixed. Loss: 0.1 × cross entropy + 0.9 × distance between the two models' probabilities + 1.0 × loss of the confidence output; earlier positions count more (Section 3.3).
- Data: the 1.3 million questions of Open-PerfectBlend, answered again by the main model, 10 passes (Section 4.1).
- Longer drafts, with Qwen3-4B as main model, from 7 to 15 drafted tokens: tokens per round rise from about 5.6 to 7.2 on mathematics, 5.1 to 6.3 on programs, 3.5 to 3.7 on chat (read off Figure 4).

Mine: longer drafts pay on mathematics and programs, hardly on chat.

### 7. Model card and evaluation page of our drafter, QuanshengGu/Qwen3-0.6B-DSpark

https://huggingface.co/QuanshengGu/Qwen3-0.6B-DSpark, with evaluation/README.md and evaluation/benchmark.csv.

Read: in full.

Says:

- Trained with SpecForge on 500,000 questions of Open-PerfectBlend, each answered by Qwen3-0.6B once with and once without reasoning. Sequences up to 4,096 tokens, batch 128, peak learning rate 6e-4, 4% warmup, cosine decay.
- Without reasoning, 16-bit weights, 7 drafted tokens in a single line: 5.61 tokens per round on GSM8K over all tokens, 5.70 averaged over the answers (benchmark.csv).
- Qwen3-0.6B answers 63.99% of all 1,319 GSM8K questions without reasoning (evaluation page).
- 3 GSM8K questions are part of the training corpus (evaluation page).

### Known only second-hand

- Gemma 3 with quantization-aware training, Google's developer blog: search results speak of about 5,000 steps and 54% less loss at Q4_0. Not read. https://developers.googleblog.com/en/gemma-3-quantized-aware-trained-state-of-the-art-ai-to-consumer-gpus/
- NVIDIA NeMo AutoModel has a recipe for DSpark drafters, with a file for Qwen3-0.6B. Seen in search results only. https://docs.nvidia.com/nemo/automodel/latest/recipes-e2e-examples/dspark-speculative-decoding
- EdgeRazor, arXiv 2605.04062, the recipe that source 5 follows for QAD. Not read.

Licences, checked on Hugging Face: Open-PerfectBlend, OpenR1-Math-220k, Qwen3-0.6B and Qwen3-1.7B are all Apache 2.0.

## Our own measurements for the plan

**Rounding costs speed too.** Ember with a single line of 7 drafted tokens gets 4.70 tokens per round on our 100 GSM8K questions (4.77 averaged over the answers, standard error 0.07). The drafter's authors get 5.61 with the original weights on all 1,319 questions. That is 16% fewer for ember. Its tree of 15 tokens makes up for part of this: 5.33. In ember both models are at 4 bits; which of them causes the loss I have not measured. The prompts may also differ from theirs.

**A main model closer to the original accepts more tokens.** Same drafter, two 4-bit versions of the main model, 40 prompts of each kind, at most 160 tokens (`py/acceptance_qwen3.py`, `results/qwen3/acceptance.txt`):

| Main model | KL to the original | tokens per round, mixed text | tokens per round, GSM8K |
|:--|--:|--:|--:|
| 4 bits, GPTQ (in use) | 0.078 | 4.58 | 5.14 |
| 4 bits, plain rounding | 0.241 | 4.05 | 4.27 |

Paired by prompt the differences are 0.52 and 0.86, with a standard error of 0.11 each.

## What I conclude from this

These are inferences, not findings of the papers.

- **Quality.** The published recoveries at 4 bits lie between 48 and 73% of the loss (83% for a vision model in source 1). Applied to our loss of 11 to 15 points on GSM8K, the trained model would get about 57 to 62%, where the original gets 65%. The KL should fall from 0.078 to about 0.04.
- **Speed.** If all of the 16% came back, a round would yield 19% more tokens. With a tree the gain is probably smaller. I use 10% in the estimates.
- **Computing time.** Source 5 processed 12,800 × 768 × 1,024 = 10 billion tokens in 440 GPU hours, about 6,400 tokens per second and GPU. At that pace 100 million tokens take 4.4 hours, and the 390 million of source 4 take 17. Our script and your GPU may be slower or faster.
- **Memory.** The weights of the layers (440 million) with gradients and the optimizer's two states take 7 GB in 32 bits. The embedding stays fixed. With the original model as teacher and the probabilities computed for a few hundred tokens at a time, 24 GB should be enough.
- **Test questions must be kept out** of the training data, by comparing texts, since the corpus contains at least 3 of them.

## Search log, 22 December 2026

1. "DSpark speculative decoding drafter training code SpecForge DSpark train Qwen3 GPU hours data"
2. "Gemma 3 quantization-aware training QAT "54%" perplexity drop Q4_0 5,000 steps probabilities non-quantized checkpoint"
3. "quantization-aware distillation small language model 4-bit weights 8-bit activations KL teacher logits recover accuracy GSM8K Qwen3-0.6B"
4. arXiv API, ti:"Quantization-Aware Distillation" AND ti:"On-Device": nothing
5. arXiv API, au:Tadimeti: found source 1
6. "Tadimeti "Quantization-Aware Distillation for 4-Bit On-Device Language Models" pdf LFM2.5 Q4_0 QAD Liquid AI": found the blog, no PDF

Not searched: training for scales fixed in advance, and pruning of layers followed by distillation.
