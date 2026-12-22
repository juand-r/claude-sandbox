# Fast LLM generation on a CPU

An inference engine ("ember") that generates text with LFM3-1.7B on four CPU cores as fast as possible, one stream, with little loss
of quality. The full story, with results and limits: [docs/report.pdf](docs/report.pdf) (or [docs/report.md](docs/report.md)).
What was tried, in order, including mistakes: [NOTES.md](NOTES.md).

Needs Linux and an Intel processor with AMX, AVX512-FP16 and GFNI (Xeon, 2023 or later), and g++ 13 or later.

## Run it

```
make                                   # builds build/ember
make test                              # kernels against direct computation
python -m venv venv; venv/bin/pip install -r requirements.txt

# model files (LFM Open License v1.0), into one directory; point LFM3_DIR at it:
#   LFM3-1.7B-QAD-Q4_0.gguf  LFM3-1.7B-DFlash2-Q4_0.gguf  tokenizer.json  chat_template.jinja

cd py; LFM3_DIR=/path/to/models SKETCH=/path/to/sketch.bin ../venv/bin/python ask.py            # ask questions; add --no-think for direct answers
```

`sketch.bin` is the fitted approximation of the output layer. To make it:

1. Record hidden states: `make_calib_prompts.py` and `make_multilingual_prompts.py` write requests; run them through
   `build/ember ... --freq counts.npy --dump-hidden states.bin gen`.
2. Fit: `fit_sketch.py target.gguf counts.npy 48000 sketch.bin 256 states.bin:0.67 states_multilingual.bin:0.44`.

`counts.npy` holds how often each token occurs (`token_freq_mix.npy` of Liquid4All/lfm3-metal; not copied here, as that repository
shows no licence file). Without a sketch the engine also works: use `--freq counts.npy` alone (a few percent slower).

## Files

- `src/kern.h` weight format, matrix multiply, attention, threads; `src/engine.h` the model, drafting, generation; `src/gguf.h` file reader;
  `src/main.cpp` command line (options at the top of the file).
- `py/test_exact.py` checks that drafting does not change the output. `py/final_bench.py` speed comparison with llama.cpp.
  `py/eval_data.py`, `eval_llamacpp.py`, `eval_ember.py`, `score.py` quality tests. `py/ab.py` speed of two builds or options. `py/figures.py` figures. `docs/build.sh` report.md to PDF.
- `bench/` small programs that measure memory, caches and kernels; `results/` what everything printed.
  `bench/kernel_v2.cpp` and `pieces.cpp` were written for the first kernel and build only at its commit.
