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
3. [x] Unit cell: read splitter, ROM loop, ROM crossing, counter, latch, clock path (tests/unit_check.py).
4. [x] Write leg with hairpins; units written in the right slots (tests/write_check.py, 4 units).
5. [x] Bus source, clock source, return path, timing solver, boot frames, assembly by injection.
6. [x] Whole machine N = 64 (random network): HashLife run decoded, 33/33 frames equal the exact
       network (tests/machine_check.py).
7. [x] Generalise to any k (counter size). Clock windows: k = 3: 240..680; k = 5: 300..680;
       k = 6: 320..680 (tests/clock_window.py). Layout checks for every glider leg (check_layout).
8. [x] Second engine: N = 8 machine, dense stepper vs HashLife, identical over 79,350 ticks
       (tests/engine_check.py). Third engine: Golly's bgolly runs the saved machine.rle; identical
       to lifelib (tests/golly_check.py): N = 64 at 10^5 and 10^6 generations, N = 128 at 10^6.
       A comparison over the whole length of the long run (109,182,976 generations, in steps of 65,536,
       populations compared after every step) started 03:55 UTC on 23 December; see NOTES.md.
9. [x] Final model compiled (N = 128, F = 64), run for 109 M generations: 6 stories x 300
       characters, 3,610 frames all equal to the exact network, text equal to the exported
       greedy continuations (data/out/run128).
10. [x] Faster assembly: each unit's ROM loop filled in its own small simulation (30 s instead of 71 s
        for N = 64, identical result; tests/assembly_check.py).
11. [x] Pictures and video for N = 128: time-lapse (data/out/run128/timelapse.mp4) and unit close-up
        (data/out/closeup/closeup.mp4; first render had the latch labels swapped; re-rendered twice, the second time
        with the names the report uses).
12. [x] Viewer page (web/site/index.html): written and tested in a browser (400 px, 1280 px, dark
        theme); counter demo checked against the dense stepper (tests/demo_check.js). Created as a
        claude.ai artifact, private to its owner: https://claude.ai/artifact/Y4xArhZjxNnk9LxztYnJBD
        (checked in the artifact viewer: videos, posters and counter.json load, no errors). Updated 04:30 with the
        new close-up and wording fixes (tested locally at 1280, 700 and 400 px in three themes). Updated 05:21: lookup
        baseline, fault-test row (tested the same way).
13. [ ] Report (docs/paper/main.tex): all sections, bibliography and credits written; facts checked
        (docs/SOURCES.md). First review (four reviewers, 100 findings) applied 04:30 UTC, Sections 4 and 5
        restructured. Final figure of the unit in (04:30). Second review (three reviewers, 193 findings) applied
        05:40 (NOTES.md). To do: Golly's full-length result, final PDF.
14. [x] README with how to rebuild everything; RLE of the final pattern (data/out/run128/machine.rle.gz).
15. [ ] Experiment (05:40): does training with the computed copies fed back improve free-running text? The report
        (Section 9) names the mismatch: training always feeds five equal copies of each character bit, but in free
        running the copies disagree in 98% of states. Mode "mixed" in src/train_bin.py: at each step the input
        copies are the copies the network computed, except for bits whose majority is wrong, which get the true
        bit (free running without its own mistakes). Runs: b14 settings with --feedback mixed, seeds 0 and 1, and
        b14 itself with seed 1 for the seed spread. Measures: teacher-forced val accuracy (the report's metric),
        val accuracy with mixed feedback, and for the free-running texts from the 13 stored prompts the share of
        words that occur in the corpus and the cycle lengths. The machine is not rebuilt in this step.
16. [ ] A better language model (user's request, 05:30): same machine, better network. Main idea: K network steps
        per character (K = 2 or 3). Then a character passes through hidden units before the prediction, which the
        report names as the main limit (one layer). The pattern is unchanged in size; the machine just runs K
        steps per character, and the decoder reads every K-th state. Steps:
        a. [x] train_bin.py: general recurrence (full state, char units computed at the steps between characters,
               optional mixed feedback); K = 1 must reproduce the old recurrence exactly (test).
               tests/recurrence_check.py: OK (also K = 1..3 against an autograd reference, and K = 2, 3 integer
               models against the training code).
        b. [x] exact_model.py, train_bin_export.py, lm.py, run_lm.py: K steps per character; feedback_eval.py with K.
               K = 1 unchanged: b14 still 463,333 right with the same text; tests/lm_check.py ALL OK.
        c. [ ] Train K = 2 and K = 3 (R = 5, F = 64, N = 128), with and without mixed feedback; compare with b14
               on teacher-forced accuracy and on free-running text (words, trigram cross-entropy).
               Done: k2 (K = 2, 20k updates): 0.5138. Running: k3 (K = 3, 20k), k2m (K = 2 mixed, 20k),
               k2mL (K = 2 mixed, 60k updates; the candidate for the machine).
        d. [ ] If clearly better: rebuild and rerun the machine (run_lm.py with K), check every frame, Golly at
               1,000,000 generations, videos, report, page. Keep the old machine's results as they are.
17. [ ] Model-to-Golly tool (user's idea, 05:40): src/make_golly.py MODEL.npz OUT writes machine.rle and a Lua
        reader for Golly that checks every frame against the network and writes the text.
        [x] b14 folder golly/b14: machine.rle byte-identical to data/out/run128/machine.rle.
        [x] tests/golly_reader_check.py in the real Golly 3.3 (Xvfb): 2 characters per story equal the model; a
            planted threshold fault stops the reader at frame 12.
        [ ] Full length in Golly (300 characters per story, about 109 million generations): running since 06:25.
        [ ] Folder for the new model; README section; send the user a zip.

Paused at 06:55 on 2026-12-23 at the user's request. State at the pause:
- Running, and they finish on their own: k3 (K = 3, about 07:00), k2m (K = 2 mixed, 20k, about 07:30),
  k2mL (K = 2 mixed, 60k, about 09:20), and the full-length Golly reader run of b14 (about 20:40; the log
  ends up in data/out/golly128/reader_full.log). Logs are in data/runs/<name>.log.
- Best finished model: k2 (K = 2), exported as data/runs/best_N128_F64_K2: teacher-forced 0.5138 (b14: 0.4646),
  free-running trigram cross-entropy 5.32 bits/char (b14: 8.64). A 6-step machine run with it checked frames 3 to 84,
  all equal to the network.
- src/life_lm.lua has two edits since its last Golly test (a message if machine_data.lua is missing, a closing
  dialog); syntax checked, not yet rerun in Golly. golly/b14/life_lm.lua is the tested version.
- Next on resuming: evaluate k3, k2m, k2mL with feedback_eval.py; pick the model; make_golly.py for it; full
  run_lm.py run (--steps 600 for K = 2); Golly reader check; then TRAINING.md section 9, report, page, artifact.
