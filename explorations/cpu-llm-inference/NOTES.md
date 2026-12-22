# Lab notes

Times are UTC, 2026-12-21/22. Newest entries last.

## Hardware measurements (22:08 - 22:22)
- 4 vCPUs, Emerald Rapids inferred from model number 207. L1d 48 KB and L2 2 MB per core, L3 260 MB shared with other tenants.
- Read bandwidth, 4 threads (bench/membw.cpp): L2 ~550 GB/s, L3 ~120 GB/s up to ~200 MB, DRAM ~65 GB/s.
- int8 multiply-adds (bench/compute.cpp): AVX512-VNNI steady 400 GMAC/s per thread. AMX 700 to 2600 per thread; it swings
  with neighbours' load. A first version of the VNNI test read 34 GMAC/s; that was a bug in the test (accumulators spilled to the stack).
- The machine is noisy: DRAM streaming fell to 28-50 GB/s at 22:21. Compare variants interleaved, never from separate sessions.

## Negative result: L3 does not retain the drafter (22:21)
Idea: keep the ~190 MB drafter in L3 while the ~800 MB target streams from DRAM. bench/l3keep.cpp shows that even a 32 MB
resident set reads back at DRAM speed after each stream, with plain loads, prefetchnta or prefetcht1. prefetchnta also
cuts streaming bandwidth by a third or more. Dropped. Consequence: bytes read per generated token is what matters.

## Model choice
LFM3-1.7B (LiquidAI, Oct 2026). 24 layers: 13 gated short convolutions, 6 global attention, 5 sliding-window attention.
Official 4-bit checkpoint trained for that precision (QAD, Q4_0) and official block drafters: DSpark (chain of 8), DFlash2 (tree).
Licence: LFM Open License v1.0.

## Baseline: llama.cpp commit 71cc0a4, native build with AMX, QAD-Q4_0
- Plain: 28.8 tok/s (4 threads), 19.6 (3 threads), 16.8 (2 threads), 16.4 (4 threads, --no-repack).
- With DFlash2 (15 drafted): 21.2 tok/s. With DSpark (8 drafted): 25.5 tok/s. Both slower than plain on this CPU
  (1 prompt per set, 160 tokens each). DFlash2 accepted 611 of 2586 drafted; about 4.2 tokens per pass.

## Engine v1 works (22:35)
src/engine.h ("ember"): AMX multiply over 4-bit weights, up to 32 token rows per pass, DFlash2 tree drafting.
- Kernel cost barely depends on rows: 24.7 GB/s of weights per thread at 1 row, 19.7 GB/s at 32 rows (weights in L2).
- Five prompts, 160 tokens each: plain 41.0 tok/s; tree of 15: 155.0 tok/s (5.37 tokens per pass, 34.7 ms per pass);
  tree of 31: 130.8 tok/s (6.02 per pass, 46.0 ms). All 800 tokens identical to plain greedy decoding in both cases.
- Per pass at 15 nodes: target 24.1 ms, head 3.7, draft layers 4.8, draft head and tree 1.6, context injection 0.5.
- The draft vocabulary (48k most frequent tokens) uses token counts shipped with Liquid4All/lfm3-metal. That repository shows no
  licence file, so the counts are read from its clone and not copied here.

## Engine v2 (22:40 - 23:40)
- Weights expanded by a table lookup per block scale (vpshufb), activations interleaved by token (16 tokens per vector). All norms,
  gates and convolutions work on 16 tokens at once; tree convolution windows are one vector permutation per tap.
- Sums over threads must not depend on scheduling: with per-thread partial sums, plain decoding differed from run to run after
  3-120 tokens. Sums are now per panel, added in fixed order. Tree decoding again equals plain decoding exactly (800 of 800 tokens).
- Accuracy against llama.cpp on the same 4-bit weights (WikiText-2, 4080 positions, start token included):
  one activation scale per token: KL 0.0187; static balancing per 32 inputs: 0.0170 at best; one scale per 512 inputs: KL 0.0064,
  perplexity 17.84 against 17.78, same top token 96.3%. The 4-bit model itself has KL 0.071 against BF16 (perplexity 16.97).
  Pitfall: this GGUF sets add_bos_token = false, so llama-perplexity runs without the start token and reports 35.2 instead of 17.8.
- One pass over the target (16 tokens), same moment: full pass 20.2 ms, multiplies alone 15.7, reading the weights alone 12.9.
- Tried and removed: a "weight feed", a per-core prefetch cursor over the whole cyclic sequence of weights, advanced also during norms,
  attention and waiting. Prefetches land in L2 only below about 14 GB/s per core; faster requests go to L3 (results/prefetch.txt).
  After fixing a cursor that fell behind and a clock read per step, it gave 29.21 ms per round against 29.19 ms for a fixed
  prefetch 17 KB ahead (31.9 ms without any far prefetch). No gain for a lot of code. (Commit "weight feed" has the code.)
- Sketched output head (23:45): hot 48,000 tokens in full + rank-256 sketch of the other 80,000, shortlist of 16 + 8, exact rescoring.
  63 MB per pass instead of 139 MB. 0 wrong winners in 9,103 held-out positions; a sketch of ALL tokens would miss 1.3% at rank 512.
- Neuron pruning: ruled out. Feed-forward output energy is spread evenly; the weakest 10% of neurons carry 2-5% of it.
- Bounded acceptance (15 prompts x 256 tokens): slack 0 / 0.25 / 0.5 / 1 / 1.5 -> 5.76 / 6.04 / 6.09 / 6.27 / 6.52 tokens per pass.
- Draft vocabulary 48k / 32k / 24k / 16k -> 5.76 / 5.63 / 5.46 / 5.19 tokens per pass; 48k stays.
- Kernel: fetching the scale bytes 8 at a time (fewer load operations) gives about 4% faster passes (23:58).
- Correction: the "DRAM" rows of the first versions of bench/gemm_threads.cpp and bench/kernel_v2.cpp (results/kernel_v2.txt) were
  served by the 260 MB L3, because the weights were too small or reused. With 1.1 GB and a fresh region per measurement the kernel
  reaches 40-47 GB/s with prefetching, 26 without, against 57 for only reading (results/gemm_threads.txt).
- Prefetch policies that run ahead faster than the kernel consumes: no reliable gain over a fixed distance (results/lead.txt).
- Draft tree shape (sharpening the drafter's probabilities, bias per depth): the plain probabilities were best (5.76 tokens per pass;
  variants 5.63 - 5.73). Options removed again.
- N-gram drafts (repeating what followed the same last L tokens earlier in the text), checked offline on 25 prompts x 300 tokens:
  a perfect merge with the draft tree would add at most 1.1% tokens per pass. Not built.
- ARC-Challenge without reasoning: letting the model write 4 tokens did not work (it starts a sentence), so the answer is now started
  with "The correct answer is" and the option letters' probabilities are compared. Same method in both engines.
- Our barriers spin, so the engine slows down a lot when other programs use the same cores. Evaluations run one at a time from here on.
- CORRECTION (22 Dec, 00:50), two errors found by testing prompts in 12 languages:
  1. The sketched head was not equivalent to the full head outside English. Rare tokens win 34% of the positions in the other languages,
     and all 24 test answers changed. Also, fit_sketch.py paired the wrong factors (B = U^T L^T instead of U^T L^-1), exact at full rank but
     poor when truncated. Fixed: right factors, fitted half on English, half on 12 languages; and the engine now scores rare tokens in full
     when one occurred within the last 64 tokens, or when the last shortlisted rare token comes within 12 of the winner.
     Offline: 0 wrong of 16,180 held-out positions (results/sketch_recall.txt has the sketch alone).
     The drafter may now propose rare tokens in the same mode: 1.90 -> 2.55 tokens per pass in the 12 languages.
  2. "Tree decoding equals plain decoding exactly" was not true in general; my check (800 tokens of English) was too small. The softmax
     normalizer was summed per vector lane, and a drafted token's lane differs from its final one. The sum is now kept in 64-bit integers.
     Now identical on 49 prompts, 14,700 tokens (py/test_exact.py).
- A low-rank output head for the DRAFTER does not pay: at rank 512 (13 MB instead of 52 MB) with a shortlist of 32 it loses 5% of the
  candidates' probability mass, which costs about as much as the memory traffic saves (inferred, not run in the engine).
- llama.cpp's speculative settings (5 prompts x 128 tokens each, server, same prompts; plain 27.5 tok/s):
  DFlash2, drafted tokens 2/3/4/6/7/8/10/12/15 -> 24.4/26.1/27.5/33.6/34.3/32.5/31.0/27.5/21.2 tok/s;
  DSpark 2/3/4/5/6/7/8 -> 28.1/31.9/33.1/33.4/33.0/30.8/25.5. Best: DFlash2 with 7 (34.3). (15 and 8 from the earlier 160-token runs.)
- Tree of 19/23/31 nodes with the current kernel: 5.94/6.03/6.32 tokens per pass against 5.70 with 15, but passes take 26-31% longer.
- Attention in integers (01:10). The fp16 attention made passes slow in long contexts: 43 ms at 4,000 tokens and 53 ms at 7,000, against
  27 ms at 100. Now keys, values and queries are int8 with one scale per token and head, multiplied by AMX; attention weights are 16-bit
  integers split in two bytes. 28.5 ms at 4,000 tokens, 31.6 ms at 7,000. Accuracy unchanged (WikiText-2, 4,080 positions:
  KL to llama.cpp's Q4_0 0.0064 before and after, perplexity 17.848 -> 17.835, reference 17.781).
- Profile of a 16-token pass (21.0 ms, 01:18), ms per thread: multiplies 17.1, waiting at barriers 1.3, feed-forward gate 0.48, attention 0.4,
  quantizing activations 0.3, adding to the residual 0.17, convolution 0.15, storing matrix outputs 0.12. Replacing the division in the gate
  function by a reciprocal estimate made no measurable difference (reverted). Nothing large is left outside the multiplies.
- CORRECTION (02:20): llama-server takes sampling defaults from the model file (general.sampling.*: repetition penalty 1.1, temperature 0.1,
  top-k 50) and applies the penalty even when a request says temperature 0. So all my earlier llama.cpp SERVER runs used a repetition penalty
  while ember decoded greedily (llama-bench and llama-perplexity are not affected). Found because ember started a reasoning block in 62 of 300
  IFEval answers and llama.cpp in 29. With "repeat_penalty": 1 it is 62 against 56, and 267 of 300 first tokens agree.
  Consequences: BF16 reference restarted; ARC redone for the 50 of 1172 questions where the penalty could have acted; the sweep of draft lengths
  has to be redone (old files: results/llamacpp_with_penalty/).
- First answer token on 60 chat prompts, KL against BF16: llama.cpp Q4_0 0.356, ember 0.360. ember against llama.cpp Q4_0: 0.037, six times the
  WikiText value; with one activation scale per 64 inputs 0.019. A few features are up to 1000 times larger than the rest near chat markers.
- Repetition penalty as an option (--repeat-penalty 1.1), applied while walking the tree, over the last 64 tokens as in llama.cpp. First tokens
  with penalty: 30 reasoning starts against llama.cpp's 29, 268 of 300 agree. Tree = plain on 3,300 tokens. 5.17 -> 4.70 tokens per pass.
- GSM8K, 200 questions, greedy: ember 88.5%; with slack 1 86.5% (difference -2.0 +- 1.6 points) at 257 instead of 217 tok/s.
- Sweep of draft lengths repeated without the penalty (first machine, 10 prompts x 128 tokens, results/llamacpp_sweep/summary.txt):
  DFlash2 4/5/6/7/8/10/12/15 -> 38.9/40.6/38.6/39.0 and 42.3/38.6/35.7/33.1/34.6 tok/s; DSpark 3/4/5 -> 41.8/44.6/42.6; plain 36.8 and 37.6.
  The machine was much faster in this half hour than before (plain with the penalty: 36.6, against 27.5 earlier), so the penalty itself costs little;
  compare only within a run.
- 02:39: the container restarted on a DIFFERENT processor (model number 167, 2.3 GHz, L3 504 MB). AMX is there, kernel tests pass. Memory reads at
  48 GB/s instead of 64 (results/membw_machine2.txt). ember 162 tok/s (35.2 ms per round), ember plain 36.0, llama.cpp plain 29.4, llama.cpp with
  DSpark 26.6 (all 10 prompts x 128 tokens, not interleaved). A 16-token pass takes 25.7 ms, a 1-token pass 26.1 ms (results/pass_time_machine2.txt).
  Read-ahead distances: 4 KB / 17 KB still best. The final comparison runs on this machine.
- Share of passes that use the full output layer: GSM8K 1.9%, IFEval 20.1% (plus 5.6% rescans).
- 03:46: second restart, back on a processor like the first (model 207, L3 260 MB), but with slower memory (52 GB/s, results/membw_final.txt).
- FINAL SPEED (03:49-04:17, interleaved, 6 rounds, 30 prompts x 256 tokens, results/final_speed.json and .txt), tok/s: llama.cpp 25.7, with DFlash2
  23.4, with DSpark 23.5; ember plain 32.0; ember 129.5 (5.04 x llama.cpp; per round 4.78-5.80); slack 1 148.7; repetition penalty 117.6.
  ember = ember plain on all 30 prompts. No competing process, 0.3% stolen time; stopped after 6 of 8 planned rounds to leave time for IFEval.
- GSM8K, 150 questions: BF16 87.3%, ember 88.7% (+1.3 +- 1.9 points). ARC 1,172: BF16 72.5%, ember 71.8% (-0.7 +- 0.8).
- IFEval, direct answers, first 150 prompts: BF16 70.7%, ember 66.0% (-4.7 +- 3.6). Where the loss sits: on the 112 prompts where neither answer opens
  a reasoning block, BF16 has 87 right and ember 90; on the 25 where only ember opens one, 17 against 8. The prompt closes the reasoning ("<think></think>"),
  but the 4-bit weights reopen it more often (35 of 150, BF16 13; of 300: ember 62, llama.cpp with the same weights 56) and then run into the limit.
- So: option --ban TOKEN (never generate this token), used by ask.py --no-think with <think>. Only answers that contained the token can change
  (20 control answers identical). ember on 300 prompts: 62.7% -> 71.0% (+8.3 +- 1.8), unfinished 61 -> 19. The remedy was found by looking at these same
  prompts, so the improvement may be somewhat flattering; the mechanism is general. The reference gets the same option for a fair comparison.
- Divergence from the original (WikiText-2, 4,080 positions), KL to BF16: llama.cpp Q4_0 0.0712, ember 0.0738; perplexity 16.97 / 17.78 / 17.84.
- Exactness re-checked with the final arithmetic: 49 prompts, 12,165 tokens, tree = plain.
- The IFEval checker guesses languages with a random generator, so scores moved by one answer between runs; score.py now fixes the seed. (The 71.0% above is 70.7%.)
- FINAL IFEval, 200 requests, BF16 against ember: as published 68.5% / 65.5% (-3.0 +- 2.9); with <think> forbidden on both sides 72.5% / 74.0% (+1.5 +- 2.6).
  ember on 300: 62.7% -> 70.7% (+8.0 +- 1.8). Neither reopens the reasoning: 148 requests, 112 / 116 right; only ember reopens it: 30 requests, 21 / 11.
- ARC repeated with the final engine (the earlier run predates integer attention): 72.2%, -0.3 +- 0.8 points against BF16. All tables use this run.

## 22 Dec, Qwen3-0.6B (details and tables in docs/PLAN_1000.md)
- N4 weights by GPTQ: KL to the original on 40 held-out answers 0.133 (weights only); unsloth's Q4_0 0.133, my Q4_0 0.172, N4 without GPTQ 0.421.
- MISTAKE worth remembering: I first compared the new weights only with another 4-bit file (56% against 50% on GSM8K, "within error"). The 8-bit
  reference gets 65%. Always compare with the best available version of the model.
- Output-layer sketch: fitted only on chat it missed " nth" and " Cases"; five kinds of text (chat, UltraChat, GSM8K, code, MATH) and 40,960
  frequent tokens fixed that (0 of 4,108 positions missed; 10 of 10, then 30 of 30 answers equal to plain decoding).
- Reading ahead 2 KB to L1 speeds the N4 kernel from memory up from 28.8 to 38.2 GB/s; every second or fourth line, NTA hints, or two panels in turn
  are worse (bench/n4_ahead.cpp). In the engine the default distances (4 KB and 17 KB) are equally good.
- Trees of 31 are slower than 15 here: 4.19 against 4.08 tokens per pass, 16.7 against 10.9 ms per target pass.

## 22 Dec, evening: preparing the move to a machine with more cores (docs/HANDOFF.md)
- BUG, fixed: ember-qwen3 gave wrong text at 12, 24 and 32 threads (1.05 tokens per round instead of 4; all 10 test prompts different from the first
  token on). `embed_rows` divided the 1,024 features among threads in blocks of 16, `features` in blocks of 64, with no barrier between them, so a
  thread could read features that another one had not written yet. It works only when the number of threads divides H / 64 (16 for Qwen3,
  32 for LFM3). At 1, 2, 4, 8 and 16 threads, and so in all published numbers, the bug did not act.
- The text also differed between 1, 2 and 4 threads (all 10 prompts). That was rounding: KL of the engine to the original model at the same 4,584
  positions is 0.080, 0.081, 0.081 (+- 0.003) with 1, 2, 4 threads. The sums of squares for the norms were added per thread, so their last bits
  depended on the number of threads. They are now added in a fixed order: same text with 1 to 48 threads, KL 0.078.
- Why such small differences change the text (py/rounding_qwen3.py, results/qwen3/rounding.txt): with 8-bit activations a change of 1e-6 in the embeddings
  changes the top token at 3.4% of the positions, in float at 0.5%. Of the loss against the original, 4-bit weights make up nearly all
  (KL 0.065); 8-bit activations with one scale per 512 inputs alone give 0.006.
- Threads now go to the CPUs the process is allowed to use (taskset, numactl). Before, thread i always went to CPU i.
- MISTAKE on the way: I first read the allowed CPUs when a team was created. A second team in the same process then saw only CPU 0, because the first had
  pinned the main thread. Found with bench/barrier.cpp, which makes several teams. The engine makes one, so its results were not affected.
  The same inheritance had put all four loader threads on CPU 0: loading takes 1.8 s now, 4.5 s before.
- The fix costs no measurable time: 12.07 ms per round before, 11.93 after (8 runs each in turn).
- Speed at 1, 2, 3, 4 threads: 97, 189, 268, 310 tokens per second (results/qwen3/scaling.txt). Time per round = 2.5 ms + 38.6 ms / threads.
  Multiplying shrinks in proportion (20.3, 10.6, 5.3 ms per pass at 1, 2, 4 threads), waiting grows (0.04, 0.47, 1.26 ms; results/qwen3/pass_profile.txt).
  A bare barrier costs 0.37, 0.51, 0.59 us with 2, 3, 4 threads, and there are about 450 per round.
- Tokens gained per round (10 prompts x 96 tokens each): all 7 drafted tokens accepted in 15% of the rounds on mixed text and in 32% on GSM8K.
  On average 77% (mixed) and 85% (GSM8K) of the branches accepted so far go one token further. If a second block of 7 were accepted as often, it
  would add 0.4 and 1.2 tokens per round, for about 0.7 ms more per round at 16 threads: no gain on mixed text, 9% on GSM8K (inferred).
- Second scaling run at another moment (results/qwen3/scaling_run2.txt): 93, 162, 214, 301 tokens per second at 1, 2, 3, 4 threads, round = 4.9 ms +
  38.7 ms / threads. The constant part is uncertain by a factor of two, and with it every extrapolation: 550 to 810 tokens per second at 16 cores.
- Quality again with the corrected engine (n4_direct_*_run2.jsonl): GSM8K 54% (8 bits: 65%, paired difference -11, standard error 4.9), IFEval 46% (50%, -4,
  3.7). Against ember before the correction: +4 (4.2) and +1 (3.9). Rounding alone moves these scores by several points.
- Rehearsal of setup.sh from a fresh clone: engine, qwen3, tests 11 min 13 s, llamacpp and lfm3 4 min 51 s on 4 cores; 6.9 GB; target_gptq.gguf and
  draft_n4.gguf identical bit for bit. It found one mistake that a syntax check does not see: score.py used DATA before importing it. Fixed.
- LFM3 without its sketch: 167, 171, 166 tokens per second against 210, 165, 211 with it and 193, 186, 187 with the token counts only (5 prompts x 64 tokens,
  in turn). Same text in all cases. I had written "a few percent slower" before measuring.
- The engine's KL (0.078) is larger than that of 4-bit weights with 8-bit activations in PyTorch (0.068). First guess, the 4-bit output layer: wrong, this mode of
  the engine uses the exact one. Cause: queries and keys at 8 bits with one scale per token and head (py/attention8_qwen3.py, results/qwen3/attention8.txt). In
  PyTorch this costs KL 0.0138 on the original weights, more than 8-bit activations in all matrices (0.0063). A factor per dimension that makes
  queries and keys equally large reduces it to 0.0019. With 4-bit weights and 8-bit activations: 0.082 -> 0.071; with 8-bit weights: 0.020 -> 0.009. It can go into the weights of q_norm and k_norm, so the engine need not change. NOT applied yet.

## 22 Dec, night: a GPU will be available for training
- The user confirmed it. Sources on training for 4 bits and on training the drafter: docs/TRAINING_NOTES.md. Plan: docs/HANDOFF.md, Section 8.
  Nothing has been trained, and there is no training script yet.
- The 4 bits cost speed as well as quality. With a single line of 7 drafted tokens ember gets 4.70 tokens per round on GSM8K (100 questions); the drafter's
  authors report 5.61 with the original weights (all 1,319). The tree brings ember to 5.33. Main model or drafter, whichever causes it: not measured.
- Same drafter, two 4-bit versions of the main model (py/acceptance_qwen3.py): KL 0.078 gives 4.58 tokens per round on mixed text and 5.14 on GSM8K,
  KL 0.241 gives 4.05 and 4.27 (40 prompts each, paired differences 0.52 and 0.86, standard error 0.11).
- New order of the next steps: fixed activation scales come before the training, because the training has to imitate the final rounding. 8-bit weights
  come last, only if the training does not bring back enough.
