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
