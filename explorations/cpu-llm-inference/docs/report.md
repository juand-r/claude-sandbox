---
title: "Fast text generation on four CPU cores"
date: "22 December 2026"
---

# 1. Result

The task was to generate text from a language model as fast as possible, on a CPU only, for one user at a time, and to lose at most one or two percentage points on standard benchmarks.

I wrote an inference engine for this, called ember (C++, about 1,000 lines). It runs LFM3-1.7B, a model with 1.7 billion weights, on four cores of an Intel server processor. Table 1 compares it with llama.cpp, a widely used engine, on the same machine, the same 4-bit weights and the same 30 prompts.

| | Tokens per second | Relative to llama.cpp |
|:---------------------------------------------|----------:|----------:|
| llama.cpp | 25.7 | 1 |
| llama.cpp with a draft model, better of two | 23.5 | 0.9 |
| ember, one token per pass | 32.0 | 1.2 |
| **ember** | **129.5** | **5.0** |
| ember, accepting near-ties (Section 4.7) | 148.7 | 5.8 |

: Generation speed for a single stream. All rows ran in turns within the same half hour.

ember generates 129.5 tokens per second, five times as many as llama.cpp. The absolute speed depends on how busy the shared host is: at other times ember reached 160 to 235 tokens per second, and llama.cpp gained as well.

Three benchmarks show no measurable loss against the original 16-bit model: -0.3 ± 0.8 points on science questions, +1.3 ± 1.9 on maths problems, and +1.5 ± 2.6 on following instructions. The third result needs a fix for direct answers, described in Section 6; without it the difference is -3.0 ± 2.9. The samples are too small to exclude a loss of two points.

Three ideas account for the speed. Each is explained in Section 4.

- One pass over the weights checks 16 tokens instead of producing one. On this machine a pass takes nearly the same time for 16 tokens as for one.
- The weights are stored in a 4-bit layout designed for the processor's matrix unit, so that unpacking them keeps up with the memory.
- Everything else that reads memory was made smaller: the output layer, the attention cache and the draft model's vocabulary.

# 2. Set-up

**Machines.** I worked on a rented virtual machine with 4 virtual CPUs of an Intel Xeon and 15 GB of memory. It has AMX, a unit that multiplies small matrices of 8-bit integers. No GPU was used at any point.

The provider restarted my session twice. The first restart moved it to a different processor; the second one brought back a processor like the original, on the same host or a similar one. I therefore have results from two kinds of machine:

| | First machine | Second machine |
|:----------------------|---------------:|---------------:|
| Nominal clock | 2.1 GHz | 2.3 GHz |
| Model number reported | 207 | 167 |
| Shared L3 cache | 260 MB | 504 MB |
| Memory read speed, 4 cores | 64 GB/s | 48 GB/s |
| Used for | development, Figures 1 and 2, final comparison | cross-check |

: The two machines. Number 207 points to the Emerald Rapids generation, which is an inference. I could not match the second one to a product. The final comparison ran after the second restart, see Section 5.

**Model.** LFM3-1.7B by Liquid AI (October 2026). Its 24 layers are a mix: 13 use short convolutions, 6 attend to the whole text, and 5 attend to the last 256 tokens. The developers publish a 4-bit version that was trained for that precision, and small draft models that propose several tokens at once. I use both unchanged. The model writes out its reasoning before it answers, unless told not to.

**Baseline.** llama.cpp, commit 71cc0a4, compiled on the first machine with AMX support. I measured it plain and with each of the two draft models published for LFM3: DFlash2, which ember uses too, and DSpark. For each I tried several draft lengths and kept the fastest, 7 tokens for DFlash2 and 4 for DSpark.

**Speed.** Tokens per second for a single stream, always choosing the likeliest token (greedy decoding), counted from the first generated token on. The time to process the prompt is reported separately. All hosts are shared with other customers, and their speed drifts by 10 to 25% within minutes, at times more. So all speed comparisons interleave the variants, and I compare only numbers from the same run.

**A correction.** For the first four hours the baseline ran with a setting that I had not noticed. The llama.cpp server reads recommended settings from the model file, and applied the repetition penalty (Section 4.8) even when asked for the likeliest token. This changed its answers, and so the quality reference. On speed the effect was small: 36.6 against 37.6 tokens per second in one run without drafts. I found it because the two engines disagreed too often on the first word of an answer. All numbers in this report were measured after the fix, with the penalty off on both sides unless stated.

**Quality.** The reference is the original model in 16-bit precision, run by llama.cpp. Section 6 gives the tests.

# 3. Why generation is slow on a CPU

A language model produces one token per pass over its weights. The weights of this model take about 0.9 GB at 4 bits, far more than the caches hold, so every pass reads them from main memory.

**Observation.** The first machine reads 55 to 65 GB per second from memory with all four cores. Reading the weights once therefore takes about 13 ms, whatever is done with them. The arithmetic for one token needs far less than that: from the cache, the matrix unit processes weights at about 100 GB per second, and it does so for 1 or for 16 tokens alike.

**Observation.** Figure 1 shows the time of one pass of the finished engine, without the output layer, for different numbers of tokens. One token takes 19.9 ms and sixteen take 22.2 ms. The seventeenth adds 9 ms at once, because the matrix unit works on blocks of 16 rows and has to start a second block.

![Time of one pass over the model against the number of tokens processed in it (median of 25 passes, interleaved). Sixteen tokens cost 12% more than one; the seventeenth starts a second block of the matrix unit and costs 40% more. First machine.](fig_pass_time.png)

On the second machine, whose memory is slower, the difference vanishes: a pass takes 26.1 ms with one token and 25.7 ms with sixteen, which is equal within the noise.

**Interpretation.** The time goes into reading the weights, and 15 of the 16 places in each pass are free. The way to generate faster is to have something useful in those places.

I also tested the opposite approach, to avoid reading from memory. The shared 260 MB cache could hold the draft model while the large model streams past it. It does not work: after each pass over the large model, even 32 MB of other data had been pushed out and came back at memory speed.

# 4. The engine

## 4.1 A tree of drafted tokens

The free places are filled with guesses. A small draft model proposes how the text might continue. The large model then checks all guesses in one pass, and keeps those that it would have written itself. This technique is known as speculative decoding. The draft model used here, DFlash2, is published with LFM3.

DFlash2 proposes the next 15 positions at once, with several candidates for each. From these I build a tree of the 15 likeliest continuations. Its first level holds alternatives for the next token, the second level holds continuations of those, and so on. Together with the last accepted token, the tree fills the 16 places of a pass exactly.

Each pass then yields 5.4 tokens on average on the prompts of the speed test, 6.5 on maths problems (GSM8K) and 3.9 on the varied requests of IFEval. Larger trees raise the yield only slightly. In one test, 31 guesses gave 6.3 tokens per pass instead of 5.7, but the pass took 27% longer.

Drafts help llama.cpp much less. In a quiet half hour on the first machine it generated 37 tokens per second without drafts, 39 to 42 with 7 tokens drafted by DFlash2, and 45 with 4 drafted by DSpark. With 15 tokens it fell to 35. In the final comparison, on a busier host, drafts cost it 9%. It checks a single chain of guesses, so it gains fewer tokens per pass than a tree does. I infer that its passes also become slower with each additional token; I did not measure them separately.

## 4.2 A weight layout for the matrix unit

The published 4-bit format stores weights in groups of 32 with one scale factor per group. The matrix unit multiplies 8-bit integers and adds up long rows. It cannot apply a different scale to every group along the way, so an engine normally has to interrupt the sum after each group of 32.

My layout folds the scale into the weight before the multiplication. Each group's scale becomes an 8-bit number b, and a weight q (4 bits) becomes the 8-bit integer round(q b / 8). There are only 16 possible values of q, so for a given b this is a table with 16 entries. The processor looks up 64 such entries with one instruction. The matrix unit can then sum over whole rows.

The cost of unpacking does not depend on how many tokens are multiplied, so checking 16 guesses costs hardly more than one. The layout takes 4.25 bits per weight, including the scales.

**Accuracy.** The inputs to each multiplication are rounded to 8 bits as well. With one scale per token this rounding changed the model's predictions more than I wanted. One scale per 512 inputs removes about two thirds of the effect at no measurable cost in time. (The measure is the KL divergence from llama.cpp's predictions, which fell from 0.019 to 0.006. For comparison, the 4-bit model itself is at 0.071 from the original.)

## 4.3 Sixteen tokens per vector

The multiplications are not everything: normalization, gates, convolutions and residual additions also take time. All data between layers is stored so that one 512-bit vector holds the same feature of 16 tokens. Each such step then processes the whole tree at once. The convolutions need, for each token, the previous six tokens on its own branch of the tree; a single permutation instruction per position collects them.

## 4.4 The output layer

The last step compares the result with all 128,000 vocabulary entries. That reads another 139 MB per pass.

Most of these entries are rare. The engine scores the 48,000 most frequent tokens in full, and the other 80,000 through a low-rank approximation of their scores. The approximation was fitted to the model's own internal states while it answered chat, maths and multilingual prompts. The best 24 candidates are then scored exactly. This reads 63 MB instead of 139 MB.

**A failure, and its repair.** My first version gave the same output as the full layer on English, maths and code, and I took it to be safe. In a test with prompts in 12 languages it changed all 24 answers. In these languages a third of all tokens are among the "rare" 80,000. The engine now falls back to the full layer in two situations: when a rare token has occurred within the last 64 tokens, or when the approximation leaves too small a margin. How often this happens depends on the text: in 2% of the passes on maths problems, in 20% on the varied requests of the IFEval benchmark. On 16,180 held-out positions the combination made no error, about half of them from the 12 languages.

The same rule lets the draft model propose rare tokens when they are likely. That raised the accepted tokens per pass in the 12 languages from 1.9 to 2.5. They remain much slower than English, because the draft model knows them less well.

## 4.5 Attention in integers

The attention layers compare each token with all earlier ones, so their cost grows with the length of the text. My first version computed this in 16-bit floating point, and rounds took 60% longer at 4,000 tokens of context than at 100. A model that reasons at length gets there quickly.

Now keys, values and queries are 8-bit integers, each token with its own scale, and the matrix unit multiplies them. Attention weights are 16-bit integers, processed as two 8-bit halves. One round (drafting and checking) at 4,000 tokens of context went from 43 to 28.5 ms, and at 7,000 tokens from 53 to 32 ms (Figure 2). The accuracy test of Section 4.2 did not change (0.0064 before and after).

![Time of one round against the length of the context (median of three runs, all settings in the same session). With integer attention, a context of 7,000 tokens costs 21% more than one of 100; before, it cost twice as much. First machine.](fig_context.png)

## 4.6 Same output as plain generation

Checking guesses should not change what the model writes. In floating point that is harder than it sounds. A guessed token sits in another place of the attention cache than it will after it has been accepted, so sums run in another order and differ in the last digit. Now and then this flips a close decision between two words.

In ember all sums over a variable set of tokens are integer sums, which do not depend on the order. Generation with the tree therefore gives the same tokens as plain generation. I verified this on 54 prompts and 12,915 tokens, among them prompts in 12 languages and contexts of up to 7,000 tokens; all were identical.

An earlier version of this claim was wrong. It rested on 800 tokens of English, and the multilingual test exposed the difference described above.

## 4.7 Optional: accepting near-ties

A guess can be useful even if it is not the model's first choice. With the option `--slack x`, a guess is also accepted if the large model gives it at least exp(-x) times the probability of its favourite; for x = 0.5 that is 61%, for x = 1 it is 37%. This changes the output, so it is off by default. Section 6 reports its effect on quality.

## 4.8 Optional: repetition penalty

The model files of LFM3 recommend a repetition penalty of 1.1: tokens that occurred among the last 64 get a lower score. It keeps small models out of endless loops. The option `--repeat-penalty 1.1` applies it exactly, also to guessed tokens. The draft model was not trained with it, so fewer guesses are accepted and the speed drops by 9%.

## 4.9 Direct answers without reasoning

LFM3 can be asked to answer without reasoning; the prompt then contains an empty reasoning block. The 4-bit weights often open a new one all the same, and sometimes never finish it. Section 6 shows how much that costs. The option `--ban` forbids one token, and the chat script uses it on the start of a reasoning block when a direct answer is wanted.

# 5. Speed

**Method.** Thirty prompts, six from each of five public test sets: two of maths, two of programming, one of chat. Each engine generated 256 tokens per prompt, or fewer if the answer ended earlier. The test ran in six rounds of five prompts. In each round all configurations took turns in random order, on four threads. The run took place after the second restart, on the first kind of machine. Memory was slower than during development: 52 GB/s against 64 GB/s.

**Observation.** ember generated 129.5 tokens per second and llama.cpp 25.7, a factor of 5.0. Over the six rounds the factor ranged from 4.8 to 5.8. Figure 3 splits the result by type of prompt.

![Tokens per second by type of prompt, six prompts each. ember is fastest on maths word problems, where the draft model guesses best, and slowest on chat; it leads llama.cpp by a factor of 3.4 there.](fig_speed.png)

| | MATH-500 | GSM8K | HumanEval | MBPP | MT-Bench |
|:--------------------------|------:|------:|------:|------:|------:|
| llama.cpp | 25 | 25 | 25 | 26 | 27 |
| llama.cpp, DFlash2 | 29 | 29 | 24 | 24 | 16 |
| llama.cpp, DSpark | 26 | 27 | 24 | 24 | 18 |
| ember, one token per pass | 32 | 33 | 32 | 32 | 31 |
| ember | 149 | 174 | 137 | 129 | 91 |
| ember, near-ties (slack 1) | 176 | 194 | 162 | 142 | 105 |
| ember, repetition penalty | 123 | 136 | 126 | 124 | 91 |

: Tokens per second by test set: maths, word problems, code, code, chat.

**Where the factor comes from.** With one token per pass, ember is 1.24 times as fast as llama.cpp. I attribute this to the weight layout and the smaller output layer, but did not separate the two. The tree multiplies this by 4.0. It yields 5.35 tokens per round, but a round also includes the drafting and so takes 1.3 times as long as a plain pass.

**Prompts.** ember reads the prompt at about 700 tokens per second and llama.cpp at 187. With these short prompts, about 110 tokens, the first token appears after 0.15 seconds instead of 0.56.

**The absolute numbers depend on the host.** All engines slow down together when neighbours use the memory. During the quality tests of Section 6, in a quieter period, ember averaged 217 tokens per second over the 200 answers to GSM8K (124,000 tokens). On IFEval it averaged 130, because the draft model guesses worse there. On the second machine it reached 162 on 25 prompts in a separate test, while llama.cpp ran at 29. The ratio is therefore a better summary than any single speed.

# 6. Quality

**Method.** The reference is the original model with 16-bit weights, run by llama.cpp. Three public tests are used, always choosing the likeliest token:

- ARC-Challenge: 1,172 science questions with multiple choice, answered without reasoning.
- GSM8K: 150 maths word problems, with reasoning of up to 2,048 tokens. Only the final number counts.
- IFEval: 200 requests with checkable instructions, such as a required number of paragraphs. Direct answers of up to 1,536 tokens, official checker, all instructions of a request must be met.

An answer that hits the length limit counts as wrong. Differences are given with one standard error, computed over the paired questions.

| Test | Original, 16 bits | ember | Difference in points |
|:-----------------------------------|----------:|----------:|---------------:|
| ARC-Challenge (1,172) | 72.5% | 72.2% | -0.3 ± 0.8 |
| GSM8K (150) | 87.3% | 88.7% | +1.3 ± 1.9 |
| IFEval (200), reasoning blocked | 72.5% | 74.0% | +1.5 ± 2.6 |
| IFEval (200), as published | 68.5% | 65.5% | -3.0 ± 2.9 |

: Quality of ember against the original model.

**Observation.** On ARC and GSM8K the differences are within one standard error.

**Observation.** On IFEval as published, ember loses points, and I looked for the reason. In 148 of the 200 requests neither model reopened its reasoning; there ember solved 116 and the original 112. In 30 cases only ember reopened it, and there it solved 11 against 21. The entire loss sits in those 30 cases. llama.cpp with the same 4-bit weights reopens the reasoning about as often as ember (56 against 62 times in 300 requests), so it comes mainly from the published 4-bit weights.

**Remedy.** With the option of Section 4.9, ember's score on 300 requests rises from 62.7% to 70.7% (+8.0 ± 1.8). The original gains from it as well: on the 200 shared requests it goes from 68.5% to 72.5%. With the option on both sides, ember is no longer behind. I found this remedy by looking at the same requests, so the size of the gain may be flattered.

**What the engine adds to the quantization.** A finer measure is how far the predicted probabilities move away from the original (KL divergence, 4,080 positions of WikiText-2):

| | KL divergence from the original | Perplexity |
|:---------------------------|---------:|---------:|
| Original, 16 bits | 0 | 16.97 |
| Published 4-bit weights, llama.cpp | 0.071 | 17.78 |
| Same weights, ember | 0.074 | 17.84 |

: Distance from the original model.

Almost all of the distance comes from the 4-bit weights. The engine's own rounding adds little. It shows more at the first word of a chat answer. On 60 chat prompts ember is there at a KL divergence of 0.037 from llama.cpp with the same weights, but both are equally far from the original (0.36).

**Accepting near-ties.** With slack 1, ember scored 86.5% on 200 GSM8K problems against 88.5% without it, a difference of -2.0 ± 1.6 points. That does not prove harm, but it does not rule out a loss of several points either. The option is therefore off by default, and I count 129.5 tokens per second as the result, not 148.7.

**Limits of this evidence.** The standard errors on GSM8K and IFEval are two to three points. These tests can exclude a large loss, but not one of two points. Only ARC comes close to that resolution. I ran no other benchmark, and none in a language other than English.

# 7. What did not help

These attempts are recorded because they cost time and may save someone else some. Numbers are in `NOTES.md` and `results/`.

| Idea | Outcome |
|:-----|:--------|
| Keep the draft model in the shared cache | The large model pushes it out on every pass |
| Read ahead across layers, during other work | No gain over reading a fixed 17 KB ahead |
| Trees of 19 to 31 guesses | More tokens per pass, but passes take 26 to 31% longer |
| Different preference for deep or wide trees | The draft model's own probabilities were best |
| Drafts copied from earlier text | At most 1% more tokens per pass, even if merged perfectly |
| Drop the least useful neurons | The work is spread evenly; even the weakest 10% carry 2 to 5% of the output |
| Low-rank output layer for the draft model as well | Loses as many good guesses as it saves time (estimated, not run) |

: Ideas that were tested and dropped.

# 8. Limits

- **One model, one processor.** The engine is written for LFM3-1.7B with its DFlash2 draft model, and needs a processor with AMX (Intel servers since 2023). The weight layout and the tree check would carry over to other models. The convolution and attention code follows this model's structure.
- **Greedy generation only.** The engine always picks the likeliest token, with or without the repetition penalty. Sampling with a temperature is possible with tree drafts but not implemented; I would expect fewer accepted guesses.
- **Predictability matters.** Speed depends on how well the draft model guesses. Maths and code go fastest, open-ended chat is slower, and languages other than English are much slower.
- **Originality.** Drafting, tree checking and AMX multiplication are known techniques. I made a short web search on the other parts and read only the search summaries, not the papers. SVD-Softmax (2017) already approximates an output layer by a low-rank one. Others make generation reproducible with integer arithmetic, or by fixing the order of sums. There is also earlier work on running DFlash drafts on Xeon processors. I found no description of the weight layout of Section 4.2, or of the fallback rule of Section 4.4, but the search was too short to call them new.

# 9. Going to larger models

This section is an estimate, not a measurement. The time per pass is dominated by reading the weights, so it should grow in proportion to their size. A model with 8 billion dense weights would take roughly five times as long per pass. It would generate about 25 to 45 tokens per second on the hosts used here, if a draft model of similar quality exists for it. Mixture-of-experts models read only a part of their weights per token. For them the advantage of checking 16 tokens at once shrinks, because different tokens need different parts.

# 10. Reproducing the results

The code, the raw results and a log of all attempts are in the directory `explorations/cpu-llm-inference` of the repository.

- `README.md` explains how to build the engine and how to ask it questions.
- `py/final_bench.py 6 256 results/final_speed.json` runs the speed comparison of Section 5. The prompts are in `results/speed_prompts.json`.
- `py/eval_data.py`, `py/eval_llamacpp.py`, `py/eval_ember.py` and `py/score.py` run the quality tests of Section 6.
- `py/test_exact.py` compares generation with and without the tree.
- `docs/build.sh` turns this text into the PDF.
- `NOTES.md` lists every experiment in order, including those that failed and the claims I had to correct.

# Appendix: how many weights fit in the caches?

For the first machine, at 4.25 bits per weight, counting 1 MB as 2^20^ bytes:

| Cache | Size | Weights at 4.25 bits | Read speed, 4 cores |
|:-----------------------------|-------:|--------------:|--------------------------:|
| L1 data, 4 cores together | 192 KB | 0.37 million | 1,000 GB/s |
| L2, 4 cores together | 8 MB | 15.8 million | 550 GB/s |
| L3, shared with other customers | 260 MB | 513 million | 110 to 120 GB/s, up to about 200 MB |
| Main memory | 15 GB | 30 billion | 55 to 65 GB/s |

: Cache sizes and what they hold.

The second machine has the same L1 and L2, and reports 504 MB of L3, enough for 995 million weights. It read at 80 to 100 GB/s from that cache up to about 130 MB, and more slowly beyond.

A model that fits into L3, up to about 400 million weights in practice, would run at about twice the speed per byte. LFM3-1.7B is about four times too large.
