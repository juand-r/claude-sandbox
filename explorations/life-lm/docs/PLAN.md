# life-lm plan

Goal (24 h, started 2026-12-22 21:39 UTC, check-in assumed 2026-12-23 21:30 UTC): a Life pattern
that writes TinyStories-style story openings, one character per network step, computed entirely by
glider collisions. The network is a binary recurrent threshold network,
x_i(t+1) = [sum_j W_ij x_j(t) >= theta_i], ternary W with exactly F = 2^k nonzeros per row.

The v1 architecture below this list (block latch, Dale's law) was replaced by v3
(docs/ARCHITECTURE.md); the v1 text is kept in git history.

## Steps
1. [x] Components measured in Life: splitter, Snarks, CC semi-Snark counter, bistable switch latch,
       eater, hairpin, perpendicular annihilation table, loops of any period = 5 (mod 8).
2. [ ] Model: trained by a background agent (docs/TRAINING.md). Best so far N = 128, F = 64,
       val accuracy 0.365 (01:15). Redundant char code (5 copies per bit) under test.
3. [x] Unit cell: read tap, ROM loop, AND crossing, counter, latch, clock path (tests/unit_check.py).
4. [x] Write leg with hairpins; units written in the right slots (tests/write_check.py, 4 units).
5. [x] Bus source, clock source, return path, timing solver, boot frames, assembly by injection.
6. [x] Whole machine N = 64 (random network): HashLife run decoded, 33/33 frames equal the exact
       network (tests/machine_check.py).
7. [ ] Generalise to any k (counter size): done in code; clock windows being measured
       (k = 3: 240..680; k = 5, k = 6 at N = 128 running).
8. [ ] Second engine: small machine (N = 8, F = 8) run with the dense stepper and with HashLife,
       cell-for-cell identical, and equal to the exact network.
9. [ ] Final model compiled (N = 128 likely), long run, stories decoded from the pattern.
10. [ ] Faster assembly for N = 128 (batch the ROM fills) if the plain version is too slow.
11. [ ] Pictures and video: overview of the machine, zoom on one unit, text appearing.
12. [ ] Viewer page (artifact).
13. [ ] Report: LaTeX, compiled to PDF.
14. [ ] README with how to rebuild everything; RLE of the final pattern.
