# Fast LLM generation on a CPU

An inference engine ("ember") that generates text on a CPU as fast as possible, one stream, with little loss of quality. It runs LFM3-1.7B
(129.5 tokens per second on four cores) and Qwen3-0.6B (281, but its 4-bit weights cost 11 to 15 points on GSM8K).

- To continue on another machine, or to start reading: [docs/HANDOFF.md](docs/HANDOFF.md) ([PDF](docs/HANDOFF.pdf)).
- LFM3, the full story: [docs/report.pdf](docs/report.pdf) (or [docs/report.md](docs/report.md)).
- Qwen3 and the attempt at 1,000 tokens per second: [docs/PLAN_1000.md](docs/PLAN_1000.md).
- Training for 4 bits, planned: Section 8 of the handoff document; what the literature says: [docs/TRAINING_NOTES.md](docs/TRAINING_NOTES.md).
- What was tried, in order, including mistakes: [NOTES.md](NOTES.md).

Needs Linux and an Intel processor with AMX, AVX512-FP16 and GFNI (Xeon, 2023 or later), and g++ 13 or later.

## Set it up

`EMBER_ROOT=/big/disk/ember EMBER_THREADS=16 ./setup.sh engine qwen3 tests llamacpp lfm3` builds the engines and downloads or rebuilds all models
and data under `EMBER_ROOT`. The steps are explained at the top of the script. The Python scripts use the same two variables (`py/paths.py`).

## Ask LFM3 questions

```
SKETCH= $EMBER_ROOT/venv/bin/python py/ask.py            # add --no-think for direct answers
```

`SKETCH=` means: without a sketch, a fitted approximation of the output layer that makes the engine faster. With one in `$EMBER_ROOT/data/sketch3.bin`,
leave out `SKETCH=`; it can also name another file. To make a sketch:

1. Record hidden states: `make_calib_prompts.py` and `make_multilingual_prompts.py` write requests; run them through
   `build/ember ... --freq counts.npy --dump-hidden states.bin gen`.
2. Fit: `fit_sketch.py target.gguf counts.npy 48000 sketch.bin 256 states.bin:0.67 states_multilingual.bin:0.44`.

`counts.npy` holds how often each token occurs (`token_freq_mix.npy` of Liquid4All/lfm3-metal; not copied here, as that repository
shows no licence file). Without a sketch the engine also works: use `--freq counts.npy` alone (about 10% slower), or neither (about 20% slower). The text is the same.

## Files

- `src/kern.h` weight format, matrix multiply, attention, threads; `src/engine.h` the model, drafting, generation; `src/gguf.h` file reader;
  `src/main.cpp` command line (options at the top of the file).
- `py/ab_qwen3.py` compares builds or options of ember-qwen3, speed and text; `py/scaling.py` speed by number of threads; `py/bench_qwen3.py` against llama.cpp;
  `py/eval_qwen3.py` and `score.py` quality; `gptq_qwen3.py`, `convert_qwen3.py`, `fit_sketch.py` make its files;
  `rounding_qwen3.py`, `attention8_qwen3.py` show which roundings cost quality.
- `py/acceptance_qwen3.py` compares the tokens per round of several versions of the main model with the same drafter.
- LFM3: `py/test_exact.py` checks that drafting does not change the output. `py/final_bench.py` speed comparison with llama.cpp.
  `py/eval_data.py`, `eval_llamacpp.py`, `eval_ember.py`, `score.py` quality tests. `py/ab.py` speed of two builds or options (needs the token counts in `$EMBER_ROOT/liquid4all/lfm3-metal/`). `py/figures.py` figures. `docs/build.sh` report.md to PDF.
- `bench/` small programs that measure memory, caches and kernels; `results/` what everything printed.
  `bench/kernel_v2.cpp` and `pieces.cpp` were written for the first kernel and build only at its commit.
