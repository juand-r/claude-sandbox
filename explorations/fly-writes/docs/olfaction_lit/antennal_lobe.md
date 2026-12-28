# Literature notes: odor responses and coding in receptors and the antennal lobe

Cluster key: antennal_lobe. Part of the olfaction literature study for the FlyWire olfactory model.

Scope: what olfactory receptor neurons (ORNs) and antennal lobe neurons (projection neurons, PNs; local neurons, LNs) actually do. Receptor-by-odor response data, the receptor-to-glomerulus map, ORN firing and dynamics, the ORN-to-PN transformation, lateral inhibition and divisive normalization, excitatory LNs, and concentration coding. Also where the receptor-by-odor data can be downloaded.

Conventions. "Paper says" holds only what I read in the paper, with its location. "Mine" holds my own inferences for the FlyWire model. Downloads are in /tmp/claude-0/s/680265890166/scratchpad/lit/antennal_lobe/ (scratch, not durable).

Corrections to the candidate list given to me:
- Hallem, Ho and Carlson 2004 is titled "The molecular basis of odor coding in the Drosophila antenna" (Cell 117, 965-979).
- Olsen, Bhandawat and Wilson 2010 "Divisive normalization in olfactory population codes" is in Neuron 66, 287-299, not Nature.
- Wilson 2013 is titled "Early olfactory processing in Drosophila: mechanisms and principles" (Annual Review of Neuroscience 36, 217-241).

---

## Machine-readable receptor-by-odor data (download test)

What I did. GitHub API access to the repository is blocked from this session (HTTP 403 from the session proxy), and the CRAN page for DoOR.data returns HTTP 404 (https://cran.r-project.org/package=DoOR.data and the CRAN archive directory both 404, so the package is not on CRAN now). Two plain-download routes worked:

1. Whole package as a tarball: `curl -sS -L -o DoOR.data-master.tar.gz https://codeload.github.com/Dahaniel/DoOR.data/tar.gz/master` returned HTTP 200, 2,401,093 bytes, gzip tar with 201 entries.
2. Single files: `https://raw.githubusercontent.com/Dahaniel/DoOR.data/master/data/door_response_matrix.csv` returned HTTP 200, 295,852 bytes, byte-identical to the file in the tarball. The same path under `ropensci/DoOR.data` also returned 200 with the same size; the package README says the repository now lives under rOpenSci.

File format (observed in the downloaded files, DESCRIPTION version 2.0.1.9001):
- All data are plain text CSV with semicolon separators and quoted strings; missing values are `NA`.
- `data/door_response_matrix.csv` is the DoOR consensus matrix. Header: 78 responding units (for example Or22a, Or42b, Gr21a.Gr63a, Ir64a.DC4, ab4B). 691 data rows: the first is the spontaneous firing rate row labelled `SFR`, the rest are odorants keyed by InChIKey. 7,379 non-missing cells. Values are the normalized consensus responses (range 0 to 1 across all units, per the DoOR 2.0 Methods). `door_response_matrix_non_normalized.csv` is the same before global normalization.
- `data/odor.csv` maps InChIKey to odor name, chemical class, CID, CAS and SMILES.
- `data/door_mappings.csv` maps receptor to sensillum, OSN, glomerulus, co-receptor and co-expressed receptors.
- One CSV per responding unit (for example `data/Or22a.csv`) holds the original source datasets as columns, in their original units, with a first row named `sfr`. The Hallem and Carlson 2006 data are the column `Hallem.2006.EN` (EN = empty neuron). That column exists in 24 receptor files (Or2a, Or7a, Or9a, Or10a, Or19a, Or22a, Or23a, Or33b, Or35a, Or43a, Or43b, Or47a, Or47b, Or49b, Or59b, Or65a, Or67a, Or67c, Or82a, Or85a, Or85b, Or85f, Or88a, Or98a). Each has 111 non-missing entries, of which one is the `sfr` row, so 110 odor responses per receptor. In Or22a.csv the `sfr` value for Hallem.2006.EN is 4. I infer these are spike rates in spikes/s, but I have not read the Hallem and Carlson 2006 paper, so the unit is not confirmed from the source. The Hallem.2004.EN column (from Hallem, Ho and Carlson 2004) is in the same 24 files, with 13 to 18 entries each.
- `data/door_AL_map.RData` is the only binary file I saw (R format), for plotting.

Mine. For the model, the cleanest input is the original `Hallem.2006.EN` spike-rate columns (24 receptors by 110 odors, with a spontaneous rate), because they come from one lab and one method. The DoOR consensus matrix covers more receptors (78 units) but its values are rank-merged and rescaled, so absolute firing rates are lost. Mapping receptors to FlyWire ORN types (ORN_DA1 and so on) goes through `door_mappings.csv` (receptor to glomerulus). Glomerulus names in DoOR follow Grabe et al. 2015 and Silbering et al. 2011; check each against FlyWire names before use.

Caution on the size of the Hallem and Carlson 2006 data. The DoOR column has 110 odors per receptor. Bhandawat et al. 2007 (Discussion) describe the same dataset as 24 ORN types and 110 odors, but Olsen et al. 2010 (Results, "Gain control reformats population codes") describe it as 176 olfactory stimuli and 24 ORN types, of which 19 odors were tested at three concentrations. So the DoOR column probably holds only the standard-concentration responses, and the concentration series would have to come from the original paper's supplement. I have not read Hallem and Carlson 2006, so this is unconfirmed.

Name check against FlyWire (my own small script, /tmp/claude-0/s/680265890166/scratchpad/al_scripts/orn_map.py, reading the project's fafb_cell_types.csv.gz and DoOR's door_mappings.csv; observation, not from a paper):
- fafb_cell_types.csv.gz has 53 ORN primary types (ORN_<glomerulus>) covering 2,279 neurons.
- 48 of the 53 glomerulus names match a DoOR glomerulus exactly. FlyWire-only names: DL2d, DL2v, VM6l, VM6m, VM6v. DoOR-only entries: DL2d/v, DL2d/v+VC3, DM5+DM3, VL1+DP1l+VC5, VL1+VM1+VL2p, VP1, VP4 (combined units, plus the two Ir40a sacculus glomeruli).
- Of the 24 receptors in the Hallem.2006.EN data, 23 map to a single FlyWire ORN type: Or2a DA4m (40 neurons), Or7a DL5 (42), Or9a VM3 (37), Or10a DL1 (69), Or19a DC1 (39), Or22a DM2 (54), Or23a DA3 (30), Or35a VC3 (31), Or43a DA4l (40), Or43b VM2 (37), Or47a DM3 (61), Or47b VA1v (94), Or49b VA5 (12), Or59b DM4 (40), Or65a DL3 (79), Or67a DM6 (52), Or67c VC4 (23), Or82a VA6 (60), Or85a DM5 (42), Or85b VM5d (67), Or85f DL4 (52), Or88a VA1d (97), Or98a VM5v (23). Or33b is mapped to DM5+DM3 because it is co-expressed in two ORN types.
- door_mappings.csv assigns Or47b to VA1v and Or88a to VA1d, which agrees with DoOR 2.0 Table 1 and not with that paper's text (see Paper 1).

---

## Paper 1. DoOR 2.0

### Reference
Münch D, Galizia CG (2016). DoOR 2.0 - Comprehensive Mapping of Drosophila melanogaster Odorant Responses. Scientific Reports 6, 21841. DOI 10.1038/srep21841. PMCID PMC4766438. Open access, CC BY.

### Read
Full text, all sections (Europe PMC full-text XML: abstract, introduction, results, discussion, methods, Table 1, figure legends, references). The supplementary tables (Tables S1 to S5, Fig. S1) were not in the file and were not read.

### Paper says
- DoOR merges odor-response data from many labs and methods into one consensus matrix. Version 2.0 has 78 responding units and 693 odorants, with 11 to 497 odorants per unit, 7381 data points in total (Abstract; Introduction last paragraph).
- New data in this paper: calcium imaging of ORNs for Or10a, Or42b, Or47b, Or56a and Or69a with about 100 odorants, adding 529 responses. Or69a was deorphanized; its best ligands are ethyl 3-hydroxyhexanoate, alpha-terpineol, 3-octanol and linalool (Results, "Different types of new data"; Fig. 2).
- Chemical class does not predict a receptor's response; calling a receptor an "alcohol receptor" or "ester receptor" is not useful (Results, end of "Different types of new data"; Fig. 2).
- Response profiles now exist for all known OSNs except Ir40a, and every glomerulus except VA7m is assigned to a sensory neuron type. Glomerulus names follow Silbering et al. 2011 and the Grabe et al. 2015 in vivo atlas (Results, "Deorphanized OSNs").
- A "responding unit" is not always one receptor: some OSNs express two receptors (for example ab5B expresses Or47a and Or33b), some recordings could not be separated by spike size (coeloconic sensilla), and Ir64a OSNs project to two glomeruli (DC4 and DP1m). Units are therefore named by receptor, OSN, sensillum or receptor plus glomerulus (Results, "Updated DoOR mappings").
- Merging method. Each dataset is rescaled to [0, 1]. Two datasets with at least 5 shared odorants are merged by fitting 10 monotonic functions (linear, exponential, sigmoid, two asymptotic types, and inverses) on the shared odorants and projecting the rest onto the best fit, judged by mean orthogonal distance (MD). Beyond the shared range the function is extended with slope 1. Merging repeats until one set remains; the merge order is chosen by testing all permutations where feasible (all units except Or22a). Datasets with fewer than 5 shared odorants, or MD above 10% of the maximum distance, are excluded (Results, "Merging algorithms"; Methods, "Data analysis: merging datasets").
- The merge rests on the assumption that the rank order of ligands for a unit is the same across methods; Pelz et al. 2006 showed this holds for calcium and spike responses in Drosophila OSNs (Results, "Merging algorithms").
- After per-unit merging, a global normalization rescales units relative to each other using studies that recorded several receptors, so the final matrix is [0, 1] across all units but a given unit need not span the full range. Spontaneous firing rate is treated as an odorant and subtracted to recover negative (inhibitory) responses; for calcium studies and for studies that subtracted but did not report it, SFR is set to 0 (Methods, "Data analysis: merging datasets").
- Tuning breadth, measured as lifetime kurtosis (LTK) over units with at least 50 odorants, is widely distributed. Most narrowly tuned: Or82a (LTK = 63.88, n = 180, geranyl acetate), ac2A (39.12, putrescine), Or49b (35.87, methylphenols), Gr21a.Gr63a (23.57, CO2), ab2B (20.9). Most broadly tuned: ac3B (-0.92), Or35a (-0.44), Or69a (-0.26), Or85f (0.17) (Results, "Broadly and narrowly tuned responding units"; Fig. 3).
- The merge systematically underestimates newly found single strong ligands of narrowly tuned units, because an outlier ligand falls outside the overlap range and is mapped with slope 1. Example: ab4B (Or56a) has LTK -1.53 in the default matrix but 89.35 when only studies that include geosmin are merged; Or47b's best ligand methyl laurate is missing from the default consensus because its dataset overlapped others by only 3 odorants (Results, same section; Fig. S1, not read).
- Population kurtosis (per odorant, over units) is continuous. The most selective odorants are CO2 (Gr21a.Gr63a), geranyl acetate (Or82a), water (Ir64a.DC4), (1R)-(-)-fenchone (Or85e) and methyl salicylate (Or10a). The broadest are 2-heptanone, hexanol, isopentyl acetate, Z3-hexenol and 4-methylphenol (Results, "Odorants activated responding units with differing specificity"; Fig. 4).
- Not in DoOR: odor concentration (absolute concentrations cannot be merged across labs), temporal dynamics, and mixtures. Saturating responses flatten patterns: butyl acetate and ethyl hexanoate give equal Or22a responses at 1:100 dilution, but the OSNs are almost three log steps more sensitive to ethyl hexanoate (Discussion, fourth and fifth paragraphs).
- Code and data are on GitHub (Dahaniel/DoOR.data and Dahaniel/DoOR.functions), releases on Zenodo, and a web interface at http://neuro.uni.kn/DoOR. The paper says the latest version "will also be made available" on CRAN (Results, "Contribute to DoOR").
- Table 1 lists sensillum, OSN, receptor, co-receptor, glomerulus, best ligand, LTK and number of odorants for each unit, for example ab1A Or42b to DM1; ab1C Gr21a/Gr63a to V; ab3A Or22a/Or22b to DM2; ab4A Or7a to DL5; at1A Or67d to DA1; pb1A Or42a to VM7d (Table 1).
- One inconsistency inside the paper: the text says Or47b axons innervate VA1d (Results, "Different types of new data"), but Table 1 assigns Or47b (at4A) to VA1v and Or88a (at4C) to VA1d. Table 1 also lists the ab2B Or85a row's responding unit as "Or59b", which looks like a typo.

### Mine
- DoOR gives a receptor-by-odor input matrix for most of the 53 ORN primary types in FlyWire. The usable mapping step is DoOR glomerulus name to FlyWire type name (ORN_<glomerulus>). VA1d/VA1v and DL2d/DL2v naming must be checked case by case given the inconsistency above.
- The consensus values are unitless and rank-merged, so they fix which glomeruli an odor activates and their rank order, not firing rates. For a rate model, either use the Hallem 2006 spike-rate columns for the 24 receptors they cover, or treat the DoOR value as a relative drive and set an overall gain.
- Inhibitory responses exist in the data (after SFR subtraction). A model input that is only non-negative would drop them; a model with a baseline ORN rate can represent them as decreases.
- The narrowly tuned "labeled line" units (CO2 to V, geosmin to DA2, Or67d to DA1) are underrepresented or flattened in the consensus matrix. If the model is tested on those, use the source datasets.

---

## Paper 2. Hallem, Ho and Carlson 2004

### Reference
Hallem EA, Ho MG, Carlson JR (2004). The molecular basis of odor coding in the Drosophila antenna. Cell 117, 965-979. DOI 10.1016/j.cell.2004.05.012.

### Read
Full text, all sections (summary, introduction, results, discussion, experimental procedures, figure legends). Source: a PDF of the published article hosted on a Florida International University course page (https://faculty.fiu.edu/~noriegaf/Papers%20comp%20Physiol/1.%20Cell%202004%20Carlson.pdf); the PDF metadata title is the article DOI, 15 pages, text extracted cleanly. The publisher's site (cell.com, sciencedirect.com) returned HTTP 403 to scripted download. I rendered and read Figure 2 (page 968) as an image. Figures 3 and 7 (bar charts and tables) were not rendered, so their per-receptor numbers are not in these notes.

### Paper says
- Method: the "empty neuron" decoder. In the Delta-halo mutant the ab3A neuron lacks its own receptors Or22a and Or22b and does not respond to odors. Each receptor was expressed in this neuron with Or22a-GAL4 and UAS-OrX, and odor responses were recorded by single-unit extracellular recording (Results, first section; Fig. 1A).
- Of 32 Or genes reported as antennal, 31 were expressed this way; 24 gave odor responses, each with a distinct spectrum. 13 of the 24 matched an identified wild-type ORN (Results, "A Receptor-to-Neuron Map"; Fig. 2).
- The 13-receptor map in Figure 2B (read from the rendered figure): ab1D Or10a; ab2A Or59b; ab2B Or85a; ab3A Or22a/b; ab3B Or85b; ab4A Or7a; ab5A Or82a; ab5B Or47a; ab6B Or49b; ab7A Or98a; ab8A Or43b. Figure 2A also pairs Or35a with a coeloconic neuron (acXB) and Or47b with a trichoid neuron (atXA).
- About 20% of the receptors in Figures 2 and 3 responded little to any tested odor (Results, same section).
- The fly antenna has about 1200 ORNs and the maxillary palp about 120. A sensillum holds up to four ORNs. Antennal basiconic sensilla contain 18 functional ORN classes in eight sensillum types (Introduction, citing earlier work).
- The receptor sets the spontaneous firing rate. Reported Drosophila ORN spontaneous rates range from about 1 to about 30 spikes/s. Expressing a receptor in the empty neuron gave a spontaneous rate matching the wild-type ORN it comes from; for example Or47b gave a high rate and Or7a a lower one (Results, "Spontaneous Firing Rate"; Fig. 4A).
- The receptor sets signaling mode. One receptor can excite with some odors and inhibit with others: Or59b is inhibited by linalool and excited by ethyl acetate, as is its native neuron ab2A. Or47b in ab3A is inhibited by 1-hexanol (Results, "Signaling Mode" and "A Single Odorant Receptor"; Fig. 4B to D).
- A neuron with two receptors (endogenous Or22a plus ectopic Or47b) gave responses intermediate between each receptor alone, including across a gamma-hexalactone dose-response curve (Results; Fig. 4E).
- The receptor sets response termination: firing 1 s after the start of a 0.5 s pulse, and the decline over 2 s, matched the native ORN. Example: Or98a and ab7A respond to ethyl butyrate with an abrupt end and a quiet period, and to geranyl acetate with a prolonged response (Results, "Response Termination"; Fig. 5A to C). Extracellular spike amplitude does not depend on the receptor (Fig. 5D).
- Tuning breadth. With a strong response defined as more than 100 spikes/s (about 40% of the largest response in the study), 16 of 24 receptors responded strongly to at least one diagnostic odor; 8 of them to one or two odors and 8 to three to seven odors. Geranyl acetate and methyl salicylate each strongly activated one receptor; ethyl butyrate activated nine and pentyl acetate eight (Results, "Odor Coding by the Antennal Repertoire"; Fig. 7A, B).
- Concentration. Comparing 10^-2, 10^-4, 10^-6 and 10^-8 dilutions, the number of strongly activated receptors fell at lower concentration but by different amounts per odor: 1-octen-3-ol strongly activated six receptors at 10^-2 and none at 10^-4; pentyl acetate activated eight at 10^-2 and three of those still at 10^-4 (Results, same section; Fig. 7C).
- Natural fruit odors (banana, orange, pineapple, mango, grape) gave about 80 to 270 spikes/s from ab2A and ab3A; firing rates in the study were below the maximum rates known for Drosophila ORNs (Discussion, "An Integrated View").
- Stimulus: 0.5 s pulse of air (5.9 ml/s) through a pipette with odor diluted 10^-2 in paraffin oil, into a 24 ml/s air stream. Excitatory responses were counted as spikes during the 0.5 s stimulus; responses involving inhibition were counted as spikes in 1 s after onset minus spikes in 1 s before (Experimental Procedures, "Electrophysiology").
- The authors propose a two-state receptor model: an active and an inactive conformation in equilibrium, with the equilibrium constant setting the spontaneous rate; excitatory odors stabilize the active state and inhibitory odors the inactive state (Discussion; Fig. 8).

### Mine
- ORN input in a rate model needs a baseline (spontaneous) rate per ORN type, roughly 1 to 30 spikes/s, so that inhibitory odors can lower it. A model that clips ORN input at zero loses inhibition.
- Peak ORN responses up to about 250 to 300 spikes/s (the Fig. 2 axes go to 250) give the scale for the input layer if the model uses spikes/s.
- The concentration result says that higher concentration recruits more receptor types. A model fed with one fixed odor vector times a scalar concentration would not reproduce this; concentration should change the pattern, not just its scale. This is an inference from the paper's Figure 7C text, not a tested claim.
- Response time course differs by receptor and odor (some phasic, some tonic). A static input vector is a first approximation only.

---

## Paper 3. Bhandawat, Olsen, Gouwens, Schlief and Wilson 2007

### Reference
Bhandawat V, Olsen SR, Gouwens NW, Schlief ML, Wilson RI (2007). Sensory processing in the Drosophila antennal lobe increases reliability and separability of ensemble odor representations. Nature Neuroscience 10(11), 1474-1482. DOI 10.1038/nn1976. PMCID PMC2838615 (author manuscript).

### Read
Full text, in part. I read the whole author manuscript as rendered on the PMC article page (abstract, introduction, results, discussion, methods, figure legends including the supplementary figure legends, references). Not read: the Supplementary Methods and Supplementary Tables 1 to 4 (the supplementary PDF on PMC is behind a browser check, and Europe PMC does not serve supplements for this non-open-access article). Data analysis details are in the Supplementary Methods, so the exact definitions of lifetime sparseness, the classifier setup beyond the main text, and per-glomerulus n are not in these notes. The figures themselves were not viewed; numbers below come from the text and legends.

### Paper says
- Recordings: single-sensillum extracellular recordings from ORNs and in vivo whole-cell recordings from PNs for 7 identified glomeruli, 18 odors, 500 ms odor pulses (Introduction last paragraph; Methods). Glomeruli named in the text and legends include VA2, DM1, DL1, DM4 and VM2.
- Convergence: about 40 ORNs of one type converge onto about 4 PNs in each glomerulus (Results, first section; Discussion, "An improved signal-to-noise ratio").
- Reliability. Odors evoke more vigorous responses in PNs than in ORNs. The spike-count SD of PNs is slightly larger but their coefficient of variation is lower (p < 10^-15, n = 779 ORN responses and 843 PN responses). At matched mean rates PNs still have lower SD (Results, "Odor responses are more reliable in PNs than in ORNs"; Fig. 1). Pooling 10 to 40 ORNs would predict a CV improvement of sqrt(10) to sqrt(40); the observed gain is at the low end of that range (Discussion).
- Kinetics. ORN responses typically peak 100 to 300 ms after odor onset. PN responses rise faster, peak earlier (p < 10^-7, n = 69 odor-glomerulus pairs) and decay faster (p < 10^-5), so more of the PN spike count falls in the first 200 ms (Results, "PNs preferentially transmit rising phase of ORN signals"; Fig. 2). The authors call PNs high-pass filters and suggest short-term synaptic depression at the ORN-to-PN synapse as one possible mechanism (Discussion, "High-pass filtering").
- Because of this, PN response magnitude is measured mainly as the mean rate in a 100 ms window starting 100 ms after odor onset; conclusions also hold for the whole 500 ms window (Results, end of kinetics section).
- Tuning. ORN and PN profiles of the same glomerulus are significantly correlated for all 7 glomeruli, but r^2 is only 0.26 to 0.81 (Results, "ORNs and PNs differ in selectivity"; Supplementary Table 1, not read). PNs are less selective (lower lifetime sparseness) than their ORNs for every glomerulus (Fig. 3b). This also holds for DM4 at weaker stimuli near the bottom of the dynamic range (Fig. 4).
- Rank order of odor preferences differs between ORNs and PNs. Example: ethyl butyrate is the 3rd-ranked odor of DL1 PNs but 16th for DL1 ORNs. Median rank correlation ORN/PN is 0.47, versus 0.65 for ORN/ORN and 0.61 for PN/PN (Results; Fig. 5). The authors attribute this to lateral connections between glomeruli.
- The ORN-to-PN transformation per glomerulus is a saturating curve, fitted as y = y0 + A e^(kx): steep at low ORN rates (high gain for weak inputs) and flatter at high rates. True for all tested glomeruli except DL1. All curves have a y-intercept above 0, so PNs respond weakly even when their ORNs do not (Results, "A nonlinear transformation function"; Fig. 6a; Discussion, "The role of lateral connections").
- Histogram equalization: across 126 responses (7 glomeruli times 18 odors), the ORN response histogram has a large peak at low rates and a long tail; the PN histogram is much flatter (Fig. 6b).
- Ensemble coding. In 7-dimensional space, PN odor representations are spread more uniformly than ORN representations. In the early window the inter-odor distances (153 pairs) are larger for PNs (p < 0.0001); the spread of distances is narrower for PNs throughout. Shuffling odor labels per glomerulus gives the same distances, so the gain in separation is what independent per-glomerulus equalization predicts (Results, "Odor representations in multi-glomerular coding space"; Fig. 7).
- Correlation between channels. The first principal component explains 54% of ORN variance and 51% of PN variance, more than in shuffled data (usually 30 to 40%). So the antennal lobe does not substantially decorrelate glomerular channels; Supplementary Fig. 6 shows "a trend toward decorrelation" for PNs (Results, "Correlations between cell types and odors"; Fig. 8). Re-analysis of Hallem and Carlson 2006 (24 ORN types, 110 odors) also gave more ORN correlation than expected (Discussion, "Ensemble odor responses").
- Classification. A linear discriminant classifier on pseudo-population responses (18 odors, 5 trials per odor per cell, leave-one-out) classifies odors more accurately from PNs than from the same number of ORNs, for every number of glomeruli tested (p < 0.005) (Results, "PN odor responses are more separable"; Fig. 9).
- DA1 is a special case: its ORNs respond weakly but selectively to a fly pheromone and its PNs stay selective but respond much more strongly, so this channel shows amplification without loss of selectivity (Discussion, citing Schlief and Wilson 2007).
- For a few odors, DM4 PN responses were larger at the lowest concentration (1:100,000) than at an intermediate one (1:10,000), consistently across experiments (Supplementary Fig. 4 legend).
- Inconsistency inside the paper about concentrations: the Results text calls the standard concentration a 1:1,000 dilution with weaker stimuli at 1:10,000 and 1:100,000 (and Supplementary Fig. 4 legend agrees), but the Methods say odors were diluted 1:100 v/v in paraffin oil and Fig. 4 used 1:100, 1:1000 or 1:10,000. The Supplementary Methods, which I could not read, may explain the difference (for example a further dilution in the air stream).

### Mine
- This is the main quantitative target for the antennal lobe stage of a FlyWire model. Testable signatures: (1) PN response vs ORN response per glomerulus is concave and saturating, with high gain at low input; (2) PN tuning is broader (lower lifetime sparseness) than ORN tuning; (3) PN response histogram across odors is flatter; (4) inter-odor distances are more uniform in PN space; (5) channel correlation does not drop much; (6) a nonzero PN response when the cognate ORN is silent.
- Measurement windows matter. If the model is a static rate model, compare to the early-window numbers (100 to 200 ms after onset) for PNs, since PNs adapt within the 500 ms pulse.
- The 40 ORN to 4 PN convergence ratio can be checked directly against FlyWire counts per glomerulus (ORN and uniglomerular ALPN counts by type). The project data list 2,281 ORNs and 685 ALPNs; my own count of primary_type ORN_<glomerulus> in fafb_cell_types.csv.gz is 2,279 neurons in 53 types (12 to 97 per type; see the name check above). FlyWire counts per glomerulus can be compared with this per-glomerulus estimate.
- The paper does not settle the mechanism of the nonlinearity; it points to lateral input (excitatory and inhibitory LNs) and to short-term depression. A pure connectome rate model with a fixed pointwise nonlinearity would give saturation only through the nonlinearity and LN feedback, not through synaptic depression.

---

## Paper 4. Olsen and Wilson 2008

### Reference
Olsen SR, Wilson RI (2008). Lateral presynaptic inhibition mediates gain control in an olfactory circuit. Nature 452(7190), 956-960. DOI 10.1038/nature06864. PMCID PMC2824883 (author manuscript).

### Read
Full text, in part. I read the whole author manuscript as rendered on the PMC article page: summary, all results sections, discussion, the short "Methods Summary", figure legends, references. Not read: the full Methods (the manuscript says they are only in the online version at nature.com) and the Supplementary Information (Supplementary Figs. 2 to 8; the PMC supplement PDFs are behind a browser check). The figures themselves were not viewed.

### Paper says
- About 90% of ORNs are in the antennae and 10% in the maxillary palps. Palp ORNs project to palp glomeruli distinct from antennal glomeruli; local interneurons connect both (Results, "Removing lateral input to PNs"; Fig. 1a, b).
- Removing the antennae (about 90% of the input, and so most drive to LNs) increased most odor responses of PNs in two palp glomeruli, VM7 and VC1, and decreased none. 18 of 20 odors were significantly disinhibited in VM7 and 13 of 20 in VC1 (p < 0.05). So lateral inhibition outweighs lateral excitation for most odors (Results; Fig. 1c, d).
- The ORN-to-PN input-output function stayed nonlinear after removing lateral input, and PNs became even more broadly tuned (lower lifetime sparseness). The authors conclude that broad PN tuning comes mainly from intra-glomerular mechanisms, such as short-term depression at ORN-PN synapses or a ceiling on PN firing (Results; Fig. 1d, e).
- Lateral input makes PN responses diverge from ORN responses: pentyl acetate and 4-methyl phenol evoke similar VM7 ORN activity but different VM7 PN activity, which become similar after antennal removal. ORN-PN rank correlation rose from 0.82 to 0.88 (VM7) and from 0.89 to 0.94 (VC1) after removal (Results; Fig. 1c).
- Each VM7 ORN fires spontaneously at about 10 spikes/s, giving PNs a steady stream of spontaneous EPSPs (Results, "Lateral inhibition suppresses ORN input").
- With the cognate ORNs removed, odors on the antennae depolarize VM7 PNs (lateral excitation). With the cognate ORNs present but shielded from odor, the same odors suppress the spontaneous EPSPs and hyperpolarize the PN. This held for all 20 odors. Hence much of the lateral inhibition acts presynaptically on ORN terminals and is only visible when the ORNs are active; there is also a postsynaptic component (Results; Fig. 2a to c; Supplementary Fig. 5, not read).
- Inhibition scales with total input. The inhibition each odor evokes in shielded VM7 correlates with the disinhibition after antennal removal (r^2 = 0.65, n = 20 odors) and with total antennal ORN spiking estimated by summing Hallem and Carlson 2006 responses over ORN types (r^2 = 0.73, n = 14 odors). It also predicts disinhibition in VC1, more weakly (r^2 = 0.32, n = 20) (Results, "Inhibition scales with total ORN input"; Fig. 2d to f).
- Many individual GABAergic interneurons innervate all glomeruli (Results, same section, citing earlier work).
- Mechanism. Odor on the contralateral antenna inhibited EPSCs evoked by stimulating the ipsilateral antennal nerve; GABA iontophoresis mimicked this. A GABAB antagonist (CGP54626) blocked the late phase and partly the early phase; adding a GABAA antagonist (picrotoxin) blocked the rest; picrotoxin alone had no effect. Both components raised the paired-pulse ratio, so both are at least partly presynaptic (Results, "GABA mediates presynaptic inhibition"; Fig. 3; Supplementary Fig. 7, not read).
- Expressing pertussis toxin only in ORNs made GABA inhibition of EPSCs briefer, insensitive to the GABAB antagonist and fully blocked by the GABAA antagonist. So GABAB receptors act purely presynaptically on ORN terminals (Results; Fig. 4).
- Only the two antagonists together mimicked antennal removal for pentyl acetate in VM7 PNs (Fig. 5). GABAA receptors were needed for a brief early phase of inhibition and GABAB receptors for the long late phase (Discussion).
- Lateral excitation coexists: odors also evoke a transient inward current in the PN that is resistant to GABA antagonists (Fig. 3b legend; Supplementary Fig. 6, not read).
- Interpretation offered: a gain control that keeps ORN-PN synapses strong when total input is weak and suppresses release when an odor drives many glomeruli, which should keep many PN types from saturating together. The authors suggest it "may tend to decrease" cross-correlations between glomeruli (Discussion, last paragraph). Antagonist concentrations: CGP54626 50 µM and picrotoxin 5 µM (Methods Summary).

### Mine
- For a FlyWire rate model, the key structural fact is that the dominant LN inhibition targets ORN axon terminals (presynaptic), and its strength tracks the summed ORN input across glomeruli. In a connectome this should appear as GABAergic LN to ORN synapses inside the antennal lobe. If W.npz has LN-to-ORN edges, a point-neuron rate model will treat them as inhibition of the ORN's rate, which approximates presynaptic inhibition of release but is not identical: in the real circuit the ORN spike train in the antenna is unchanged and only its transmitter release is reduced.
- The model should show that silencing LNs (or the antennal ORNs) broadens PN tuning further, and that a PN in a non-stimulated glomerulus with spontaneous ORN input is suppressed by odors that drive other glomeruli. Both are direct tests of a FlyWire AL model.
- The two time scales (fast GABAA, slow GABAB) are not representable with a single time constant. A static model can only capture the steady-state gain change.

---

## Paper 5. Olsen, Bhandawat and Wilson 2010

### Reference
Olsen SR, Bhandawat V, Wilson RI (2010). Divisive normalization in olfactory population codes. Neuron 66(2), 287-299. DOI 10.1016/j.neuron.2010.04.009. PMCID PMC2866644 (author manuscript). Note: the candidate list gave the venue as Nature; it is Neuron.

### Read
Full text, in part. I read the whole author manuscript as rendered on the PMC article page: abstract, introduction, all results sections, discussion, experimental procedures (including fitted parameter values and the modeling methods), figure legends, and the start of the references. I checked the structure of Equation 5 in the page's MathML. Not read: the Supplemental Information (Supplemental Table 1, Figures S1 to S8, Supplemental Experimental Procedures with stimulus details and the alternative subtractive models), which is behind a browser check on PMC. The figures were not viewed.

### Paper says
- Design. "Private" odors drive only one ORN type; a "public" odor (pentyl acetate) drives many ORN types but not the recorded glomerulus. Mixing them varies direct and lateral input independently (Introduction; Fig. 1A). Private odors were picked from Hallem and Carlson 2006 and checked by recording other ORN types and receptor mutants (Results, first section; Fig. S1, not read).
- Intra-glomerular transformation. For three of four glomeruli the PN-versus-ORN curve was nearly the same: weak ORN inputs boosted, strong inputs saturated. The fourth (DM1) was shallower and became typical with GABA antagonists (5 µM picrotoxin plus 10 µM CGP54626); the antagonists did not change VM7 (Results, "A uniform intra-glomerular transformation"; Fig. 1B).
- Equation 1: PN = Rmax * ORN^1.5 / (ORN^1.5 + sigma^1.5). PN and ORN are the odor-evoked rates of one PN and one presynaptic ORN. The saturation reflects short-term depression at ORN-PN synapses and the PN relative refractory period, citing Kazama and Wilson 2008 (Results; Equation 1).
- Fitted values: Rmax = 170, 167, 163 and 144, sigma = 16.3, 11.8, 12.4 and 44.8, for DM4, DL5, VM7 and DM1. The exponent 1.5 was chosen by scanning 1 to 2 in steps of 0.1 (best 1.5 for DL5, 1.6 for VM7). Equation 1 fits better than the logarithmic function of earlier papers (Experimental Procedures, "Fitting input-output functions").
- Lateral interactions are inhibitory. Pentyl acetate suppressed VM7 PN responses to 2-butanone more at higher concentration; GABA antagonists blocked this. DL5 (private odor trans-2-hexenal) was suppressed less than VM7, so glomeruli differ in sensitivity (Results, "Lateral interactions are inhibitory"; Fig. 2).
- Input gain, not response gain. Equation 2 (input gain): PN = Rmax * ORN^1.5 / (ORN^1.5 + s^1.5 + sigma^1.5). Equation 3 (response gain): PN = Rmax * ORN^1.5 / (ORN^1.5 + sigma^1.5) / (s^1.5 + 1). With Rmax and sigma fixed, Equation 2 fit better for both VM7 and DL5, because weak private-odor responses were suppressed proportionally more than strong ones. It also beat two subtractive models (Results, "Lateral inhibition normalizes input"; Fig. 3C to G).
- The suppression factor s grows linearly with antennal LFP, which itself scales linearly with total ORN activity: s = m * LFP (Equation 4), with m = 10.63 for VM7 and 4.19 for DL5. Sublinear fits did not predict novel odors well (Results, "Lateral inhibition scales with total ORN activity"; Fig. 3H; Experimental Procedures).
- Driving a single other ORN type to about 100 spikes/s (DM4, DL5 or DM1) gave only weak suppression of VM7 PNs. The authors conclude that each inter-glomerular inhibitory connection is weak and many glomeruli must be active to give measurable inhibition (Results, same section; data not shown).
- Prediction. With only two inputs (cognate ORN rate and LFP), Equation 2 predicted PN responses to novel odors with r^2 = 0.95 for VM7 and r^2 = 0.88 for DL5 (Fig. 4C, D legends; the text says "87% of the variance" for DL5) (Results, "Predicting PN responses to novel odors").
- Population model. Input was the Hallem and Carlson 2006 data, described here as 176 olfactory stimuli and 24 ORN types. The first principal component explains 49% of the variance and is essentially a proxy for stimulus intensity; pairwise ORN correlations are high and population response magnitudes vary widely (Results, "Gain control reformats population codes"; Fig. 5A1 to C1). Color scale maxima: 290 spikes/s for ORNs, 165 for PNs (Fig. 5A legend).
- For the simulation, total ORN activity was expressed via Equation 5, LFP = (sum over the 24 ORN types of r_i) / 190, with units printed as "mV·sec^2/spikes", so s = m * (sum r_i) / 190 (Equation 6). All glomeruli used Rmax = 165 spikes/s, sigma = 12 spikes/s and m = 10.63 (input gain); response gain used m = 0.164. Negative ORN responses (below baseline) gave PN response 0 (Experimental Procedures, "Simulating PN responses").
- Effects on correlations. Mean pairwise correlation between glomeruli: 0.35 for ORNs, 0.41 after Equation 1 alone, 0.09 with input gain control, 0.15 with response gain control (Fig. 5B legend). Equation 1 alone leaves the spread of population magnitudes broad; input gain control makes magnitudes more equal. Shuffling odor labels before computing s removes both effects, so decorrelation needs inhibition that grows with total input (Results; Fig. 5).
- Discrimination. 176 non-negative perceptrons, each trained to respond to one stimulus, with noise drawn from PN data: performance rose from raw ORN input, to Equation 1, to input gain control; response gain control was worse than input gain control (Results, "Input gain control promotes selective discrimination"; Fig. 6). For 19 odors at three concentrations (low and medium are 100-fold and 10,000-fold dilutions of high), concentration-invariant classification was also best with input gain control (Results; Fig. 7; Experimental Procedures).
- Dynamics. More public odor made PN responses more transient (peak-to-mean ratio up), mainly when the private odor was weak; stronger public odor gave a faster LFP rise (Results, "Increasing total activity makes responses more transient"; Fig. 8).
- Discussion points. The saturating step is intrinsic to each glomerulus and the normalization step comes from lateral inhibition. Normalization decorrelates neurons, but the intra-glomerular step tends to correlate them, which reconciles this with Bhandawat et al. 2007's finding of little decorrelation (also their narrower intensity range). Good fits need no specific connectivity: all-to-all uniform weights work, and sparser connectivity also works because ORN types are correlated (Fig. S8, not read); most individual LNs innervate most glomeruli. Presynaptic inhibition acting before the saturating step explains why it gives input gain control (Discussion).
- Stated limitations: only a few glomeruli measured (private odors are rare); no dynamics, because the Hallem and Carlson input is a 500 ms average; the decoders pool all glomeruli, which is unrealistic (Discussion, "Limitations of the model").
- Data size: 1299 ORN measurements, 225 LFP measurements, 591 PN measurements, each a mean of 4 trials. Response = spikes in the 500 ms stimulus minus baseline rate in the preceding 500 ms (Experimental Procedures).

### Mine
- This paper gives a complete, parameterized phenomenological antennal lobe model that a FlyWire model can be checked against: PN_g = 165 * ORN_g^1.5 / (ORN_g^1.5 + 12^1.5 + (10.63 * sum_i ORN_i / 190)^1.5), in spikes/s, with ORN input from Hallem and Carlson 2006. A connectome rate model should reproduce its qualitative signatures: saturating per-glomerulus curves with half-maximum near 12 spikes/s of ORN input, input-gain (rightward) shifts under strong total input, and lower inter-glomerular correlation than the ORN layer (0.35 to about 0.1 in their simulation).
- It also gives a cheap baseline to compare against. If the FlyWire model's PN layer does no better than Equation 2 on these signatures, the extra wiring detail is not buying anything for odor coding.
- The paper's claim that non-specific all-to-all inhibition suffices is testable on FlyWire: compute, for each glomerulus, the total LN-to-ORN-terminal (and LN-to-PN) input weight, and see whether it is roughly uniform or glomerulus specific. Their m differs by a factor of about 2.5 between VM7 and DL5, so some specificity exists.
- Exponent 1.5 means the PN nonlinearity is expansive at low input before saturating. A plain tanh or ReLU on summed synaptic input will not give that shape by itself; a rate model may need a nonlinearity of the Naka-Rushton form, or must get it from recurrent LN circuitry. This is an inference.

---

## Paper 6. Wilson 2013 (review)

### Reference
Wilson RI (2013). Early olfactory processing in Drosophila: mechanisms and principles. Annual Review of Neuroscience 36, 217-241. DOI 10.1146/annurev-neuro-062111-150533. PMCID PMC3933953 (author manuscript).

### Read
Full text, all sections of the author manuscript as rendered on the PMC article page (abstract, introduction, both main parts with all subsections, future directions, figure legends). I did not read the literature-cited list in full. Figures were not viewed; the legends were read. This is a review: claims below are the review's summary of other work, and the primary papers are named where the review names them.

### Paper says
ORNs (part 1):
- Each sensillum typically houses two ORNs (some three or four). There are about 50 ORN types, matching roughly the 50 to 60 receptors expressed in antennae and palps (part 1, "Anatomical Organization").
- ORN firing rises with concentration over a dynamic range of about two orders of magnitude in concentration; higher concentration recruits more ORN types and broadens tuning (part 1, "Phenomenology", citing Hallem and Carlson 2006).
- ORN responses peak quickly, relax to a tonic level, and are often suppressed below spontaneous rate after odor offset; dynamics depend on ORN type, ligand and concentration (same section).
- ORN types are functionally generic apart from the receptor they express: swapping receptors swaps odor tuning, dynamics and spontaneous rate (part 1, "Diverse Receptors, Generic Cells"). Inhibitory odor responses reflect inverse agonism; most odors inhibit at least one ORN type and excite others (part 1, "Spontaneous Transduction").
- Transduction is slower than natural odor fluctuations; responses are strongly attenuated above 1 to 10 Hz, with the cutoff depending on odor and receptor (part 1, "Transduction Speed", citing Nagel and Wilson 2011). Drosophila ORN responses can peak in 30 ms and terminate in 200 ms (part 1, "Comparisons with Vertebrates").
- ORN spike rate depends on both the level and the rate of change of transduction, so ORNs encode concentration and its rate of change (part 1, "From Transduction to Spiking").
- On average an ORN fires 8 spikes/s without odor; with 1,200 ORNs per antenna the brain receives about 20,000 ORN spikes/s at rest (part 1, "Some Fundamental Principles").
- ORN odor selectivity is correlated across types: a stimulus that drives one type strongly tends to drive many (same section).

Antennal lobe (part 2):
- LNs lack axons and release GABA from their dendrites; PNs also release transmitter from their dendrites. Sister PNs in a glomerulus have highly correlated activity (part 2, "Anatomical Organization").
- How PN responses differ from ORN responses: lower trial-to-trial variability; earlier peak and faster decay; broader tuning; a sublinear ORN-to-PN relation; suppression by activity in other glomeruli (part 2, "Phenomenology").
- Convergence. Each receptor is expressed in about 10 to about 100 ORNs per antenna or palp; most ORNs project bilaterally; each PN receives input from all ORN axons entering its glomerulus (part 2, "Convergence", citing Kazama and Wilson 2009).
- ORN-to-PN synapse. Each ORN spike gives a 5 to 7 mV unitary event in a PN; each ORN axon forms several dozen release sites onto each PN with high release probability; the synapse is cholinergic (nicotinic) and shows strong short-term depression (part 2, "Olfactory Receptor Neuron Synapses", citing Kazama and Wilson 2008). Depression explains transience, the sublinear ORN-PN relation and most of the broad PN tuning; the sublinearity persists under GABA antagonists (same section).
- ORNs release about 40% more transmitter per spike from the ipsilateral than the contralateral axon branch, which supports odor lateralization (same section, citing Gaudry et al. 2013).
- About three synchronous unitary ORN inputs drive a PN from rest to threshold in a passive model. PN spontaneous spiking comes mainly from ORN spontaneous input. Almost all PNs are cholinergic and also excite sister PNs and LNs inside the lobe (part 2, "Projection Neurons").
- Lateral inhibition is mainly presynaptic on ORN terminals. PNs also receive GABA inhibition, but paired LN-PN recordings show only weak, slow effects with no clear unitary connections, suggesting volume transmission; LN-LN inhibitory connections are also weak and slow (part 2, "Targets of Lateral Inhibition").
- Selectivity of inhibition is unresolved. Evidence for odor-specific spatial patterns of GABA release (Ng et al. 2002) versus global inhibition predicted by total ORN activity (Olsen et al. 2010). Most LNs innervate most or all glomeruli; LNs innervating fewer than half of all glomeruli are 11% of LNs (Chou et al. 2010). Sensitivity to inhibition differs by glomerulus (part 2, "Selectivity of Lateral Inhibition"; Fig. 3).
- Inhibition raises the ORN rate needed to saturate PNs, makes PN responses more transient (inhibition is multisynaptic and arrives later), and may coordinate oscillations, which are weak in Drosophila (part 2, "Functional Consequences").
- Lateral excitation comes from cholinergic excitatory LNs (eLNs) that couple to PNs through gap junctions (electrical synapses), not through acetylcholine release onto PNs. A gap-junction mutation abolishes odor-evoked lateral excitation. Lateral excitation lags direct ORN excitation by less than 2 ms. eLNs receive cholinergic input from ORNs and PNs and can also recruit GABAergic LNs, so their net effect depends on glomerulus and odor. Some LNs are glutamatergic, with unclear role (part 2, "Lateral Excitation", citing Yaksi and Wilson 2010, Huang et al. 2010, Shang et al. 2007).
- Most odor-evoked ORN rates are below 50 spikes/s, against a maximum of about 300 spikes/s (part 2, "Some Fundamental Principles", citing Hallem and Carlson 2006).
- Glomeruli differ: ORN number per glomerulus varies by a factor of about four and LN number by about five (part 2, "Key Open Questions").
- Plasticity and state: chronic CO2 increases GABAergic LN innervation of the CO2 glomerulus; hunger increases ORN release via insulin and neuropeptide signaling (part 2, "Long-Term Plasticity").

### Mine
- Three distinct synapse types must be represented for a faithful AL model: ORN-to-PN cholinergic chemical synapses with depression; GABAergic LN-to-ORN-terminal presynaptic inhibition (plus weak LN-to-PN and LN-to-LN); and eLN-to-PN electrical coupling. FlyWire W.npz contains chemical synapses only, so eLN gap junctions are absent from the wiring. Any lateral excitation in a FlyWire rate model will come from cholinergic LN chemical synapses, which the review says do not act on PNs through acetylcholine. This is a known mismatch to flag.
- Sign assignment by transmitter in W.npz: glutamatergic LNs would be treated with some sign by the project's convention; the review says their synaptic action is unknown. The model's results for glutamatergic LNs should be treated as an assumption.
- A spontaneous ORN rate near 8 spikes/s and peak near 300 spikes/s set the input scale; most odor drive is below 50 spikes/s, which is the regime where the PN nonlinearity matters most.
- Volume transmission for LN-to-PN means synapse counts may underestimate or misrepresent LN effects on PNs. LN-to-ORN synapses should be counted separately in FlyWire.

---

## Paper 7. Kazama and Wilson 2008

### Reference
Kazama H, Wilson RI (2008). Homeostatic matching and nonlinear amplification at identified central synapses. Neuron 58(3), 401-413. DOI 10.1016/j.neuron.2008.02.030. PMCID PMC2429849 (author manuscript).

### Read
Full text, in part. I read the whole author manuscript as rendered on the PMC article page: summary, introduction, all results sections, discussion, experimental procedures and figure legends. Not read: the Supplemental Experimental Procedures and Supplemental Figures S1 to S7 (supplement PDF behind a browser check), and the reference list. Figures were not viewed.

### Paper says
- PNs receive a fast monosynaptic EPSC from ORNs and a slow lateral component, presumably via cholinergic LNs. Lateral onset is about 1.5 ms later than direct (p < 10^-4), consistent with a disynaptic path; at the peak of the fast component, the slow component averages only about 1% of its size. Both are blocked by the nicotinic antagonist mecamylamine (50 µM) (Results, "Direct and lateral excitatory inputs to PNs"; Fig. 1).
- A single ORN axon spike gives a unitary EPSC of 29.0 ± 2.6 pA (n = 45) and a unitary EPSP of 6.19 ± 0.45 mV (n = 23) in antennal PNs. Ipsilateral and contralateral antennal nerve stimulation give equal unitary EPSCs (Results, "A single ORN spike has a large and reliable impact"; Fig. 2).
- Spontaneous ORN rates quoted: DM4 ORNs about 4 spikes/s; VM2 ORNs about 7 spikes/s (Results; unpublished observations of R.I.W.).
- Size matching. Unitary EPSC amplitude differs by glomerulus (larger in DL5 and DM4 than in DM6 and VM2; p < 10^-6) and correlates with glomerular volume (r = 0.75), while unitary EPSP amplitude is the same across glomeruli (p > 0.43). Lowering PN input resistance by Kir2.1 overexpression increased unitary EPSCs, so synaptic current is homeostatically matched to PN input resistance (Results, "Synaptic current is matched"; Figs. 3, 4).
- Quantal parameters (DL5 and DM4, multiple-probability fluctuation analysis): N = 51.4 ± 7.8 release sites per ORN axon onto one PN, q = 1.05 ± 0.11 pA, p = 0.79 ± 0.02 (Fig. 5C). Release probability is uniform across glomeruli; the number of release sites N is larger in large glomeruli (Figs. 6, 7). The Discussion states more than 25 release sites per axon for a large glomerulus and release probability "near 0.75" (Discussion, first paragraph).
- Glomerular volume correlates linearly with the number of ORNs presynaptic to the glomerulus, across 12 glomeruli (Discussion, "Size matching"; Fig. S7, not read).
- Short-term depression. PN firing driven by somatic current does not decline over 500 ms (104.2% of initial rate, n = 8), so PN transience is not intrinsic. Trains mimicking ORN spiking depress ORN-PN synapses: about 40% depression at a 7 Hz basal rate, and strong depression at all frequencies above about 50 spikes/s. The change in 1/CV^2 tracks the depression, pointing to a presynaptic origin (Results, "Short-term depression"; Fig. 8; Discussion).
- Total synaptic charge over the first 100 ms or 500 ms of a train grows sublinearly with stimulus frequency, with a shape similar to the in vivo PN-versus-ORN odor response curve. Depression can thus contribute to the nonlinear amplification of weak ORN inputs (Results, "Short-term synaptic depression produces a nonlinear transformation"; Fig. 9).
- Odors that evoke under 20 spikes/s in ORNs can evoke over 100 spikes/s in PNs. ORN-PN synapses are highly reliable (CV 0.16). Odors can drive sustained ORN rates well above 200 spikes/s (Discussion).
- The PN firing rate grows sublinearly with synaptic current because of the relative refractory period (Discussion; data not shown). Lateral excitation and intrinsic properties may also broaden PN tuning (Discussion).

### Mine
- In FlyWire terms, ORN-to-uniglomerular-PN synapse counts per connection should be large (the paper estimates about 50 release sites per axon per PN in large glomeruli). If FlyWire synapse counts per ORN-PN pair scale with glomerulus size, that is consistent with this paper's N scaling; whether one FlyWire synapse corresponds to one release site is not established here.
- Because uEPSPs are equal across glomeruli while synapse number scales with glomerulus size, using raw synapse counts as weights would overstate drive in large glomeruli unless PN input resistance (size) is also modeled. A rate model may need per-PN input normalization (for example dividing incoming weight by total input synapses or by dendrite size). This is my inference and would need testing.
- Depression is the main source of PN saturation and transience. A static rate model can mimic the steady-state effect with a saturating input-output function on the ORN-to-PN pathway (like the Olsen 2010 Naka-Rushton form); a dynamic model would need a depression variable per ORN-PN pathway.

---

## Paper 8. Yaksi and Wilson 2010

### Reference
Yaksi E, Wilson RI (2010). Electrical coupling between olfactory glomeruli. Neuron 67(6), 1034-1047. DOI 10.1016/j.neuron.2010.08.041. PMCID PMC2954501 (author manuscript). The PMC page notes a published correction (Neuron volume 68, page 801), which I did not read.

### Read
Full text, in part. I read the whole author manuscript as rendered on the PMC article page: abstract, introduction, all results sections, discussion, experimental procedures and figure legends. Not read: Supplemental Figures S1 to S5 (supplement PDF behind a browser check), the reference list, and the correction notice. Figures were not viewed.

### Paper says
- Optogenetic activation of krasavietz-Gal4 LNs (a mix of GABA-positive and GABA-negative LNs) gives PNs fast excitation plus slow inhibition. Blocking chemical transmission with Cd2+ (100 µM) removes the slow inhibition and leaves (and increases) the fast excitation (Results, first section; Fig. 1).
- Dual recordings: 74 krasavietz LN-PN pairs; 37 excitatory, 17 inhibitory, the rest unconnected. Excitatory LNs (eLNs) have ventrolateral somata, spontaneous IPSPs and small attenuated spikes; every LN with these properties excited the paired PN, implying each eLN connects to most or all PNs (Results, "Identifying eLNs"; Fig. 2).
- eLNs are depolarized by all odors tested, are broadly tuned, sensitive to weak ORN input, and their responses barely grow with total ORN activity. Odor-evoked lateral excitation in deafferented PNs (VC1, VC2, DM1) has the same broad, saturating profile (Results; Fig. 3).
- eLN-to-PN connections transmit both depolarizing and hyperpolarizing steps, are not reduced by Cd2+ or mecamylamine, and are abolished by the shakB2 gap-junction mutation, so they are electrical. Depolarization passes better than hyperpolarization. Whether there is a small cholinergic component is unresolved (alpha-bungarotoxin slightly reduced coupling) (Results, "eLNs make electrical synapses onto PNs"; Fig. 4A to C; Discussion).
- PN-to-eLN connections are mixed chemical (cholinergic) and electrical; every PN tested excited the paired eLN, suggesting all PNs converge onto each eLN (Results; Fig. 4D to F; Discussion).
- eLN-to-iLN (GABAergic LN) connections are mainly cholinergic chemical synapses with a smaller electrical component, and are stronger than eLN-to-PN connections; shakB2 abolishes them entirely, suggesting the electrical component is needed for the chemical one to develop. iLN-to-eLN connections are heterogeneous, some GABAergic (Results, "eLNs make mixed synapses onto iLNs"; Fig. 5; Discussion).
- Sister PNs in DA1 (seven PNs) are reciprocally coupled by mixed chemical-electrical synapses, which shakB2 abolishes (Results; Fig. 6).
- shakB2 abolishes odor-evoked lateral excitation in VC1, VC2 and DM1 PNs; weak lateral inhibition remains. DM1 normally receives unusually small lateral excitation, interpreted as weaker electrical coupling to the eLN network (Results, "Genetic elimination of odor-evoked lateral excitation"; Fig. 7).
- In intact circuits, shakB2 reduced VC1 PN odor responses (VC1 has one PN), except for a private odor with antennae removed; reduced DA1 responses to cis-vaccenyl acetate (loss of PN-PN amplification); and increased some VC2 responses while reducing the effect of GABA antagonists, consistent with eLNs helping recruit GABAergic inhibition. DM1 responses were unchanged (Results; Figs. 8, 9, S5).
- Proposal: with weak odors eLN excitation of PNs promotes sensitivity; with strong odors eLN drive onto iLNs, together with PN drive, helps recruit inhibitory gain control (Abstract; Discussion).
- Methods details: the olfactometer dilutes the odor vial headspace a further about 10-fold in clean air before it reaches the fly, "as described previously (Bhandawat et al., 2007)". Odors were 500 ms pulses every 45 s, 6 trials per odor per cell (Experimental Procedures, "Olfactory stimulation"). PNs were identified by small spikes (< 12 mV), iLNs by large spikes (> 25 mV) and no IPSPs (Experimental Procedures, "Dual whole-cell recordings").

### Mine
- Gap junctions are absent from FlyWire chemical synapse data, so the eLN-to-PN excitation path and PN-PN sister coupling are not in W.npz. In a FlyWire rate model, lateral excitation onto PNs will be missing or will come from the wrong route (cholinergic LN chemical synapses onto PNs, which this paper says are not the main mechanism). Expected consequence: the model PN will not respond when its own ORNs are silent (no y-intercept above zero as in Bhandawat 2007 Fig. 6). This is a predicted failure mode to check, not a result.
- The eLN-to-iLN cholinergic chemical synapses should be in FlyWire. So the model can capture the "eLNs recruit inhibition" part but not the "eLNs excite PNs" part.
- The 10-fold olfactometer dilution, if it applies to Bhandawat et al. 2007, would reconcile that paper's 1:100 (vial) with its "1:1,000" (effective) wording. This is my reading of two papers from the same lab, not a statement in either.

---

## Paper 9. Nagel and Wilson 2011

### Reference
Nagel KI, Wilson RI (2011). Biophysical mechanisms underlying olfactory receptor neuron dynamics. Nature Neuroscience 14(2), 208-216. DOI 10.1038/nn.2725. PMCID PMC3030680 (author manuscript, open access in Europe PMC).

### Read
Full text, in part. From the Europe PMC full-text XML I read the introduction, all results sections, the discussion, the online methods, and the last part of the reference list; for the eight figure legends I read only the first few sentences of each. Not read: the Supplementary Figures 1 to 7 (not in the XML) and the rest of the figure legends. Figures were not viewed.

### Paper says
- ORN spike responses to an odor pulse have odor- and receptor-dependent time courses: onset transients with offset inhibition, tonic responses, multi-phase responses, or inhibition during the odor followed by firing after offset (Results, first section; Fig. 1).
- Method: in maxillary palp sensilla (six ORN types in three sensillum types), the sensillum local field potential (LFP) serves as a proxy for transduction current; TTX abolishes spikes but leaves the LFP time course unchanged. Single-ORN LFPs were obtained by receptor mutants or genetic ablation of the partner ORN (Results, "Measuring transduction and spiking"; Fig. 2).
- Odor-to-LFP (transduction) is a monophasic low-pass filter. In the example (pb1A, 2-butanone) its half-width is 105 ms, it tracks fluctuations up to about 6 Hz (20 dB attenuation), latency is under 10 ms, and it predicts the LFP with correlation 0.94. Filter width and polarity depend on both odor and receptor (Results, "Dynamics of transduction and spike generation"; Figs. 3b to d, 4a, b).
- LFP-to-spike-rate is a biphasic, differentiating filter that is similar across odors and receptors, predicting spike rate with correlation 0.97. It explains onset transients, offset inhibition, and rebound firing after inhibitory odors. Its magnitude shrinks for larger LFP fluctuations (adaptive rescaling). The output nonlinearity is rectification near zero and saturation at high rates (Results; Figs. 3e to g, 4c, d).
- Knocking down the single Na+ channel gene (DmNav) in ORNs lowered firing and made spiking more transient and the spike filter more purely differentiating, without changing transduction dynamics (Results, "Genetic manipulation"; Fig. 5).
- Transduction onset is faster than offset. A kinetic binding-activation scheme (R to OR to OR*) explains this: onset rate grows with concentration, offset rate barely does, which the data confirm for two odors (Results, "A kinetic model"; Fig. 6a, b).
- Adaptation: strong, long pulses cause a slow decline in LFP and an overshoot after offset; it persists in TTX. Adaptation shifts the concentration-response curve rightward and slows onset, and is overcome by high test concentrations (Results, "Adaptation slows response kinetics"; Fig. 6c to f).
- Two receptors in one ORN cross-adapt, so adaptation is not intrinsic to a receptor. An inhibitory response de-adapts the cell (larger, faster excitatory test responses), so adaptation is induced by transduction channel opening and likely uses a diffusible negative feedback signal, possibly calcium (Results, "Adaptation is not intrinsic" and "Adaptation is induced as a consequence of transduction"; Fig. 7; Discussion).
- ORNs ectopically expressing Or47b had higher spontaneous rates (36.4 ± 17.9 versus 12.8 ± 2.6 spikes/s) and smaller initial responses to 2-butanone (11.0 ± 5.2 versus 20.3 ± 2.5 mV), consistent with high basal transduction producing a more adapted state (Results).
- Natural plumes (wind speeds 0.11 to 0.39 m/s): transduction low-pass filters plume fluctuations with a cutoff that depends on the odor-receptor pair. Under brief discrete encounters, LFP event shape is similar for small and large events (slow adaptation not strongly engaged). Spike generation gives disproportionately large spike rates for small LFP events, peaks before the LFP, and adds high-frequency power (Results, "Responses to natural odor plumes"; Fig. 8).
- The fastest responses peak in under 30 ms and terminate in under 200 ms, versus about 400 ms to peak and about 1000 ms to end in frog ORNs (Discussion).
- Stimulus caveat: the odor delivery device gives effective concentrations "substantially lower" than conventional devices at the same nominal dilution (Online Methods, "Odor Delivery").

### Mine
- For a FlyWire model with time dynamics, a reasonable ORN front end is a two-stage model: a receptor- and odor-specific low-pass transduction stage (time constant of order 100 ms, faster onset than offset), then a shared differentiating spike stage with rectification. For a static rate model, these dynamics are averaged out, and 500 ms mean rates such as the Hallem and Carlson 2006 data (described as 500 ms averages by Olsen et al. 2010, Discussion) are the right input.
- ORN-level adaptation (rightward shift of the dose-response curve) is a second gain control acting before the antennal lobe. It is not in the connectome and would have to be added by hand if the model is tested on long or repeated stimuli.

---

## Paper 10 (not read). Hallem and Carlson 2006

### Reference
Hallem EA, Carlson JR (2006). Coding of odors by a receptor repertoire. Cell 125(1), 143-160. DOI 10.1016/j.cell.2006.01.050. PMID 16615896. Citation details confirmed by Europe PMC search and by the reference lists of DoOR 2.0, Bhandawat et al. 2007 and Olsen and Wilson 2008.

### Read
Not read. The article is not in PMC or Europe PMC full text. The Elsevier metadata API reports it as open archive, but cell.com and sciencedirect.com return HTTP 403 (browser challenge) to scripted downloads, the Semantic Scholar open-access link points to the same cell.com PDF, Unpaywall requires a personal e-mail address (not used), and three web searches found no other copy.

### Paper says
Nothing recorded here, because I did not read it. What other papers I read say about it is in their own entries: it is the source of 24 receptors' responses, used as model input by Olsen et al. 2010 (176 stimuli by 24 ORN types, maximum 290 spikes/s on their color scale) and re-analyzed by Bhandawat et al. 2007 (24 ORN types and 110 odors). Its data are in DoOR.data as the `Hallem.2006.EN` columns.

### Mine
- The receptor-by-odor matrix is usable without the paper through DoOR.data, but the paper's methods (exact stimulus, response window, spontaneous-rate handling) should be read before the numbers are relied on. Ask the project lead whether a manual download through a browser is possible.

---

## Search log (in order, as typed)

Europe PMC REST search (https://www.ebi.ac.uk/europepmc/webservices/rest/search?...&format=json&resultType=core):
1. `TITLE:"Coding of odors by a receptor repertoire"`: found Hallem and Carlson 2006 (no PMCID, not open access).
2. `TITLE:"molecular basis of odor coding in the Drosophila antenna"`: found Hallem, Ho and Carlson 2004 (no PMCID).
3. `TITLE:"DoOR 2.0"`: found Münch and Galizia 2016 (PMC4766438), its bioRxiv preprint (10.1101/027920), and an unrelated bacterial operon database with the same name (not relevant).
4. `TITLE:"Divisive normalization in olfactory population codes"`: found Olsen et al. 2010, Neuron (PMC2866644).
5. `TITLE:"Sensory processing in the Drosophila antennal lobe increases reliability and separability"`: found Bhandawat et al. 2007 (PMC2838615).
6. `TITLE:"Early olfactory processing in Drosophila"`: found Wilson 2013 (PMC3933953) and Wang 2012, "Presynaptic modulation of early olfactory processing in Drosophila" (not read).
7. `TITLE:"Lateral presynaptic inhibition mediates gain control"`: found Olsen and Wilson 2008 (PMC2824883).

Access attempts for the two Hallem papers:
8. DOI resolution (doi.org) for both: resolved to linkinghub.elsevier.com.
9. cell.com PDF and full-text URLs, sciencedirect.com pdfft: HTTP 403 (browser challenge).
10. api.elsevier.com article endpoint for Hallem 2006: metadata only, marks it open archive.
11. Semantic Scholar API (`/graph/v1/paper/DOI:...?fields=...openAccessPdf`): both papers point to cell.com PDFs (403).
12. Unpaywall API: refused without a personal e-mail; not pursued.

Web searches (WebSearch tool, standard mode):
13. `Hallem Carlson 2006 "Coding of odors by a receptor repertoire" pdf`: found a faculty.fiu.edu PDF that is the 2004 paper (used for Paper 2); no 2006 full text.
14. `"Coding of Odors by a Receptor Repertoire" Hallem Cell 125 143 filetype:pdf`: nothing new.
15. `Hallem Carlson receptor repertoire 2006 Cell pdf site:edu`: nothing new.

DoOR data access:
16. api.github.com/repos/Dahaniel/DoOR.data and `gh api`: HTTP 403 (GitHub access not enabled for this session).
17. https://cran.r-project.org/package=DoOR.data and the CRAN archive directory: HTTP 404.
18. https://raw.githubusercontent.com/Dahaniel/DoOR.data/master/DESCRIPTION: HTTP 200.
19. https://codeload.github.com/Dahaniel/DoOR.data/tar.gz/master: HTTP 200, full package (used).
20. raw.githubusercontent.com single CSVs under Dahaniel/ and ropensci/: HTTP 200.

Supplements: Europe PMC `/supplementaryFiles` for PMC2838615 and PMC2866644 returned "not open access"; PMC supplement PDFs are behind a browser check (not bypassed).

Europe PMC REST search, second round:
21. `TITLE:"Molecular, anatomical, and functional organization of the Drosophila olfactory system"`: Couto et al. 2005 (no PMCID; not read).
22. `TITLE:"Homeostatic matching and nonlinear amplification at identified central synapses"`: Kazama and Wilson 2008 (PMC2429849; read).
23. `TITLE:"Biophysical mechanisms underlying olfactory receptor neuron dynamics"`: Nagel and Wilson 2011 (PMC3030680; read).
24. `TITLE:"Excitatory interactions between olfactory processing channels in the Drosophila antennal lobe"`: Olsen et al. 2007 (PMC2048819; not read).
25. `TITLE:"Excitatory local circuits and their implications for olfactory processing in the fly antennal lobe"`: Shang et al. 2007 (PMC2866183; not read).
26. `TITLE:"Electrical coupling between olfactory glomeruli"`: Yaksi and Wilson 2010 (PMC2954501; read).
27. `TITLE:"Generating sparse and selective third-order responses in the olfactory system of the fly"`: Luo, Axel and Abbott 2010 (PMC2890779; not read).

Web search, last:
28. `"Hallem" "Carlson" "Coding of Odors by a Receptor Repertoire" Cell 2006 full text pdf download`: found www.bio.fsu.edu/~dfadool/Carlson7.pdf, which on download is Su, Menuz and Carlson 2009, "Olfactory perception: receptors, cells, and circuits", Cell review (DOI 10.1016/j.cell.2009.09.015), not the 2006 paper. No 2006 full text.

## Candidates not read, and why
- Hallem and Carlson 2006, Cell: full text not reachable from this machine (see Paper 10). High priority for a manual download.
- Couto, Alenius and Dickson 2005, Current Biology (receptor-to-glomerulus map): not open access in Europe PMC; not attempted further. DoOR 2.0 Table 1 and door_mappings.csv cover the map for modeling purposes.
- Fishilevich and Vosshall 2005, Current Biology (map): not searched for full text; same reason.
- Olsen, Bhandawat and Wilson 2007, Neuron (lateral excitation): author manuscript available (PMC2048819); not read for time. Its main mechanism is updated by Yaksi and Wilson 2010, which I read.
- Shang et al. 2007, Cell (excitatory LNs): author manuscript available (PMC2866183); not read for time. Its cholinergic-transmission proposal is contested by Yaksi and Wilson 2010.
- Luo, Axel and Abbott 2010, PNAS (model of PN to KC coding with AL normalization): available (PMC2890779); not read; belongs to the models cluster.
- Su, Menuz and Carlson 2009, Cell review: downloaded by accident of search (see query 28) but not read.
- Root et al. 2008 (GABAB presynaptic inhibition), Silbering and Galizia 2007 (mixture suppression), Asahina et al. 2009, Wilson, Turner and Laurent 2004 (Science), Wilson and Laurent 2005, Kazama and Wilson 2009 (sister PNs), Schlief and Wilson 2007 (DA1), Silbering et al. 2011 (IR glomeruli), Galizia et al. 2010 (DoOR 1.0), Grabe et al. 2015 (AL atlas), Chou et al. 2010 (LN diversity), Wang 2012 (review): cited by the papers I read; not searched or read for time.
- Clusters not searched by me: concentration-invariance and mixture coding beyond the papers above, temporal coding and oscillations, and the IR and pheromone subsystems in detail.
