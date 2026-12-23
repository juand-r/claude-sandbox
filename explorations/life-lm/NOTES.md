# Notes (life-lm)

Working log of findings and decisions. Times are UTC. Training notes are in data/runs/NOTES.md and
docs/TRAINING.md (kept by the training agent).

## Coordinates and conventions
- Glider trajectory tr = (d, L, tau): direction d, lane L (x - y if d is SE or NW, x + y if NE or SW),
  tau = t - 4 dx x for the phase-0 corner. Two perpendicular gliders meet with a relative timing that
  does not change under translation.
- Rotated coordinates for layout: u = (x - y)/2 grows toward NE, v = (x + y)/2 toward SE.
- "Slide k" moves a part k diagonal steps along its input lane.

## Component facts (all measured by simulation)
- Splitter (from the Life Lexicon): NE input lane 0, tau 0 -> forward NE lane +22 tau 37, back SW
  lane +48 tau 167. Needs >= 78 ticks between input gliders.
- Snark (4 pruned variants, data/snarks.json; the machine places only variant 0, Playle's original, drawn at the
  top of the Lexicon diagram): every variant preserves lane parity. A SE glider can
  pass a quiescent Snark at 18 lanes (9 steps) on either side; closer is unsafe.
- Counter: chain of CC semi-Snarks. Overflow output leaves SE for even k and NE for odd k. The delay
  from the trigger glider to the latch set input is the same for every preset (164 ticks, k = 6).
- Latch: Callahan's bistable switch. Read on the home state passes the read glider (output P); read on
  the set state resets it and emits O2, 115 ticks later and 8 lanes further. Set alone emits O1.
- Perpendicular annihilation (SE glider A on lane 0, NE glider B on lane b, relative tau tb): 886 clean
  configurations. Valid tb depends only on the parity of b: even b {-9,-2,1,3,6,13}, odd b sixteen
  values. All stay clean with neighbours 115 ticks away in both streams. Used: AND crossing tb = 3
  (even), write crossing tb = 3 (even b) or 8 (odd b).

## Timing constraints
- Every splitter + 4-Snark loop has period 5 (mod 8), so the frame length H = (2N + 7) * 115 must be
  5 (mod 8). Since 115 = 3 (mod 8), this holds exactly when 2N + 7 = 7 (mod 8), i.e. when N is a
  multiple of 4. N = 8, 64 and 128 qualify (H = 2645, 15525, 30245).
- Snark-only NE -> NE paths shift tau by a multiple of 8; a splitter shifts by 5 (mod 8). The write leg
  per unit must run 2 slots (230 ticks) behind the read leg, which needs a splitter's back output in
  the write leg: the hairpin (splitter back output turned SE then NE), tau shift 267.
- Lane drift: the read leg moves 11 steps SE per unit (splitter lane +22), the write leg 42 (hairpin
  lane +84). The unit bodies are translates by (U + 11, -U + 11); the hairpins by (U + 42, -U + 42).
  The latch outputs P and O2 travel SE through empty space from the body to the write leg, so their
  path is 31 steps longer per unit. An SE glider travelling d steps further is the same trajectory
  delayed by 4d ticks, so the slot shift per unit is (D_WRITE - D_READ - 124) / 115 = 2 exactly.
  (Checked in src/machine.py by an assert, and in tests/write_check.py on 4 units.)
- Lane parity: splitters and Snarks preserve lane parity, so the bus returns to the read lane (0)
  only if the write leg is on an even lane. The first version used an odd write lane; the return
  path could not close. Fixed 2026-12-23 00:47.
- Latency L (frames from reading frame f to writing it as frame f + L) must be even. The counter
  pairs consecutive frames by its own phase (V = V0 at the start of every A frame); written pairs keep
  that alignment only if L is even. L is set by the return path length (8 ticks per step) and the
  clock offset (any tick inside the read window), so any even L above the minimum is reachable.
- Clock read window, measured with worst cases (overflow on the last data slot of frame A; overflow
  on slot 0 of frame B), tests/clock_window.py. N = 64, k = 6: the clock copy's tau may be 320..690
  ticks after slot 2N-1's copy tau. 700..720 fails (the clock crosses the read leg together with the
  next frame's slot 0). The compiler keeps 80 ticks of margin on each side.

## Construction of the initial state
- Assembly by injection: start with all static parts, then add gliders one at a time at their own
  times: ROM loop fills (just upstream of each loop's splitter), the boot frames on the write-in lane
  (as if the bus source had emitted them), the bus source's gliders timed so that its first emission is
  frame L, and the clock source's glider timed for frame 0. Run to t_snap after the last injection;
  that state is the machine. No local snapshots are needed.
- Bug found 00:59: upstream() only delays a trajectory, so when the start trajectory's t = 0 glider
  was already upstream of the splitter (outside the loop, behind its last Snark) the injected glider
  hit the Snark. just_upstream() positions it exactly. The ROM loops had worked by chance.

## Verification so far
- tests/unit_check.py: one unit, two cycles, random rows: synthetic ROM (7 seeds) and real ROM loop
  (4 seeds): latch outputs exact, all parts restored.
- tests/write_check.py: 2, 3 and 4 units with real ROM loops and the write leg: the stream leaving the
  last hairpin is exactly the expected one glider by glider.
- tests/machine_check.py: whole machine, N = 64, random dense +-1 network, 6 computations. Assembly
  4993 injections in 92 s; HashLife run of 560k ticks in 35 s; 33 frames decoded from the pattern
  (frames 4..36), all equal to the exact network. 2026-12-23 00:50.

## Bugs that the tests caught (kept here so they are not repeated)
- write_check used i * D_READ for unit i's copy tau; the right value is the translated trajectory's
  tau (translation changes tau by -4 ax). Symptom: unit 1 counted every glider.
- Assembly test placed the t = 0 input gliders at the start of the fill window (-H) instead of t = 0.
- build_front: the counter size parameter k was overwritten by a slide-search loop variable.
- Generalised cell (small counters): the clock lane only cleared the counter and J1, not the read tap.
- 02:08 Two N = 128 lifelib jobs at once (Golly check + close-up) exceeded the 16 GB container and the
  kernel killed both lifelib back ends. Run N = 128 simulations one at a time.
- 02:05 Golly cross-check, N = 128 language-model machine (tests/golly_check.py): after G = 1,000,000
  generations bgolly and lifelib give identical patterns (288,018 cells; bgolly 248 s, lifelib 231 s),
  and frames 36 and 37 decoded from Golly's result equal the exact network. Log: data/out/golly128/log_run1.txt.
  N = 64 machine (data/out/test64): identical at G = 100,000 and 1,000,000 (rerun at 03:00 with a log,
  data/out/golly64/log.txt, because the first run's output was not saved).
- 02:45 Reran the random-network machine checks with the current code (data/out/machine_checks.log;
  tests/machine_check.py now prints the fraction of units on): N = 8 (4 steps, seed 0) 47/47 frames, units on
  0.69 on average (0.38-0.88); N = 64 (2 steps, seed 0) 33/33, 0.52 (0.42-0.62); N = 128, F = 64 (2 steps,
  seed 0) 33/33, 0.56 (0.51-0.62). The trained model running freely has 0.19 of its units on.
- 02:40 Latch labels were swapped in closeup.py. Simulation: a set glider turns a boat into a block, so the
  home state is the boat and the set state the block (as in the Life Lexicon's description of Callahan's
  switch). Fixed the label text; the close-up is re-rendered (old frames in trash/).
- 02:40 Counter demo for the viewer page: a carry takes 106 generations per stage, so the count is only
  readable once the ripple has settled (up to ~600 generations for 63 -> 0). Clipping the grid edge cut the
  overflow glider into a block, so the demo has a real eater on the overflow lane.
- 02:50 Citation and prior-art check (workflow): all cited facts verified except three noted in
  docs/SOURCES.md. No earlier neural network or language model built in B3/S23 was found; the conwaylife.com
  forums, LifeWiki search and Reddit could not be searched directly. The machine places only Snark variant 0,
  Playle's original.
- 03:05 Viewer page created as a claude.ai artifact (private to its owner):
  https://claude.ai/artifact/Y4xArhZjxNnk9LxztYnJBD, from web/site/index.html, web/counter.js,
  web/counter.json, the two videos and their posters. Checked in the artifact viewer: both videos load
  (60.2 s, 35.8 s), both posters load, counter.json loads (demo 21 + 10 = 31), no console errors, no
  horizontal overflow at the default width and at 400 px in the dark theme.
- 03:05 The 1,801 characters, checked again from text.jsonl: the first 300 of each computation equal the
  exported 300-character continuations; computation 0 wrote one more, equal to the 301st character of
  lm.py's greedy continuation. Computations 2-5 were checked at steps 0-300, computation 0 at 1-301,
  computation 1 at 1-300 (the paper said "every computation had taken 301 steps"; corrected).
- 03:05 Population after generation 2 M: mean 287,886, standard deviation 98; least-squares slope -0.018
  cells per million generations (-2 cells over the run); first half 287,887, second half 287,885.

Lessons from this stretch (kept here so they are not repeated):
- Write a number into a document only after computing it. I typed "1,773 samples" before counting
  (1,779) and wrote that the counter demo is checked against lifelib (it is the dense stepper). Both were
  caught at once, but both came from writing ahead of the check.
- Before concluding that a display is broken, sample it densely. I thought the close-up never showed the
  latch as set because frames 300, 500, 900 and 1073 all read "home"; the set state lasts from frame
  ~520 to ~780, and frame 650 shows it. The diagnostic cost 8 minutes and changed nothing.

## Review of the report (03:30-04:30)
- Four reviewers (facts, exposition, language, skeptic) and one checker each: 100 findings, 77 confirmed,
  22 partly, 1 refuted. Mistakes they or I found in the report, now corrected:
  - the saved pattern was described as the idle start; it is generation 393,106, with frame 0 already at unit 49;
  - the kept b14 checkpoint is from update 10,000, not from the end of the 20,000 updates;
  - "random networks exercise the machine more": the number of glider hits and overflows per cycle is the same
    for every network; only weights, presets and states differ;
  - "16 times faster" assembly had no log behind it. Measured in separate processes, N = 64, F = 64: grouped 30.1 s,
    plain 70.7 s;
  - "share no code with lifelib": lifelib has rule-file converters credited to Golly's authors. B3/S23 does not use
    them, but the sentence was too strong;
  - the 3,610 checked frames are numbers 3 to 3,612: nine boot frames, 3,600 frames for 300 steps of 6
    computations, and one more A frame;
  - lifelib's memory: the limit is 8 GB by default and the long run reached 8.4 GB (run128.log), not "about 6 GB".
- The smaller numbers in the report now come from one script, tests/paper_facts.py (log: data/out/paper_facts.log).

## Second review of the report (04:40-05:40)
- Three reviewers (facts, first-time reader, language), each followed by a checker: 20, 38 and 135 findings. The
  checkers confirmed all but four, which they narrowed. Applied in about 120 edits to docs/paper/main.tex.
- Mistakes in the text that the review found, now corrected:
  - Slot assignment: the old text gave 37 generations for the read-leg splitter and 267 for the hairpin, which do not
    add up to the delays it stated. The delays per unit are 881 on the read leg (800 + 81) and 1,235 on the write leg
    (800 + 435), as in src/machine.py, which asserts the resulting two-slot shift.
  - Reset output: the old text said "115 generations later and 8 lanes over". Its path lies 4 diagonal steps further
    along the bus, and it reaches the write leg 131 generations after the pass output would, so the two outputs meet
    bus gliders 131 - 16 = 115 generations apart.
  - Layout checks: the two output paths of each unit are not in the compiler's check. The write-leg test covers them
    for up to 4 units, and the whole-machine runs cover all of them.
  - Unit test: it compares the parts outside the ROM loop, not every part (tests/unit_check.py docstring fixed too).
  - Long run: frame 2 is left out because it had partly left the output leg when the run began; the last checked
    frame, 3,612, follows from the decoder's rule (a frame is checked once a frame two later has been seen) and the
    end of the run.
  - Speed: the introduction no longer gives 5.5 minutes for the first 20 steps; that time includes one interval of
    87 s at step 18. Section 8 now gives the speeds together with the step at which a state first repeats (22) and the
    step from which every state repeats (203). tests/paper_facts.py prints both and the early interval speeds.
- Terms made consistent: frame pair (cycle now means only a repeating sequence of states), frame A and frame B,
  frame period, integer model, Snarks 1 to 4 (A to D in the code). The layout figure moved to Section 4.2.
- Added: the fault and decoder tests (Section 7.6 and two rows of Table 3), the lookup-table baselines (35.3% and
  55.9%), and, as a limitation, the mismatch between training and free running (the copies of some character bit
  disagree in 98% of the long run's states).

## Golly over the full length (started 03:55)
- bgolly with one jump of 54,000,000 generations had not finished after an hour. Steps that are not powers of two
  are very slow in bgolly: two steps of 31,050 on the N = 64 machine did not finish in 100 s, while four steps of
  32,768 took 13.5 s. (Inferred, not checked in its source: it advances by the largest power of two that divides the
  step.)
- tests/golly_check.py now has --step S (S a power of two): both engines advance in steps of S and the populations
  are compared after every step. With S = 65,536 each step takes 12-22 s at first on the N = 128 machine.
- Lesson: I stopped the first stepped run after 21 minutes because it had printed nothing. It printed every 100 steps,
  so the first line was not due for another ten minutes. Work out when the first progress line is due before calling
  a job stuck.

## Can the check fail? (04:25)
- tests/fault_check.py, N = 8 random machine: leaving out any one of its 161 gliders makes the frame check fail. The 64
  ROM gliders (weights) give a wrong state after at most 13 correct frames; the 97 others (80 boot, 16 bus source, 1
  clock) a wrong state (24) or a pair without exactly one glider (73) after at most 21. 25 s for the whole test.
- tests/decoder_check.py: on 10 whole frames (5 A, 5 B) of the same machine, 80 gliders removed (all refused), 80 moved to
  the other slot of the pair (each read as exactly one wrong unit), 80 moved off the slot grid (all refused).
- run_lm.py checked the frames it saw, so a frame with no gliders at all would not have been listed as missing. In the
  long run this did not happen: the 3,610 checked frames are the consecutive numbers 3 to 3,612. run_lm.py now also
  requires the checked frames to be consecutive (tested with 3 steps of the N = 64 model: frames 3 to 48, all equal).

## Close-up with the report's names (04:17-04:30)
- Re-rendered with the labels the report uses (read splitter, copy turn, ROM crossing, counter, latch, clock splitter,
  clock turn, ROM loop, ...): 1,074 images, 35.8 s, unit 64, frame 40, the same window and times as before. Checked at
  images 0, 200, 400, 650 and 1000: counter 63, carry, latch set, latch home after the read.
- The old render is in trash/closeup_old_labels. Figure 3 of the report, the page's poster and the artifact's video
  are now made from the new render; the artifact was updated at 04:30 together with the page's wording fixes.

## The full-length Golly comparison was killed (06:05)
- At generation 30,081,024 (6,418 s), the kernel killed bgolly for lack of memory: bgolly held 9.2 GB (-M 9000) and I
  started src/make_golly.py, whose assembly peaks at about 4 GB, with 4.3 GB free. My mistake: I had read the free
  memory and started the job anyway. tests/golly_check.py failed loudly (CalledProcessError, SIGKILL); nothing was
  compared at the end, so the full-length result does not exist.
- Rule from now on: before starting any job, add up the resident memory of the running ones (ps -o rss) and the new
  job's known peak; keep 2 GB spare. Assembly of the N = 128 machine: about 4 GB. bgolly: its -M value plus a little.
- Instead of the cell-by-cell comparison at one generation, the long Golly check is now the reader below run for the
  whole length in the Golly GUI, which checks every frame against the network.

## Model to Golly (05:45-)
- The user asked for "something that takes in a given model and then creates the cellular automata for it", to try on
  their own machine. src/make_golly.py MODEL.npz OUT writes machine.rle, machine_data.lua, life_lm.lua (a copy of
  src/life_lm.lua), README.txt and meta.json. check() names the rules a model must meet (F in {8, 32, 64}, N a
  multiple of 4, room for hidden units); load_model asserts the rest (ternary weights, exactly F nonzeros per row,
  R odd). The thresholds are the integer model's, clamped as exact_model.py clamps them.
- For b14 (data/runs/best_N128_F64.npz), golly/b14/machine.rle is byte-identical to data/out/run128/machine.rle.
- life_lm.lua runs in Golly: HashLife, setbase(2), setstep(16), step(); after each step it probes the 3 x 3 box of every
  slot on the SW leg (5 glider cells in the expected phase, or nothing; anything else stops it), builds frames, checks
  each against the network it computes itself, and reads characters. The SW leg is 25,571 diagonal steps long, so a
  glider spends about 102,000 generations on it; with probes 8 steps inside each end, every slot is seen once or twice
  per pass at 65,536 generations per step.
- Golly 3.3 is installed here (/usr/games/golly, Lua 5.3.5) and runs under xvfb-run. Checked there: getpop and getgen
  return strings, getcell a number; setbase(2), setstep(3), step() advances 8 generations.
