# Olfactory system anatomy and wiring from EM connectomes (cluster "anatomy")

Purpose: notes for designing an olfactory model on the FlyWire (FAFB v783) wiring. Each entry
separates what the paper says (with locations) from my own inferences ("Mine").

Reading method: full texts were fetched as JATS XML from Europe PMC (fullTextXML) or NCBI
efetch (db=pmc), converted to plain text with a short script, and read in chunks to the end.
For XML full texts, "full text, all sections" means main text, methods, figure and table
captions and in-text tables. Figures themselves (images) were not viewed, and supplementary
data files (spreadsheets, videos) were not opened, unless stated.

---

## 1. Schlegel et al. 2021, eLife: full olfactory connectome in the hemibrain

### Reference
Schlegel P, Bates AS, Stürner T, Jagannathan SR, Drummond N, Hsu J, Serratosa Capdevila L,
Javier A, Marin EC, Barth-Maron A, Tamimi IFM, Li F, Rubin GM, Plaza SM, Costa M, Jefferis GSXE.
2021. Information flow, cell types and stereotypy in a full olfactory connectome. eLife 10:e66018.
DOI 10.7554/eLife.66018. PMCID PMC8298098. (Preprint: bioRxiv 10.1101/2020.12.15.401257.)

### Read
Full text, all sections (main text, methods, figure captions, Tables 1 to 3, list of
supplementary files). Figure images and supplementary data files not viewed.

### Paper says
Data and scope
- Main data set is the Janelia hemibrain (right hemisphere of a female central brain, about
  25,000 neurons; proofreading recovered on average about 39% of synaptic connectivity).
  Their processed graph has 12.6M chemical synapses, 1.7M edges, 24.6k neurons (Results,
  "Neurons of the olfactory system"; Methods, "Graph traversal model"). Graph built from v1.2
  neurons with a type or "Traced"/"Roughly traced" status; single-synapse connections and
  KC-KC connections (considered false positives) removed (Methods, "Graph traversal model").
- The LH has one of the lowest completion rates in the hemibrain, about 18% of postsynapses
  mapped to a neuron (Methods, "Neuronal reconstructions in the hemibrain data set").
- Annotation effort covered 4732 cells and 966 types (Results, "Neurons of the olfactory system").
- FAFB (the volume FlyWire is built on) was used for cross-brain comparison; at the time FAFB
  reconstructions were mostly manual in CATMAID (Methods, "Neuronal reconstructions in the FAFB
  data set").

Counts (right hemisphere of the hemibrain)
- Receptor neurons: about 2600 ALRNs project to one of 58 glomeruli of the right AL (Results,
  "Antennal lobe receptor neurons"). Discussion gives 2644 receptor neurons in all 58 glomeruli,
  338 second-order PNs (uPNs and mPNs), 196 ALLNs and 2300 third-order neurons outside the MB
  (Discussion, "Cell-type annotations..."). Methods give ALRNs (2643) identified, and 1680 ALRNs
  in the 39 whole glomeruli (Methods, "Antennal lobe receptor neurons"). The paper itself uses
  2643 and 2644 in different places.
- Glomeruli: 58 in total, 51 olfactory plus 7 thermo/hygrosensory (Methods, "Antennal lobe
  glomeruli"). The sentence there names only six (VP1d, VP1l, VP1m, VP2, VP3, VP4); VP5 is
  mentioned elsewhere in the methods ("AL glomeruli meshes") and the text speaks of "VP1-5
  ALRNs" (Results, "Connections to the motor system").
- Truncation: 19 glomeruli medially or anteriorly truncated, 8 more intact but with very
  fragmented ALRNs; coverage per glomerulus estimated around 70% of published counts. 31 fully
  intact glomeruli: all 7 thermo/hygro and 24 olfactory (Results, "Antennal lobe receptor
  neurons"). Substantially (>25%) truncated: DA4l, DA4m, DM5, VA2, VC5, VM1, VM2, VM3; partially
  (<25%): D, DA2, DA3, VA1d, VA6, VA7m, VM6, VM4, VM5d, VM5v, VM7d (Methods, "Truncated glomeruli").
- Per-type ALRN numbers: TRN/HRN types mostly unilateral (6/7) with 8 ALRNs per type on average;
  ORN types predominantly bilateral (22/24) with 27 ALRNs per type (Results, "Antennal lobe
  receptor neurons").
- Renamed glomeruli: VC5 to VM6, VC3m to VC5, VC3l to VC3 (Results; Methods, Table 2). VM6 ALRNs
  split into three subpopulations (VM6v, VM6m, VM6l) with different receptors, but they converge
  onto the same PNs, so the AL is still counted as 58 glomeruli (Methods, Table 2 and text).
- ALLNs: 196 in the right hemisphere; 5 lineages, 4 morphological classes (broad, patchy,
  regional, sparse), 25 anatomical groups, 74 cell types. About 40% (78) are bilateral; 49 of
  these from the v2 lineage. Fragments of 88 ALLNs from the left AL enter the right AL
  (Results, "Antennal lobe local neurons"). Earlier light microscopy estimate about 200 ALLNs.
- PNs: hemibrain v1.1 has 188 ALPN types (Results, "Stereotypy in olfactory projection neurons").
  Earlier FAFB right-hemisphere inventory: 164 uPNs (81 types) and 181 mPNs (untyped) (same
  section). 17/56 uPN types vary in number across three hemispheres (Figure 6C caption); total
  ALPN counts almost identical across hemispheres and animals (Figure 6B caption). Variation is
  seen only in larval-born secondary neurons (same section).
- Convergence-divergence ratios: 2581:137:2035 ORN:PN:KC for the MB path and 2581:330:2383
  ORN:PN:TOON for the non-MB path (Results, "Higher-order olfactory neurons").
- TOONs (non-MB third-order olfactory neurons) defined as neurons with at least 1% (or 10
  postsynapses) of input from one ALPN, or 10% from any combination of ALPNs, outside the MB:
  about 2383 neurons (Results, "Higher-order olfactory neurons"; Methods).
- LHNs: about 60% (1428) of TOONs have dendrites in the LH; split into 496 cell types; about 35%
  matched to light-level data. KCs, by contrast, fall into 15 types (same section). Later the
  text gives 569 morphological cell types broken into 642 connectivity types (Results,
  "Stereotypy in superior brain olfactory neurons").
- DNs: about 350 to 600 per hemisphere; 345 confirmed DNs in the hemibrain; only 11 are early
  (layer 3 or 4) with respect to olfaction (Results, "Layers..." and "Connections to the motor system").

Connectivity (hemibrain, right AL)
- ALRN output: 43% (ORNs) and 48% (TRN/HRNs) to ALLNs; 34% (ORNs) and 41% (TRN/HRNs) to ALPNs;
  remainder to ALRNs or other targets (Results, "Antennal lobe receptor neurons").
- ALRN-ALRN connections occur almost exclusively within a type, for example DA1 to DA1 but not
  DA1 to DA2 (same section, "data not shown").
- Pheromone ORNs (DA1, DL3, VA1v) are among those with the least ALLN input onto their terminals
  (same section).
- Laterality: contralateral ORNs give more to, and receive more from, ALLNs than ipsilateral ORNs;
  ipsilateral input has stronger feedforward connections to ALPNs (Results; Discussion,
  "Class-level connection motifs").
- uPN dendrites: ALRN input fraction ranges 16 to 71% across uPN types, ALLN input 15 to 70%
  (Results, "Connectivity of olfactory projection neurons", Figure 7D). mPNs receive less total
  input and a smaller ALRN share than uPNs (30% vs. 50%).
- In glomeruli with more than one uPN type, the second uPN is usually from the GABAergic vPN
  lineage and receives significant input from the first, likely cholinergic, uPN (same section).
- PN dendritic outputs: uPNs have hundreds of presynapses and thousands of outgoing connections
  from dendrites; 56 to 75% of these are onto ALLNs, the rest onto other ALPN dendrites (same section).
- ALLNs: about half feed back strongly onto ALRN axons; ALLNs of lineages v2 and v send very
  little to ALRNs (1.2 to 5.2%) compared with others (>16% of their outputs) (Results, "Antennal
  lobe local neurons"). Strong ALLN-ALLN connectivity arises mostly from broad lateral-lineage
  ALLNs. A bilateral pair of broad il3LN6 neurons (likely analogue of larval Keystone LNs)
  receives fivefold more contralateral ORN input and provides strong presynaptic inhibition onto
  ORN terminals. Regional vLNs receive more than 10 times as much ipsi as contra ORN input.
- Sparse ALLNs form a local network around thermo/hygro glomeruli (same section).
- Centrifugal feedback into the AL (AL-MBDL1) targets ALLNs (14 patchy lLN2P and a pair of broad
  lLN2F_b), not PN dendrites or ORN axons (Results; Discussion).
- Layers: a probabilistic graph traversal from ALRNs (traversal probability = input fraction /
  0.3, capped at 1; 10,000 runs) gives most ALPNs and ALLNs layer 2; KCs and LHNs span layers 3
  and 4; mPNs appear slightly later than uPNs. Layers 1 to 3 connect mainly forward; layers 4 to 7
  have more intra-layer connectivity; from layer 6 the direction begins to reverse (Results,
  "Layers in the olfactory system"; Methods, "Graph traversal model").
- LH: layer 3 LHNs are mainly putative GABAergic or glutamatergic (inhibitory), layer 4 LHNs more
  commonly cholinergic (Results, "Higher-order olfactory neurons"). Transmitter assigned by
  hemilineage, explicitly called "far from definitive". Layer 3 TOONs feed back onto ALPN axons
  with GABAergic axo-axonic contacts. mPNs connect to LHNs of layers 3 to 6.
- No clear subgrouping of ALPNs into subsets that serve as preferred inputs onto distinct
  target subsets (Results, Figure 9 and supplement 1).
- MBON input to LHNs is mostly onto LHN axons, PN input onto dendrites; more than 20% of layer 4
  LHN axons get MBON input; LHN to MBON connections are very few (Results, "Integration of
  innate and learned olfactory pathways"). LHAD1b2 (12 neurons) gets up to about 37% of its input
  from MBONs.
- LHCENT1-3, 5-6 and 9 predicted GABAergic; LHCENT4 glutamatergic; LHCENT7 dopaminergic
  (PPL202) (Results, "Higher-order olfactory neurons").

Stereotypy
- Neurons are as stereotyped across brains (hemibrain vs. FAFB) as across the two hemispheres of
  FAFB, by NBLAST (Results, "Stereotypy in olfactory projection neurons").
- Within-type connectivity cosine similarity for TOON cell types is about 0.75 (Results,
  "Stereotypy in superior brain olfactory neurons"). ALPN to LHN variability between data sets is
  no greater than within a data set (same section).
- Functional connectivity (Jeanne and Wilson 2018) matches structural connectivity for some LHNs
  but not many others; no clear correlation between functional strength (mV) and synapse count
  (same section).
- FAFB polyadic synapses have a mean of 11 postsynapses per presynapse (human annotation) vs.
  about 8 in the hemibrain for the same matched neurons (same section).
- Discussion: PN to KC contacts "exhibit near-random wiring" with some biases (citing Caron 2013,
  Eichler 2017, Zheng 2020), whereas PN to LHN contacts look stereotyped (Discussion,
  "Between-animal stereotypy").

### Mine
- The glomerulus is the natural input channel. 51 olfactory glomeruli plus 7 thermo/hygro.
  FlyWire's 53 ORN primary types (local data) should be compared against this list; the
  difference likely reflects VM6 subdivisions, thermo/hygro types or naming. Must check, not guess.
  (Checked later, see "Local FlyWire annotation check": 53 = 51 glomeruli with VM6 split in three.)
- In the hemibrain about 43% of ORN output goes to LNs and about 34% to PNs. A model that only
  wires ORN to PN misses most ORN output. ORN-ORN axo-axonic synapses are same-type only, so they
  can be treated as within-glomerulus self-coupling.
- uPN dendrites also make many output synapses (onto LNs and other PNs). In a rate model with a
  single node per neuron, dendritic outputs and axonal outputs are merged; this matters for PNs,
  which have both.
- The second (GABAergic) uPN in a glomerulus receives input from the cholinergic uPN. Sign of
  PNs must come from transmitter labels (FlyWire nt_type), not assumed excitatory.
- The 2581:137:2035 ratio gives a right-hemisphere scale for the ORN to PN to KC expansion
  (about 1 PN per 15 KCs) in the hemibrain. FlyWire whole-brain numbers will differ (both
  hemispheres; KCs of all classes).
- Transmitter labels for LHNs in this paper were inferred from hemilineage. FlyWire's nt_type is
  an EM image classifier (Eckstein et al.), a different method; both are predictions.

---

## 2. Dorkenwald et al. 2024, Nature: the FlyWire whole-brain connectome

### Reference
Dorkenwald S, Matsliah A, Sterling AR, Schlegel P, Yu SC, McKellar CE, Lin A, Costa M, Eichler K,
Yin Y, Silversmith W, Schneider-Mizell C, Jordan CS, Brittain D, Halageri A, Kuehner K, Ogedengbe O,
Morey R, Gager J, Kruk K, Perlman E, Yang R, Deutsch D, Bland D, Sorek M, Lu R, Macrina T, Lee K,
Bae JA, Mu S, Nehoran B, Mitchell E, Popovych S, Wu J, Jia Z, Castro MA, Kemnitz N, Ih D, Bates AS,
Eckstein N, Funke J, Collman F, Bock DD, Jefferis GSXE, Seung HS, Murthy M, and the FlyWire
Consortium. 2024. Neuronal wiring diagram of an adult brain. Nature 634:124-138.
DOI 10.1038/s41586-024-07558-y. PMCID PMC11446842. (Preprint: bioRxiv 10.1101/2023.06.27.546656.)
Volume 634, issue 8032, pages 124-138, and the 46 named authors before the FlyWire Consortium,
confirmed from the article XML.

### Read
Full text, all sections (main text, Discussion, Methods, Extended Data figure captions, data and
code availability). Supplementary information PDF and figure images not viewed.

### Paper says
Scale and version
- 139,255 proofread neurons and 54.5 million synapses between them (Main). The abstract states
  5 x 10^7 chemical synapses. Analysis uses version 783 (section "Reconstruction of a whole fly
  brain").
- The whole brain contains about 130 million synapses after filtering (Methods, "Synaptic
  connections"). About 122 million presynapses (93.7%) and 58.1 million postsynapses (44.7%) are
  attached to proofread segments (Reconstruction section). Raising postsynaptic attachment from
  44.7% to 50% would need more than 700,000 more fragments proofread (Discussion, "Limitations").
- Volume F1 score of 99.2% against a further proofreading round on 826 neurons (Reconstruction
  section; Methods, "Quality assurance").

Connection threshold
- A threshold of 5 synapses (>4) is used to define a connection; Codex connections use the same
  threshold. The authors call 5 "a reasonable but arbitrary" choice; the synapse-count
  distribution shows no bimodality (Methods, "Connection threshold"). With this threshold there
  are 2,700,513 connections between 134,181 neurons (section "Synapses and connections").
- Median in-degree 11 and out-degree 13 for intrinsic neurons at the 5-synapse threshold (same
  section).
- False negatives dominate; observed counts underrepresent true synapse numbers; nearly all
  connections with more than nine synapses are detected (Discussion, "Limitations").
- Synapse detection (Buhmann et al.) was trained on CREMI ground truth from the calyx (three
  5 x 5 x 5 um cubes, 1,965 synapses); "sensory neurons are particularly affected" by lower
  detection performance (Methods, "Synaptic connections"; Discussion, "Limitations").

Neurotransmitters and signs
- Each neuron gets one transmitter (ACh, GABA, Glu, 5-HT, DA, OA) by combining per-synapse
  predictions, assuming Dale's law. Eckstein et al. report 87% per-synapse and 94% per-neuron
  accuracy (Methods, "Synaptic connections"; section "Neurotransmitter identity").
- Rule used: cholinergic excitatory; GABAergic and glutamatergic inhibitory (section
  "Neurotransmitter identity").

Neuron classes and annotations
- Flow classes afferent, intrinsic, efferent; nine superclasses (Methods, "Neuron
  categorizations"). 118,501 neurons are intrinsic. 5,375 non-visual sensory neurons, mostly
  entering via nerves to the AL or SEZ (section "Afferent and efferent neurons").
- More than 8,400 cell types from the companion paper (Schlegel et al. 2024) (section "Cell
  types and other annotations").
- In the information-flow UMAP, Kenyon cells fall into two clusters: one reached very early from
  ORNs, the other reached early from VPNs (section "Analysis of information flow").
- The MB and central complex show little crosstalk with SEZ neuropils (section "From connectome
  to projectome").
- MB principal neurons "show high variability" between brains, citing the companion paper; some
  MB connectivity was found near random, with later deviations from randomness reported (Main,
  citing refs 47 and 48).

Other caveats
- FAFB images are left-right inverted relative to the real brain; FlyWire side annotations use
  the true biological side (Methods, "Correction of left-right inversion").
- Only chemical synapses; no electrical synapses (section "Synapses and connections").
- Inhibition can be shunting in some fly neurons, and an inhibitory synapse conductance can be
  ten times higher than an excitatory one (Discussion, "Connectome analysis", citing refs 100 and
  101). Prior simulations assume strength proportional to synapse count.
- Most fly neurites carry both pre- and postsynapses; the dendrite-to-soma-to-axon picture does
  not apply for non-sensory fly neurons (section "Neurons and glia").

### Mine
- Our local W.npz (at least 5 synapses per pair) matches the Codex 5-synapse convention.
- Synapse detection is weaker for sensory neurons. ORN to PN and ORN to LN weights in FlyWire may
  be undercounted relative to central connections. A model may need a separate gain on ORN
  outputs rather than using raw counts.
- Postsynaptic attachment of 44.7% means many inputs onto twigs are missing. KC claws are on
  dendritic twigs; KC input counts may be undercounted. Ratios within a neuron's input are more
  trustworthy than absolute counts (inference, not tested by the paper).
- Glutamate is treated as inhibitory by default. That is a convention, not a measurement at each
  synapse.
- Side labels in our neurons.pkl should be biological sides (assuming they come from Codex).

---

## 3. Schlegel et al. 2024, Nature: whole-brain annotation and multi-connectome cell typing

### Reference
Schlegel P, Yin Y, Bates AS, Dorkenwald S, Eichler K, Brooks P, Han DS, Gkantia M, dos Santos M,
Munnelly EJ, Badalamente G, Serratosa Capdevila L, Sane VA, Fragniere AMC, Kiassat L, Pleijzier MW,
Stürner T, Tamimi IFM, Dunne CR, Salgarella I, Javier A, Fang S, Perlman E, Kazimiers T,
Jagannathan SR, Matsliah A, Sterling AR, Yu SC, McKellar CE, FlyWire Consortium, Costa M,
Seung HS, Murthy M, Hartenstein V, Bock DD, Jefferis GSXE. 2024. Whole-brain annotation and
multi-connectome cell typing of Drosophila. Nature 634:139-152. DOI 10.1038/s41586-024-07686-5.
PMCID PMC11446831. Author list and pages from the article XML. (Preprint title: "Whole-brain
annotation and multi-connectome cell typing quantifies circuit stereotypy in Drosophila",
bioRxiv 10.1101/2023.06.27.546055.)

### Read
Full text, all sections (main text, Discussion, Methods including the KC model, Extended Data
figure captions, data availability). Supplementary data files and figure images not viewed.

### Paper says
Annotation hierarchy
- Four levels: flow > superclass > class > cell type, plus hemilineage and morphology group
  (section "Hierarchical annotation of a connectome"; Methods, "Hierarchical annotations").
  Class is sparsely annotated (43%) in the central brain; 98% of central brain neurons have a
  terminal cell type. Over 870,000 annotations for 139,255 neurons.
- Two cell type columns: hemibrain_type (one or more hemibrain types) and cell_type (refinement
  or non-hemibrain type); cell_type takes precedence when both exist (Methods, "Cell typing").
- 8,453 terminal cell types: 3,643 hemibrain-derived and 4,581 new (Abstract; Methods).
- For sensory neurons, side means the nerve the neuron enters by (Methods, "Soma position and side").
- Olfactory, thermosensory and hygrosensory neurons of the AL were identified "through their
  connectivity to cognate uniglomerular projection neurons" and NBLAST matching to hemibrain
  neurons (Methods, "Sensory and motor neurons"). That is how glomerulus labels for ORNs were
  assigned in FlyWire.
- The central brain receives 5,512 sensory and 2,362 ascending neurons (section "Hierarchical
  annotation"). Only 18% of central brain synaptic input comes from peripheral sensory neurons;
  55% from the optic system; 25% from ascending neurons.
- Sample artefact: some neurons have dark cytosol that degrades segmentation and synapse
  detection; "anecdotally" this happens much more often in sensory neurons. Example: the left
  DM3 adPN axon (Methods, "Biological outliers and sample artefacts"; Extended Data Fig. 5F).
  Such neurons are flagged as status outlier_seg.
- Hemilineages: 120 lineages and 183 hemilineages for 88% (30,233) of central brain neurons;
  MBp4, which makes KCs, has 1,335 neurons counting both hemispheres (section "A full atlas of
  neuronal lineages").

Edge reliability (FlyWire left, right and hemibrain)
- Graph of 139,255 nodes and around 15.1 million weighted edges (Main).
- Edge weights correlate within brains (Pearson R = 0.97) and across brains (R = 0.8) (section
  "Interpreting connectomes").
- 53% of hemibrain edges also found in FlyWire; 61% left to right and 59% right to left within
  FlyWire. A 1-synapse hemibrain edge has a 42% chance of appearing in one FlyWire hemisphere and
  16% in both. Edges of more than ten synapses are found again more than 90% of the time; these
  are 16% of edges but about 79% of synapses (same section, Fig. 4f,g).
- In normalized terms, edges at or above 0.9% of the target type's input persist more than 90%
  of the time; about 7% of edges, holding 54% of synapses. Edges above 2.6% (or 31 synapses)
  persist at 99% and are called strong (same section).
- A 30-synapse edge on FlyWire left averages 31 synapses on the right, but 25% of such edges have
  21 or fewer on the right (same section, Fig. 4h).
- A technical noise model (rescale by postsynaptic completion rate, resample, add/remove synapses
  with precision 0.72 and recall 0.77) explains on average 65% of observed left-right edge-weight
  variability. Heuristic: weight differences of 30% or less may be technical noise (same
  section; Methods, "Technical noise model"). The calyx left completion rate used is 52.5%.
- Normalized weights (fraction of target's total input) are more robust to technical noise than
  raw counts (Methods, "Connectivity normalization").
- KCs and ALRNs were excluded from the connectivity stereotypy analysis (Methods, "Connectivity
  stereotypy analyses").

Mushroom body
- KC counts: 2,597 (FlyWire right), 2,580 (FlyWire left), 1,917 (hemibrain); 30% more per
  hemisphere in FlyWire (section "Variability in the mushroom body").
- Five main KC types: KCab, KCab-p, KCg-m, KCa'b', KCg-d. KCab, KCa'b' and KCg-m are the main
  recipients of "largely random" olfactory input (citing Caron 2013 and Li 2020; "but see"
  Zheng 2022) from around 130 ALPNs comprising 58 canonical types (same section).
- KCg-m (and less so KCg-d and KCa'b') are almost twice as numerous in FlyWire as in the
  hemibrain; KCab and KCab-p are similar (Fig. 5c).
- KCg-m makes 32% of KC presynapses and receives 45% of KC postsynapses in all datasets; about
  55% of ALPN output to KCs goes to KCg-m (Fig. 5d,e).
- K, the number of ALPN types (glomeruli) a KC gets input from, for KCg-m: 5.74 (FlyWire left),
  5.89 (FlyWire right), 8.76 (hemibrain) (Fig. 5f). K computed from uniglomerular ALPN input,
  counting how many of the 58 glomeruli a KC gets any input from, with no synapse threshold.
  Thresholding lowers K but the FlyWire vs. hemibrain difference persists (Methods, "Calculating
  K"; Extended Data Fig. 7g).
- The APL is a single large GABAergic neuron providing inhibitory feedback; APL output share to
  KCg-m is constant across hemispheres, so each KCg-m gets less excitation and less inhibition
  with a similar E/I ratio (Fig. 5g,h).
- KCa'b' uses reduced K plus reduced ALPN to KCa'b' connection strength (Extended Data Fig. 7f).
- Technical bias: total postsynapses and postsynapse density in the MB lobes are more than double
  in the hemibrain compared with FlyWire, largely from KC-KC connections (rosettes along axons),
  which are much more frequent in the hemibrain. APL makes about twice as many synapses onto KCs
  in the hemibrain (Methods, "Connection weight normalization and synaptic budget analysis";
  Extended Data Fig. 7a-d).
- MB postsynaptic completion: 57.2% (FlyWire left) and 60.7% (FlyWire right) vs. 81.3%
  (hemibrain) (Extended Data Fig. 7A caption).
- KC model (Methods, "KC model"): linear rate model h = W r_PN; W has K entries of 1 - alpha and
  N - K entries of -alpha per row; alpha = A/M with A = 100 (arbitrary) and M the KC count;
  dimension dim(h) = (Tr C)^2 / Tr(C^2). Optimal K is lower for FlyWire KCg-m than hemibrain
  KCg-m, consistent with observed values (Fig. 5k). Stated limits: binary weights, uniform APL
  inhibition, linear model, constant K.

Cell type stereotypy
- Mean difference in cells per type: 0.3 (plus or minus 1.8) within brains and 0.8 (plus or
  minus 10) across brains; about one in six types differ left vs. right (section "Cell types are
  highly stereotyped").
- Over 50% of the connectome graph (edges) is not reproduced between brains; these edges are
  mostly weak (Discussion, "Have we collected a snowflake?").

### Mine
- FlyWire ORN glomerulus labels were assigned by connectivity to cognate uPNs. Using those labels
  to define ORN-to-uPN channels is partly circular: an ORN is labelled DA1 because it connects to
  DA1 uPNs. The labels are still the best available, but channel purity cannot be tested with
  them.
- K in FlyWire (about 5.7 to 5.9 for KCg-m) is lower than in the hemibrain. Classic models that
  use K around 6 to 7 for all KCs need to check FlyWire per KC type (I have not computed this).
- For KCs, raw input counts in FlyWire are biased by lower MB completion and by fewer KC-KC
  synapses. A model should normalize APL and PN inputs per KC (fraction of input) or per budget,
  as this paper does.
- KC-KC axonal connections in W are likely undercounted relative to the hemibrain and of unclear
  function. Decide explicitly whether to keep them; the hemibrain-based Schlegel 2021 graph
  removed them as false positives.
- Edges of more than 10 synapses (or at least 0.9% of target input) are the reliable core. Our W
  at 5 or more synapses includes a band of 5 to 10 synapse edges that is less reproducible.
- Sensory neurons are more often affected by dark-cytosol artefacts. Check outlier_seg status on
  ORNs if available.

---

## 4. Caron et al. 2013, Nature: random convergence of glomerular inputs onto KCs

### Reference
Caron SJC, Ruta V, Abbott LF, Axel R. 2013. Random convergence of olfactory inputs in the
Drosophila mushroom body. Nature 497(7447):113-117. DOI 10.1038/nature12063. PMCID PMC4148081
(author manuscript).

### Read
Full text, all sections of the PMC author manuscript (main text, Methods including statistics,
figure captions 1 to 4). Supplementary figures and Supplementary Table 1 not available in the
file and not read. This is a light-microscopy tracing study, not EM.

### Paper says
Method
- PA-GFP photolabelling of a single KC per fly, then dye electroporation into each claw to label
  the single PN bouton and its glomerulus (main text; Methods). Male flies, 1-3 days old
  (Methods, "Photolabelling"). Functional check: stimulating a glomerulus and filling an
  activated microglomerulus labelled a PN of the stimulated glomerulus (n = 10) (Fig. 2).
- Each claw receives input from only one PN bouton; a bouton contacts many claws, forming a
  microglomerulus (main text, citing refs 8-10, and supported by single-PN labelling, n = 665 in
  text, n = 684 in Fig. 1e caption).

Numbers
- KCs have 2 to 11 claws, average 7 (n = 200) (main text, Fig. 1).
- First set of 100 random KCs: 84 alpha/beta, 14 alpha'/beta', 2 gamma; 100 more gamma KCs
  were then targeted with Fru-GAL4 (main text). Each MB is cited as containing about 1000
  alpha/beta, 370 alpha'/beta' and 670 gamma KCs (ref 15).
- On average 3 glomerular inputs identified per KC (not all claws could be filled) (main text).
- 683 inputs onto 200 KCs; 654 from PNs of 49 of the 51 AL glomeruli (DA3 and VL1 absent from
  the data, although their boutons are seen in the calyx); 29 from other regions, of which 11
  from thermosensory pseudoglomeruli; 665 connections used for statistics (main text; Fig. 3).
- Input frequency is non-uniform: DA1 and DC3 each give 5.1% of connections, reflecting more
  calycal boutons for those PNs (main text).
- Only 11 of 200 KCs receive two inputs from the same glomerulus, none three or more; this matches
  the shuffled null (Fig. 4b).
- 508 of 1378 possible glomerulus pairs appear; frequencies of pairs, trios and quartets match
  the shuffle (Fig. 4a,c). The DA1-DC3 pair converges on nine KCs.
- No structure by sensillum type, odour response profile, PN overlap in calyx or lateral horn,
  zonal topography, PN lineage, or Fru expression; SVD finds no structure beyond the non-uniform
  input frequencies (main text; Methods; Fig. 4d-h).
- A small but significant difference exists between inputs to alpha/beta and gamma KCs
  (p < 0.001); analyses split by class found no further difference (main text).
- Null model: shuffle the list of glomerular connections across KCs, keeping per-glomerulus
  frequency and per-KC input count; 1000 shuffles (Methods, "Statistical analyses").
- Stated limit: only one KC per fly, so small subsets of KCs with determined inputs cannot be
  excluded (main text).

### Mine
- The null model "random draws from the observed non-uniform glomerulus distribution, with each
  KC's claw count fixed" is the baseline that later EM studies (Zheng 2022, Li 2020) test against.
  It is also a clean recipe for a shuffled-wiring control on FlyWire: keep each KC's number of PN
  inputs and each glomerulus's total KC output, permute the pairing.
- The average of 7 claws counts claws, not distinct glomeruli. Distinct glomeruli per KC (K) can
  be lower because of repeats; Schlegel 2024 reports K about 5.7 to 5.9 for FlyWire KCg-m.
- This dataset is male flies; FAFB is female. The papers read here do not say whether sex
  differences affect KC sampling.

---

## 5. Zheng et al. 2022, Current Biology: structured sampling of PN input by KCs (FAFB, manual)

### Reference
Zheng Z, Li F, Fisher C, Ali IJ, Sharifi N, Calle-Schuler S, Hsu J, Masoodpanah N, Kmecova L,
Kazimiers T, Perlman E, Nichols M, Li PH, Jain V, Bock DD. 2022. Structured sampling of
olfactory input by the fly mushroom body. Current Biology 32(15):3334-3349.e6.
DOI 10.1016/j.cub.2022.06.031. PMCID PMC9413950 (author manuscript; fetched through NCBI efetch
because Europe PMC full text returned HTTP 500). Preprint: bioRxiv 10.1101/2020.04.17.047167.

### Read
Full text, all sections of the author manuscript (Summary, Introduction, Results, Discussion,
STAR Methods, figure captions 1 to 7, key resources table). Supplementary Tables S1 to S4 and
Figures S1 to S7 were not in the file (a Europe PMC supplementary download returned a 296-byte
XML error), so the list of core community PN types (Table S2) was not read.

### Paper says
Data and method
- FAFB EM, right hemisphere. KCs randomly sampled from a cross-section of the pedunculus (2740
  seed nodes on section 4186); 440 KCs reconstructed manually and 916 with segmentation-assisted
  tracing; 1,356 KCs in total, 7,102 claws, about 62% of all claws on the right side (Results,
  "Reconstruction of the PN-to-KC network"; Methods, "Random sampling of KCs").
- Claws per KC 5.2 plus or minus 1.6 (mean plus or minus s.d.) (Fig. 1F). Earlier values quoted:
  6.8 plus or minus 1.7 (Caron 2013) and per-class values from ref 32 (Methods).
- About 9% of claws get input from mPNs, thermo/hygro PNs, LHNs, APL, MBONs, or have fewer than
  3 synapses; the analysis uses the 91% of claws with uniglomerular olfactory PN input (Methods).
- Claws were partially reconstructed in the segmentation-assisted set: enough to identify the PN
  bouton and annotate at least 3 synapses (Methods, "Automated segmentation-assisted tracing").
- KC subtypes alpha/beta-p and gamma-d get non-olfactory input in accessory calyces and were
  excluded (Methods, "Manual tracing of KCs").
- Introduction states the MB has about 2,200 KCs per side, 35 MBON types comprising about 44
  MBONs, about 150 olfactory PNs from 51 olfactory glomeruli, and each KC samples about 6-8 PNs
  (citing earlier work).

Findings
- Input is non-uniform: PN number per glomerulus and boutons per PN vary. DA1, VA1v (sex
  pheromone) and DA2 (geosmin) have many PNs but few boutons per PN; DC4 has few of both (Results,
  "Non-uniformity"; Fig. 2).
- Against a "random bouton" null (each claw assigned a random bouton; 10,000 networks), a "core
  community" of mostly food-responsive PN types converges onto KCs above chance (Fig. 3B). The
  observed number of claws receiving core community input is 1,916 vs. 1,421.7 plus or minus 35.7
  under the null (z = 13.8) (Fig. 3C).
- Core community boutons have more claws per bouton: 17.4 plus or minus 9.3 vs. 11.5 plus or
  minus 7.4 (Fig. 3D). Food-responsive PNs: 15.66 vs. 10.53 claws per bouton, 162.95 vs. 100.06
  claws per glomerulus (Fig. 3H,J).
- Structure is dominated by alpha/beta and alpha'/beta' KCs; gamma KCs show little structure
  (Results; Fig. S4, not read).
- A "random claw" null (keeps claws per bouton and claws per KC) still shows the core community
  but captures more structure (Fig. 4). A "local random" null (each claw assigned to one of its
  five nearest boutons) captures the core community: 1,890.6 plus or minus 22.5 vs. observed
  1,916 (Fig. 5B), and core z-scores are no longer elevated (Fig. 5E,F).
- Interpretation by the authors: structure comes from (1) overlap of food PN axons with alpha/beta
  and alpha'/beta' KC dendrites in the calyx periphery and (2) preferential ensheathment of food PN
  boutons (Results, "Preferential ensheathment" and "Spatial structure"). Core boutons are closer
  together: nearest different-type distance 10.9 plus or minus 6.8 vs. 18.6 plus or minus 7.4 (units
  not given in the caption) (Fig. 6C).
- A similar core community appears in the hemibrain; reanalysing Caron 2013 data finds none,
  and subsampling FAFB to Caron's size also hides it (Results, "Comparison with other datasets").
- About 92% of FAFB PN-KC pairs connect through a single bouton-claw contact (Methods,
  "Comparison of postsynaptic KC counts").
- Per-PN-type fraction of KC connections correlates between FAFB and hemibrain, r^2 = 0.83, with a
  3-synapse threshold (Fig. 1G,H).
- The core community in the calyx is nearly identical to a PN subnetwork formed by axo-axonic
  synapses in the LH (Bates et al. 2020, Fig. 3F) (Discussion).
- Discrimination model (Methods, "Modeling of a Discrimination Task"): based on Litwin-Kumar 2017
  code; 10 stimulus odours, two random categories; PN activity per type from a rectified unit
  Gaussian plus Gaussian noise (s.d. 0.4); KC activity = PN activity times the observed synapse
  count matrix, without threshold in this work; maximum-margin classifier; 2,200 KCs (844 extra
  KCs drawn from the traced population). Random-glomerulus networks perform best; realistic
  networks do worse unless all signal goes through community PN types (Fig. 7).

### Mine
- FlyWire contains these same right-hemisphere KCs and PNs (FAFB), now fully proofread. The core
  community structure should be visible in our W. A good sanity check before building the model:
  compute per-glomerulus claw counts and the random-bouton z-scores on FlyWire PN to KC edges.
  Note FlyWire edges are neuron-level synapse counts, not bouton-claw units.
- For a model, KC input structure is not purely random. If the model's KC layer is built from the
  real W, the structure is included automatically. If a random control is built, the "random
  claw" or "local random" null is the fair one; "random glomerulus" is unrealistically uniform.
- Thresholding matters: this paper uses 3 synapses per claw; our W uses 5. Some real PN to KC
  contacts below 5 synapses are dropped from W. Claw synapse counts are not given in this text, so
  I cannot say what fraction is lost; check on the full FlyWire data if needed.
- The authors' discrimination model is linear (no KC threshold). It does not test sparse coding
  with APL inhibition.

---

## 6. Bates et al. 2020, Current Biology: complete inventory of PNs in FAFB and LH wiring

### Reference
Bates AS, Schlegel P, Roberts RJV, Drummond N, Tamimi IFM, Turnbull R, Zhao X, Marin EC,
Popovici PD, Dhawan S, Jamasb A, Javier A, Serratosa Capdevila L, Li F, Rubin GM, Waddell S,
Bock DD, Costa M, Jefferis GSXE. 2020. Complete connectomic reconstruction of olfactory
projection neurons in the fly brain. Current Biology 30(16):3183-3199.e6.
DOI 10.1016/j.cub.2020.06.042. PMCID PMC7443706 (fetched through NCBI efetch).
Correction to the candidate list: the candidate "Bates et al. 2020 Current Biology on the lateral
horn" is this paper; its title is about PNs, and it includes the LH connectivity analysis.

### Read
Full text, all sections (Summary, Results, Discussion, STAR Methods, figure captions 1 to 7
which are embedded in the text). Supplementary Document S1 (Figures S1 to S7) and Data S1 to S4
not read.

### Paper says
PN inventory (FAFB right hemisphere, manual CATMAID tracing)
- 347 PNs with dendrites in the right AL: 164 uniglomerular and 183 multiglomerular, "2-3 times
  more than previously reported" (Results, "A Full Account"). (Schlegel 2021 later quotes 181
  mPNs for the same set; the number here is 183.)
- AL finalized at 51 olfactory and 7 non-olfactory glomeruli (Results; Methods, "Antennal Lobe
  Model").
- 80 uPN types defined by hemilineage, glomerulus and tract. All members of 58 uPN types were
  also reconstructed on the left; left vs. right numbers vary by 1.1 plus or minus 0.3 SD for
  10/58 types (Results). Discussion: up to 50% variation (2 RHS vs. 4 LHS VA1d uPNs) in about 17%
  of cases. DA1 and DA2 uPN counts LHS/RHS 7/8 and 6/5.
- Most uPNs cholinergic; mPNs split between cholinergic and GABAergic; cholinergic PNs sparser in
  glomerular innervation than GABAergic (Fig. 1F,G). Transmitters assigned by hemilineage plus
  literature: adPN (BAMv3) ACh; vPN (BAla1, mlALT) GABA; lPN ACh; l2PN unassigned; lvPN ACh;
  VUMa2 octopamine (Methods, "PN Types and Putative Neurotransmitters").
- Glomerulus assignment for PNs by NBLAST against FlyCircuit light-level PNs plus manual checks
  (Methods, "Bridging EM and light-level Data").
- Glomerulus meshes from uPN dendrite KDEs; validated on about 32,000 sensory-neuron synapses:
  82.4% assigned correctly, 5.4% wrongly, 12.2% unassigned (Methods, "Antennal Lobe Model").
- mPN cell types provisionally estimated at about 100 (Methods, "PN Classification").
- VC5/VM6 naming confusion noted; a large glomerulus with three uPNs from two lineages, possibly
  thermo/hygrosensory (Methods, "Antennal Lobe Model"). (Schlegel 2021 later renamed VC5 to VM6.)

Synaptic organization of PN axons
- LH and calyx (CA) are the main targets by PNs and synapses. LH receives almost all of the AL's
  feedforward inhibition, although GABAergic synapses are only about 15% of its olfactory input
  (Results, "The Synaptic Organization").
- PN axons in the LH get heavy input, in the CA very little: the DP1m uPN receives 1,236 inputs
  on its LH axon and 50 in the CA (same section).
- LH axonal postsynapse density 0.19 plus or minus 0.008 (SEM) per micron; presynapse density
  1.14 plus or minus 0.008 (cholinergic uPNs) vs. 0.47 plus or minus 0.02 (GABAergic PNs) per
  micron; about 12 postsynaptic sites per presynapse on average (same section; Fig. 2D,E).
- Glomerulus volume correlates with number of PN axonal output synapses (Pearson r = 0.78,
  p < 0.001). DM1 has 3,898 feedforward presynapses: 86% cholinergic uPNs, 9% cholinergic mPNs,
  2% GABAergic PNs. VL1 has 2,404: 30% cholinergic uPNs, 36% cholinergic mPNs, 26% GABAergic (same
  section; Fig. 2F,G).
- Left and right homologs of 7 uPN types differ in total pre- and postsynapses by only 12%
  (Fig. 2I). Synapse number compensates for cell number for DA1 and DA2; VA1d compensates only
  partly (1.3 times rather than 1 times) (Discussion).
- Axo-axonic PN-PN connections are common in the LH and rare in the CA. 26% of PNs are strongly
  connected (weighted degree at least 50); only 7.4% of edge weight is reciprocated vs. 29.7% in a
  proximity null; 13 communities, for example a pheromone community (DA1, DL3, DC3, VA1v) (Results,
  "Axo-axonic Network"; Fig. 3). DM1 uPN is a local hub onto other food PNs such as DM4.

Lateral horn
- About 1,400 LHNs estimated (Fig. 4A caption). 82 LHNs fully reconstructed (56 LHONs, 26 LHLNs)
  plus 15 KCs for comparison (Results, "Feedforward Olfactory Input"). All examined LHLN types are
  GABAergic or glutamatergic.
- uPN input is 34% plus or minus 14% SD of an LHN's postsynaptic budget; PNs give 79% plus or
  minus 6% SD of KC input (same section). Only 21% of KC dendritic input is from non-PN neurons;
  for LHONs 60% and LHLNs 47% of inputs are non-PN (Results, "Neuron Class- and
  Compartment-Specific Upstream Connectomes").
- LHONs sample 6.9 plus or minus 4.9 SD cholinergic uPNs, LHLNs 6.0 plus or minus 3.5 SD (1.5%
  input cutoff); light-microscopy values for KCs 6.0 plus or minus 1.2 SD and LHNs 6.2 (same section).
- All 82 LHNs, including local neurons, have separable dendrite and axon; LHLN axon presynapse
  density 0.22 plus or minus 0.07 SD vs. dendrite 0.08 plus or minus 0.03 SD per micron.
- About 80% of upstream partners of LHN dendrites are weak (<1% of inputs). LHLNs supply about a
  third of input to LHLN dendrites (37%), LHON dendrites (26%) and PN axons (30%), but 4.5% of LHLN
  axon input. 86% of LHLN to PN unitary connections are strong (>1%) (Results).
- LHON dendrites provide input to other LHON dendrites (13%), LHLN dendrites (14%) and axons
  (14%), and PN axons (5%).
- Two bilateral GABAergic LHPV12a1 neurons supply 5% of all PN axon input. 12% of PN axon input
  comes from putative mechanosensory LH input neurons. Ten LH centrifugal neurons (9 types)
  supply up to about 25% (average 2.5%) of input onto uPN axons; DM1 uPN axon receives 196
  connections from one LH centrifugal neuron; MBON-gamma5beta'2a targets LHCENT1 with 618 synapses
  (Results, "Higher-Order Brain Areas Feedback").
- KCs appear to have few dendritic presynapses (Discussion, "Structural Differences").
- Summary counts in Fig. 7B caption (per hemisphere, compiled from literature and this work):
  1,400 ORNs, 2,200 KCs, about 200 AL LNs, 347 PNs, 35 MBONs, 10 MB-LH centrifugal, 8 AL feedback,
  100 DANs, 1 APL, 1 DPM, 560 LHLNs, 830 LHONs.
- Larva to adult scaling: glomeruli 21 to 51; AL LNs, uPNs and mPNs increase by factors of 5, 6
  and 14; mPN cell types from 14 to an estimated 100 (Discussion, "Scaling Up").

### Mine
- PN axons in the LH receive large inhibitory and modulatory input (LHLNs, LHCENTs, LHPV12a1,
  axo-axonic PN input), but PN boutons in the calyx receive little. A single-node PN in a rate
  model merges these. Calyx output may therefore be modulated by LH-local inhibition in the
  model even though anatomy suggests the calyx branch is relatively clean. This is a known
  limit of point-neuron models; it may matter for KC responses.
- KC input is about 79% from PNs (manual FAFB, 15 KCs). In FlyWire W, the PN share of KC input
  can be checked directly; if it is much lower, attachment or thresholding effects are likely.
- LHNs receive only about 34% of input from uPNs. LH responses will depend heavily on non-PN
  inputs in any model on the full wiring.
- The counts here (164 uPN, 183 mPN, right hemisphere) are the manual FAFB reference that FlyWire
  ALPN annotations derive from (FlyWire ALPN 685 total in our local data across both sides and all
  classes, to be checked).

---

## 7. Li et al. 2020, eLife: the hemibrain mushroom body connectome

### Reference
Li F, Lindsey JW, Marin EC, Otto N, Dreher M, Dempsey G, Stark I, Bates AS, Pleijzier MW,
Schlegel P, Nern A, Takemura S, Eckstein N, Yang T, Francis A, Braun A, Parekh R, Costa M,
Scheffer LK, Aso Y, Jefferis GSXE, Abbott LF, Litwin-Kumar A, Waddell S, Rubin GM. 2020.
The connectome of the adult Drosophila mushroom body provides insights into function.
eLife 9:e62576. DOI 10.7554/eLife.62576. PMCID PMC7909955. Authors, volume and article number
confirmed from the XML.

### Read
Full text, in part. This is a very long paper (about 56,800 words of text and captions). Read:
Abstract; Introduction; Results from "An updated MB cell type catalog" through "Segregation of
information flow through the MB" (KCs, DANs, MBONs, atypical MBONs, all four calyces, randomness
and structure, segregation), with the captions of Figures 1 to 7 and 9 to 15 and their
supplements (Figure 8 atypical-MBON supplement captions skimmed only in truncated form); the
Results sections "Structure of DAN connectivity" and "Feedback from MBONs to DANs" (text only);
Discussion sections "Advantages, limitations and challenges", "Comparison with the larval MB",
"Sensory input to KCs" (with Figure 38 caption) and "Sub-compartmental modulation by DANs";
all of Materials and methods.
Not read: Results on MBON downstream targets, MB to central complex pathways, MBON-to-MBON
networks, atypical MBON networks and motor paths, inputs to individual DANs and PAM subtypes
(the Results from "Downstream targets of MBONs" to "Atypical MBONs provide a direct path to motor
control", and from "Inputs to individual DANs" to the end of Results); Discussion sections from
"Functional implications of DAN input heterogeneity" to "Concluding remarks"; videos and data
files.

### Paper says
Data and methods
- All analyses use hemibrain v1.1 (one female fly, right hemisphere essentially complete)
  through neuPrint (Methods, "Connectivity and morphological data"). Thresholds, when used, are
  stated per figure; otherwise all connections are included.
- In the MB lobes more than 80% of predicted synapses were assigned to identified neurons
  (Discussion, "Advantages, limitations and challenges"). The paper lists gap junctions and
  non-synaptic modulation as invisible to the connectome, and correlated activity as probably
  the largest uncertainty in mapping synapse counts to function (same section).
- Effective two-step connectivity: normalize each connectivity matrix so that inputs to each
  postsynaptic cell sum to 1, then multiply (Methods, "Calculation of multi-step effective
  connectivity").

KC counts and types (right hemisphere, hemibrain)
- 1927 KCs in 14 subtypes (Results, "KCs"):
  - gamma: 701 total = 590 KCgamma-m, 99 KCgamma-d, 8 KCgamma-t, 4 KCgamma-s.
  - alpha'/beta': 337 total = 91 ap1, 127 ap2, 119 m.
  - alpha/beta: 889 total = 60 p, 223 s, 354 m, 252 c.
- By input modality: 1664 olfactory KCs, 102 olfactory plus thermo/hygrosensory KCs, 161
  olfactory plus visual KCs (Results, "Segregation of information flow"). alpha/beta-p,
  gamma-d and gamma-s1 KCs get more than 90% of input from visual neurons; gamma-s2,3,4 get
  more than 50% from thermo/hygrosensory PNs.
- The main calyx holds the dendrites of 90% of KCs; the three accessory calyces (ventral,
  dorsal, lateral) carry mainly non-olfactory input (Results, "Sensory inputs to the KCs").
- KCs are born from four neuroblasts; the alpha/beta KCs form four equal groups that occupy
  separate calyx subregions, but their axons mix in the lobes (Results, "alpha/beta KCs").

PN to KC input
- 126 PNs innervate the main calyx at a threshold of 25 synapses, and two innervate the lateral
  accessory calyx (Fig. 2A caption). The Fig. 2D caption describes generally 3 to 4 PNs per
  glomerulus reaching the MB and about 6 claws per KC, each claw innervated by a single PN.
- Main calyx (1757 KCs): 129 uPNs supply 63.6% of KC input; KC-to-KC synapses 11.9%; APL 9.5%;
  MB-C1 4.6%; centrifugal neurons 1.3%; MB-CP2 1.0%; 23 olfactory mPNs and thermosensory mPNs
  (35) and uPNs (19) also contribute (Fig. 9A caption).
- A PN axon ends in about 6 boutons on average in the calyx. Bouton counts per KC (as worded
  in the paper): alpha'/beta' 4.40 plus or minus 1.58; alpha/beta 4.67 plus or minus 1.78;
  gamma 8.49 plus or minus 2.17 (Results, "Main calyx").
- Average 5.6 dendritic claws per KC in the main calyx (Results, "Randomness and structure").
- Visual input in the ventral accessory calyx: VPNs 46.1%, local visual interneurons 24.6%,
  KC-KC 10.8%, APL 9.1% of input to gamma-d KCs; these synapses lack claws (Fig. 10A caption).
  Dorsal accessory calyx (60 alpha/beta-p KCs): VPNs 9.8%, LVINs 57.8%, KC-KC 13.3%, APL 10.9%
  (Fig. 11 caption). Lateral accessory calyx: more than 90% of input from two thermosensory PNs
  (VP3+ vPN, VP2 adPN), and much less KC-KC and APL input (Results; Fig. 12 caption).

Random versus structured sampling
- Test: binary uPN-to-KC matrix at a threshold of 5 synapses; PCA compared with shuffles that
  keep each KC's number of inputs and each uPN's overall connection probability (Results,
  "Randomness and structure"; Fig. 13A caption).
- Three PCs exceed the random model. Much of this is due to KC class: alpha'/beta' and alpha/beta
  KCs are skewed toward highly represented glomeruli, most notably DP1m and DM1, while gamma KCs
  sample more uniformly (Fig. 13B). Some structure remains after allowing type-dependent
  probabilities.
- Boutons of PNs from the same glomerulus lie closer together than those from different
  glomeruli. Shuffling claws among boutons within a radius r shows that participation ratio and
  model KC dimension are lower for the real wiring, but "the effect is modest"; it becomes
  noticeable above about 10 micrometres, strongest for alpha/beta and alpha'/beta' KCs, minimal
  for gamma KCs (Results; Fig. 14). The structure does not noticeably persist in KC-to-MBON
  outputs (Fig. 13 supplement 2).
- Discussion: structural features reduce dimensionality somewhat, and are consistent with Zheng
  et al.'s food-PN overconvergence; they likely arise from stereotyped PN axon placement plus
  local sampling ("Sensory input to KCs").

APL, DPM and other MB intrinsic neurons
- APL is GABAergic, innervates the whole MB, and provides negative feedback important for sparse
  odor coding (Fig. 3 supplement 1A caption, citing earlier work). DPM innervates the lobes and
  distal pedunculus and is reported gap-junction coupled to APL (Fig. 3 supplement 1B caption,
  citing earlier work).
- PPL201 (dopaminergic) contacts 16% of alpha/beta KCs and 25% of alpha'/beta' and gamma-m KCs in
  the calyx (Fig. 3 supplement 1G caption).

MBONs and DANs
- 15 compartments (five per lobe group), defined by overlap of DAN axons and MBON dendrites
  (Introduction; Fig. 2 caption). Each adult KC innervates 5 of 15 compartments (Discussion,
  "Comparison with the larval MB").
- All previously described MBON types found except MBON08; plus 14 atypical MBON types with
  dendrites partly outside the lobes (Results). The number of KCs connected to an MBON ranges
  from 122 (MBON10) to 1694 (MBON11) (Results, "KCs").
- KC-to-MBON synapses are cholinergic. MBON transmitter groups follow anatomy: glutamatergic
  MBONs in medial horizontal-lobe compartments innervated by reward PAM DANs; most cholinergic
  MBONs in vertical lobes with punishment PPL1 DANs; GABAergic MBONs in punishment-DAN
  compartments (Results, "MBONs").
- 158 DANs innervate the MB (Introduction). 6 PPL1 types with one cell each per hemisphere;
  15 PAM types with 3 to 26 cells per type (Results, "DANs").
- All five PPL1 DANs and 99 of 150 PAM DANs analysed receive direct MBON input; 19 of 20 typical
  and 12 of 14 atypical MBON types contact DANs; glutamatergic MBONs are biased toward feedback
  onto DANs of their own compartment (Results, "Feedback from MBONs to DANs").

Larva to adult
- First-instar larva: about 70 mature KCs (adult nearly 30 times more), 8 compartments, 7
  confirmed DANs plus 5 putative modulatory cells; each larval KC innervates all 8 compartments
  (Discussion, "Comparison with the larval MB").

Model in the paper
- Figure 38: KCs either specialized per modality or mixed, linear MBON readout. Separate KC
  populations help when valence factorizes by modality. The Discussion text defines the
  factorizable task as OR (positive if either component is positive) while the Fig. 38B caption
  says positive only if both are positive; the paper is internally inconsistent on this point.

### Mine
- KC count check (inference from arithmetic): Schlegel 2024 gives 2,597 right and 2,580 left KCs
  in FlyWire; these sum to 5,177, exactly the Kenyon_Cell count in our local neurons.pkl. The
  hemibrain right MB has 1927. So FlyWire has about 35% more KCs per side than the hemibrain;
  Schlegel 2024 attributes part of such differences to biology and part to annotation.
- For an olfactory model, KCs should be split by calyx: about 10% of KCs (visual alpha/beta-p,
  gamma-d, thermo gamma-t, alpha'/beta'-ap1) get little or no olfactory PN input. Including them
  in the "olfactory KC" population will dilute sparseness statistics. In FlyWire these may be
  identifiable by cell_type (for example KCab-p, KCg-d) rather than by class.
- gamma KCs have about twice the PN inputs of alpha/beta and alpha'/beta' KCs in this count.
  A single claw number for all KCs is a simplification; a model using the real W gets this for
  free.
- In the calyx, APL (9.5%) and KC-KC synapses (11.9%) together are about a third as large as
  uPN input in synapse count. A model on W will include APL-to-KC inhibition directly. KC
  output synapses onto MBONs are cholinergic (this paper, Results, "MBONs"); if W signs KC-KC
  synapses the same way, they act as excitation in the model. I have not checked how W signs
  them. Whether KC-KC synapses are functional is not settled by this paper.
- The PN-KC structure is real but modest in effect on dimensionality. A random-wiring control
  that keeps per-PN and per-KC degrees is the right null for any claim our model makes about
  the real wiring.

---

## Local FlyWire annotation check (my own inspection of project data, not a paper)

Read-only pandas look at data/neurons.pkl merged with data/fafb_cell_types.csv.gz on root_id.
Everything in this section is observation of our files plus my comparison with the papers above.

Observations
- class "olfactory" has 2,281 neurons: 1,134 right, 1,117 left, 30 with no side (10 of these
  are ORN_VA1v). 2 have no primary_type. Right-side ORNs per type: minimum 5, median 17,
  maximum 66.
- 53 ORN primary types. They are the 51 olfactory glomeruli with VM6 split into VM6l, VM6m and
  VM6v. The list uses the renamed glomeruli (VC3, VC5, VM6 family) of Schlegel 2021.
- Thermo/hygro sensory neurons are separate classes: hygrosensory 74 (HRN_VP4 29, HRN_VP1d 16,
  HRN_VP5 16, HRN_VP1l 13) and thermosensory 29 (TRN_VP1m 13, TRN_VP2 7, TRN_VP3a 7,
  TRN_VP3b 2). Together with the 51 olfactory glomeruli these give the 58 glomeruli of
  Schlegel 2021 and Bates 2020.
- Kenyon_Cell 5,177: right 2,597, left 2,580, matching Schlegel 2024 exactly. Types: KCg-m
  2,190; KCab 1,643; KCapbp-m 338; KCapbp-ap2 298; KCg-d 295; KCapbp-ap1 280; KCab-p 128;
  KCg-s1 2; KCg-s2 2; KCg-s3 1. No KCg-t label appears.
- ALPN 685 (right 344, left 341); sub_class uniglomerular 277, multiglomerular 400, missing 8;
  183 distinct primary types.
- APL: two neurons, one per side, class MBIN. MBON 96 (48 per side, 35 types). DAN 331 (165
  right, 166 left).

Mine
- Right-side ALPN count 344 is close to the 347 PNs with right-AL dendrites in Bates 2020.
  The uniglomerular count (277 over two sides, about 139 per side) is lower than Bates 2020's
  164 uPNs per side. The difference is probably definitional: Bates 2020 counts thermo/hygro
  uPNs and uses its own uni/multi split; FlyWire's sub_class may follow the Schlegel 2021
  ALPN classes. I have not resolved this.
- For an olfactory model, the visual KCs (KCab-p, KCg-d) and the thermo/hygro KCs
  (KCapbp-ap1 partly) can be identified by type in our data and handled separately.
- One APL per side, as in the papers, so APL feedback in a model on W is a single node per
  hemisphere, with all of its KC synapses lumped together. Whether a single-node APL is
  adequate is a question for the physiology cluster; the papers read here do not address it.

---

## Search log (in order, as typed)

All searches were Europe PMC REST queries
(https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=...&format=json&resultType=core).
1. `"Information flow, cell types and stereotypy in a full olfactory connectome"`. Found the
   eLife paper (PMC8298098) and its preprint.
2. `TITLE:"Neuronal wiring diagram of an adult brain"`. Found Dorkenwald et al. 2024.
3. `TITLE:"Whole-brain annotation and multi-connectome cell typing"`. Found Schlegel et al. 2024
   and its preprint.
4. `TITLE:"connectome of the adult Drosophila mushroom body"`. Found Li et al. 2020.
5. `TITLE:"Random convergence of olfactory inputs in the Drosophila mushroom body"`. Found Caron
   et al. 2013.
6. `AUTH:"Zheng Z" AND mushroom body AND structured AND 2022`. Found Zheng et al. 2022 plus one
   irrelevant hit (a food bibliometric paper).
7. `TITLE:"structured sampling of olfactory input by the fly mushroom body"`. Found Zheng et al.
   2022 (confirmation).
8. `AUTH:"Bates AS" AND lateral horn AND 2020`. 16 hits. Found Bates et al. 2020 Current
   Biology (the candidate "Bates 2020 lateral horn" is this PN paper). Other hits: Schlegel 2021,
   Schlegel 2024, natverse, Scheffer 2020 hemibrain, a mosquito AL paper, Eckstein 2024
   neurotransmitter prediction, Berg 2025 male CNS preprint. Not read.
9. `TITLE:"Wiring variations that enable and constrain neural computation in a sensory
   microcircuit"`. Found Tobin, Wilson, Lee 2017 eLife (PMC5440167). Not read.
10. `AUTH:"Horne JA" AND antennal lobe AND 2018`. Found Horne et al. 2018 eLife (VA1v
   glomerulus connectome, PMC6234030) and Scheffer et al. 2020. Not read.
11. `AUTH:"Eichler K" AND mushroom body AND connectome AND 2017`. 11 hits, none the larval MB
   connectome (nothing relevant).
12. `TITLE:"complete connectome of a learning and memory centre"`. Found Eichler et al. 2017
   Nature (PMC5806122). Not read.

Full-text fetches: Europe PMC fullTextXML worked for PMC8298098, PMC11446842, PMC11446831,
PMC7909955, PMC4148081; it returned HTTP 500 for PMC9413950 (Zheng) and PMC7443706 (Bates).
PMC web pages returned a reCAPTCHA page. NCBI efetch (db=pmc) returned full JATS XML for both.
Europe PMC supplementaryFiles for Zheng 2022 returned an XML error, so Zheng's supplementary
tables were not read. No WebSearch was used.

Clusters not searched in this file: FlyWire Codex documentation of glomerulus labels (the
labelling method is covered only through Schlegel 2024); male CNS and other new connectomes;
the APL's compartmentalized physiology; ORN and PN physiology (other clusters).

## Candidates not read, and why
- Tobin, Wilson, Lee 2017, eLife 6:e24838 (DM6 ORN-PN wiring in FAFB). Found, not read for
  lack of time; lower priority than whole-AL connectomes.
- Horne et al. 2018, eLife 7:e37550 (VA1v glomerulus connectome). Found, not read; single
  glomerulus, superseded in scope by Schlegel 2021.
- Eichler K, Li F, Litwin-Kumar A, et al. 2017, "The complete connectome of a learning and
  memory centre in an insect brain", DOI 10.1038/nature23455, PMC5806122 (from the Europe PMC
  record; volume and pages not checked). Larval MB; not read because the task is the adult.
- Scheffer et al. 2020, eLife (hemibrain). Found as a search hit; not read; its olfactory
  content is covered by Schlegel 2021 and Li 2020.
- Eckstein et al. 2024 (neurotransmitter prediction). Found as a search hit; not read; its
  accuracy numbers are quoted here only through Dorkenwald 2024.
- Li et al. 2020: the MBON downstream, MB-CX, MBON-MBON, and DAN-input Results sections and
  the later Discussion sections (see entry 7).
- Bates 2020 and Zheng 2022 supplementary documents and data files; Schlegel 2021 and 2024
  supplementary files.
