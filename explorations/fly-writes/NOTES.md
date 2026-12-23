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
