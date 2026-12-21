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
