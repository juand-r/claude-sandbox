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
