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
2. [x] Model: trained by a background agent (docs/TRAINING.md). Best: N = 128, F = 64, R = 5
       redundant char code, val accuracy 0.4646 (data/runs/best_N128_F64).
3. [x] Unit cell: read tap, ROM loop, AND crossing, counter, latch, clock path (tests/unit_check.py).
4. [x] Write leg with hairpins; units written in the right slots (tests/write_check.py, 4 units).
5. [x] Bus source, clock source, return path, timing solver, boot frames, assembly by injection.
6. [x] Whole machine N = 64 (random network): HashLife run decoded, 33/33 frames equal the exact
       network (tests/machine_check.py).
7. [x] Generalise to any k (counter size). Clock windows: k = 3: 240..680; k = 5: 300..680;
       k = 6: 320..680 (tests/clock_window.py). Layout checks for every glider leg (check_layout).
8. [x] Second engine: N = 8 machine, dense stepper vs HashLife, identical over 79,350 ticks
       (tests/engine_check.py). Third engine: Golly's bgolly runs the saved machine.rle; identical
       to lifelib (tests/golly_check.py; N = 64 done, N = 128 running).
9. [x] Final model compiled (N = 128, F = 64), run for 109 M generations: 6 stories x 300
       characters, 3,610 frames all equal to the exact network, text equal to the exported
       greedy continuations (data/out/run128).
10. [x] Faster assembly: each unit's ROM loop filled in its own small simulation (16x faster,
        identical result; tests/assembly_check.py).
11. [ ] Pictures and video: time-lapse (src/timelapse.py) and unit close-up (src/closeup.py)
        work on N = 64; N = 128 versions in progress.
12. [ ] Viewer page (artifact).
13. [ ] Report: LaTeX, compiled to PDF.
14. [ ] README with how to rebuild everything; RLE of the final pattern.
