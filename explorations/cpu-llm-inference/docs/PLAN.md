# Plan: fastest single-stream LLM generation on this CPU

Started 2026-12-21 22:07 UTC. Deadline 2026-12-22 06:07 UTC (8 hours).

## Agreed scope
- Hardware: this VM. 4 vCPUs of an Intel Xeon with AMX (Emerald Rapids inferred from model number 207), 15 GB RAM.
- Metric: single-stream generation speed, tokens/second, batch of one. Prompt processing reported separately.
- Quality: at most 1-2 points lost on a few standard benchmarks (instruction following/chat, plus maths or reasoning), plus perplexity.
- No GPU spending. Build on any existing engine; innovation wanted.

## Steps
- [x] Measure the hardware: cache/memory bandwidth, AMX and VNNI throughput
- [x] Choose a model: LFM3-1.7B with the 4-bit weights and draft models published for it
- [x] Baseline: llama.cpp, best settings (threads, quantization)
- [x] Own engine with block verification on AMX
- [x] Speculative drafting
- [x] Quality evaluation: ARC-Challenge, GSM8K, IFEval, perplexity
- [x] Final benchmark: 6 of 8 planned rounds, interleaved (the host is shared, so never idle)
- [x] Report (markdown + PDF)

## Log
See NOTES.md.
