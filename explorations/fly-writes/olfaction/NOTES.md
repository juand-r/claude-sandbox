# Notes: olfactory model

2026-12-27 17:14 FlyWire olfactory pathway (olfaction/extract.py, anatomy.py; exact synapse counts,
no cutoff). 9,595 neurons, 869,272 connections, 3,211,582 synapses among them.
Per side (left / right): ORNs 1,117 / 1,134 (53 glomerulus types); PNs 341 / 344 (269
uniglomerular by name in total, covering 55 glomerulus names; 416 other); LNs 214 / 213; KCs 2,580
/ 2,597; APL 1 / 1 (GABA); MBONs 48 / 48; DANs 166 / 165; LH neurons 255 / 259 (LHLN) and 21 / 21
(LHCENT). ORN types with no uniglomerular PN of the same name: VM6l, VM6m, VM6v.
- ORN outputs: 47.1% of synapses onto LNs, 46.6% onto PNs, 5.4% onto other ORNs. Of ORN-to-PN
  synapses, 83.4% go to uniglomerular PNs of the same glomerulus.
- KC inputs: 36.8% from PNs, 42.4% from other KCs, 11.0% from APL, 6.8% from DANs.
- Distinct PN inputs per KC: median 6 at 1 synapse or more, 5 at 3 or more, 5 at 5 or more
  (10th-90th percentile 2-8 at 1+). KCab-p (128) and KCg-d (295) get almost no PN input.
- Cutoff effects: 3.8% of PN-to-KC synapses are in connections below 5 synapses; under 0.1% of
  KC-APL synapses; but 33.8% of KC-to-MBON synapses. Every KC connects to APL both ways.

2026-12-27 17:20 Odor data: DoOR.data (Münch and Galizia; GitHub Dahaniel/DoOR.data, master tarball via
codeload.github.com, HTTP 200, 2,401,093 bytes, sha256 20d2b6d1...fb1) unpacked in
data/olfaction/door_dl/ (not committed). door_response_matrix.csv: 78 responding units by 690
odorants plus a spontaneous-rate row (semicolon CSV, consensus values normalized to 0-1).
door_mappings.csv maps receptor to glomerulus. Mapping to FlyWire ORN types (ORN_<glomerulus>):
55 of the 78 units map to a FlyWire glomerulus, covering 47 of FlyWire's 53; no data for DL2d,
DL2v, VA7m, VM6l, VM6m, VM6v. The Hallem and Carlson 2006 spike rates (column Hallem.2006.EN in
24 receptor files, 110 odors each) map to 23 FlyWire glomeruli one-to-one (Or33b is listed for
DM5+DM3). Units the reader found: spike rates, inferred, not yet confirmed from the paper.

2026-12-27 17:21 First forward test (olfaction/forward.py): the language model's equations and kernel
(FlyNet), its starting settings (gain 2, bias 0, leak 0.5, W with the 5-synapse cutoff), on the
olfactory submatrix; 98 DoOR odors measured on at least half of the 47 glomeruli with data
(missing entries 0); odor held 12 ticks from zero; "active" = rate above 0.01 at the last tick.
  setting          ORN active  PN active  KC active  odor-pair correlation ORN / PN / KC
  bias 0           0.519       0.728      0.705      0.363 / 0.520 / 0.548
  APL silenced     0.519       0.738      0.935      0.365 / 0.527 / 0.508
  bias -0.05 (all) 0.383       0.124      0.188      0.264 / 0.266 / 0.183
  bias -0.10 (all) 0.252       0.054      0.033      0.200 / 0.186 / 0.106   (KCs never active: 53.8%)
OBSERVATION: with the language model's settings, 70% of KCs respond to every odor and KC codes
are more correlated across odors than ORN codes. APL makes KCs sparser (70% vs 94% without it)
but weakly. A uniform negative bias sparsens and decorrelates KCs but also silences PNs.
INTERPRETATION (pending the literature targets): the language model's neuron model lacks the
high KC firing threshold of the real mushroom body; with zero bias any positive input fires a
neuron. This is a modeling issue that a language task would not reveal.

2026-12-27 17:39 Odor tasks with FlyNet's training (olfaction/odor_task.py).
DoOR identification (90 odors, multiplicative noise 1.0, concentration 0.1-10x, 500 steps):
readout only 0.966-0.986, whole network 0.91-0.94 (results/olfaction/grid1.log). Easy; not decisive.
Wang et al. 2021 task (96 classes, 2 prototypes each, random receptor vectors on the 53 FlyWire
glomeruli; chance 0.010; 3,000 steps x 32 trials; results/olfaction/grid2.log):
  KC readout only 0.223 (training loss 9-13 nats, above chance's 4.56); PN readout only 0.306;
  whole network 0.233 (peak 0.276 at step 2,000); whole network with eps 1e-16 0.235.
Probe (olfaction/probe.py; L-BFGS softmax fit on 10,000 trials, same task):
  glomeruli 0.427, ORN 0.405, PN 0.381, KC 0.378, MBON 0.322, textbook random expansion 0.344.
OBSERVATION: the FlyWire KC rates hold more class information (0.378 from 10,000 trials) than
FlyNet's readout training extracts from 96,000 trials (0.223). They beat a textbook random
expansion of the same size. INTERPRETATION (to test, grid3): the readout's Adam steps are too
large. Each weight moves about lr per step, so a logit moves about lr x N x mean|z|: about 12
nats per step for 5,177 KCs at lr_io 0.003. The PN readout (631 live inputs) does better, as this
predicts. The language model's readout (1,303 DNs, lr_io 0.01) would move about 10 nats per step.

2026-12-27 17:50 Readout learning rate (grid3, KC readout only, Wang task, 3,000 steps; results/olfaction/grid3.log):
  lr_io = lr_r0:  0.003 -> 0.223 (grid2) | 0.001 -> 0.260 | 0.0003 -> 0.286 | 0.0001 -> 0.330 | 0.00003 -> 0.287
  Training loss falls below chance (4.56 nats) for 3e-4 and below. The prediction holds in direction:
  the language model's readout rates are 30-100x too large for a readout with thousands of inputs.
  Still below the L-BFGS fit on 10,000 trials (0.378); other differences remain (per-sample
  normalisation across neurons in FlyNet's readout vs per-feature z-scores in the probe; clipping).
KC bias only (probe): bias -0.05 -> 81% of KCs active, test 0.368; bias -0.10 -> 76%, 0.366.
  The Wang inputs (uniform 0-1) drive KCs much harder than DoOR odors; a small bias barely sparsens them.

2026-12-27 18:00 Stage A calibration (olfaction/calib.py; results/olfaction/grid_calib*.jsonl). FlyNet's kernel and
weight normalisation, plus class-level numbers: KC gain g_kc, APL gain g_apl, and a KC bias fitted
by bisection so 6% of olfactory KCs (KCab-p, KCg-d excluded) respond per odor (Turner et al. 2008).
Receptors driven by absolute rates x 0.01 (DoOR consensus mapped to 8 + 250 (v - sfr)/(1 - sfr)
spikes/s, an assumption; or Hallem 2006 SFR + response). 30 ticks; last-tick change <= 0.011.
Uniform KC threshold, g_kc 8 (first grid: g_kc 2/4/8 behave alike once the bias is refitted):
  g_apl 8 -> APL removal x2.03 (DoOR) / x1.99 (Hallem); target about 2 (Kennedy 2019 citing Lin 2014).
  g_apl 2 -> x1.28; g_apl 32 -> x5.0. So APL strength is identifiable from this one check.
  Separation (1 - cos, as Turner Fig. 5): KC > ORN for 0.88 (DoOR) / 0.96 (Hallem) of odor pairs; target 0.86.
  PN tuning broader than ORN: 0.98 of 46 glomeruli (DoOR), 1.00 (Hallem); target all 7 of 7.
  LN removal raises PN responses in 0.55 (DoOR) / 0.75 (Hallem) of responding pairs; target "most".
  PN responding share 0.52 (criterion: change > 0.01, my choice); target 0.59 +/- 0.14.
  FAIL: KCs that never respond: 0.46 (DoOR), 0.71 (Hallem). Not a coverage artefact for DoOR: the
  median KC gets 100% of its PN synapses from glomeruli with DoOR data (Hallem: 39%).
Per-cell thresholds (percell=2, Kennedy 2019's procedure: each KC fires for 12% of odors with APL
removed, then the APL gain fitted to bring activity to 6%; APL ratio near 2 by construction):
  DoOR: silent 0.097, APL x1.90, separation 0.94, g_apl 3.4. Hallem: silent 0.207, x1.73, 0.89.
  percell=1 (fixed point with APL on) overshoots to 14-53% active; kept in the code for the record.
INTERPRETATION: with one threshold and two gains per class, the FlyWire model reproduces the
measured sparseness, APL dependence, separation and AL broadening. It needs per-cell thresholds
to avoid many silent KCs, as Kennedy 2019 found for a random-wiring model. The language model had
none of this: zero biases, so 70-84% of KCs were active (forward test above).
