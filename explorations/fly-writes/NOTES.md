# Notes (chronological)

## 2026-12-22

17:25 Data. Zenodo 23427197 (CC-BY 4.0; accompanies "Heavy-tailed connections support
robust neural communication"): FlyWire FAFB tables. 139,255 neurons, 16,847,997 rows
(neuron pair x neuropil), 54,492,922 synapses, 15,091,983 connected pairs; 2,700,513
pairs with at least 5 synapses. Transmitter labels: ACh 82,298, GLUT 19,605, GABA 16,017,
SER 1,021, DA 584, OCT 72, missing 19,658. GABA and GLUT are taken as inhibitory, all
others (including missing) as excitatory: 25.6% of neurons inhibitory.

17:30 Frozen brain, first probe (`probe.py`, KJV Genesis+Exodus, 28 symbols): with one
tick per letter the descending neurons barely hold the current letter (recall 0.29);
with three ticks, 0.92, and letters 1 to 3 back are recalled at 1.00. Gain 8 is worse
than gain 3 (too much recurrent drive washes out the input).

17:33 Baselines on the same text (validation, bits per letter): unigram 4.07, bigram
3.17, 3-gram 2.41, 4-gram 1.85, 5-gram 1.59, 6-gram 1.50 (Witten-Bell). Linear readout
of the last 1/4/8 letters (one-hot): 3.20/2.85/2.87 at 60k training letters.
Frozen fly, descending-neuron readout, gain 3, leak 0.5: 3.07.

17:40 Grid, first block (gain 3, leak 0.5): degree-preserving shuffle beats the real
wiring when frozen: 2.70 vs 3.07 (descending readout), 2.69 vs 2.92 (4,000-neuron
readout). Consistent with reports that fly wiring does not beat random reservoirs.

17:45 New goal from the user (see PLAN.md). Trainable connection strengths.

Path lengths (>= 5 synapse graph): from olfactory receptors, 112/865/1220/1254 of 1303
descending neurons within 2/3/4/5 synapses; from all sensory afferents, 1261 within 2.
55% of the connections have both ends in the optic lobes or visual neurons (97,504
neurons). The largest strongly connected component has 86% of all neurons.

Kernel: hand-written forward and backward ticks (AVX-512, OpenMP). Backward fuses
the transposed product and the weight gradient in one pass over the CSC structure, so
each tick gathers once forward and once backward. Gradient check against dense
PyTorch autograd: relative error ~1e-7 with float32 storage; 1e-4 to 1e-3 with the
float16 storage used in training.

Bug found by the gradient check: FlyNet sorted the caller's sparse matrix in place
through shared index arrays (scipy aliasing), scrambling the caller's copy. Fixed by an
explicit copy; regression test added.

Speed, whole brain, K = 3: 713 characters/s at B = 32 (forward tick 4.0 ms, backward
10.9 ms), 803 at B = 64, 581 at B = 16. Training step with L = 80, B = 32: ~4.3 s.

Neuron positions for the page: Codex downloads need a sign-in; no coordinate table on
Zenodo except the 9.5 GB synapse table (10676866), which has every synapse's position.
Plan: stream it and average each neuron's synapse positions.

18:00-18:20 Learning-rate tests (whole brain, B=32, L=80, warmup 20, ~50 steps each;
training bits per character, all domains). The run folders were deleted by mistake
(my error; old runs now go to trash/); these numbers are copied from the printed logs.

Readout as first written (raw descending-neuron rates, readout bias starting at 0):

| lr | step 10 | 20 | 30 | 40 |
|---|---|---|---|---|
| 1e-3 | 6.54 | 6.04 | 5.30 | 5.27 |
| 3e-3 | 6.32 | 5.10 | 5.13 | 5.24 |
| 1e-2 | 5.27 | 5.14 | 5.11 | - |

All stall near 5.09 bits, the letter-frequency entropy of the whole mixture (per
domain: story 4.42, math 3.88, code 4.31, logic 4.56). The readout was the bottleneck:
it starts at zero, nothing reaches the brain until it learns, and Adam moves each
weight only ~lr per step. Changes: (1) rates of the descending neurons are normalised
across neurons at each moment before the linear readout (no learned scale); (2) the
readout bias starts at the log letter frequencies; (3) input embedding and readout
learn at 1e-2, the readout bias at 3e-2, connection strengths, biases and leaks at lr.

| lr (connections) | step 1 | 10 | 20 | 30 | 40 | 50 |
|---|---|---|---|---|---|---|
| 3e-3 | 5.61 | 5.01 | 4.96 | 4.99 | 4.70 | 4.44 |
| 1e-2 | 5.61 | 5.02 | 4.95 | 5.07 | 4.77 | 4.42 |

Indistinguishable at 50 steps (the readout dominates early). Chose 3e-3 for the
connections, the safer value for a long run. Gradient norms 2 to 8, clipped to 1.

18:22 Frozen-brain grid cut to its first two blocks (gain 3; leak 0.5 and 0.8; all four
wirings) to free the processor. Through block 2, the random graph and the
degree-preserving shuffle beat the real wiring as frozen reservoirs (descending readout,
leak 0.5: random 2.68, degree 2.70, counts-shuffled 3.05, fly 3.07 bits per letter).

Held-out split detail: the hash key for arithmetic is repr(("math", op, a, b)) where op
is a numpy string, so the hashed text is "('math', np.str_('+'), 37, 48)" (numpy 2.5).
Logic keys use plain strings: "('order', 'Fay', 'Ned', 'Hal')", "('syll', 'wug', 'gar',
'Ned')". Harmless, but the web page must hash exactly this text to say whether a sum
was held out.

Provenance check (18:40): Zenodo 23427197, where the fafb_*.csv.gz tables came from, is
not a FlyWire release. It is the data deposit of Betancourt, Varanasi, Clark and Lynn,
"Heavy-tailed connections support robust neural communication" (2026), which says it
holds the unmodified FlyWire FAFB tables (Dorkenwald et al. 2024; Schlegel et al. 2024),
accessed March 2025. The neuron count, 139,255, matches FlyWire release 783. The
synapse positions come from FlyWire's own Zenodo record 10676866 (version 783.0).

18:56 Fairness fix before the GRU control runs: its output bias now starts at the log
letter frequencies, as the fly's readout bias does (gru.py, train.py). GRU parameter
count at hidden 1000: 3,394,097 (fly trainable: 3,326,768).

19:16 Reach of olfactory input (>= 5 synapse graph; visual system = optic, visual
projection and visual centrifugal classes, 86,035 neurons): within 1/2/3/4 synapses of
an olfactory receptor neuron lie 0/0.1/14.9/72.0% of visual neurons, 1.6/30.8/77.2/97.4%
of central-brain neurons, 2.0/9.0/30.3/71.9% of all neurons. 54.0% of connections join
two visual-system neurons. (The earlier 55% used a wider visual group, 97,504 neurons.)

19:20 Is most of the brain dead? The log's "active" share (rate > 0.01 at the end of a
chunk) is only ~0.11, which raised the worry that silent neurons, having zero gradient
under the rectifying model, never train. Checked on the step-382 checkpoint: 56.6% of
connections and 79% of biases have already moved (optic lobe 87%, central brain 91%,
descending 93%; non-olfactory sensory neurons, which get no input, 20%). So activity
reaches most of the brain at some moment, even if few neurons are active at once. No
change to the model.

19:35 Reflection (per CLAUDE.md). Mistakes so far today, and the rule each one teaches:
- Deleted the first learning-rate run folders by mistake. Rule: old runs go to trash/.
- night.sh trained the GRU without --stop_at (caught before it ran). Rule: when writing a
  driver, check every run line for the same stopping and schedule flags.
- Two notes stamped with estimated rather than actual times. Rule: take times from date.
- The frozen-brain grid ran as a harness background task; pausing it pushed it past the
  two-hour limit and it was killed. Rule: launch anything longer than an hour with nohup.
- Called Zenodo 23427197 a FlyWire release; it is another group's unmodified copy.
  Rule: check a dataset's provenance on first use, not when citing it.
- Wrote "45 templates" from memory; the code has 48. Rule: count from the code.
None of these touched a result. The main run has been healthy since 18:21.

19:51 Fly, step 1,000 (2.56M characters), held out: bits per character story 3.16, sums
2.81, code 1.48, logic 2.13 (letter frequencies: 4.79, 6.13, 4.85, 5.07). Exact answers:
sums 1.2% (3/256), logic 7.4% (19/256), code runs 0/64. It writes digits after "=",
"Unkny..." after puzzle questions, and runs of spaces after "def f(...):" (so no code
runs). Training story bits flatten near 3.05 over steps 700-1000 (block means 3.11, 3.04,
3.05, 3.07); code and logic still falling. For calibration: always answering "Unknown"
would score about 20% on the puzzles (40% of syllogisms, half the puzzles).

20:03 Contention. An ablation test run beside training slowed the fly from 4.3 to 14 s per
step (steps 1070-1100; two OpenMP programs on four cores). Killed it. Rule: no analysis
or test that uses more than a sliver of one core while a training run is going; the
driver now runs analyses between trainings. Small single-threaded checks run with
OMP_NUM_THREADS=1 nice -n 19 and cost about 1% of a step.

20:13 What the shuffle changes (analysis.py graph; results/analysis/graph_*.json; the
model's own graph, >= 5 synapses). Neurons within k synapses of an olfactory receptor
neuron (ORN):

| k | descending, fly | descending, degree shuffle | visual share, fly | visual share, shuffle |
|---|---|---|---|---|
| 1 | 1 | 357 | 0.0% | 9.0% |
| 2 | 112 | 1,198 | 0.07% | 85.5% |
| 3 | 865 | 1,261 | 14.9% | 98.1% |
| 4 | 1,220 | 1,262 | 72.3% | 98.3% |

Reciprocity (share of connections whose reverse also exists): fly 14.0%, shuffle 0.30%.
The second shuffle seed gives the same picture (381 / 1,192 / 1,261 descending).
Why it matters: a character drives the ORNs in its first tick and is read out after the
third, so only neurons within two synapses of the ORNs can carry it at readout. In the
fly that is 112 of 1,303 descending neurons; in the shuffle, 1,198. The shuffle therefore
changes the input-to-output distance as well as the partners, the same confound the
verifiers flagged in the closest prior paper (arXiv 2610.10014: rewiring "shortens
sensory-to-output paths" and destroys reciprocity).
(The 19:16 table above came from an earlier inline BFS whose counts were slightly lower,
e.g. 864 vs 865 descending within 3; I could not reconstruct its edge set. The numbers here
come from the model's graph through committed code, so the report uses these.)

20:13 New control, "layered": each connection's source is replaced by a random source
from the same layer, where a neuron's layer is its distance in synapses from the nearest
ORN (unreachable neurons form one more layer). Each target keeps its inputs' layers, so
by induction on the BFS every neuron keeps its exact distance from the inputs (checked:
identical distance table; test_rewire.py checks it on random graphs, with the plain
shuffle as a positive control). Degrees and signs are kept as in the degree shuffle.
Reciprocity still falls (0.44%), and duplicates merge more often (2,678,802 connections
vs 2,700,513). Reading: fly vs layered isolates partners at fixed distance; layered vs
degree measures what the distance itself is worth.
Cost: 2,000 steps, ~2.6 h. Paid for by ending the fly and the GRU at 8,000 steps instead
of 10,000 (night5.sh).
20:18 corrected three timestamps written as estimates (NOTES 20:20/20:25, PLAN and night5.sh header 20:30) to the logged 20:12-20:13

20:24 Partial-credit analysis (`analysis.py answers`, then `breakdown`), tested on the
step-382 checkpoint with training paused for 29 s. It saves every held-out answer and
scores them more finely than exact match, next to simple baselines. Each baseline is
computed on the same held-out problems; the best constant digit per operator is chosen
knowing the test answers, so it is an optimistic bar.

| step 382 | network | best simple guess |
|---|---|---|
| sums exact | 1.2% | - |
| sums, last digit right | 18.0% | 17.6% (best constant digit per operator) |
| sums, first digit right | 38.3% | 42.2% |
| sums, right number of digits | 62.9% | 64.1% |
| order puzzles exact (142) | 0.0% | 45.1% (always the last name mentioned), 33.3% (a random name) |
| syllogisms exact (114) | 6.1% | 42.1% (always "Unknown") |
| syllogisms, answer is Yes/No/Unknown | 42.1% | - |

So at step 382 the network's sums are no better than a constant guess. The order-puzzle
baseline is 45%, not 33%, because of how puzzles are written: the two facts come in random
order and the answer is the top or bottom person with equal chance, so the last-mentioned
name is right half the time in expectation (first-mentioned: a quarter). Exact-answer
accuracies in the report must be read against these bars.
20:25 night5.sh replaced by night6.sh, which adds answers + breakdown after each model;
the run order is unchanged. 20:38 renamed the puzzle measure "in_prompt" to "well_formed"
(it meant "names someone from the prompt" for order puzzles and "is Yes/No/Unknown" for
syllogisms).

20:56 Code review (read-only workflow, started 20:27; verification still running). Findings
I have checked myself so far, with the project's own code:
- The held-out key of a sum is ("math", op, a, b), so for + and * the swapped sum has its
  own hash. 124 of the 132 held-out additions and 46 of the 58 held-out products have their
  swapped twin (same answer) in the training pool. Only 86 of the 256 test sums have no twin
  in training (8 additions, 12 products, all 66 subtractions). (The reviewer, hashing by
  hand, counted 122 additions; the count here uses tasks.is_test.)
- The 256 test sums are 205 different problems; the 58 products are 13 different ones.
  A rule about 0 and 1 (x*0, x*1, x+0, x-0, x-x) answers 27 of the 256 (10.5%).
- The syllogism key includes the person's name, which does not affect the answer, so
  every held-out syllogism's premises, category and answer occur in training with other
  names. There is no strict subset of syllogisms to fall back on.
- The 64 code prompts are 28 different function descriptions.
- 58 of the 64 test stories are cut at 600 characters and still end with an
  end-of-document target. At step 382 that target costs 11 bits (median) and removing it
  lowers story bits from 3.383 to 3.370 per character.
What changes: training cannot change (the controls must see the fly's data stream), so
the held-out claims in the methods and on the page get corrected, and the analyses score
the strict subsets: `breakdown` adds sums_strict (no twin, no identity rule, distinct)
and per-description code results; `perdoc` records the final end-of-document cost so that
`compare` reports stories with and without it ("story_uncut"). Both tested on the step-382
checkpoint (training paused 40 s at 20:53).

21:03 Review verification finished: every finding confirmed except one left uncertain
(whether off-by-one code could pass the 20 test inputs). Checked it: for the three
held-out threshold functions (greater than 1, greater than 2, less than 9; 13 of the 64
draws), none of the off-by-one bodies (k-1, k+1, >= for >) passes, so none would be scored
correct. Gradient check rerun on the current code (model.py of 18:08, after the readout
change; the 17:45 figures predate it): relative error at most 2.6e-7 with 32-bit storage,
at most 6.3e-4 with 16-bit storage (rho is the worst group); `python test_model.py` prints
this. Methods updated. Loose wording of the frozen control fixed in report.tex and PLAN.md
("everything but the readout frozen", not "frozen strengths").

21:10 Fly at step 2,000 (the matched step). Held-out bits per character: stories 2.966,
sums 2.686, code 1.113, puzzles 1.790 (letter frequencies: 4.792, 6.131, 4.853, 5.071).
Exact answers: sums 1.2% (3/256), puzzles 0%, code runs 0%. Every code answer is the same
line, "return a % 9==0", whatever the prompt. Strengths barely moved: correlation with the
starting strengths 0.9997; 1% and 99% quantiles of the change in log strength -0.085 and
+0.129; 0.036% of connections changed twofold; 41% did not change at all (corrected at
21:26: I first wrote "more than half", from the median change of 0, without measuring; the
measured share is 41.3%. Presumably these connections touch neurons that never fire, which
get no gradient; that is an inference, not checked). Activity while reading held-out
text: 30% of central-brain neurons have mean rate above 0.01, 9% of optic-lobe neurons,
and 0.1% of the descending neurons the readout uses (mean rate 0.000); the readout
standardises those rates, so it works from very small differences. perdoc matches
eval.jsonl to three decimals.
21:17 Signs analysis (analysis.py signs): each neuron's inhibitory share of input, by
synapse count. Fly mean 0.409; degree shuffle 0.354; layered shuffle 0.331. Correlation
with the fly, neuron by neuron: -0.007 (degree) and 0.070 (layered); 45% and 43% of
neurons change by 0.2 or more. Each neuron's total input is kept exactly. So both shuffles
erase every neuron's excitation-inhibition balance, and signs are never trained: this is a
difference between the fly and both shuffles, alongside the partners (and reciprocity).
21:18 Page with the step-2,000 brain tested headless (web/test_page.js): loads, writes,
answers 7*12= with 100 (wrong; held out with its twin), results and samples render, no
errors. Export check: 3.7e-3 in log p (float16 weights), brain.js against numpy 4e-6.
An earlier attempt at this test hit my own stale server from 18:53 on the same port,
serving an old scratch copy; I stopped it and the test now uses its own port.
21:19 The machine restarted. Every process died: night6.sh and the degree run (step 30,
no checkpoint yet; moved to trash/degree_aborted_2119). The disk survived (fly checkpoints,
all step-2,000 analyses, data). night7.sh replaces night6.sh: the same runs in the same
order from the degree run on, but resumable (skips finished runs and analyses; resumes a
run from its checkpoint and logs it). train.py now saves ckpt.pt every 10 minutes, not 30,
so a crash costs at most 10 minutes and a resumed run's data stream departs from the
original at most 10 minutes before the crash. Degree run restarted 21:21.

21:29 Schedule change: night8.sh replaces night7.sh. The degree run's logged step times are
5.4 to 6.1 seconds in its first 50 steps (some of that while my strengths analysis and the page
test ran), against 4.8 on average for the fly's first 2,000 steps. At about 5.3 seconds a step
the fly's part 2 to 8,000 would end near 15:40, leaving no time for the GRU's part 2, the grid
conditions, the final analyses or a second machine restart. Part 2 of the fly and of the GRU
now stops at 6,000 steps (15.4 million characters), with the rate lowered over steps 4,800 to
6,000, the last fifth as before. Matched comparisons at step 2,000 are unaffected. The GRU's
part 2 and the grid are skipped if they would start after 15:30. I stopped only the night7.sh
shell; its degree trainer kept running, and night8.sh waits for it before going on.
Methods, appendix, PLAN timeline, README and report_numbers (--final 6000) updated.

21:45 Report work while the degree run trains. Limitations rewritten (shuffles change
reciprocity and each neuron's excitation-inhibition mix; strengths stay near their start, so
partners and starting strengths are not separated; SimpleStories with verified numbers: top
4-gram 59.38% of TinyStories stories, 7.49% of SimpleStories). "What would settle the
question" written. Strengths section written (step 2,000). Figures: learning curves now zoom
to the data and mark the matched step; the brain map leaves out the 280 neurons without a
synapse position (1 receptor neuron, 2 descending neurons), which plots.py had drawn at
(0, 0); the page's export already skipped them. report_numbers.py writes a verbatim sample
block per model (docs/samples_*.tex). All 64 code answers of the fly at step 2,000 are the
same string; 110 of 114 syllogism answers are "Unknowt th". A read-only fact-check workflow
of the finished sections started at 21:33.

21:53 Fact-check workflow (read-only, 4 checkers, each with a skeptic; started 21:33). Fixed
so far, after checking each finding myself:
- First experiment: the letter's signal reaches two synapses before the readout, not three
  (brain.py adds the input after the sparse product, as model.py does): 0.07% of visual
  neurons, not 15%. The leak-0.8 runs were lost to a time limit, not skipped. The frozen fly
  matches a 4-to-8-letter readout at leak 0.8 (only at leak 0.5 is it near one letter). The
  "nonlinear mixing" explanation is now marked untested; "largely feed-forward" dropped.
- Sum twins: a twin counts only if the generator can make it. 814+49 has twin 49+814, which
  math_problem never makes (a first operand below 100 forces both below 100). Corrected:
  168 of 256 test sums have a twin in training, 88 do not (I had 170 and 86 at 20:56). The
  page had the same rule and is fixed; tasks.math_generable is now the one definition, and
  web/test_keys.py checks it.
- Introduction: gradient descent trains more than the strengths (biases, speeds, input code,
  readout: 19% of the trained numbers); FlyWire's map has the 54.5 million synapses between
  its proofread neurons, not every synapse (about 130 million); FlyGPT's GRU won only on best
  validation loss and then overfitted; the prior-work tally now counts consistently (prior_art.md
  2.2); the novelty claim about the layered control is narrowed.
- Methods: the five-synapse threshold is FlyWire's "reasonable but arbitrary" convention, not
  a filter for reconstruction errors; only one learning rate was tested; the gradient check
  uses a small random network; TinyStories V2 is GPT-4 only per the dataset card.
- README: step.so build line, King James download and mkdir were missing; figures now read
  committed files (results/grid.jsonl, results/positions.npz).

21:53 Process fix: I typed a clock time into NOTES for the third time (21:55 for 21:53).
Rule from now on: a NOTES timestamp is written by the shell in the same command
($(TZ=America/Chicago date '+%H:%M') in an unquoted heredoc), never typed.

22:06 Fact-check closed (workflow wo1rmt1b1: 4 checkers, 53 findings; a skeptic re-checked each).
50 confirmed, 3 refuted. All confirmed ones are fixed. The refuted ones changed my fixes:
- The five-synapse cut: FlyWire does say it is "likely to be adequate for avoiding false
  positives" (Dorkenwald p.129), so that reason is back, quoted, next to "reasonable but arbitrary".
- The frozen-brain gain over raw letters: nonlinear mixing is the better-supported reading,
  because the raw-letter readout stops improving after four letters (a longer linear memory
  is unlikely to add 0.2-0.3 bits). Now stated as an inference with that argument.
- FlyGPT's GRU "did better": supported for best validation loss; my more precise wording stays.
Code test: 154 of the 225 held-out chained descriptions define a function that some training
description also defines (e.g. "take a, add 4" = "take a, add 1, then add 3"); of the 64
problems the code test draws, 36 have such a twin and 28 do not. analysis.py breakdown now
reports the code score on those 28 (code_twins(), exact: evaluated on a 7x7 integer grid,
each variable has degree at most 2; checked against the generated code). My independent
script agreed with the checker's counts exactly.

22:17 Readout and silencing, fly at step 2,000 (analysis.py readout, group_hops; by hand).
- At each readout moment about 25 of the 1,303 descending neurons are active (23-40, on the
  first 300 characters of 16 held-out documents); largest rate 0.044; spread across neurons
  about 1.0e-3, which model.readout divides by (+1e-4). So the readout rides on a few tiny rates.
- My earlier guess (not written down before; made when the silencing results came in at about
  21:15) was that silencing makes the normalisation blow up. Wrong: with the projection neurons silenced the
  spread is unchanged (0.98e-3); about half of the active outputs go silent (13 left) and
  bits per character on those documents go from 2.38 to 18.1 (uniform guessing: 6.6).
- Distance from the input per silencing group: projection neurons 49% one synapse from a
  receptor neuron, 92% within two; local neurons 44%/91%; lateral horn 0%/99%; Kenyon cells
  0%/90% (yet silencing them costs <0.06 bits); central complex and visual system 4 synapses
  on median, about 1% and 0% within two. Distance explains part of the silencing pattern, not
  all of it.

22:22 Page: artifact updated (index.html only, version 1797999751-c8d1) with the twin rule of
d21632f; the other four files are unchanged (sha256 checked against the local copies).

22:23 Reflection (mistakes so far tonight and the rule each one gives):
- Typed times: four times now, in NOTES and in a script comment ("22:20-22:25" for a file
  written at 22:14; "19:xx" for a guess I made near 21:15). Rule: a time in any file comes
  from the clock ($(TZ=America/Chicago date '+%H:%M')) or a file time (date -r FILE), never typed.
- Claims written from memory of the code: most of the 53 fact-check findings were sentences
  that said more than the code or data do (what is trained, what the drivers run, what a
  test compares). Rule: look up each claim about code or data in the same step as writing it;
  quote the number from the file, not from memory.
- Guesses: twice I had a plausible mechanism (41% unchanged strengths read as "more than half";
  the readout normalisation blowing up under silencing) that a measurement then contradicted.
  Rule: a mechanism goes into the report only after a check, or labelled as untested.

22:26 Checked the claim now in the wiring section that no training story repeats in the first
2,000 steps: a replay of train.py's 32 streams (same seeds, 80 new characters a step) reads 92 to
107 stories per stream, each stream owning at least 3,045, and no stream reads a story twice.
Streams own disjoint stories (train_stories[b::32]). After a resume the stream is re-seeded, so
stories can repeat in part 2; the training-curve figure stops at step 2,000 and drops resumed steps.

22:31 How I will read the layered result, written before the layered run starts (it starts after
the degree run, near 00:50). The degree-vs-fly direction is already visible in the training
curves (degree lower by about 0.5 bits per character through step 650), so only the layered
outcome is unseen. Notation, held-out bits per character at step 2,000: F fly, D degree
shuffle, Y layered shuffle. Both shuffles change reciprocity and every neuron's
excitation-inhibition mix in the same way; they differ mainly in distance from the input.
- Y - D is what the distance costs (both have random partners).
- F - Y is what the fly's own partners cost or give at a fixed distance, mixed with the
  reciprocity and sign-mix changes the two shuffles share.
- The share of the gap due to distance is (Y - D) / (F - D), per kind of text.
Reading rules. "Explained by distance": Y within the seed spread of F (step-500 spread of
the fly and degree seeds) and the share near 1. "Not explained by distance": Y within the
seed spread of D (share near 0); then the fly's partners at fixed distance are worse than
random ones, or reciprocity or the sign mix matter, and this design cannot tell which.
Anything between is reported as a share with its bootstrap interval, not rounded to either
story. If Y is better than D, the distance is not the cause and the layered constraint helps.

22:34 Started a read-only workflow (timing-across-studies, run wf_00285804-1f8) on the 12 cited
studies, from the local clones in the scratchpad (same commits as refs.bib) and Cho et al.'s
paper text. It extracts, per study: updates of the network per input symbol, which neurons
take the input and which are read, the input-to-readout path length in the real and control
graphs when reported, any route that lets the input bypass the graph, the control and the
result; one verifier per group re-checks every field. Purpose: the discussion's comparison
with earlier work. If the studies where the real wiring lost are those where the current
symbol could not reach the readout in time, that would connect their results to the timing
argument of the distance section; it would be a pattern across a dozen unlike studies, so it
can only be a hypothesis, stated with its exceptions.

22:36 Self-test of the GRU path night8.sh will take near 05:00: a 2-step GRU run in the scratchpad
(the gru_lr command with --stop_at 2), then analysis.py perdoc, answers, breakdown and compare
on its checkpoint. All exited 0 (perdoc 12 s, answers 7 s, breakdown 3 s, one thread). The
outputs went to trash/gru_selftest. One GRU step took 0.96 s on one thread.

22:39 analysis.py share F D Y: the share of the fly-minus-degree gap that the layered shuffle keeps,
(Y-D)/(F-D) per kind of text, with a 95% interval from resampling documents (the same ones for
all three models; resamples with F = D dropped and counted). Tested on synthetic perdoc files
built from perdoc_fly_2000 with known answers (0.3, 1 and 0 recovered exactly, intervals of zero
width, story_uncut included). Macros Share*, ShareCI* in report_numbers.py. by_hand.sh now has
two parts, "before" night8.sh (the old content) and "after" (share; later the final-step readout);
appendix and README say so.

22:41 Bug found by the second fact-check (finding ablation 0), confirmed by reading the code: analysis.py
readout took its statistics over every moment of net.run, but net.run keeps feeding the start
symbol after a short document ends, without resetting the state. Twelve of the 16 documents are
shorter than 300 characters, so 48% of the moments were padding the network never sees in
training. Fixed: only scored moments count (moment t predicts character t+1), checked by an
assert against the number of log-probabilities (2,496 moments). Rerun at 22:41 (file time), 37 s:
  intact: rate above zero in 26 descending neurons at the median (24 to 40), spread median
  6.0e-4 (was 1.0e-3 unmasked), rate max 0.043, bits 2.38 (unchanged: bits always counted
  only real characters);
  projection neurons silenced: 15 (12 to 29), spread median 3.8e-4 (was 9.8e-4), bits 18.1.
This reverses the 22:17 entry's "silencing does not collapse the spread": the median spread
falls by about a third (the 10% and 90% quantiles barely move: 3.8e-4 to 3.7e-4 and 9.5e-4 to
9.2e-4), though nothing near a collapse. The unmasked file is in the scratchpad
(readout_fly_2000_unmasked.json) for comparison. The report paragraph is being rewritten.

22:43 Finding ablation 2 checked against data/fafb_cell_types.csv.gz: the silencing group called
"lateral horn" is the FlyWire classes LHLN (514) and LHCENT (42). 1,116 neurons have cell types
with lateral-horn tract names (LHAV, LHPV, LHAD, LHPD): 994 have no class label (so they are in
"other central brain"), 120 are LHLN, 2 ALIN. The group "mushroom body output and dopamine" is
MBON 96, DAN 331, MBIN 4. Table and text will name groups by their classes. (A secondary source,
Costi et al. 2025, PMC12109256, expands LHLN as "Lateral Horn Local Neuron".)

22:48 Second fact-check, learned and silencing sections: verdicts in (verify:learned 9 confirmed,
2 refuted; verify:ablation 4 confirmed, 2 refuted as optional polish). Checked by me:
- Order-puzzle answers at step 2,000 by question word (answers_fly_2000.json): fastest -> "Tom"
  23/23; tallest -> "Ann" 18/18; heaviest -> "Ann" 10/10; lightest, oldest, shortest, slowest,
  youngest -> "Tom and th" 91/91. The answer depends only on the question word; the 7/142
  well-formed answers are cases where Ann or Tom was in the puzzle. (Finding 2's own claim,
  "whatever the puzzle said", was refuted by the verifier; its point about the 4.9% stands.)
- Code descriptions: 2,048 chained plus 48 fixed templates, about 2,100 (tasks.py code_problem).
- Mean silencing cost (four kinds of text): random 685 central neurons 0.217, random 2,869 2.843
  bits, a ratio of 13 (ablate_fly_2000.json).
Fixed in the report: story prompts are not held out; code predictability reason (little free
content); sum answers cut at 6 characters (111000 unfinished), puzzle answers at 10, stated in
the methods; the digit baseline is per operator, chosen knowing the answers; the order baseline
names the person introduced last; syllogisms have three answers, and "Unknowt th" also failed
to stop; order answers by question word; the code answer's real shape; "arithmetic, even on the
last digit"; 28 no-twin draws are 10 descriptions (new macro CodeNoTwinDistinct); readout
paragraph rewritten on the masked numbers, "rate above zero" defined; distance labelled as
untested with the size confound; groups named by FlyWire class; one random draw of each size.
New helper tex() in report_numbers.py escapes LaTeX special characters (tested on a string with
all ten).

22:51 Second fact-check, edits since f342e40 (check:edits, 9 findings; its verifier still running).
Checked myself and fixed 1-8: README's by_hand order (night.sh did more than the first 2,000
steps); the learning-rate tests (two tests, the first with one rate for all parameters and the
old readout, 36 to 40 steps; methods, appendix, discussion); no step copied results.jsonl to
results/grid.jsonl (now by_hand.sh after); by_hand before also has readout and group_hops,
night8 needs only perdoc; grid caption (only counts at leak 0.8 was lost, random never started:
grid.sh order and results/grid.jsonl, 12 rows, checked); by_hand comment on the 22:00
breakdown (file time 22:00:12) and the 22:41 readout rerun; night8 replaced night7 eight
minutes later, not ten. Finding 0 (the prior-work tally: flyasalm's advantage is large but
after 1,000 updates with weights moved by the rewiring; flywordbrain inside its own equivalence
margin) waits for the timing workflow's verified records on those studies.

23:00 Second fact-check closed except finding edits 0. verify:edits confirmed 0-7, uncertain on 8
("ten minutes later" is right from the 21:19 restart, eight from night7's start; now "at 21:29").
Refinements applied: test 2's length past step 50 is not recorded ("the second at least 50");
group_hops is a graph analysis (loads no checkpoint), grouped with graph and signs; the grid must
run before the main experiment for by_hand.sh after's copy to be complete (appendix says so;
stop_grid.sh named). Totals for this fact-check: 26 findings (learned 11, ablation 6, edits 9);
confirmed 21, refuted 4 (two optional fixes adopted anyway), uncertain 1. One was a real bug in
an analysis (readout padding), now fixed and rerun.

23:26 Timing across earlier studies (workflow wf_00285804-1f8 done; docs/prior_timing.json).
12 records, one reader each, every field checked by a second reader: 173 of 193 fields
confirmed; the 20 corrections touch no cell of the new table (cho2026's 20-rewire ensemble
reuses its factorial runs; FlyGPT's overlap neurons also keep a leaky memory; fly-hf's control
interface is undocumented). Checked myself in the clones: flyscope scripts/language/model.py
20-24 (2 updates, input only on 128 cells, readout only the 384 others); flyasalm ar_model.py
224-271 (1 update, code added before W) and 127-133 (initial weights scaled by the old target's
fan-in, then targets permuted); story_pilot.py loads the real graph, so the replication's control
is that permutation, not connectome.shuffled_graph; both graph checksums match the studies' own.
New counts (prior_reach.py), routes through one connection from input to readout:
  flyscope real 2,854 edges, 359 of 384 readout cells reached, structural rank 82 of 128;
           row shuffle 5,082, 382, rank 128 (exact matching; shuffle rebuilt with seed 71).
  flyasalm six seeds: real 1,683-2,125 edges, shuffle 1,626-2,010 (real 1-10% more in every
           seed); readout reached 242-254 vs 245-253; rank 182-191 vs 184-192. Its recorded port
           lists match the rebuilt ones, both conditions, all seeds.
Discussion sec:earlier written with table tab:prior. Pattern (a hypothesis, six studies): without
a bypass, where the control gave the input more or shorter routes, the control won or tied (this
one, flyscope, fly-arithmetic, fly-distill); where routes were about equal, the real wiring won
(Cho et al., flyasalm). It does not explain why the real wiring won in those two. fly-distill's
author proposed the same account ("broad, short-path mixing", PAPER.md:188).
Edits finding 0 closed: the introduction's tally now gives each lead's size and caveat; checked
in the clones: flyasalm 6/6, median .6587, exactly 1,000 updates; flywordbrain +0.0100
[+0.0026, +0.0175] inside +-0.10; nanoFLY 1.979 vs 1.933, one run each; fly-hf val 4.27 vs 3.84,
train 0.77 vs 1.02, 1,000 stories.
Degree shuffle at step 1,000, held-out bits per character (fly in brackets): stories 2.612
(3.165), sums 2.667 (2.807), code 0.897 (1.485), puzzles 1.205 (2.134); sums exact 4.7% (1.2%),
puzzles 18.0% (7.4%).

23:38 New analysis, analysis.py latest: how soon a character reaches the readout, measured in the
trained network rather than counted in the graph. Each of 16 held-out stories (300 inputs: the start symbol and the first 299
characters) runs in 16 copies: one intact, and in each other one character replaced (15
evenly spaced positions; replacement drawn from the stories' character frequencies). Only
the input changes; the scored targets stay true. Cost at the readout k characters after the
replaced one = extra bits on the true next character. Fly at step 2,000 (23:31-23:37, one
thread): k=0 3.59 (3.15 to 4.04), k=1 2.35, k=2 0.69, k=3 0.19, k>=4 0.10 and below; the
intact network's bits at those moments 2.96. So the fly uses its latest character at once,
despite only 112 descending neurons being within reach of it (the readout's normalisation
across neurons also spreads their change to the rest), and a character stops mattering after
about three more. The report's sentence that everything else about the latest character arrives
at least one character late stays true, but the timing account cannot be "the fly cannot see its
latest character in time". The degree shuffle's profile (after 00:46) decides whether access to
the latest character differs at all. by_hand.sh: fly in "before", degree and layered in "after".
Figure plots.py latest; macros Lat{Zero,One,Two,Three}{,CI}{Fly,Deg,Lay}.

23:42 Reading rule for the latest-character profiles, written before the degree shuffle's
profile exists (its run is at step 1,250). L_k = cost at the readout k characters after the
replaced one. Comparison by analysis.py latest_compare (paired: same stories, same positions,
same replacements; intervals resample stories).
 1. Primary: L_0(degree) - L_0(fly). The timing account says the degree shuffle beats the fly
    because many more outputs carry the latest character at readout (1,198 against 112), so it
    predicts a positive difference whose interval excludes zero.
 2. Shape: the share of the summed cost (k = 0..8) at k = 0. A better model overall can raise
    every L_k; the timing account predicts specifically a larger share at k = 0 in the degree
    shuffle. A larger L_0 with an equal share reads as "better overall", not as timing.
 3. Layered (same distances as the fly): the account predicts L_0 and the share near the fly's.
Readings. Both 1 and 2 positive, and the layered near the fly: the measured profiles support the
account's mechanism. L_0 difference with an interval containing zero: the networks use the latest
character equally, and access to it does not separate them, whatever the bits-per-character gap.
A negative difference contradicts the account.
Fly rerun at 23:41 (log time) to store per-story values (needed for the pairing).

23:55 Paused at the user's request. Review workflow wtmv2fqpm stopped part way. The code
reviewer's six findings, all minor and not yet verified or fixed: (F1) latest files do not record
which stories, positions and replacements they used, so latest_compare cannot check the pairing;
(F2) plots.py latest clips values below zero; (F3) the Lat..CI macros lack math mode; (F4)
LatShareFly should come from the fly file itself; (F5) stories are cut to 299 characters plus the
start symbol, not 300; (F6) the costs at k = 3 to 5 are small but their intervals exclude zero,
so "close to nothing" and "stops mattering about three characters after" overstate. The claims and
reading-rule reviews did not finish. night8.sh keeps running on its own.

2026-12-27 01:47 (27 December) Resumed after a long stop. The machine stopped on 23 December at
00:04 CST (last file times), a few minutes after the pause; it had restarted with nothing running
(uptime 0 min at 01:41). The degree run's checkpoint is at step 1,436; its log ran to 1,450.
Fix before resuming: train.py seeded each data stream with 7919 x step on resume, so a resumed run
would have seen different batches from the fly after the resume point, and the report's paired
training curves would no longer be paired. train.py now rebuilds the streams from their starting
seeds and fast-forwards them past the steps already trained (3 s for 1,436 steps). Uninterrupted
runs are unchanged (7919 x 0 = 0). No earlier run used for the report was resumed. Log lines from
after the checkpoint move to runs/degree/log_after_ckpt.jsonl.
Check: the resumed run's logged losses at steps 1,440 and 1,450 equal the killed run's exactly
(bits, the four kinds of text and the gradient norm; largest absolute difference 0.0 in float64). So the replay reproduces the batches and the restored state.
night9.sh replaces night8.sh: same runs; no 15:30 clock guard (its deadline has passed); runs the
latest-character analyses, their paired comparisons and the share between trainings. by_hand.sh
after now only copies the grid file.
Inferred, not verified: the container seems to stop when the session goes idle, so runs progress
only while a turn is active.

2026-12-27 01:55 Review of the latest-character analysis (workflow wf_38212443-ba4, resumed after the
pause). Code lens: six findings, all confirmed by the verifier and fixed: F1 latest now stores
inputs_sha1 (every input sequence) and latest_compare asserts it matches; F2 the figure no longer
clips below zero and draws a zero line; F3 interval macros in math mode; F4 LatShareFly comes from
the fly file (0.51); F5 stories are the start symbol plus 299 characters (wording corrected in the
docstring and above; the cut is unchanged so the existing fly numbers stay valid). F6 (wording of
"close to nothing") is handled with the claims findings. The fly's analysis was rerun to store the
checksum: every value identical to the earlier file; inputs_sha1 fb5c5e19...

2026-12-27 01:59 Revised reading rule for the latest-character profiles, after the reading-rule review
(findings R1-R5, all confirmed), written before any shuffle profile exists (the degree run is still
training; latest_degree_2000.json does not exist). It replaces the rule of 22 December 23:42.
Measurement changes (analysis.py): 64 stories instead of 16 (R4: 16 gave paired half-widths of
0.2-0.7 bits on L_0); every cost per story, position and k, the intact bits per story and k, and
each (position, original, replacement) are stored; latest_compare also splits the cost difference
into its intact and replaced parts, and gives the k = 0 difference over letter-for-letter
replacements only (R5: about 44% of draws involve a space or punctuation, a coarse change that
few neurons could carry). The fly is being rerun with 64 stories now.
Margins (my choice, fixed now): for L_0, 10% of the fly's own 64-story L_0; for the share of the
summed cost at k = 0, 0.03 (about what a 0.5-bit rise in L_0 alone would add). Each paired 95%
interval is read as: positive (wholly above zero), negative (wholly below zero), equivalent (wholly
inside plus or minus the margin), otherwise undetermined, reported with its interval. Positive and
inside the margin together reads as a real but small difference. Only "equivalent" allows saying
two networks use the latest character equally (R1).
Comparisons: degree - fly, layered - fly, and layered - degree (R2; by_hand.sh after, since
night9.sh cannot be edited while it runs).
Readings:
 a. Distance mechanism supported: degree - fly L_0 positive, degree - layered L_0 positive, and
    layered - fly equivalent. The shares should go the same way; a larger share is necessary for
    the timing account but does not single it out (R3), so the share is secondary.
 b. Layered like the degree (layered - fly positive, degree - layered equivalent): the higher L_0
    does not come from distance; it comes from something both shuffles share (reciprocity, the sign
    mix, random partners) or from overall quality.
 c. In between: report the differences with their intervals.
 d. Degree - fly equivalent: access to the latest character does not separate the two networks.
 e. Degree - fly negative: contradicts the timing account.
Quality (R3): L_0 also grows with a sharper, better model. The intact/replaced split is reported
descriptively, and a quality-matched check is added: degree seed 1 at step 500 (story bits near
the fly's at 2,000) against the fly at 2,000 (by_hand.sh after). If the timing reading holds only
against the better-trained degree network, it is weak.
The letters-only difference is read with the same margins.

2026-12-27 02:09 Fly latest-character profile with 64 stories (rerun 01:58 to 02:08 by log and file time, one thread;
training slowed to about 11 s a step meanwhile): L_k for k = 0..8 = 3.90 (3.61 to 4.21), 2.37,
0.68, 0.18 (0.13 to 0.23), 0.10, 0.06, 0.03, 0.018, 0.012 (0.004 to 0.021); intact bits at those
moments 2.92; share at k = 0 0.53; 95% of the summed cost falls at k = 0..2. With 64 stories every
interval excludes zero up to k = 8 (with 16 they included zero from k = 6). Margin for the
comparisons (10% of L_0): 0.39 bits. inputs_sha1 1cdd32e5...

2026-12-27 02:47 Degree shuffle at step 2,000 (run finished 02:36; analyses 02:36-02:42 by log).
Held-out bits per character, fly / degree: stories 2.97 / 2.30, sums 2.69 / 2.60, code 1.11 / 0.63,
puzzles 1.79 / 0.92. Paired differences, fly minus degree: +0.664 (0.633 to 0.693), +0.090 (0.066 to
0.116), +0.480 (0.422 to 0.533), +0.875 (0.843 to 0.908). Exact: sums 8.6% (fly 1.2), puzzles 16.0%
(fly 0), code runs 64.1% (fly 0), correct 0. The degree's points are shallow: 20 of its 22 right
sums are products with 0 or 1; 0.9% of the 229 sums an identity rule does not settle; last digit
16.8% against a best constant 17.6%; "Yes" to all 114 syllogisms (28.9% right, below the majority
answer's 42.1%); order puzzles 5.6% exact. All 64 code answers are "return a % 7 == 0" then end of
document; they run for the 41 prompts with def f(a, b) (41 = 64.1% of 64).
Start of training: equal batch loss at step 1 (5.61); at step 50 degree 3.54, fly 4.82. Active share
(state > 0.01) at step 1: degree 0.23, fly 0.12.
Latest-character, degree minus fly (64 stories, margin 0.39): L_0 +1.17 (0.92 to 1.42) = positive,
beyond the margin; L_1 +0.44, L_2 +0.37; share at k = 0 0.531 vs 0.542, difference -0.010 to +0.032
= undetermined; letters only +1.38 (1.06 to 1.71). Split at k = 0: intact -0.70 (-0.80 to -0.60),
replaced +0.47 (0.24 to 0.70); at k = 1 and 2 the replaced part is negative (-0.25, -0.38). Under
the rule, item 1 holds and the share is undetermined; which reading applies waits for the layered
profile and the quality-matched check (degree seed 1 at step 500).

2026-12-27 02:47 Observation, not a test: the layered shuffle's first 50 steps track the fly's, not the
degree's. Batch loss at step 50: layered 5.19, fly 4.82, degree 3.54 (equal at step 1). Active share
(state > 0.01) at step 1: layered 0.44, degree 0.23, fly 0.12. The reading rule applies at step 2,000.

2026-12-27 03:10 Fact-check of the fly-versus-degree text (workflow wp2lrk1d9, 3 checkers and
3 verifiers, read-only): 23 findings, all confirmed, all applied (commit e7e35db). Main ones: the
opening claim now says "against the degree shuffle, at step 2,000, one run each"; the intact part of
the latest-character split is about -0.7 bits at every readout, so it measures overall quality,
not a gain from the right character (my first reading was wrong); the timing account meets its
first condition (L_0 beyond the margin) and leaves the second open (share undetermined), and the
shuffle also pays more at k = 1 and 2, when the character reaches about 96-97% of descending
neurons in both graphs; the margin rule is stated as a rule on the interval; the share interval is
printed to three decimals (its upper end, 0.032, is just above the 0.03 margin); baselines printed
to one decimal as in the table; the shuffle's products copy an operand in 41 of 58.
Then wrote the degree's activity (20.4% of neurons active against 14.4%; 6 descending neurons
against 1) and strength changes (6% never moved against 41%).

2026-12-27 03:11 Observation, training batches only (five-batch means, all text): at step 400 the
layered shuffle is at 2.89 bits, the fly at 3.01, the degree shuffle at 2.42. The layered run was
worse than the fly to about step 250 and slightly better after. Its active share fell from 0.44 at
step 1 to 0.16, the degree's level. The reading rule is fixed and applies at step 2,000.

2026-12-27 03:18 Observation at step 500 (held-out, one evaluation each; not the test, which is at
step 2,000): layered stories 3.18, sums 2.74, code 1.55, puzzles 2.14; fly 3.30, 2.81, 2.00, 2.42;
degree 2.83, 2.75, 1.13, 1.43. Layered lies between the two on stories, code and puzzles, nearer the
fly ((Y-D)/(F-D) by hand: 0.75, 0.49, 0.72), and slightly below both on sums.

2026-12-27 03:53 Observation at step 1,000 (held-out; not the test): layered stories 2.87, sums 2.72,
code 1.01, puzzles 1.52; fly 3.17, 2.81, 1.49, 2.13; degree 2.61, 2.67, 0.90, 1.21. By hand,
(Y-D)/(F-D) = 0.47, 0.39, 0.19, 0.34: the layered run has moved from near the fly (step 500) toward
the degree shuffle.

2026-12-27 04:29 Observation at step 1,500 (held-out; not the test): layered 2.78, 2.62, 0.84, 1.17;
fly 2.99, 2.72, 1.26, 1.73; degree 2.43, 2.62, 0.69, 0.90. By hand, (Y-D)/(F-D) = 0.62 stories,
about 0 sums, 0.26 code, 0.33 puzzles. The story share moves between evaluations (0.75, 0.47, 0.62),
so single-evaluation shares are noisy; the test uses the paired bootstrap at step 2,000.

2026-12-27 05:09 Layered shuffle at step 2,000 (training 02:42-05:0x; night9 analyses then; GRU learning-rate
tests started 05:08). Held-out bits per character, F fly / D degree / Y layered: stories 2.966 / 2.302
/ 2.667; sums 2.686 / 2.596 / 2.594; code 1.113 / 0.633 / 0.785; puzzles 1.790 / 0.915 / 1.110.
Share of the fly's gap that the layered shuffle keeps, (Y-D)/(F-D), paired bootstrap: stories 0.55
(0.52 to 0.58), sums -0.02 (-0.40 to 0.25; the gap is only 0.09), code 0.32 (0.26 to 0.39), puzzles
0.22 (0.20 to 0.25). Under the 22:31 rule (22 December) this is "in between" for stories, code and
puzzles: reported as shares. The seed spread (step 500) is still to come.
Latest-character, under the 01:59 rule (27 December), margin 0.39: degree - fly L_0 +1.17 (0.92 to
1.42) positive; degree - layered +1.24 (1.01 to 1.46) positive; layered - fly -0.07 (-0.27 to +0.13)
equivalent. That is reading a on its L_0 conditions. Letters only agree: degree - layered +1.41
(1.14 to 1.69), layered - fly -0.03 (-0.27 to +0.21), equivalent. The share at k = 0, secondary,
does not go the same way: degree - layered -0.021 to +0.012, inside the 0.03 margin (equivalent);
layered - fly -0.004 to +0.035 (undetermined). So the timing account's necessary share sign is
absent, as for degree - fly. Quality: the layered network is better than the fly on held-out
stories by 0.30 bits yet its L_0 equals the fly's, so L_0 is not simply growing with overall
quality; the degree_s1 check at step 500 is still to come.

2026-12-27 05:21 GRU (learning rate 0.003, the better of 0.001 and 0.003 at step 300; tests 05:08-05:12,
training 05:12-05:2x, about 0.2 s a step) at step 2,000, held-out bits per character: stories 1.43,
sums 2.26, code 0.32, puzzles 0.48; exact: sums 11.7%, puzzles 27.3%, code runs 100%, correct 3.1%
(2 of 64). Far ahead of all three connectome networks (best: degree shuffle, 2.30 on stories).
Frozen fly started 05:20.

2026-12-27 05:30 Fact-check of the layered text and discussion (workflow wnrnxpdxf, 3 checkers, 3 verifiers):
36 findings, 34 confirmed, 1 refuted (N9), 1 uncertain (R8, numbers right). Applied. Main fixes: the
discussion had the share backwards ("closes about half ... less on code" is wrong; keeping the
layers takes back half of the degree shuffle's advantage on stories, a third on code, a fifth on
puzzles); the layered crossing on puzzles is about step 200, not 300; "exactly as much" became
"within the margin"; the share at k = 0 is absent between the shuffles but only undetermined
against the fly; the quality argument from the layered net is marked as added afterwards; the
readings are provisional until the seed spread; the share moved 0.74 / 0.47 / 0.62 / 0.55 on
stories over steps 500-2,000, so it describes step 2,000 only; the layered shuffle keeps the layer
structure, not only distance; the discussion now states this report's own exception to the
"equal routes, real wiring wins" pattern; the layered net is named "layered shuffle" everywhere.

2026-12-27 05:47 Observation, frozen fly (readout and output bias trained; strengths, biases, speeds and input
patterns frozen; the fly's learning rates, as planned): held-out bits at step 500 are 4.88 stories,
5.63 sums, 5.49 code, 5.28 puzzles, worse than at step 0 (4.79, 6.13, 4.85, 5.07, the letter
frequencies) on all but sums. The training loss stays at 5.0-5.6 with spikes (grad norm up to 6.8
before clipping) and does not fall after step 50. So far the readout alone does not use the frozen
network's descending neurons. Possible reasons, untested: few descending neurons carry anything
(only 112 within two synapses of the input, and the trained fly had about one with a mean rate
above 0.01), and the readout standardises the rates across neurons, which can magnify noise when
almost all are zero. I will not change the planned settings; the result is reported as it is.

2026-12-27 06:52 Frozen fly at step 2,000 (05:20-06:5x): held-out 4.66 stories, 5.98 sums, 5.13 code, 5.53
puzzles; letter frequencies 4.79, 6.13, 4.85, 5.07. Exact: one sum. The readout alone learned
almost nothing, with an unstable training loss. Written up as observed; the reasons are untested.
fly_s1 (second seed, to step 500) started 06:51; degree_s1 follows.

2026-12-27 07:15 Fact-check of the GRU, frozen-fly, summary and discussion text (workflow wf_6f312915-058):
25 findings, all confirmed by the verifiers; applied. Main ones: the summary said the timing share
was "no more concentrated" in the shuffle, but against the fly that comparison is undetermined;
the GRU's syllogism skill is almost all the premise's first word (Unknown to all 59 "No"
syllogisms; Yes to 26/33 Yes and 13/22 Unknown among "All" ones); the code-form measure is
partly given by the prompt, replaced by operator order (37/41) and list-body kind (23/23); carry
examples had training twins, replaced by the subtraction first digit (45/66, constant 16);
"training its connections mattered more" overreached (the frozen control froze more and may
have an unsuitable readout rate). One proposed fix was false and not used: "the wirings differ
from one another by less than any of them trails the GRU" fails on code (0.48 vs 0.31) and
puzzles. New macros: SubFirst, SylNoUnknown, SylAllYes(OnUnknown), CodeOpOrder, CodeListKind,
CodeVarsWrong, FrozTrain*, SumsOkN, SumsAll, BaseLenN.

2026-12-27 07:23 Observation: fly seed 1 at step 500 (held out, stories / sums / code / puzzles): 3.43 / 2.87 / 2.48 / 3.08,
against seed 0: 3.30 / 2.81 / 2.00 / 2.42. Seed spread at step 500 is 0.13 on stories but 0.48 on
code and 0.66 on puzzles; at step 500 the fly-degree gaps (seed 0) are 0.46, 0.06, 0.87, 1.00.
Waiting for degree seed 1 before reading anything into this. The planned rule (22 December 22:31)
uses the step-500 spread of the fly and degree seeds.

2026-12-27 07:55 Degree seed 1 at step 500 (07:21-07:52): 2.77 / 2.87 / 1.13 / 1.54 (stories / sums / code /
puzzles), against seed 0: 2.83 / 2.75 / 1.13 / 1.43. Spreads (difference of the two runs at 500):
fly 0.13 / 0.06 / 0.48 / 0.66; degree 0.07 / 0.12 / 0.00 / 0.12. Every fly run is behind every degree
run on stories, code and puzzles by at least 0.46 / 0.87 / 0.88; on sums the runs overlap. Applying
the 22 December rule with spread = difference of a network's two runs: no kind of text meets
either reading; the story share (0.55) is well supported; the code and puzzle shares are rough,
since the fly's spread there (0.48, 0.66) is close to F-D at step 2,000 (0.48, 0.87). The rule did
not say how to combine the two networks' spreads; with the larger for both, code is undecidable.
Report updated (results: seeds table and paragraphs; layered reading; discussion; summary).
Quality-matched latest-character analysis (degree_s1 at 500) started 07:53, one thread, nice 10.

2026-12-27 08:04 Mistake: the first run of the quality-matched latest analysis (07:53) was stopped at story 63 of
64 by the 10-minute limit I gave the background command, before it wrote its file. Restarted with
a 40-minute limit. Rule for myself: a background command's timeout is its run-time limit; give
analyses at least three times their expected time.

2026-12-27 08:20 Quality-matched check (planned 01:59): degree seed 1 at step 500 (held-out stories 2.77) minus the
fly at 2,000 (2.97): L_0 +0.24 (0.04 to 0.43) = positive by the rule, point estimate inside the
0.39 margin; letters only +0.24 (0.02 to 0.46); share at k = 0 0.565 vs 0.531, difference +0.014
to +0.053 = positive (against the fully trained degree it was undetermined). Intact part at k = 0
-0.12, replaced +0.12 (-0.08 to 0.32). Reading: the L_0 part of the timing reading holds against
both degree runs, but four fifths of its size goes with the degree shuffle's better prediction.
Added after seeing this (not planned): the same run minus the layered shuffle at 2,000 (stories
2.67, slightly better): L_0 +0.31 (0.10 to 0.50), letters +0.27 (0.05 to 0.49), share +0.001 to
+0.035. At about equal quality the degree shuffle still leans more on the latest character, by a
quarter of the fully trained difference (+1.24). Report updated: distance section, layered
section, discussion, summary.

2026-12-27 08:44 Fact-check of the seed and quality-check text (workflow wf_20a8eb80-dc5): 20 findings, all
confirmed; applied. Main one: the planned quality-matched check showed a positive share
difference (+0.014 to +0.053), so "the concentration was not shown against the fly" was out of
date. To understand it I measured fly seed 1 at step 500 (latest analysis 08:30-08:40, added after
the results) and ran three more compares (08:4x, file times):
 - degree_s1@500 minus fly_s1@500: L_0 +2.37 (2.14 to 2.59), share +0.041 to +0.090 (positive,
   beyond the margin), letters +2.06.
 - fly@2000 minus fly_s1@500: L_0 +2.13; share +0.007 to +0.058 (the fly's share rose with training).
 - degree@2000 minus degree_s1@500: L_0 +0.93; share -0.041 to -0.004 (the degree's share fell).
Profiles: fly@500 L_0 1.77 share 0.498; fly@2000 3.90, 0.531; degree@500 4.14, 0.565; degree@2000
5.07, 0.542; layered@2000 3.83, 0.547. Reading (tentative, cross-run): the concentration the timing
account needs is present at step 500 and fades by 2,000 while the fly's use of the latest
character more than doubles; few outputs in reach seem to slow, not stop, that use. The planned
quality check: L_0 +0.24 is consistent with the extra cost growing in proportion to quality
(expected 0.36), so it cannot show a residual at equal quality. Report: new table
tab:latestruns; distance section, layered section, discussion and summary rewritten to match.

2026-12-27 09:00 Fact-check of the timing rewrite (workflow wf_3743af9e-680): 18 findings, all confirmed (one in
part); applied. Main ones: (a) the step-500 second runs are as far apart on stories as the step-2,000
first runs (0.67 vs 0.66) but have twice the extra cost (+2.37 vs +1.17), so the extra cost is not
set by the quality gap alone and "most of it goes with better prediction" is not supported;
(b) across the five profiles the share at readout 0 rises then falls with held-out story bits,
and all five fit one such curve, so share differences (including the step-500 one) could come
from quality alone; (c) the cost at readout 0 puts the layered shuffle below the others (better
than degree_s1@500 and fly@2000 at no higher cost) - the one hint that distance itself matters.
New figure fig:latestquality (plots.py latest_quality). Reading now: the profiles cannot separate
quality, training and wiring; whether the hard limit adds to the deficit stays open.

2026-12-27 09:25 Revision review (workflow wf_01fa70b6-7b8; three lenses: argument, scope, language; each
edit checked by a verifier). 65 proposed (scope 20, language 25, argument 20); 64 approved, 26
of them with corrected wording; one rejected (scope R2). Applied all approved edits; overlapping ones merged by hand
(summary rewritten from scope S1-S6, language S1-S3, argument E02/E03/E14/E15; discussion
distance paragraphs from E04 + language D2 + scope D3; E08/E09 move of the "other changes"
paragraph; E16 by hand; E17 superseded by language E6). Main changes: one name per network
(degree shuffle, layered shuffle; "frozen fly" only for the readout-only control); the timing
account defined where the limit is introduced; "tuning favoured the fly" replaced by "not tuned
against it; untested whether it suits it better"; strengths-barely-moved caveat next to the main
claim and in the summary; GRU and frozen-fly confounds in the summary; new subsection
sec:reference for the GRU and frozen fly; takeaways in the captions of Figures 3, 5, 7, 8;
\SignCorr printed with a real minus.

2026-12-27 09:44 Fact-check of the hand-merged passages (workflow wf_db3bea38-473): 16 findings, 15 confirmed
and applied, 1 refuted (an "X, not Y" scope statement, kept). Main one: the summary and the
discussion had dropped the planned quality check from the timing paragraph; its share difference
(+0.014 to +0.053) is positive, like the added step-500 comparison. Both now say the
concentration appeared both times the degree shuffle's second run was set against the fly
network. Also: the layered caption claim weakened to "no higher" (equal to the fly by the rule);
the fly's run difference on code equals its whole deficit; the train-curve caption names the
other clipped points; "ticks" defined in the summary.

2026-12-27 16:04 DIAGNOSIS: why the fly network fails the problems (user: "figure out why it's not
working. Then make it work."). Read-only workflow wf_6940fa8a-894 (four investigators: task,
interface, optimiser, memory; a synthesis that re-checked the numbers; a critic). Synthesis
saved at /tmp scratch, its ranked causes, in short:
  1. Proximate: the fly network uses about the last 2-3 characters; its answers follow the format
     of the problem, never its content (syllogisms "Unknown" 108/114; order puzzles name someone
     from the prompt 16/142, what a fixed name gets; code bodies ignore the signature 7 characters
     back; 2+2-digit sums fit 0.21a + 0.21b + 79, R2 0.44, 10 distinct answers). One exception:
     "multiply" in a code comment gives "*" in 15/23 bodies vs 0/28 otherwise.
  2. It learns about 20 times more slowly per character than the GRU (fly at 15.4 M characters
     = GRU at 0.6-0.8 M on training bits). The GRU at step 4,000-6,000 solves 18-43% of sums,
     34-43% of puzzles, 42-55% of code, so the tasks can be learned within the fly's budget.
  3. Mechanism (now measured, below): strengths and leaks barely train.
  4. Narrow readout: about 25 of 1,303 descending neurons active; rates ~1e-3 amplified ~1,400x
     by the readout's 1/(std + 1e-4).
  5. A fly-specific handicap against the shuffles (not distance; mechanism unknown).
Adam census (diag/adam_census.py; checkpoints fly 2,000 and 6,000, degree 2,000). MEASURED:
  - The neurons' biases carry 99.7-99.9% of the squared gradient norm (degree: 96.4%), so the
    global clip (norm 15-107 against clip 1, every step) is set by the biases.
  - After that clip, the RMS gradient of 91.6% of connection log-strengths and 93.6% of leaks
    is below Adam's eps = 1e-8 (fly, step 6,000); the median is 7e-13 (strengths) and 4e-13
    (leaks). Adam's step is then about lr * sqrt(v)/eps, i.e. nearly zero. 15.7% of strengths
    and 20.6% of leaks never received any gradient (silent neurons).
  - Degree shuffle at step 2,000: 49.4% of strengths below eps (fly 88.7%), 3.9% never a gradient.
  - 71.6% of the fly's neurons are exactly 0 in every stream of the checkpoint's batch (degree 56%).
INTERPRETATION: under this recipe, the fly network's 2.7 M connection strengths and its leaks are
effectively frozen by an optimiser setting (eps relative to tiny gradients), not by anything in
the wiring. The strengths' gradients are small because presynaptic rates are ~1e-3 and smaller.
This also confounds the wiring comparison: the fly's strengths were more frozen than the degree
shuffle's (88.7% vs 49.4% below eps at step 2,000). To be stated in the report.
Screens (300 steps, identical batches, diag/screens.sh): bias lr 1e-4; Adam eps 1e-16;
both. New train.py flags (defaults unchanged): --lr_bias, --leak0, --bias0, --leak_min, --eps.

2026-12-27 16:30 Diagnosis, continued.
- Critic (last agent of wf_6940fa8a-894), main points, checked where marked:
  (a) the biaslr screen is confounded by the clip (its norm set the clip); not evidence against
      slower biases;
  (b) the readout rates look too high: CHECKED, the frozen control (readout only, a convex
      problem) never improved after step 10 (training bits 4.95 at step 10, 5.10 at 200, 5.56 at
      300, 4.93 at 1,000, 5.19 at 2,000; single batches). The GRU uses 3e-3 for its readout.
  (c) the sum criteria need 5-6 characters of usable context (best k-character predictor: first
      digit 44.9/52.0/66.0/92.6% for k = 3/4/5/6; NOT re-checked by me);
  (d) the resume pitfall: load_state_dict restores the saved eps and scales (screens start fresh);
  (e) fp16 storage of tiny gradients may turn into noise under eps 1e-16 (not measured).
- Census follow-up (fly, step 2,000): strengths with sqrt(v) in (1e-14, 1e-8] are 61% of all;
  their |m|/sqrt(v) is 0 at the median and the 90th percentile (0.16 at the 99th): their
  gradients arrive in rare bursts. Above eps (11%): median 0.03, 90th 0.19.
- Position control (diag/position.py): exact after a reset vs after one solved training problem:
  GRU 2,000 sums 0.117/0.121, puzzles 0.273/0.277; fly 6,000 sums 0.039/0.047, puzzles
  0.207/0.191. The "after a reset" numbers reproduce evaluate.full. No position handicap.
- diag/level1.py scores the Level 1 criteria; it reproduces the agents' numbers (fly 6,000 sums
  fit 0.21/0.21, R2 0.44; code form 41/64, operator 30/51). GRU passes sums, syllogisms and
  code at 2,000 and 6,000; fly (2,000 and 6,000), degree and layered pass none.
- Screens so far (training bits on identical batches, runs/fly vs screen): biaslr 4.02 vs 4.65 at
  step 110 (stopped); eps 4.02 vs 4.02 at 110, 3.69 vs 3.81 at 140 (running).

2026-12-27 16:37 Regime check of the UNTRAINED network (diag/regime.py; forward only; 8 held-out
stories, character 60 replaced; seed-0 starting parameters as train.py builds them). "Moved" is
the median of ||x' - x|| / ||x|| over the 8 stories, k characters after the replaced one.
  setting              alive  DN>0.01  moved, all neurons k=0/1/4/6/10        moved, output neurons k=0/1/4/6/10
  gain 2 (as trained)  0.633  217      0.628 0.089 0.002 0.000 0.000          0.028 0.025 0.001 0.000 0.000
  gain 3               0.660  507      0.309 0.047 0.001 0.000 0.000          -
  gain 4               0.665  637      0.185 0.029 0.001 0.000 0.000          -
  bias0 0.01           1.000  737      0.546 0.077 0.001 0.000 0.000          -
  gain 3, bias0 0.01   1.000  739      0.280 0.042 0.001 0.000 0.000          -
  leaks in [0.03,0.5]  0.619  174      0.368 0.155 0.048 0.031 0.016          0.007 0.015 0.007 0.004 0.001
  leaks in [0.01,0.5]  0.610  116      0.350 0.150 0.050 0.034 0.020          0.007 0.018 0.013 0.008 0.003
  gain 3, leaks [0.03] 0.659  442      0.184 0.078 0.024 0.015 0.008          -
(leaks drawn log-uniformly per neuron; "alive" = mean rate > 0; neurons more than 6 synapses
from the input or unreached: 1% alive except with bias0.)
OBSERVATION: with every leak at 0.5, a character is gone from the state after about 4-5
characters, before any training; gain and starting bias do not change this. A spread of leaks
leaves a slow tail (1.6-2.0% of the state after 10 characters), visible at the output neurons
too, at the price of a weaker immediate response there (0.007 vs 0.028).
INTERPRETATION: the trained network's short memory is the starting regime it never left (its
leaks did not train: gradients below eps). The problems need 5-64 characters.

2026-12-27 18:46 End of session. The olfactory test, the finished screens (fastlr -0.526 +/- 0.028 bits at steps
210-300; lrio +0.324), suggested fixes and next steps are in docs/status_2026-12-28.md. Olfaction
details in olfaction/NOTES.md. Nothing running.
