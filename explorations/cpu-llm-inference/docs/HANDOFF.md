---
title: "Handoff: fast text generation on a CPU, continued on a machine with more cores"
date: "22 December 2026"
---

To continue with Claude on the new machine: open a session on this repository, branch `claude/relaxed-goodall-3jb8qm`, and say "read explorations/cpu-llm-inference/docs/HANDOFF.md and continue".

# 1. Where it stands

The goal is at least 1,000 tokens per second from a small language model, for one user at a time, computed on a CPU only, with little loss of quality. It has not been reached. The best so far is 281 tokens per second on 4 cores.

The engine is called ember, about 1,100 lines of C++ written for this project. It is compiled into one program per model:

| | LFM3-1.7B | Qwen3-0.6B |
|:-----------------------------------------|----------:|----------:|
| Program | `build/ember` | `build/ember-qwen3` |
| ember, tokens per second on 4 cores | 129.5 | 281 |
| llama.cpp, same model at 4 bits, 4 cores | 25.7 | 40.5 |
| GSM8K: ember / original weights | 88.7% / 87.3% | 50% and 54% / 65% |
| IFEval: ember / original weights | 74.0% / 72.5% | 46% / 50% |

GSM8K are mathematics word problems, IFEval are instructions whose fulfilment a program can check. The percentages are correct answers. LFM3 reasoned before answering GSM8K, Qwen3 did not. "Original" is 16 bits for LFM3 and 8 bits for Qwen3. LFM3: 150 and 200 questions; Qwen3: 100 each, standard error 5 points. The two GSM8K results of ember with Qwen3 come from versions that differ only in rounding, which shows how much chance there is in these numbers.

Two problems are open. The speed should grow with the number of cores (Section 2), and Qwen3 loses 11 to 15 points on GSM8K because its weights were cut to 4 bits (Section 7).

LFM3 is described in [report.pdf](report.pdf), Qwen3 in [PLAN_1000.md](PLAN_1000.md), and everything that was tried, including failures and mistakes, in [../NOTES.md](../NOTES.md).

# 2. What more cores should bring

Generation goes in rounds. A small second model, the drafter, proposes a tree of 15 tokens. The main model checks all of them in one pass, and about 4 turn out right. The speed is the number of tokens per round divided by the time per round.

The present machine has 4 cores of an Intel Xeon (probably Emerald Rapids, the 5th generation; inferred from its model number 207), an L3 cache of 260 MB shared with other customers, and 15 GB of memory.

**Measured** with 10 mixed prompts of 128 tokens, five times in turn, at two different moments (`py/scaling.py`; medians, in brackets the slowest and fastest run):

| Threads | Run 1, tokens per second | Run 1, ms per round | Run 2, tokens per second | Run 2, ms per round |
|-----------:|------------------:|---------------:|------------------:|---------------:|
| 1 | 97 (96 to 102) | 41.3 | 93 (82 to 101) | 43.3 |
| 2 | 189 (149 to 195) | 21.2 | 162 (157 to 191) | 24.8 |
| 3 | 268 (248 to 279) | 14.9 | 214 (208 to 248) | 18.7 |
| 4 | 310 (304 to 379) | 13.0 | 301 (240 to 329) | 13.3 |

The 281 of Section 1 come from another set: 30 prompts with answers of up to 256 tokens. The two sets cannot be compared directly.

The times roughly follow a simple rule. A round takes 39 ms divided by the number of threads, plus a part that more threads do not shorten. The first run puts that part at 2.5 ms, the second at 4.9 ms.

**Extended to more cores,** the two runs give this range:

| Cores | ms per round | Tokens per second, mixed text |
|--:|:-----------------|:-----------------|
| 8 | 7.3 to 9.7 | 410 to 550 |
| 12 | 5.7 to 8.1 | 500 to 700 |
| 16 | 4.9 to 7.3 | 550 to 810 |
| 24 | 4.1 to 6.5 | 620 to 970 |

This is a long extrapolation, from 4 threads to 16 and beyond. It assumes that the memory keeps up (Section 3), and it ignores that some steps cannot use more than 8 or 16 threads yet (Section 6). I said about 750 for 16 cores before; that figure was borrowed from LFM3, and these data only support the range. Mathematics text should be about a quarter faster, because a round yields 5 tokens there instead of 4.

**What 1,000 needs.** On mixed text a round must take 4.0 ms. With 16 cores the divisible part takes 2.4 ms, so the constant part must fall from between 2.5 and 4.9 ms to 1.6 ms.

**Where the constant part comes from.** About 80% of it lies in the main model's pass. This is one such pass, in ms per thread (`results/qwen3/pass_profile.txt`):

| | 1 thread | 2 threads | 4 threads |
|:-----------------------------|-----:|-----:|-----:|
| multiplying matrices | 20.3 | 10.6 | 5.3 |
| attention | 4.3 | 2.3 | 1.3 |
| waiting for other threads | 0.0 | 0.5 | 1.3 |
| everything else | 4.4 | 2.9 | 1.9 |

Multiplying and attention divide almost perfectly. Waiting grows. The meeting points themselves explain little of it: a barrier costs 0.59 µs with 4 threads, about 0.2 ms per pass. The rest is time in which fast threads wait for the slowest one. How this develops with 16 threads is the main unknown, and the first thing to measure.

# 3. Choosing the machine

**Processor.** An Intel Xeon of the 4th generation (Sapphire Rapids) or later. The engine needs AMX, a unit that multiplies small matrices, and [AMD and Arm processors do not have it](https://docs.cloud.google.com/compute/docs/cpu-platforms). This must print four lines:

```
grep -o -w -e amx_tile -e amx_int8 -e avx512_fp16 -e gfni /proc/cpuinfo | sort -u
```

**Cores.** Count physical cores. Clouds sell hardware threads ("vCPUs"), usually two per core. On AWS, for example, m7i.8xlarge and m8i.8xlarge have [32 vCPUs on 16 cores](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/cpu-options-supported-instances-values.html), and one thread per core can be chosen. All estimates above mean one thread per core. I have not tested two; they would share one AMX unit.

**Memory speed.** This can become the limit, and I found no published measurements for these machines. A round reads about 310 MB of weights: 224 MB for the main model's layers, 33 MB for its output layer, 56 MB for the drafter (computed from the matrix sizes). The four cores here read the 224 MB in 5.3 ms, which is 42 GB/s. At the same pace per core, 16 cores need about 170 GB/s. If they get only 100 GB/s, a round takes about 1 ms longer.

A large L3 cache helps too. Here 4 threads read 97 GB/s from blocks of up to 200 MB, which fit into the cache, and 52 to 60 GB/s from blocks of 512 MB or more, which do not. How much of the weights the cache holds during generation I have not measured.

**Space.** 10 GB of disk are enough for everything below. 16 GB of memory are enough as well; I have not tried less.

# 4. Setup

```
git clone -b claude/relaxed-goodall-3jb8qm \
    https://github.com/juand-r/claude-sandbox
cd claude-sandbox/explorations/cpu-llm-inference
export EMBER_ROOT=/big/disk/ember EMBER_THREADS=16
./setup.sh engine qwen3 tests llamacpp
```

`EMBER_ROOT` receives everything that is not in git: models, data, the Python environment, llama.cpp. All scripts look there, and all engines use `EMBER_THREADS` threads. It needs g++ 13 or later, Python 3.12 or later (I used 3.13), git, curl, unzip, and for llama.cpp also cmake and ninja.

I rehearsed this from a fresh clone in an empty directory. On 4 cores the steps engine, qwen3 and tests took 11 minutes, 8.5 of them for GPTQ, the method that chooses the 4-bit weights; llamacpp and lfm3 took another 5. The resulting model files were identical, bit for bit, to the files behind all numbers here. To check yours:

- GPTQ ends with "KL 0.1329 nats, same top token 0.8479", measured on held-out calibration text.
- `sha256sum $EMBER_ROOT/models/qwen3/target_gptq.gguf` begins with 35f75bf3, that of `draft_n4.gguf` with 4db79ef8.
- `scaling.py` (Section 5) prints the checksum b0e5842588a7 for the generated text.

Another processor may round differently inside PyTorch. Then the checksums change, but the KL should stay within a few thousandths; judge by the quality tests:

```
PY=$EMBER_ROOT/venv/bin/python
$PY py/eval_qwen3.py gsm8k 100 direct /tmp/g.jsonl 1024
$PY py/score.py gsm8k results/small_models/sm_q06q8_gsm8k.jsonl /tmp/g.jsonl
```

The downloads come from huggingface.co (which redirects to us.aws.cdn.hf.co), github.com, raw.githubusercontent.com, pypi.org, files.pythonhosted.org and download.pytorch.org. A machine with a restricted network must allow these.

# 5. What to measure first

In this order, because each result decides whether the next one means anything. Nothing else may run at the same time.

```
PY=$EMBER_ROOT/venv/bin/python
F="-std=c++20 -O3 -march=sapphirerapids"
# one CPU per physical core, all on the first socket (NUMA node 0)
C=$(lscpu -p=CPU,CORE,NODE |
    awk -F, '!/^#/ && $3 == 0 && !s[$2]++ { print $1 }' |
    head -$EMBER_THREADS | paste -sd,)

g++ $F -o build/membw bench/membw.cpp -lpthread
g++ $F -Isrc -o build/barrier bench/barrier.cpp -lpthread
taskset -c $C build/membw 1 4 8 16
taskset -c $C build/barrier 2 4 8 16
taskset -c $C $PY py/scaling.py 3 1,2,4,8,12,16 results/qwen3/scaling_NAME.json
taskset -c $C $PY py/bench_qwen3.py 30 results/qwen3/speed_NAME.json
```

1. `membw` prints the reading speed for 1, 4, 8 and 16 threads. The rows from 512 MB (524288 KB) upwards show the memory, the smaller ones the caches. Here 4 threads get 52 to 60 GB/s from 512 MB on. Below 170 GB/s at 16 threads, memory slows the multiplications down (Section 3).
2. `barrier` prints what one meeting point of all threads costs. Here it is about 0.6 µs with 4 threads. A round has about 450 of them, so 2 µs would cost 0.9 ms per round.
3. `scaling.py` prints the speed for each number of threads and the time of each phase, and stops with an error if the text depends on the number of threads. Compare it with Section 2.
4. `bench_qwen3.py` compares with llama.cpp on 30 prompts. This is the measurement behind the 281.

To see where the time inside a pass goes (multiplying, attention, waiting, ...):

```
g++ $F -w -DQWEN3 -DPROFILE -o build/prof src/main.cpp -lpthread
echo "16 4352 17408" | taskset -c $C build/prof \
    -m $EMBER_ROOT/models/qwen3/target_gptq.gguf \
    --sketch $EMBER_ROOT/data/qwen3_sketch.bin -t $EMBER_THREADS bench
```

# 6. How the engine works, for whoever changes it

**A round.** The names are those in the output of `scaling.py`.

1. `draft_block`: the drafter (DSpark, 5 layers) proposes 16 candidates for each of the next 7 tokens.
2. `draft_tree`: the 15 likeliest continuations become a tree.
3. `target`: the 28 layers of the main model process the last accepted token and the 15 proposed ones in one pass.
4. `head`: the output layer chooses the next token after each of the 16; the longest branch that agrees is accepted. 40,960 frequent tokens are scored in full and the others through an approximation of rank 192 (the "sketch"). When the winner's margin is small, all are scored in full.
5. `commit`: rejected tokens leave the attention cache.
6. `inject`: what the main model computed for the accepted tokens in layers 1, 7, 13, 19 and 25 goes to the drafter. The drafter therefore cannot start before the pass is nearly over.

**What must stay true.** The tree changes the speed, never the text: it is what the main model would write one token at a time. The number of threads does not change the text either. After every change, run the following. Each line must say "10 of 10".

```
cp build/ember-qwen3 /tmp/before     # before you change anything
$PY py/ab_qwen3.py 3 "before|/tmp/before|" "after|build/ember-qwen3|" \
    "plain|build/ember-qwen3|--nodes 0" "2 threads|build/ember-qwen3|-t 2"
```

This also shows whether the change made the engine faster. If a change is meant to alter the numbers, for example new weights, "before" will differ and the others must still agree with "after".

**Weights.** Two 4-bit codes per byte, one scale per output and 512 inputs (called N4 in the code), arranged in panels of 32 outputs so that AMX can use them almost as they are. Activations are quantized to 8 bits at run time.

**Threads.** One fixed team; every step is divided among all threads and ends at a barrier, 13 per layer. Matrix multiplications are handed out panel by panel, and a thread that is done takes panels from the others. The other steps are divided evenly in advance. Several steps have few pieces, which will matter above 8 threads:

| Step (`src/engine.h`) | Pieces | Consequence |
|:-----------------------------------|----:|:-----------------------------------|
| attention, preparing its inputs | 8 | at most 8 threads get work |
| norms, residuals, quantizing (1,024 features) | 16 | at most 16 threads get work |
| choice of the tree | 7 | at most 7 threads get work |
| matrices `o_proj` and `down_proj` | 32 | 2 pieces per thread at 16 threads, so nobody can help a slow one |

**Files.** `src/kern.h`: weight formats, multiplication, attention, threads. `src/engine.h`: model, drafter, generation. `src/arch.h`: shapes and constants of both models. `src/main.cpp`: command line.

# 7. What I would do next

In this order. Steps 1 and 2 are about speed, 3 and 4 about quality. Gains are estimates unless I say otherwise. Whether steps 1 and 2 are enough for 1,000 I can only say after the measurements of Section 5.

**1. Give every thread work.** Cut the attention into 16 or 32 pieces instead of 8, and the features into blocks of 32 or 16. At 16 threads the 8 pieces cost about 0.3 ms per round. This is a small change.

**2. Fewer barriers.** What more cores do not shorten is the waiting and the small steps between the multiplications. Of the 13 barriers per layer, 8 serve only to find the scale of the activations: one to add up what the threads found, one after quantizing, four times per layer. With scales fixed in advance from calibration text, each thread could quantize its own results as it produces them. The norms need one sum per block, which can be applied after the multiplication. I expect 5 to 7 barriers per layer. The quality must be tested again afterwards, because a few activations are far larger than the rest.

**3. Round queries and keys better, which costs no time.** The engine keeps queries and keys at 8 bits, with one scale per token and head. I found only while writing this that it loses more than the 8-bit activations of all matrices together. The remedy is one factor per dimension that makes queries and keys equally large. The engine need not change, only two vectors per layer in the model file. I calculated the effect in PyTorch (`py/attention8_qwen3.py`). KL is the distance between the predictions and those of the original model; 0 means identical.

| Weights | KL now | KL with the factors |
|:------------------|---------:|---------:|
| 4 bits, as now | 0.082 | 0.071 |
| 8 bits (step 4) | 0.020 | 0.009 |

I have not applied it, because it changes the text, and with it every checksum and score in this document. With 4-bit weights the gain may be too small to show in 100 questions. With 8-bit weights it removes more than half of the remaining distance.

**4. 8-bit weights, if the memory is fast enough.** This should recover most of the lost quality: in llama.cpp at 8 bits Qwen3 answers 65% of GSM8K instead of 50 to 54%. A pass then reads about 440 MB instead of 224. On 4 cores this would cost about a third of the speed, on 16 cores with 200 GB/s perhaps 15%. It needs a new kernel, simpler than the present one because nothing has to be unpacked. Keeping only some matrices at 8 bits helps little, because the loss is spread over all layers (`py/sensitivity_qwen3.py`).

**5. More tokens per round.** The drafter looks 7 tokens ahead. All 7 are accepted in 32% of the rounds on GSM8K and in 15% on mixed text (10 prompts each). A second block of 7 would add about 1.2 and 0.4 tokens per round if it were as good as the first, and cost about 0.7 ms. At 16 threads that is 9% more speed on GSM8K and nothing on mixed text, so it can wait. Larger trees gain even less: 31 nodes gave 4.19 tokens per round, 15 gave 4.08. The option `--slack 1` also accepts tokens that are nearly as likely as the first choice. It gives 4.55 tokens per round instead of 4.22, but changes the text, and I have not measured what that costs Qwen3 in quality.

**6. Training, which needs a GPU and your approval.** LFM3 keeps its quality at 4 bits, and its developers trained these weights for that precision. Qwen3-0.6B could be trained the same way. The drafter could be trained on the 4-bit model's own answers, which should raise the number of accepted tokens. I have not estimated the cost of either.

If quality matters more than reaching 1,000, LFM3-1.7B is the better model. Its times on 1 to 4 threads extrapolate to about 350 tokens per second on 16 cores.

# 8. Traps

- **Nothing else may run during a speed test.** Threads wait by spinning, so one busy core slows all of them down.
- **Speeds drift by 20% within minutes** on shared machines. Compare two versions only by running them in turn, as `py/ab_qwen3.py` does (`py/ab.py` for LFM3).
- **llama.cpp's server applies a repetition penalty** taken from the model file, even at temperature 0. Always send `"repeat_penalty": 1`. My first comparisons were wrong because of this.
- **Compare quality with 8 or 16 bits,** never only with another 4-bit file. I first missed Qwen3's loss that way.
- **Threads go to the allowed CPUs in order.** Without `taskset`, 16 threads on a machine with two hardware threads per core can end up on 8 cores, depending on how the CPUs are numbered. Stay on one socket: the engine does not know about several, so a thread could end up reading its weights from the memory of the other one.
- **Large memory pages.** The engine asks for pages of 2 MB. The Linux setting for this (`enabled` in `/sys/kernel/mm/transparent_hugepage`) must be `madvise` or `always`. I have not measured the loss without them.
- **More threads than CPUs** gives the right text but crawls. To test that case, replace `_mm_pause()` by `sched_yield()` in a copy of `src/kern.h`.
- **The repository is public.** Do not commit the no_robots prompts (licence CC BY-NC) or the token counts of Liquid4All/lfm3-metal (no licence), nor LFM3's sketch, which was made from them. Large model files do not belong in git either.

# 9. Decisions so far, and open questions

Agreed: one user, one stream, greedy decoding; a GPU may be used for preparation but not for generation, and not without asking; the choice of the model is free; quality is measured with GSM8K and IFEval; 1 to 16 threads.

Changed on 22 December without asking, because more cores need it: at 12, 24 and 32 threads `ember-qwen3` produced wrong text, because a thread could read data that another had not written yet. That is fixed, and the text no longer depends on the number of threads. Threads now also respect `taskset`. The published numbers were measured with 4 threads, where the error did not act. The change is in commits 28dcf2e0 and 0a28e044, and it costs no measurable time.

Open, for you to decide:

- Which other engines should ember be compared with? So far it is only llama.cpp.
- The report on LFM3 does not credit Liquid4All/lfm3-metal, an engine for Apple computers with the same drafter, trees of 15 tokens and drafts from the 48,000 most frequent tokens. Ember uses that project's token counts. Should I add a credit?
- Is a GPU available for step 6 of Section 7?

# 10. LFM3 on the new machine

`./setup.sh lfm3` downloads the model and its drafter. The engine then runs without a sketch of the output layer, about 20% slower (5 prompts, 3 runs), with the same text. To make the sketch, see [../README.md](../README.md); it needs `token_freq_mix.npy` from github.com/Liquid4All/lfm3-metal. `SKETCH= $PY py/ask.py` answers questions typed in; leave out `SKETCH=` once the sketch exists.
