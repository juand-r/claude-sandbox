# Mushroom body: Kenyon cell coding, APL inhibition and learning

Cluster notes for the olfaction literature study. Each entry separates what the paper says from my own inferences ("Mine"). Locations refer to sections, figures and pages of the copy I read. Each entry's "Read" line says exactly how that paper was obtained and how much of it I read. Sources were, depending on the paper, the PMC article page converted from HTML, the JATS XML from NCBI E-utilities, a publisher PDF, or a fetch tool that returns an account of a page rather than its text. Figure images were not viewed for any paper; numbers that exist only inside figure panels are therefore not reported. The reading status of every paper is tabulated near the end of this file.

---

## 1. Lin, Bygrave, de Calignon, Lee and Miesenböck 2014

### Reference
Lin AC, Bygrave AM, de Calignon A, Lee T, Miesenböck G (2014). Sparse, decorrelated odor coding in the mushroom body enhances learned odor discrimination. Nature Neuroscience 17(4):559-568. DOI 10.1038/nn.3660. PMC4000970 (author manuscript).

### Read
Full text, all sections (summary, introduction, results, discussion, online methods, supplementary figure legends). The figure images and the supplementary PDF itself were not viewed, so values shown only in figure panels are not available to me.

### Paper says
- Background (Introduction): PNs code odors broadly. In locust and Drosophila only about 5-10% of KCs respond to a given odor, and responding KCs fire only a few spikes.
- Blocking KC synaptic output (shits1 at 32 °C, driver mb247-LexA; or acute TeTx with OK107-GAL4 plus tubP-GAL80ts) greatly increases odor-evoked Ca2+ in KC axons (alpha lobe). PN responses in the calyx do not increase, so the feedback acts within the mushroom body (Results, "Feedback inhibition of Kenyon cell responses", Fig. 1).
- Feedback is all-to-all: blocking all KCs raises responses in every lobe. Blocking only alpha/beta KCs gives a small rise in the alpha lobe only; blocking only alpha'/beta' or only gamma KCs has no effect. The class sizes are about 1/2 (alpha/beta), 1/6 (alpha'/beta') and 1/3 (gamma) of all KCs (Results, "Feedback is from all Kenyon cells to all Kenyon cells", Fig. 2).
- KCs drive APL: dTRPA1 activation of KCs raises Ca2+ and vesicle release (synapto-pHluorin) in APL processes in the vertical lobes; blocking KC output abolishes the odor response of APL (Fig. 3). The data do not tell whether the KC to APL connection is direct.
- APL inhibits KCs: with an intersectional APL-only driver (NP2631-GAL4 with GH146-Flp and tubP-FRT-GAL80-FRT), dTRPA1 activation of APL almost abolishes KC odor responses; shits1 or TeTx in APL greatly increases them (Fig. 4, Supplementary Fig. 3). One APL neuron per hemisphere innervates calyx, peduncle and lobes.
- Sparseness and decorrelation: blocking KC or APL output lowers population sparseness and raises inter-odor correlations of KC soma activity maps, for a panel of 7 odors (ethyl acetate, 3-octanol, butyl acetate, isoamyl acetate, ethyl butyrate, 2-pentanol, 4-methylcyclohexanol) (Fig. 5c-e). Values are given only in the figure.
- Effect depends on input breadth: blocking APL raises KC responses and lowers sparseness for the broad-input IA:EB mixtures much more than for the narrow-input delta-decalactone (Fig. 6). Model PN input totals were 937 (delta-DL), 1,238 (IA) and 1,310 (EB) spikes/s; ORN totals across 24 ORN types were 286, 2,030 and 1,860 spikes/s (Results, "Inhibition enables learned discrimination of similar odors").
- Behaviour: single-fly chamber, CS+ paired with shock, CS- not presented in training, test 5 min later; 694 flies with stochastic APL labelling. Blocking both APLs impairs discrimination of IA:EB 4:1 vs 1:4 (similar) at 32 °C but not discrimination of IA:EB 4:1 vs delta-DL or OCT vs MCH (dissimilar). Interaction of temperature and APL labelling for the similar pair, P=0.0012; 3-way interaction P=0.009 (Fig. 7, Supplementary Fig. 6). Blocking APL does not impair learning as such at 5 min.
- GAD RNAi in APL has a much smaller effect than shits1 and does not change sparseness; the authors explain earlier reports that GAD knockdown improves learning by this partial effect (Fig. 8, Discussion).
- Discussion: thresholded summation alone gives a narrow, unstable band between silence and indiscriminate firing in models; global inhibition gives robustness. Feedback inhibition is argued to scale with input.
- Methods: a pixel is responsive if its stimulus-period mean exceeds baseline by more than 2 standard deviations of the pre-stimulus intensity. Population sparseness uses the Vinje-Gallant / Treves-Rolls form, SP = [1 - (sum r_i / N)^2 / (sum r_i^2 / N)] / (1 - 1/N), computed on unsegmented pixel maps. Correlation is Pearson correlation of aligned activity maps (Online Methods, "Functional Imaging").

### Mine
- A FlyWire model should include one APL per hemisphere that sums activity of all KCs and inhibits all KCs. Class-specific local loops are not required to reproduce these data. Whether the inhibition should act in the calyx, the lobes or both is not settled by this paper.
- A good functional test of the model: remove APL output and check that (a) KC population activity rises, (b) sparseness falls and inter-odor correlation rises, more for broad-input odors, and (c) a downstream readout loses discrimination of similar mixtures but not dissimilar odors.
- Use the same sparseness formula so model numbers are comparable with imaging work.
- The 5-10% figure in this paper is a background statement citing other work, not their measurement.

---

## 2. Gruntman and Turner 2013

### Reference
Gruntman E, Turner GC (2013). Integration of the olfactory code across dendritic claws of single mushroom body neurons. Nature Neuroscience 16(12):1821-1829. DOI 10.1038/nn.3547. PMC3908930 (author manuscript).

### Read
Full text, all sections (abstract, introduction, results, discussion, methods). The supplementary PDF and figure images were not viewed.

### Paper says
- Background (introduction): 54 glomerular channels, on average three PNs per glomerulus; about 2000 KCs; each claw contacts a single PN bouton; KCs typically have 5 to 7 claws.
- Claw imaging (Results, "Functional imaging of dendritic odor responses", Figs. 1-2): single KCs labelled by MARCM (biased toward alpha'/beta' KCs by heat-shock timing, Methods), 10 odors, n=34 KCs. Claws of one KC often have different tuning: 13/34 KCs had a claw pair with correlation below 0, 25/34 below 0.5, 30/34 below 1 (Fig. 2B). Claws of the same KC were more similar than claws of different KCs, also after excluding odors that drove the soma (Fig. 2C). Most odors activated one or two claws, the range went up to seven; somatic responses usually needed several active claws, and odors activating six or seven claws always gave a somatic response (Fig. 2D).
- Optogenetics (Fig. 3): ChR2 in Mz19 PNs (13 PNs of glomeruli DA1, DC3, VA1d; Methods). Of 80 recorded KCs, 39 had a clear synaptic response and a good fill. Connected via 1, 2, 3 or 5 claws: 17, 14, 6 and 2 KCs. Random convergence with p=0.05 (fraction of PN boutons labelled by Mz19) predicts fewer multi-claw connections than observed, so convergence of these PNs is not random (Fig. 3g).
- Integration (Fig. 4): depolarization plateaus about 30 ms after stimulus onset even though PN firing stays above 100 spikes/s. Summation across claws is linear for 2 claws and sublinear for 3 and 5 claws. No voltage-dependent amplification; somatic current plus synaptic input add linearly at all relative timings (Fig. 4d,e, Supplementary Fig. 5 as described in text).
- Spiking needs several claws (Fig. 5): only 2 of 39 connected KCs spiked reliably (>0.5 spikes/trial), with 3 and 5 connected claws. In a separate search of 191 KCs, 13 reliably spiking cells had 1, 2, 3, 4 and 6 connected claws (n=2, 3, 1, 6, 1). Spike count did not depend on claw number (R2=0.02). The proportion of KCs that spike rises sharply between 3 and 4 strongly activated claws. KCs have 7 claws on average (Supplementary Fig. 3, as stated in text), so more than half of the claws must be strongly active. The requirement is strong but not absolute; 2 of 191 KCs spiked with a single connected claw. Single-claw EPSP amplitudes vary widely (Supplementary Fig. 6, as stated in text).
- Discussion: KCs are called "degenerate decoders" that respond to several related PN patterns. Inhibition was not studied here.

### Mine
- For the FlyWire model: each KC should be a linear (or mildly saturating) sum of its PN inputs followed by a high threshold. A threshold set so that roughly 4 of 7 strongly active inputs are needed matches this paper. FlyWire gives actual claw-level synapse counts, so input weights can be taken from synapse counts rather than set equal.
- The paper finds non-random PN-KC convergence for Mz19 PNs; the FlyWire wiring should be used as is, not replaced by random wiring.
- The plateau at about 30 ms despite sustained PN firing suggests short-term depression or fast inhibition; a rate model may need input adaptation to reproduce transient KC responses. This is my inference, not a claim of the paper.
- 2000 KCs is per hemisphere (the paper's number). FlyWire has 5,177 KCs in total, which is larger than 2 x 2000; the model should use the FlyWire count.

---

## 3. Hige, Aso, Modi, Rubin and Turner 2015 (Neuron)

### Reference
Hige T, Aso Y, Modi MN, Rubin GM, Turner GC (2015). Heterosynaptic plasticity underlies aversive olfactory learning in Drosophila. Neuron 88(5):985-998. DOI 10.1016/j.neuron.2015.11.003. PMC4674068 (author manuscript).

### Read
Full text, all sections (summary, introduction, results, discussion, experimental procedures, data analysis). Supplementary figures were described only through the main text; the supplementary PDF and figure images were not viewed.

### Paper says
- Architecture (Introduction, Fig. 1A): MBON dendrites tile KC axons into 15 non-overlapping compartments; each compartment is innervated by specific DANs.
- Induction protocol (Results, Fig. 1): whole-cell recording from MBON-gamma1pedc while optogenetically activating the single DAN PPL1-gamma1pedc (split-GAL4 MB320C, CsChrimson). One pairing of a 1 s odor with four 1 ms light pulses at 2 Hz, starting 0.2 s after odor onset.
- Effect: CS+ (OCT) spike count fell from 118 +/- 8.3 to 24 +/- 7.4 spikes (mean +/- SEM, n=7); CS- (MCH) fell from 110 +/- 11 to 83 +/- 14. Suppression lasted at least 40 min with little recovery (Fig. 1D-1F and Fig. S4 as described).
- Timing rule: backward pairing, odor starting 0.5 s after the last light pulse, produced no change (Fig. 1G-1J). The order requirement holds at sub-second precision (Discussion).
- Site of change: KC calcium responses did not change in a CS+-specific way; pairing with no light gave the same small drift; KC spike threshold and sustained spike rate were unchanged (Fig. 2, Fig. S7). Voltage-clamp showed a 90 +/- 3.7 % reduction in EPSC charge transfer for CS+, close to the 80 +/- 5.7 % reduction in spiking (Fig. 3).
- Postsynaptic spikes are not needed: LTD occurred with spikes blocked by QX-314, and with spikes suppressed 83 +/- 4.5 % during pairing (Figs. 3, 4).
- Compartment specificity: activating PPL1-gamma2alpha'1 (MB099C) did not change MBON-gamma1pedc; inducing LTD in gamma1pedc did not change MBON-gamma2alpha'1, which shares KC inputs (Fig. 5).
- Different rules per compartment: the 1 s protocol failed in the alpha2 compartment (MBON-alpha2sc with PPL1-alpha'2alpha2), but a 1 min odor with 120 light pulses at 2 Hz gave robust odor-specific LTD there (Fig. 6).
- Generalization: four odors with known KC overlap (pentyl acetate, butyl acetate, 2-heptanone, ethyl lactate; overlap data from Campbell et al. 2013). Pairing PA depressed PA, BA and HP but not EL; pairing EL depressed EL and slightly HP. The magnitude of depression correlated with KC overlap, Pearson r = 0.90, p < 0.005 (Fig. 7I). Behaviour generalized the same way (Fig. 7J,K).
- Overlap of OCT and MCH KC representations: 33 % of MCH-responding KCs and 30 % of OCT-responding KCs respond to both (Results, "Synaptic Interference and Olfactory Generalization").
- Valence: MBON-gamma1pedc is said to signal positive valence, since activating it drives approach (Discussion, citing Aso et al. 2014b). Aversive learning depresses it. In general the behaviour from MBON activation is opposite in sign to the valence of the DAN of the same compartment.
- Imaging methods: 82 +/- 9 KC somata per fly (mean +/- SD, n=7); a cell counts as responding if peak dF/F in 0.5 to 4.5 s after onset exceeds 2.33 SD of baseline on at least half the trials.

### Mine
- The plasticity rule to implement: dw/dt for a KC-to-MBON synapse is negative and proportional to (KC activity) x (DAN activity), with the DAN signal following the KC activity within a short window; no dependence on MBON output. This is a two-factor rule with a neuromodulator gate, not Hebbian in the postsynaptic sense.
- Depression of about 90 % of the synaptic current for a single pairing is a large step; in a model, one pairing should take a compartment's CS+ drive nearly to zero rather than making a small increment.
- Compartment independence means the model needs per-compartment weight matrices from KCs to MBONs, with DAN-to-compartment assignment taken from FlyWire. Learning rate can differ per compartment (gamma1pedc fast, alpha2 slow).
- The r = 0.90 correlation between KC overlap and generalization is a direct quantitative target for a FlyWire model: compute KC overlap for odor pairs, train one, predict transfer.

---

## 4. Aso et al. 2014 (eLife, architecture paper)

### Reference
Aso Y, Hattori D, Yu Y, Johnston RM, Iyer NA, Ngo TT, Dionne H, Abbott LF, Axel R, Tanimoto H, Rubin GM (2014). The neuronal architecture of the mushroom body provides a logic for associative learning. eLife 3:e04577. DOI 10.7554/eLife.04577. PMC4273437.

### Read
Full text of the main article: abstract, eLife digest, introduction, all results sections (Kenyon cells, MB output neurons, dopaminergic neurons, interactions between compartments, inputs to DANs and outputs of MBONs), discussion and the methods sections I needed (cell counting). Figure legends were read as text. I read the Kenyon cell rows of Table 1 and skimmed the rest of that long table; I did not read every row of Table 1, and I did not view figure images or supplements.

### Paper says
- Numbers (Abstract, Discussion first paragraph, Table 1): about 2000 KCs per MB; 21 MBON types made of 34 MBONs; 20 DAN types with over 100 (about 130) DANs; 15 compartments tiling the lobes, plus the core of the distal pedunculus.
- KC types and counts per hemisphere (Table 1, Kenyon cell rows): gamma-d about 75, gamma-main about 600, alpha'/beta'-ap about 210, alpha'/beta'-m about 140, alpha/beta-p about 90, alpha/beta-s about 500, alpha/beta-c about 400. Five of the seven types have dendrites in the main calyx; gamma-d and alpha/beta-p have dendrites in the accessory calyces and are thought to carry non-olfactory input (Results, "The Kenyon cells", Figs. 6-7).
- Input side (Fig. 1C legend): 51 antennal lobe glomeruli, generally 3 to 4 PNs each, about 200 PNs in total; each KC has on average 6.4 claws (citing Butcher et al. 2012) and each claw is innervated by a single PN; little order in PN to KC connections.
- Transmitters (Results, "The MB output neurons", Fig. 9): 7 glutamatergic, 4 GABAergic and 8 cholinergic MBON types, plus 2 of undetermined transmitter. Cholinergic MBONs sit in the vertical lobes, glutamatergic in the medial lobes, GABAergic in between.
- MBON cell counts: 14 types have one cell per hemisphere, 6 types two cells, 1 type eight cells (Results, "The MB output neurons").
- Convergence: the convergence ratio from KCs to a single MBON ranges from about 2300:1 (MBON-beta2beta'2a, counting both hemispheres) down to about 90:1 (MBON-alpha2p3p), assuming each KC synapses in each elemental subdivision (Fig. 13 legend). 2000 KCs converge onto 34 MBONs.
- Compartments: MBON dendrites tile the lobes with little overlap; each DAN type targets one, or at most two, compartments; 3 DAN types cover two compartments (Figs. 10, 12).
- Feedforward network inside the lobes (Results, "Interactions between the MBON compartments", Fig. 17): MBON-gamma4>gamma1gamma2 (glutamatergic) projects into gamma1 and gamma2; MBON-beta1>alpha (glutamatergic) into alpha1, alpha2, alpha3; MBON-gamma1pedc>alpha/beta (GABAergic) into all alpha/beta compartments bilaterally. 12 MBON types read KC activity as a single layer. The alpha lobe readout is described as a four-layer feedforward network. One DAN type (PAM-gamma4<gamma1gamma2) has dendrites in gamma1 and gamma2 and terminals in gamma4, a recurrent loop.
- Outputs: MBON axons converge on five neuropils, CRE, SMP, SIP, SLP and LH. DAN dendrites overlap MBON axons in four of the five (Results, "Inputs to the DANs and outputs of the MBONs", Figs. 18-20).
- DAN cluster sizes: PPL1 types have one or two cells per hemisphere; PAM types up to about 20 cells per hemisphere (Results, "Dopaminergic neurons").
- Interpretation (Discussion): KC dimension is at least an order of magnitude above the roughly 50-dimensional PN space; MBON dimension is at most 34 and likely smaller, so MBONs encode behavioural bias rather than odor identity. Learning is described as a transition from a reactive DAN representation to a predictive MBON representation.
- The APL neuron (GABAergic) and DPM (serotonergic) are listed as MB intrinsic neurons that broadly innervate the MB (Fig. 12A legend).

### Mine
- Numbers to check against FlyWire: the local data has 5,177 Kenyon_Cell, 96 MBON, 331 DAN. Aso's counts are per hemisphere (about 2000 KCs, 34 MBONs, about 130 DANs), so doubling gives about 4000 KCs, 68 MBONs, 260 DANs. FlyWire's larger counts likely include cell types Aso's split-GAL4 screen did not resolve or classify differently. Worth checking which FlyWire MBON and DAN primary types map onto Aso's 21 and 20 types before assigning compartments.
- A minimal model needs per-compartment KC-to-MBON blocks. Compartment identity is not in the local neurons.pkl columns; it has to come from the MBON and DAN cell type names, which encode the compartment (for example MBON-gamma1pedc).
- The MBON-to-MBON feedforward links are real and in FlyWire, so a model that only has KC to MBON will miss the gamma1pedc inhibition of the alpha/beta compartments. That inhibition matters for the behavioural readout.
- The transmitter assignment (7 glutamatergic, 4 GABAergic, 8 cholinergic) should be compared with the nt_type column in the local data rather than assumed.

---

## 5. Honegger, Campbell and Turner 2011

### Reference
Honegger KS, Campbell RAA, Turner GC (2011). Cellular-resolution population imaging reveals robust sparse coding in the Drosophila mushroom body. The Journal of Neuroscience 31(33):11772-11785. DOI 10.1523/JNEUROSCI.1099-11.2011. PMC3180869.

### Read
Abstract read directly from the NCBI E-utilities record. The rest read second-hand through a fetch tool that returns an account of the PMC page, in two passes covering the first 100,000 characters of the page, which the tool reports contains the results and methods. I did not obtain the PDF or the raw full text: three direct download routes were refused (the publisher blocks XML download through E-utilities, the journal site returns a Cloudflare challenge, and further direct fetches of the PMC page were blocked in this environment). Treat every number below the abstract as second-hand.

### Paper says (abstract, read directly)
- Two-photon imaging with GCaMP3 of more than 100 MB neurons at once in vivo, about 5 % of the total population.
- Different odors activate distinct KC patterns. No spatial organisation by response probability or odor tuning within the cell body layer.
- Sparseness is consistent across monomolecular odors, artificial blends and complex natural smells, and largely invariant across concentrations, which the authors attribute to recent odor experience.
- No response feature distinguished natural stimuli from monomolecular odors.

### Paper says (second-hand, through a fetch tool)
- On average an odor evokes responses in about 5 % of the KCs in an imaging plane, n = 8 flies and n = 933 neurons (Fig. 5A). The mean proportion responding did not exceed 0.1 for any odor; single flies reached up to 0.17.
- Blends: each component odor alone activates 9 % of KCs on average; presented simultaneously the proportion rises only to 11 % (Fig. 7A).
- Natural odor sparseness fell within the range of monomolecular compounds (Fig. 7G-I).
- Concentration: a significant main effect of concentration (p < 0.0001, F(4,73) = 32.9), but it depends on presentation order. Sparseness was modulated by concentration in the high-to-low order but not in the low-to-high order (p = 0.71, F(3,32) = 0.47). The authors invoke a slow adaptive process (Fig. 6).
- Lifetime sparseness: most KCs did not respond to any tested stimulus (Fig. 4A); no single number given.
- Reliability: on a given trial about 20 % of KCs may be active, but only some show significant changes on more than two presentations (Fig. 2). 121 KCs by five odors by five repeats gave 3,025 KC-stimulus pairs.
- Response criterion: peak dF/F in 0.5 to 4.5 s after onset, after a five-point running average, above 2.33 SD of the 8 s pre-stimulus baseline, one tailed, alpha = 0.01; a cell counts as responsive if it passes on more than half the presentations of that odor.
- Odor panel: 14 monomolecular odors (2-heptanone, 3-octanol, 6-methyl-5-hepten-2-one, alpha-humulene, benzaldehyde, ethyl lactate, ethyl octanoate, hexanal, isoamyl acetate, 4-methylcyclohexanol, methyl octanoate, diethyl succinate, pentanal, pentyl acetate) plus natural odors (apple cider vinegar, yeast, banana, mango, orange). Monomolecular odors mostly at 1:100 of saturated vapor, natural odors at 1:2.

### Mine
- The headline target for a FlyWire model: about 5 % of KCs active per odor, essentially never above 10 % on average, and stable across concentrations over at least a decade. A model with a fixed threshold and no gain control will not hold that constant; this is the strongest argument for including APL as divisive feedback.
- The blend result (9 % each, 11 % together) is a sharp test of a feedback gain control model: the union of two 9 % sets would be about 17 % without normalisation.
- Because this reading is second-hand, I would re-check any number used in a figure or in the writeup against the PDF before relying on it.

---

## 6. Campbell, Honegger, Qin, Li, Demir and Turner 2013

### Reference
Campbell RAA, Honegger KS, Qin H, Li W, Demir E, Turner GC (2013). Imaging a population code for odor identity in the Drosophila mushroom body. The Journal of Neuroscience 33(25):10568-10581. DOI 10.1523/JNEUROSCI.0682-12.2013. PMC3685844.

### Read
Second-hand through a fetch tool that returns an account of the PMC page. Two passes: the first 100,000 characters (results and methods) and the remainder, which the tool reports is only the reference list. Direct download was refused by the same three routes as for Honegger 2011. Treat all numbers as second-hand.

### Paper says (second-hand)
- Imaging: GCaMP3 under OK107-Gal4; typically more than 120 KCs per fly, range 65 to 168, about 5 % of the roughly 2,000 KCs. Odor identity classification used 7 flies (Fig. 1G); blend discrimination used 11 flies (Fig. 3B); generalization analysis used 24 recordings (Fig. 4C). 2,756 KCs in total for the pentyl acetate / butyl acetate counts.
- Decoding: a nearest-centroid Euclidean classifier with leave-one-out cross validation reached 74 % in the example fly against 14 % chance for seven odors (Fig. 1F,G). Scrambling trial labels or cell identity dropped it to chance, so the identity of the responding cells carries the signal.
- Overlap: 64.6 % of PA-responsive KCs also responded to BA and 63.1 % the other way; only 21.8 % of ethyl lactate responsive KCs responded to either (Fig. 4B). Mean correlations across 24 recordings: r = 0.70 for PA-BA, r = 0.15 for PA-EL, r = 0.11 for BA-EL (Fig. 4C,D).
- Discrimination: the neurometric curve from KC populations matched the behavioural psychometric curve for 3-octanol / 4-methylcyclohexanol blends; about 25 KCs sufficed to approach behavioural accuracy (Fig. 3C,D).
- Generalization: the classifier predicted which odor trios flies would generalize across, and behaviour matched for PA/BA, PA/HP and OCT/OE (Fig. 5B,C). For the PA/BA/HP trio the prediction of no clear generalization was broadly borne out, with one weak effect (p = 0.046).
- Response criterion: same as Honegger 2011, peak dF/F in 0.5 to 4.5 s above 2.33 SD of an 8 s baseline after five-point smoothing, one tailed, alpha = 0.01.

### Mine
- This is the quantitative link from KC overlap to behaviour that Hige et al. 2015 later used. For a FlyWire model it supplies three checkable numbers: about 5 % of KCs per odor, PA-BA overlap near 64 %, and roughly 25 KCs needed for behaviour-level discrimination.
- "About 25 KCs suffice" suggests that a readout model does not need the whole KC population to reach the behavioural level, which matters when choosing how many KCs to simulate.

---

## 7. Turner, Bazhenov and Laurent 2008

### Reference
Turner GC, Bazhenov M, Laurent G (2008). Olfactory representations by Drosophila mushroom body neurons. Journal of Neurophysiology 99(2):734-746. DOI 10.1152/jn.01283.2007. PMID 18094099. No PMCID; the journal copy is paywalled.

### Read
Full text, all sections (introduction, methods including simulations, results, discussion), from a PDF of the published article, 14 pages, hosted on the Bazhenov lab website at UC San Diego and found by web search. The PDF extracted cleanly with pdftotext; figure panels did not extract, so numbers that exist only inside panels are not reported. The journal site, PMC and the Max Planck repository all refused access.

### Paper says
- Methods: wild-type Canton-S females. 71 KCs recorded with odors at an effective 1:1,000 dilution, each cell tested with 10 odors on average from a panel of 25; a second set of 40 KCs recorded at a higher concentration with 8 odors to match the olfactory receptor neuron data of Hallem and Carlson 2006. A KC counts as responding if its firing rate exceeds 3.5 SD above baseline within 2 s of odor onset on at least half the trials; the PN threshold was 4 SD.
- Basic KC properties (Results, "Whole cell patch-clamp recordings"): soma input resistance above 10 Gohm; held at -58 +/- 2 mV; spontaneous firing 0.1 +/- 0.4 spikes/s; somatic spikes typically under 15 mV and blocked by 1 micromolar TTX.
- Sparseness (Fig. 2A,B): a given odor evoked spiking in 6 +/- 5 % of KCs (n = 71) against 59 +/- 14 % of PNs (n = 37). Tuning width: 6 +/- 12 % of tested odors per KC against 53 +/- 39 % per PN, distributions different at p < 10e-5. For comparison the paper cites 11 % of KCs and 64 % of PNs in locust.
- KC subtypes (Fig. 2D,E): alpha'/beta' KCs were more broadly tuned than the others (p < 0.05, one-way ANOVA), with the only significant pairwise difference between gamma and alpha'/beta'. alpha'/beta' KCs fired 4.9 +/- 3.0 spikes per odor response against 2.2 +/- 1.2 for alpha/beta (p = 0.007, t-test). Only 1 of 15 gamma KCs in that odor set spiked to any odor.
- Synaptic input (Fig. 3): EPSP rate 32.6 +/- 12.7 per s (n = 27 KCs); in TTX the rate fell from 19.8 +/- 13.2 to 1.8 +/- 1.3 per s (n = 8). EPSP amplitude 1.4 +/- 0.8 mV, falling to 1.0 +/- 0.5 mV in TTX. EPSP rise time 2.1 +/- 0.5 ms with a decay constant of 11.5 +/- 5.3 ms; EPSC rise 0.9 +/- 0.4 ms with decay 2.8 +/- 1.2 ms. Somatic membrane time constant longer than 200 ms. Distance from rest to spike threshold 21.5 +/- 5.6 mV (n = 17 KCs).
- Convergence (Results, "Estimating PN-KC convergence"): the ratio of KC EPSP rate to PN spontaneous rate (4.6 +/- 4.2 per s, n = 37 PNs) gives about 7 PNs per KC. An anatomical estimate using about 150 PNs projecting to the MB, 7.2 +/- 4.2 boutons per PN (216 PNs from 31 glomeruli), about 30 active zones per bouton and about 2,500 KCs gives 33,450 PN synapses and about 13 PNs per KC. The paper settles on a mean near 10:1, about 5 %, with a likely range of 5:1 to 15:1.
- Model (Results, "Testing our estimates of convergence", Fig. 3J): 1,000 passive conductance-based model KCs driven by the recorded spike trains of 23 PNs responding to benzaldehyde, threshold at -36.3 mV. With a 10:1 convergence and 1.4 mV EPSPs the model reproduced the measured 6 % response probability; with 1.2 mV EPSPs it needed 15:1.
- No oscillations (Fig. 4): unlike locust, Drosophila KC membrane potential showed no periodic structure in power spectra or autocorrelation. The discussion argues that locust needs 25 ms integration windows reset by inhibition because its convergence is about 50 % (around 400 PNs per KC) while under 70 simultaneous inputs suffice to fire a KC; Drosophila has low convergence and so can be sparse without oscillations.
- Decorrelation (Fig. 5): for 8 odors, angular separation 1 - cos(alpha) between population vectors was greater in 40 KCs than in 24 OSN types, overall p < 10e-7 and for 24 of 28 odor pairs (Wilcoxon signed-rank p = 10e-4). The four exceptions all involved methyl salicylate, which activates only one of the 24 OSNs strongly.
- Thresholding test (Fig. 5D): of 22 KCs responding to two or more odors, only 4 tuning profiles could be produced by thresholding a single characterised OSN tuning curve; the chance of the mismatch arising from the uncharacterised OSNs is 0.008.
- A stated arithmetic point (Discussion, "Mechanisms for sparsening"): 21.5 mV to threshold divided by 1.4 mV EPSPs implies a minimum of about 15 coincident inputs, more than the roughly 10 PN inputs a KC has, so amplification or temporal summation is needed.

### Mine
- This paper gives the cleanest electrophysiological targets for a FlyWire model: 6 % of KCs per odor, 6 % of odors per KC, and odor-pair separation larger in KCs than in the receptor layer.
- The "15 inputs needed but only 10 available" arithmetic is important. It means a model whose KC threshold is set from a naive EPSP sum will be too high. Something has to supply extra gain: temporal summation of several spikes per PN, dendritic amplification, or a lower effective threshold. In a rate model this is absorbed into the gain, but it should be acknowledged rather than hidden.
- Note the convergence estimates are 7 to 13 PNs per KC here, versus 6.4 claws per KC in Aso et al. 2014 and 5 to 7 claws in Gruntman and Turner 2013. These count different things: EPSP-rate convergence counts functional PN partners, claw counts count anatomical units. FlyWire gives the actual in-degree, so this is a check rather than a parameter to set.
- alpha'/beta' KCs being the most responsive and the most involved in acquisition suggests a model could weight them differently, but the effect here is modest.

---

## 8. Modi, Shuai and Turner 2020

### Reference
Modi MN, Shuai Y, Turner GC (2020). The Drosophila mushroom body: from architecture to algorithm in a learning circuit. Annual Review of Neuroscience 43:465-484. DOI 10.1146/annurev-neuro-080317-0621333. PMID 32283995. Note: the DOI really does end in 0621333; Crossref confirms it and the shorter form 10.1146/annurev-neuro-080317-062333 has no record.

### Read
Abstract only, read directly from the NCBI E-utilities PubMed record. The Annual Reviews page returned HTTP 403 and there is no PMC copy, so the full review was not read.

### Paper says (abstract only)
The review organises fly learning around four operations: pattern separation, where dense combinatorial odor representations are preprocessed into highly specific nonoverlapping patterns; convergence onto a small set of output neurons that guide action; plasticity, where remapping sensory input to behavioural output needs a strong reinforcement signal that is modulated by internal state and context; and modularisation, where a memory is several parallel traces in anatomically defined modules that differ in stability and flexibility, with cross-module interactions letting past experience shape future learning.

### Mine
Nothing beyond the abstract can be attributed to this review. Its four operations match what the primary papers above show, so it is a useful framing but not a source of numbers for me.

---

## 9. Hige, Aso, Rubin and Turner 2015 (Nature) [added beyond the candidate list]

### Reference
Hige T, Aso Y, Rubin GM, Turner GC (2015). Plasticity-driven individualization of olfactory coding in mushroom body output neurons. Nature 526(7572):258-262. DOI 10.1038/nature15396. PMC4860018 (author manuscript).

### Read
Full text, all sections: main text, methods (fly stocks, nomenclature, odor delivery, calcium imaging, electrophysiology, data analysis, population coding analyses, odor classification, cluster analysis) and the figure legends. Extended data figure legends were read as text; the figure images were not viewed. I obtained this one as JATS XML through NCBI E-utilities.

### Paper says
- Framing (first paragraph): 2000 KCs converge onto a population of only 35 MBONs in 22 anatomically distinct cell types, citing Aso et al. 2014 and Tanaka et al. 2008. (Note this differs slightly from Aso et al.'s own 34 MBONs in 21 lobe types plus one calyx type; the methods section here says 21 lobe types plus one from the calyx.)
- Imaging: GCaMP5 in MBONs via split-GAL4; data from 17 types or combinations covering 19 of 22 cell types. Odor panel of ten odors plus CO2 at 1 %: 2-heptanone, 1-hexanol, 3-octanol, 4-methylcyclohexanol, ethanol, isoamyl acetate, hexanal, 1-butanol, hexyl acetate, peppermint and citronella oils, apple cider vinegar, yeast.
- Main result 1: MBON tuning curves are broad and highly correlated with one another, in contrast to the progressive decorrelation seen in earlier layers (Figs. 1d, 2e). KC responses to the same odors were sparse and much less correlated (Fig. 2a,b,e).
- Main result 2: odor classification accuracy from the MBON population was lower than from KCs; artificially decorrelating MBON tuning by shuffling odor labels per cell raised accuracy markedly, so the correlation, not the small cell number or broad tuning, is the limit (Fig. 2d). Cluster analysis by k-means and silhouette value gave few clusters in MBON space and the full number of odors after artificial decorrelation (Fig. 2f).
- Main result 3: odor-pair correlations in KCs peak sharply near zero; in MBONs they spread widely, and negative correlations between odor representations, rare in KCs, become common (Fig. 2g,h). KC and MBON odor-pair correlations are positively related, R2 = 0.42, p < 10e-5 (Fig. 2i). Two groups of opposite valence, apple cider vinegar with yeast and CO2 with citronella, were the most distant in MBON space and never misclassified with each other.
- Main result 4: tuning of a given MBON type varies a lot across flies, most of all for MBON-alpha2sc, but is nearly identical between the two hemispheres of one fly (n = 8 flies, p < 10e-4, Fig. 3e,g). Bulk KC population tuning imaged at the alpha2 region was consistent across flies, so the variability is not inherited from the KC population level (Fig. 3f,g).
- Main result 5: paired whole-cell recordings between alpha/beta KCs and the alpha2sc MBON found only 8 statistically significant postsynaptic responses out of 24 pairs, of which 5 were judged monosynaptic excitatory, 2 were weaker excitatory and 1 was inhibitory with a long delay. The paper states a connection probability below 30 %, far below the all-to-one convergence suggested by the anatomy, and concludes that KC-to-MBON weights are highly heterogeneous (Fig. 4, Extended Data Fig. 9, Methods "Electrophysiology").
- Main result 6: in rutabaga (rut2080) mutants the across-fly variability of alpha2sc tuning is lost and within-fly and across-fly correlations no longer differ (Fig. 5).
- Methods note: MBON population analyses used "virtual flies" assembled from 17 single-type recordings, justified by showing that within-animal and across-animal tuning correlations did not differ for four pairs of MBON types (Extended Data Fig. 6).

### Mine
- The strongest modelling consequence: effective KC-to-MBON connectivity is sparse and heterogeneous, not all-to-all. A FlyWire model should keep the measured synapse counts and not uniformise them, and it should expect a given MBON to be driven by a minority of KCs.
- The MBON layer is not a decorrelated code. If the project wants a functional readout, MBON population activity is low-dimensional and structured by valence, which is a reasonable target but a poor place to look for odor identity.
- The individualisation result means a FlyWire model built from one connectome will reproduce one fly's idiosyncratic MBON tuning, not a species average. That is a caveat for comparing model MBON tuning with published mean tuning curves.

---

## 10. Prisco, Deimel, Yeliseyeva, Fiala and Tavosanis 2021 [added beyond the candidate list]

### Reference
Prisco L, Deimel SH, Yeliseyeva H, Fiala A, Tavosanis G (2021). The anterior paired lateral neuron normalizes odour-evoked activity in the Drosophila mushroom body calyx. eLife 10:e74172. DOI 10.7554/eLife.74172. PMC8741211.

### Read
Full text, all sections: abstract, introduction, all results sections, discussion, and the figure and figure-supplement legends. I skimmed the long materials and methods rather than reading every protocol line; I read the connectomics methods summary and the imaging analysis criteria referred to in the text. Figure images were not viewed. Obtained as JATS XML through NCBI E-utilities.

### Paper says
- Framing (Introduction): 51 olfactory glomeruli feed about 2000 KCs, an expansion ratio of 40 (citing Litwin-Kumar et al. 2017). Each microglomerulus has one central PN bouton wrapped by on average 13 claw-like KC dendritic terminals from as many different KCs (attributed to a personal communication). Each KC receives six to eight PN inputs on average, of which more than half must be coactive to make it spike (citing Gruntman and Turner 2013).
- Connectomics (Results, Fig. 1): from the hemibrain dataset, 126 of the 136 PNs innervating the main calyx both make and receive synapses with APL. 1,871 of the 1,919 KCs in the dataset interact with APL in the calyx. 84 % +/- 2 % (mean +/- SEM) of the APL-to-PN synapses sit on PN boutons. The number of APL-to-PN synapses correlates with the number of PN-to-APL synapses, r2 = 0.63; the same for KCs, r2 = 0.60 (Fig. 1D,E). APL synapses onto alpha/beta KCs are less often on claws and more often along dendritic branches than for the other KC types (Fig. 1 supp. 1C, n = 210, 70 per type, p < 0.0001).
- APL response scales with input (Fig. 2): APL calcium in the calyx was larger for 3-octanol than for 4-methylcyclohexanol (n = 10, p = 0.002) and larger than for delta-decalactone (n = 10, p < 0.0001). The gap was bigger for Oct versus delta-DL (76 % +/- 30 %) than for Oct versus Mch (45 % +/- 27 %), p = 0.0234.
- PN boutons vary, KC claws do not (Fig. 3): the average peak among responding PN boutons was higher for Oct than Mch (n = 10, p = 0.0002) and the whole distribution shifted (p < 0.0001), while the number of active boutons did not change (p = 0.689). At KC claws, by contrast, the average peak did not differ between Mch and Oct (n = 9, p = 0.1648) and the distributions overlapped (p = 0.0982). The overall PN activation for the three odors correlated with calycal APL response, Pearson r = 0.95 across the three odors.
- Blocking APL (Fig. 4): with tetanus toxin in APL, the average KC claw response became odor-dependent again (Oct larger than Mch, p = 0.0003), the number of responding microglomeruli rose slightly (p = 0.047), and the distribution of claw peaks came to resemble that of PN boutons (p = 0.9698 for PN boutons versus APL-off KC claws).
- Locality (Fig. 5): using PA (glomerulus DM3, posterior calyx), MP (VA1d, anterior) and FA (DC3, anterior), the ratio of APL calcium across calyx sections varied much more for the spatially segregated pair than for the two anterior odors (n = 7, p = 0.0004 by slope comparison). The authors describe APL inhibition as a gradient peaking at active microglomeruli and falling off with distance.
- Discussion: APL keeps KC claw responses inside a range, so that whether a KC spikes depends on the combination of inputs rather than on the strength of individual inputs. The circuit is described as both feedforward (PN boutons to APL to KC claws) and feedback. The authors note that APL and its locust homologue GGN depolarise more with higher odor concentration, so normalization may also hold across concentrations.

### Mine
- This paper changes where APL belongs in a model. It is not only a lobe-level feedback neuron: in the calyx it acts at the input stage and makes the drive to each KC claw roughly odor-independent. A rate model could implement this as divisive normalization of the PN-to-KC input by total PN drive, instead of or in addition to subtractive feedback from KC activity.
- The locality result argues against a single scalar APL variable if the model is meant to be faithful. A compromise is to divide APL into a few spatial pools. FlyWire gives APL synapse locations, so pools could be defined from the data. Whether this matters for a first model is an open question.
- The reciprocal-synapse correlations (r2 about 0.6) mean a model that gives APL a uniform weight to every KC will miss real structure that is present in the connectome and therefore free to use.
- Note the tension with Lin et al. 2014, which concluded that feedback from KCs is the main driver. Both can be true if APL has calyx and lobe compartments; Prisco et al. cite Amin et al. 2020 for that compartmentalisation. A model should state which compartment it is implementing.

---

## 11. Ahmed et al. 2023 [added beyond the candidate list]

### Reference
Ahmed M, Rajagopalan AE, Pan Y, Li Y, Williams DL, Pedersen EA, Thakral M, Previero A, Close KC, Christoforou CP, Cai D, Turner GC, Clowney EJ (2023). Input density tunes Kenyon cell sensory responses in the Drosophila mushroom body. Current Biology 33(13):2742-2760.e12. DOI 10.1016/j.cub.2023.05.064. PMC10529417 (author manuscript).

### Read
Full text, all results sections, the discussion and the parts of the STAR methods on imaging and analysis of KC and MBON responses. I did not read the resource tables or every behavioural protocol line, and did not view figures. Obtained as JATS XML through NCBI E-utilities.

### Paper says
- Baseline numbers (Results, first paragraph): about 2000 KCs receive combinatorial input from about 160 uniglomerular PNs carrying 52 channels; individual KCs receive a median of 5 to 6 inputs (Introduction).
- Changing KC number (Fig. 1): with mud RNAi the KC population expands. The proportion of KCs responding to each odor was strikingly similar to controls, and in each condition about 50 % of cells responded to 0 or 1 of 4 odors and about 10 to 15 % responded to all 4. Normalized Bruchpilot density per calyx was unchanged, so synapses per claw are maintained. Earlier work by the same group varied KC number from 500 to 4000 with claw number held near 6 per cell.
- More claws (Figs. 2, 3): Tao knockdown in KCs raised claw number by 50 % and lowered KC number by 25 %. Twice as many KCs responded to each odor and to mineral oil; pairwise correlations between stimulus responses rose; the fraction of cells responding to all odors went from under 20 % in controls to a mean of 40 %. The authors note this resembles acute APL inhibition.
- Fewer claws (Figs. 4, 5): overexpressing a dendritically targeted Dscam1 isoform cut the median claw number to 1 and halved the number of ChAT-positive boutons. About half as many KCs responded to each odor, and 60 % of cells responded to no odor versus 20 % in controls.
- Threshold model (Discussion, "Claw number and strength"): two models were considered, (A) the number of active claws needed scales with total claw number, and (B) it is constant. The data favour (B), a constant number of coactive claws. The authors cite their earlier work that KCs are very likely to fire when at least three inputs are active, that two often suffice, and that one can suffice in some conditions.
- Behaviour (Figs. 6, 7): with hydroxyurea ablation, flies with at least one remaining KC clone still learned a two-choice task with PAM-DAN reward; learning did not correlate with the number of KC clones; flies with all eight clones lost failed. Control flies chose the rewarded odor on 59 % of trials after training against 51 % before. Learning improved with calyx size in mud RNAi flies. In a circular arena with the similar odor pair pentyl acetate and butyl acetate, excess-claw (Tao RNAi) flies performed at chance while reduced-claw flies discriminated like controls but more slowly.
- MBON responses (Figs. 6H-I, 7F-H): MBON-gamma2alpha'1 peak odor responses were similar across KC repertoires differing by nearly an order of magnitude, and higher for two odors in Tao RNAi flies. MBON dendrites kept their compartment.
- Imaging criteria: responsiveness was a 20 % increase in fluorescence (Results, Fig. 1H); odors at a final 1:100 dilution, 2 s pulses, about 5 Hz imaging, only the second presentation of each odor analysed.

### Mine
- This is the strongest causal evidence that KC in-degree, not KC count, sets sparseness, and that the spike threshold is close to a fixed number of coactive claws rather than a fixed fraction. For a FlyWire model that means the threshold should be set in absolute units of input, not normalised by each KC's in-degree. That is an easy mistake to make when wiring is read from a connectome where in-degree varies widely.
- The claim "three active inputs usually suffice" sits below Gruntman and Turner's "more than half of about 7 claws". The two were measured differently (odor-driven natural input versus strong optogenetic drive of a few PNs). A model should probably be tuned to match the population sparseness target rather than either threshold number directly.
- The behavioural result that very few KC clones still support learning, and that about 25 KCs can be enough (their citation of Campbell et al. 2013), means a reduced-size model of the MB is defensible.

---

## 12. Amin, Apostolopoulou, Suarez-Grimalt, Vrontou and Lin 2020 [added beyond the candidate list]

### Reference
Amin H, Apostolopoulou AA, Suarez-Grimalt R, Vrontou E, Lin AC (2020). Localized inhibition in the Drosophila mushroom body. eLife 9:e56954. DOI 10.7554/eLife.56954. PMC7541083.

### Read
Full text of abstract, introduction, all results sections and the discussion, plus the figure legends that carry the connectomic numbers. I skimmed the long materials and methods and the appendix rather than reading every line. Figure images were not viewed. Obtained as JATS XML through NCBI E-utilities.

### Paper says
- Activity in APL is spatially restricted. Activating only alpha'/beta' KCs with dTRPA1 activated only the alpha' lobe of APL; activating alpha/beta or alpha/beta plus gamma KCs activated only the alpha lobe. APL neurites 2 to 3 micrometres away in the unresponsive lobe did not respond (Results, "Activity in APL is spatially restricted", Fig. 3).
- Local stimulation of APL with P2X2 and ATP decayed to undetectable levels within as little as 100 micrometres (Discussion).
- APL's inhibitory effect on KCs is strongest locally and weaker with distance, but reaches further than APL's own calcium signal. Stimulating APL in the horizontal lobe inhibited KC odor responses strongly in the lower vertical lobe and less at the vertical lobe tip (node 200 micrometres versus 260 micrometres, p < 0.01, paired t-test) (Results, "APL inhibits Kenyon cells mostly locally", Figs. 6, 7).
- Direct GABA application gave the same spatial pattern as ATP stimulation of APL, which argues that the calcium signal is a good proxy for GABA release (Fig. 7).
- Connectomic analysis (hemibrain): 96,867 unique KC-to-APL synapse locations and 15,656 unique APL-to-KC synapse locations. Weighting each KC1-APL and APL-KC2 synapse pair by exp(-distance / space constant) along APL's skeleton, with a fitted space constant of 50 micrometres, each KC inhibits itself through APL more strongly than it inhibits any other individual KC, for 1,923 KCs, p < 0.0001 by Wilcoxon test (Fig. 8). With an infinite space constant the self bias largely disappears (Fig. 8I).
- APL neurites average about 0.5 micrometres in diameter, about 95 % of neurite length is under 1 micrometre and the maximum is about 3 micrometres, which the authors give as a reason activity propagates poorly compared with the locust GGN (Discussion, Fig. 8 supp. 4).

### Mine
- This is a direct challenge to the simplest APL model. A single global scalar inhibition overstates lateral inhibition between KCs and understates self inhibition. Self inhibition is closer to per-neuron gain control or adaptation than to competition.
- A practical compromise for a FlyWire model: split APL into a few spatial compartments (calyx, vertical lobe, horizontal lobe), each pooling the KCs that synapse onto it. FlyWire has the synapse positions needed to do this.
- Note the honest tension in the cluster. Lin et al. 2014 inferred all-to-all feedback from the fact that blocking any one KC class had little effect. Amin et al. 2020 show the effect is graded with distance. Both can hold: blocking one class leaves most of the drive intact, which is also what a local model predicts.

---

## Summary of reading status

| Paper | Status |
| --- | --- |
| Lin et al. 2014, Nat Neurosci | full text, all sections |
| Gruntman and Turner 2013, Nat Neurosci | full text, all sections |
| Hige et al. 2015, Neuron | full text, all sections |
| Aso et al. 2014, eLife | full text, all sections of the main article; Table 1 partly |
| Honegger et al. 2011, J Neurosci | abstract directly; rest second-hand through a fetch tool |
| Campbell et al. 2013, J Neurosci | second-hand through a fetch tool |
| Turner et al. 2008, J Neurophysiol | full text, all sections (PDF from the Bazhenov lab site) |
| Modi et al. 2020, Annu Rev Neurosci | abstract only |
| Hige et al. 2015, Nature (extra) | full text, all sections |
| Prisco et al. 2021, eLife (extra) | full text; methods skimmed |
| Ahmed et al. 2023, Curr Biol (extra) | full text; resource tables skipped |
| Amin et al. 2020, eLife (extra) | full text; methods and appendix skimmed |

## Search log

Queries are given as typed. Europe PMC queries went to the REST search endpoint
https://www.ebi.ac.uk/europepmc/webservices/rest/search with resultType=core.

1. Europe PMC: `TITLE:"Olfactory representations by Drosophila mushroom body neurons"` - found the paper, no PMCID.
2. Europe PMC: `TITLE:"Imaging a population code for odor identity in the Drosophila mushroom body"` - found, PMC3685844.
3. Europe PMC: `TITLE:"Sparse, decorrelated odor coding in the mushroom body enhances learned odor discrimination"` - found, PMC4000970.
4. Europe PMC: `Honegger Campbell Turner 2011 mushroom body sparseness` - did not return the target paper; returned reviews and unrelated APL papers. Useful side effect: surfaced Prisco et al. 2021 and Betkiewicz et al. 2020.
5. Europe PMC: `TITLE:"The neuronal architecture of the mushroom body provides a logic for associative learning"` - found, PMC4273437.
6. Europe PMC: `TITLE:"Heterosynaptic plasticity underlies aversive olfactory learning in Drosophila"` - found, PMC4674068.
7. Europe PMC: `Gruntman Turner 2013 integration Kenyon cell` - did not return the target paper; returned reviews and unrelated work.
8. Europe PMC: `Modi Shuai Turner mushroom body Annual Review` - found, no PMCID, DOI listed with a trailing 3 that Crossref later confirmed is correct.
9. Europe PMC: `AUTH:"Honegger KS" AND AUTH:"Turner GC" AND PUB_YEAR:2011` - found Honegger 2011.
10. Europe PMC: `AUTH:"Gruntman E" AND AUTH:"Turner GC"` - found Gruntman and Turner 2013.
11. Europe PMC: `AUTH:"Turner GC" AND TITLE:"mushroom body"` - gave the full Turner-lab list, including Hige et al. 2015 Nature and Ahmed et al. 2023.
12. Europe PMC: `EXT_ID:<pmid>` for 21849538, 23785169, 18094099, 32283995, 24561998, 26637800, 24141312, 25535793, 26416731 - full bibliographic records and full-text URLs.
13. Europe PMC: `TITLE:"Localized inhibition in the Drosophila mushroom body"` - found Amin et al. 2020, PMC7541083.
14. Europe PMC: `Kenyon cell dopamine plasticity timing rule presynaptic depression mushroom body compartment` - no new paper I needed, but confirmed there is a large recent literature on DAN timing rules (Davidson and Hige 2024; Zeng et al. 2023; Stahl et al. 2022).
15. Europe PMC: `TITLE:"Structured sampling of olfactory input by the fly mushroom body"` - found Zheng et al. 2022, Curr Biol. Left for the wiring cluster.
16. Semantic Scholar API, by DOI, for 10.1523/JNEUROSCI.1099-11.2011, 10.1523/JNEUROSCI.0682-12.2013, 10.1152/jn.01283.2007, 10.1146/annurev-neuro-080317-062333 - the last returned "not found", which is how I noticed the DOI question.
17. OpenAlex API, by DOI, for the two J Neurosci papers and Turner 2008 - listed CSHL and Max Planck repository copies.
18. OpenAlex: `filter=title.search:Drosophila Mushroom Body From Architecture to Algorithm` - confirmed the Modi 2020 DOI form.
19. Crossref API for both candidate Modi 2020 DOIs - only 10.1146/annurev-neuro-080317-0621333 exists.
20. WebSearch: `Turner Bazhenov Laurent 2008 "Olfactory representations by Drosophila mushroom body neurons" pdf` - found the PDF on the Bazhenov lab site, which is how I got that full text.
21. WebSearch: `"Cellular-resolution population imaging reveals robust sparse coding" Honegger Turner 2011 pdf turnerlab` - only the same CSHL and PMC routes, both unavailable to me.

Access notes. Europe PMC fullTextXML returned HTTP 500 for every PMCID I tried, so I used NCBI E-utilities efetch on db=pmc instead, which worked for eLife, Nature and Current Biology author manuscripts. For the two Journal of Neuroscience papers, efetch returns only front matter with the note that the publisher does not allow XML download; the journal PDFs sit behind a Cloudflare challenge; the first PMC page fetch returned a reCAPTCHA page and further direct fetches of those pages and of the CSHL repository copies were blocked in this environment. That is why Honegger 2011 and Campbell 2013 are second-hand.

## Candidates I did not read, and why

- Modi, Shuai and Turner 2020, Annual Review of Neuroscience. Paywalled, no repository copy found. Abstract only.
- Zheng et al. 2022, Structured sampling of olfactory input by the fly mushroom body, Current Biology, DOI 10.1016/j.cub.2022.06.031, PMC9413950. Verified but not read: it is about PN-to-KC wiring structure and belongs to the connectome cluster.
- Litwin-Kumar, Harris, Axel, Sompolinsky and Abbott 2017 on optimal degrees in expansion layers. Cited repeatedly by the papers I read but not verified or read by me; it belongs to the modelling cluster.
- Papadopoulou et al. 2011 on the locust GGN, Ray et al. 2020 on the GGN model, Perez-Orive et al. 2002 on locust KCs. Locust work, cited heavily by this cluster; not read.
- Owald et al. 2015, Sejourne et al. 2011, Aso et al. 2014b (the companion behaviour paper on MBON valence). Not read; the companion paper would be the right source for the valence of each compartment if the model needs it.
- Davidson and Hige 2024, Zeng et al. 2023, Stahl et al. 2022, Parnas, Manoim and Lin 2024. Found in search 14 and not read for lack of time; they would refine the DAN timing rule and presynaptic locus of plasticity.
- Betkiewicz, Lindner and Nawrot 2020, and Jurgensen, Schmitt and Nawrot 2023. Modelling papers surfaced by search 4; left for the modelling cluster.
