# The fly olfactory system: biology, models, and a model to build on the FlyWire wiring

A review for the FlyWire olfactory experiment. It is written for a reader who knows nothing
about the fly olfactory system and who will have to implement a model of it.

Six readers each took one part of the literature and wrote notes in
`/home/user/claude-sandbox/explorations/fly-writes/docs/olfaction_lit/`:
`anatomy.md`, `antennal_lobe.md`, `mushroom_body.md`, `normative_models.md`,
`simulations.md`, `language.md`. This file is the synthesis. Every claim here comes from
one of those notes files, and every claim carries the paper and the place inside it.

## How to read the citations

A citation looks like this: (Turner et al. 2008, Results "KC responses are sparse"; mushroom_body.md).
The last field is the notes file the claim was taken from.

Reading of a paper was often incomplete. Where a claim comes from a paper that the reader did
not read in full, the citation says so in square brackets:

- `[in part]` the reader read some sections and said which.
- `[second-hand]` the reader could not download the paper and read an account of it produced by
  a fetch tool. Two mushroom body papers are in this state.
- `[abstract only]` nothing beyond the abstract was read, so nothing beyond the abstract is claimed.

Claims with no bracket come from a paper read in full, which here means all main sections and
methods. Figure images were not viewed for any paper, and most supplementary files could not be
downloaded. Numbers that live only inside a figure panel are therefore absent throughout.

Sections marked "Inference" are not in any paper. They are the synthesis of this review and
should be treated as hypotheses.

## Reading status in counts

63 distinct papers have an entry in the six notes files.

| Status | Count |
| --- | --- |
| Read in full (all main sections and methods) | 43 |
| Read in part (some sections, or second-hand) | 16 |
| Not read beyond the abstract | 4 |

Notes on the counts. Three of the 43 full readings had their methods or resource tables skimmed
rather than read line by line (Prisco et al. 2021, Ahmed et al. 2023, Amin et al. 2020;
mushroom_body.md). Two of the 16 partial readings are second-hand through a fetch tool, with no
raw text obtained (Honegger et al. 2011, Campbell et al. 2013; mushroom_body.md). The four papers
known only by abstract are Hallem and Carlson 2006 (not read at all; antennal_lobe.md),
Modi, Shuai and Turner 2020 (mushroom_body.md), Endo, Tsuchimoto and Kazama 2020 and
Babadi and Sompolinsky 2014 (normative_models.md). One paper, Liang et al. 2021, was read in full
by two readers and is counted once.

The single most important gap is Hallem and Carlson 2006. It is the source of the receptor by
odor spike rate matrix that almost every model in this review uses as input, and no reader could
reach its full text. Its data are available through the DoOR package, but its methods, including
the exact stimulus and response window, were not read by anyone here.

---

# 1. The real system, stage by stage

The olfactory pathway is four processing stages deep. Odor molecules bind receptors on olfactory
receptor neurons (ORNs) in the antenna and maxillary palp. ORNs of one receptor type all project
to one glomerulus in the antennal lobe, where they drive projection neurons (PNs) and are
regulated by local neurons (LNs). PNs send axons to two places: the mushroom body calyx, where
they drive Kenyon cells (KCs), and the lateral horn. Kenyon cell axons run through the mushroom
body lobes, where mushroom body output neurons (MBONs) read them and dopaminergic neurons (DANs)
modify the KC to MBON synapses. One large inhibitory neuron per side, the anterior paired lateral
neuron (APL), spans the whole mushroom body.

## 1.1 Receptors

**Counts.** The antenna holds about 1,200 ORNs and the maxillary palp about 120. A sensillum
holds up to four ORNs (Hallem, Ho and Carlson 2004, Introduction; antennal_lobe.md). There are
about 50 ORN types, matching the 50 to 60 receptors expressed in antenna and palp
(Wilson 2013, part 1 "Anatomical Organization"; antennal_lobe.md). About 90 percent of ORNs are
in the antennae and 10 percent in the palps (Olsen and Wilson 2008, Results "Removing lateral
input to PNs") [in part] (antennal_lobe.md).

In the hemibrain connectome, about 2,600 receptor neurons project to one of 58 glomeruli of the
right antennal lobe. The paper gives 2,643 in its Methods and 2,644 in its Discussion
(Schlegel et al. 2021, Results "Antennal lobe receptor neurons"; Discussion; anatomy.md). Of the
58 glomeruli, 51 are olfactory and 7 are thermosensory or hygrosensory (Schlegel et al. 2021,
Methods "Antennal lobe glomeruli"; Bates et al. 2020, Methods "Antennal Lobe Model"; anatomy.md).

**Firing.** Spontaneous rates run from about 1 to about 30 spikes/s and are set by the receptor,
not the cell: expressing a receptor in an empty host neuron reproduces the spontaneous rate of
the wild-type neuron that normally carries it (Hallem, Ho and Carlson 2004, Results "Spontaneous
Firing Rate"; antennal_lobe.md). The average across ORNs is about 8 spikes/s
(Wilson 2013, part 1 "Some Fundamental Principles"; antennal_lobe.md). Most odor-evoked rates are
below 50 spikes/s against a maximum of about 300 spikes/s (Wilson 2013, part 2 "Some Fundamental
Principles"; antennal_lobe.md).

**Inhibition is part of the code.** The same receptor is excited by some odors and inhibited by
others. Or59b is inhibited by linalool and excited by ethyl acetate (Hallem, Ho and Carlson 2004,
Results "Signaling Mode"; antennal_lobe.md). Most odors inhibit at least one ORN type and excite
others (Wilson 2013, part 1 "Spontaneous Transduction"; antennal_lobe.md).

**Concentration changes the pattern, not only its size.** Comparing dilutions, 1-octen-3-ol
strongly activated six receptors at 10^-2 and none at 10^-4, while pentyl acetate activated eight
at 10^-2 and three of those at 10^-4 (Hallem, Ho and Carlson 2004, Results, Fig. 7C;
antennal_lobe.md).

**Dynamics.** Transduction is an odor- and receptor-specific low-pass filter. For one example
pair the half-width is 105 ms, the filter tracks fluctuations to about 6 Hz, latency is under
10 ms, and it predicts the sensillum field potential with correlation 0.94. Spike generation then
adds a biphasic differentiating filter that is similar across odors and receptors and predicts
spike rate with correlation 0.97 (Nagel and Wilson 2011, Results, Figs. 3 and 4) [in part]
(antennal_lobe.md).

**Where ORN output goes.** In the hemibrain, 43 percent of ORN output synapses go to antennal
lobe local neurons and 34 percent to projection neurons; the rest go to other receptor neurons or
elsewhere. Receptor to receptor synapses occur almost only within one type, for example DA1 to
DA1 but not DA1 to DA2 (Schlegel et al. 2021, Results "Antennal lobe receptor neurons";
anatomy.md).

## 1.2 Antennal lobe

**Convergence.** About 40 ORNs of one type converge onto about 4 PNs in each glomerulus
(Bhandawat et al. 2007, Results first section; Discussion) [in part] (antennal_lobe.md). Each PN
receives input from all ORN axons entering its glomerulus (Wilson 2013, part 2 "Convergence")
(antennal_lobe.md).

**Cell counts.** The hemibrain right antennal lobe has 338 projection neurons and 196 local
neurons in 74 cell types; about 40 percent of the local neurons are bilateral
(Schlegel et al. 2021, Results "Antennal lobe local neurons"; Discussion; anatomy.md). Manual
tracing of the FAFB volume, the volume FlyWire is built on, found 347 PNs with dendrites in the
right antennal lobe: 164 uniglomerular and 183 multiglomerular, in 80 uniglomerular types and
about 100 provisional multiglomerular types (Bates et al. 2020, Results "A Full Account";
Methods "PN Classification"; anatomy.md).

**Input budgets.** Uniglomerular PN dendrites receive between 16 and 71 percent of their input
from receptor neurons and between 15 and 70 percent from local neurons, depending on type.
Multiglomerular PNs receive a smaller receptor share than uniglomerular PNs, 30 percent against
50 percent (Schlegel et al. 2021, Results "Connectivity of olfactory projection neurons",
Fig. 7D; anatomy.md).

**The ORN to PN synapse is strong and reliable.** A single ORN spike produces a unitary
excitatory postsynaptic current of 29.0 plus or minus 2.6 pA and a unitary potential of
6.19 plus or minus 0.45 mV. Quantal analysis gives 51.4 plus or minus 7.8 release sites per ORN
axon onto one PN, quantal size 1.05 pA and release probability 0.79
(Kazama and Wilson 2008, Results, Figs. 2 and 5C) [in part] (antennal_lobe.md).

**Synapse number is matched to cell size.** Unitary current amplitude correlates with glomerular
volume (r = 0.75), while the unitary potential is the same across glomeruli, because synaptic
current is matched to the PN's input resistance (Kazama and Wilson 2008, Results, Figs. 3 and 4)
[in part] (antennal_lobe.md). This matters for any model that reads weights off synapse counts,
and is taken up in section 5.

**Depression.** The ORN to PN synapse depresses by about 40 percent at a 7 Hz basal rate and
strongly above about 50 spikes/s. Total synaptic charge grows sublinearly with input frequency,
with a shape similar to the measured PN against ORN response curve
(Kazama and Wilson 2008, Results, Figs. 8 and 9) [in part] (antennal_lobe.md).

**Inhibition is mostly presynaptic and mostly global.** Removing the antennae, which removes
about 90 percent of receptor input and so most drive to local neurons, increased PN responses in
two palp glomeruli and decreased none: 18 of 20 odors were significantly disinhibited in VM7 and
13 of 20 in VC1 (Olsen and Wilson 2008, Results, Fig. 1) [in part] (antennal_lobe.md). The
inhibition acts largely on ORN axon terminals: GABA-B receptors act purely presynaptically, shown
by expressing pertussis toxin only in ORNs, with GABA-A giving a fast early phase and GABA-B a
slow late phase (Olsen and Wilson 2008, Results, Figs. 3 to 5) [in part] (antennal_lobe.md).

**Inhibition tracks total input.** The inhibition an odor evokes correlates with total antennal
ORN spiking estimated by summing receptor responses across types (r2 = 0.73, n = 14 odors)
(Olsen and Wilson 2008, Results, Fig. 2) [in part] (antennal_lobe.md). Driving one other ORN type
to about 100 spikes/s gives only weak suppression, so each pairwise inhibitory link is weak and
many glomeruli must be active before inhibition is measurable
(Olsen, Bhandawat and Wilson 2010, Results "Lateral inhibition scales with total ORN activity")
[in part] (antennal_lobe.md). Most local neurons innervate most or all glomeruli; those
innervating fewer than half are 11 percent of the population
(Wilson 2013, part 2 "Selectivity of Lateral Inhibition", citing Chou et al. 2010;
antennal_lobe.md).

**There is also lateral excitation, and it is electrical.** Excitatory local neurons excite PNs
through gap junctions, not acetylcholine: the coupling survives cadmium and a nicotinic
antagonist and is abolished by the shakB2 gap junction mutation. The same neurons excite
GABAergic local neurons mainly through cholinergic chemical synapses. Sister PNs within a
glomerulus are also electrically coupled (Yaksi and Wilson 2010, Results, Figs. 4 to 6) [in part]
(antennal_lobe.md). This is the one circuit element that a chemical connectome cannot contain.

## 1.3 Mushroom body: Kenyon cells and APL

**Counts.** Light-level anatomy gives about 2,000 Kenyon cells per hemisphere in seven types
(Aso et al. 2014, Abstract and Table 1; mushroom_body.md). The hemibrain has 1,927 in 14 subtypes:
701 gamma, 337 alpha-prime/beta-prime, 889 alpha/beta (Li et al. 2020, Results "KCs") [in part]
(anatomy.md). FlyWire has 2,597 on the right and 2,580 on the left, about 30 percent more per
hemisphere than the hemibrain (Schlegel et al. 2024, "Variability in the mushroom body";
anatomy.md). Those two numbers sum to 5,177, which is exactly the Kenyon cell count in the
project's local `neurons.pkl` (anatomy.md, local annotation check).

**Not all Kenyon cells are olfactory.** By input modality the hemibrain has 1,664 olfactory KCs,
102 olfactory plus thermo/hygrosensory and 161 olfactory plus visual. Subtypes alpha/beta-p,
gamma-d and gamma-s1 receive more than 90 percent of their input from visual neurons
(Li et al. 2020, Results "Segregation of information flow") [in part] (anatomy.md). In FlyWire
these are identifiable by cell type: KCab-p (128 cells) and KCg-d (295 cells) in the project's
data (anatomy.md, local annotation check).

**Claws and sampling.** Each Kenyon cell dendrite ends in claws, and each claw wraps a single
projection neuron bouton. Light-microscopy tracing of 200 KCs found 2 to 11 claws, average 7
(Caron et al. 2013, main text, Fig. 1; anatomy.md). Manual EM tracing of 1,356 KCs in FAFB found
5.2 plus or minus 1.6 claws per KC across 7,102 claws (Zheng et al. 2022, Fig. 1F; anatomy.md).
The hemibrain gives an average of 5.6 claws per KC in the main calyx
(Li et al. 2020, Results "Randomness and structure") [in part] (anatomy.md). The number of
distinct glomeruli a KC samples, usually called K, is 5.74 for FlyWire left, 5.89 for FlyWire
right and 8.76 for the hemibrain, for the KCg-m subtype
(Schlegel et al. 2024, Fig. 5f; anatomy.md).

**Calyx input budget.** For the 1,757 Kenyon cells of the hemibrain main calyx, 129 uniglomerular
PNs supply 63.6 percent of input, KC to KC synapses 11.9 percent, APL 9.5 percent and the
centrifugal neuron MB-C1 4.6 percent (Li et al. 2020, Fig. 9A caption) [in part] (anatomy.md).
Manual tracing of 15 KCs gives PN input as 79 plus or minus 6 percent of KC input
(Bates et al. 2020, Results "Feedforward Olfactory Input"; anatomy.md).

**Kenyon cell biophysics.** Soma input resistance above 10 gigaohm, resting potential about
-58 mV, spontaneous firing 0.1 plus or minus 0.4 spikes/s, unitary excitatory potential
1.4 plus or minus 0.8 mV with 11.5 ms decay, and 21.5 plus or minus 5.6 mV from rest to spike
threshold (Turner, Bazhenov and Laurent 2008, Results "Synaptic drive from PNs to KCs";
mushroom_body.md). The paper's own arithmetic notes a problem: 21.5 mV divided by 1.4 mV implies
about 15 coincident inputs are needed, more than the roughly 10 inputs a KC has, so amplification
or temporal summation must make up the difference
(Turner et al. 2008, Discussion "Mechanisms for sparsening"; mushroom_body.md).

**Dendritic integration is linear or sublinear.** Input across claws sums linearly for two
connected claws and sublinearly for three and five. There is no voltage-dependent boosting and no
sensitivity to the relative timing of dendritic and somatic input
(Gruntman and Turner 2013, Results "Linear additivity of dendritic inputs", Fig. 4c to e;
mushroom_body.md). The proportion of KCs that spike rises sharply between three and four strongly
activated claws, so with seven claws on average more than half must be driven; 2 of 191 recorded
cells spiked with a single connected claw (Gruntman and Turner 2013, Results, Fig. 5d;
mushroom_body.md).

**Input density, not cell number, sets sparseness.** Expanding the Kenyon cell population left the
fraction responding per odor almost unchanged. Raising claw number by 50 percent doubled the
number of responding KCs and took the fraction of cells responding to all four odors from under
20 percent to 40 percent. Cutting the median claw number to 1 left 60 percent of cells
unresponsive (Ahmed et al. 2023, Figs. 1H, 3E to F and 5D to E; mushroom_body.md). The same work
concludes that the spike threshold behaves as a constant number of coactive claws rather than a
constant fraction (Ahmed et al. 2023, Discussion "Claw number and strength"; mushroom_body.md).

**APL.** One APL neuron per hemisphere, GABAergic, innervating calyx, peduncle and lobes
(Lin et al. 2014, Results, Fig. 4; mushroom_body.md). The project's local data has exactly two,
one per side (anatomy.md, local annotation check). In the hemibrain, 1,871 of 1,919 Kenyon cells
and 126 of 136 main-calyx projection neurons make reciprocal synapses with APL, and 84 plus or
minus 2 percent of APL to PN synapses sit on PN boutons (Prisco et al. 2021, Fig. 1B to E;
mushroom_body.md).

## 1.4 Lateral horn

**Counts.** About 1,400 lateral horn neurons, split into 496 cell types in the hemibrain analysis,
against 15 types for Kenyon cells (Schlegel et al. 2021, Results "Higher-order olfactory neurons";
anatomy.md).

**Input budget differs sharply from the mushroom body.** Uniglomerular PN input is
34 plus or minus 14 percent of a lateral horn neuron's input but 79 plus or minus 6 percent of a
Kenyon cell's (Bates et al. 2020, Results "Feedforward Olfactory Input"; anatomy.md). Lateral horn
output neurons sample 6.9 plus or minus 4.9 cholinergic uniglomerular PNs, a number close to the
Kenyon cell figure, so the difference is in the non-PN input, not in PN sampling
(Bates et al. 2020, Results; anatomy.md).

**PN axons are themselves a target in the lateral horn.** The DP1m uniglomerular PN receives 1,236
inputs on its lateral horn axon and 50 in the calyx, and 72 percent of PN axon input in the
lateral horn comes from non-PNs (Bates et al. 2020, Results "The Synaptic Organization";
anatomy.md). PN axons also form an axo-axonic network among themselves, with 26 percent of PNs
strongly connected and 13 communities, one of them a pheromone community of DA1, DL3, DC3 and
VA1v (Bates et al. 2020, Results "Axo-axonic Network"; anatomy.md).

**Caveat on the data.** The lateral horn has one of the lowest completion rates in the hemibrain,
about 18 percent of postsynapses assigned to a neuron
(Schlegel et al. 2021, Methods "Neuronal reconstructions in the hemibrain data set"; anatomy.md).

## 1.5 Mushroom body output and dopamine

**Compartments.** MBON dendrites and DAN axons tile the Kenyon cell axons into 15 compartments
that each span the full width of the lobe. Light-level anatomy counts 34 MBONs in 21 types and
over 100, about 130, DANs in 20 types (Aso et al. 2014, Abstract and Discussion first paragraph;
mushroom_body.md). The hemibrain counts 158 DANs: 6 PPL1 types with one cell each and 15 PAM
types with 3 to 26 cells each (Li et al. 2020, Results "DANs") [in part] (anatomy.md). Each adult
Kenyon cell innervates 5 of the 15 compartments
(Li et al. 2020, Discussion "Comparison with the larval MB") [in part] (anatomy.md). The project's
local data has 96 MBONs in 35 types and 331 DANs, across both hemispheres (anatomy.md, local
annotation check).

**Transmitters.** Seven glutamatergic MBON types sit in the medial lobes, four GABAergic in
between, eight cholinergic in the vertical lobes, and two are undetermined
(Aso et al. 2014, Results "The MB output neurons"; mushroom_body.md).

**Effective connectivity is sparse, not all-to-all.** Paired whole-cell recordings between
alpha/beta Kenyon cells and MBON-alpha2sc found 8 significant responses in 24 pairs, only 5 of
them clearly monosynaptic and one inhibitory, a connection probability below 30 percent
(Hige, Aso, Rubin and Turner 2015, Fig. 4 and Methods "Electrophysiology"; mushroom_body.md).

**Output network inside the lobes.** Three MBON types send axons back into the lobes:
MBON-gamma4>gamma1gamma2, MBON-beta1>alpha and the GABAergic MBON-gamma1pedc>alpha/beta, which
inhibits all alpha/beta compartments bilaterally. The alpha lobe readout is therefore a four-layer
feedforward network, while 12 MBON types read Kenyon cells as a single layer
(Aso et al. 2014, Results "Interactions between the MBON compartments", Fig. 17; mushroom_body.md).

**Feedback onto dopamine.** All five PPL1 DANs and 99 of 150 PAM DANs analysed receive direct MBON
input (Li et al. 2020, Results "Feedback from MBONs to DANs") [in part] (anatomy.md).

## 1.6 The FlyWire connectome itself, and its limits

The project's wiring comes from FlyWire FAFB v783: 139,255 proofread neurons and 54.5 million
synapses between them, with a connection defined as 5 or more synapses, giving 2,700,513
connections (Dorkenwald et al. 2024, Main; Methods "Connection threshold"; anatomy.md). The
authors call the threshold of 5 "a reasonable but arbitrary" choice and note the synapse-count
distribution is not bimodal (same Methods section; anatomy.md).

Four limits matter for an olfactory model.

**Detection is weaker for sensory neurons.** The synapse detector was trained on ground truth from
the calyx, and the paper states that sensory neurons are particularly affected by lower detection
performance (Dorkenwald et al. 2024, Methods "Synaptic connections"; Discussion "Limitations";
anatomy.md). Postsynaptic attachment across the brain is 44.7 percent, so many inputs onto fine
branches are missing (same paper, Reconstruction section; anatomy.md).

**Mushroom body completion is lower in FlyWire than in the hemibrain.** 57.2 percent on the left
and 60.7 percent on the right against 81.3 percent in the hemibrain. Kenyon cell to Kenyon cell
synapses and APL to Kenyon cell synapses are about twice as frequent in the hemibrain
(Schlegel et al. 2024, Extended Data Fig. 7; Methods "Connection weight normalization";
anatomy.md).

**Weak edges are not reproducible.** Edges of more than 10 synapses are found again in another
brain more than 90 percent of the time; those edges are 16 percent of edges but about 79 percent
of synapses. In normalized terms, edges at or above 0.9 percent of the target's input persist more
than 90 percent of the time. Left-right weight differences of 30 percent or less may be technical
noise (Schlegel et al. 2024, "Interpreting connectomes"; Methods "Technical noise model";
anatomy.md). The project's 5-synapse matrix therefore contains a band of 5 to 10 synapse edges
that would often not reappear in another animal.

**Receptor glomerulus labels were assigned through connectivity.** FlyWire olfactory,
thermosensory and hygrosensory neurons were identified through their connectivity to cognate
uniglomerular projection neurons, plus shape matching
(Schlegel et al. 2024, Methods "Sensory and motor neurons"; anatomy.md). A consequence, noted by
the anatomy reader and repeated here as inference: the purity of the ORN to PN channel cannot be
tested using those labels, because an ORN is labelled DA1 partly because it connects to DA1 PNs.

**What the project's own data shows.** Read-only inspection of `neurons.pkl` and
`fafb_cell_types.csv.gz` gives 2,281 olfactory receptor neurons in 53 primary types, which are the
51 olfactory glomeruli with VM6 split into VM6l, VM6m and VM6v; 685 ALPNs; 5,177 Kenyon cells;
two APLs; 96 MBONs; 331 DANs. Thermosensory and hygrosensory neurons are separate classes, 29 and
74 cells (anatomy.md, local annotation check; observation of project data, not a paper).

---

# 2. What the circuit computes, and the measurements a model must reproduce

This section states, stage by stage, the computation the literature attributes to each stage and
the specific numbers a model can be held to. Section 5 turns these into a checklist.

## 2.1 Receptors: a broad, correlated, concentration-dependent code

**Observation.** Receptor responses are not independent. A stimulus that drives one type strongly
tends to drive many (Wilson 2013, part 1 "Some Fundamental Principles"; antennal_lobe.md). In
seven simultaneously characterised glomeruli, the first principal component explains 54 percent of
ORN variance (Bhandawat et al. 2007, Results "Correlations between cell types and odors", Fig. 8)
[in part] (antennal_lobe.md). In a 24-type population simulation, the first component explains
49 percent and is essentially a proxy for stimulus intensity
(Olsen et al. 2010, Results "Gain control reformats population codes") [in part]
(antennal_lobe.md).

**Interpretation.** Odor identity and odor intensity are entangled at the receptor layer. This is
the problem the antennal lobe is usually said to solve.

## 2.2 Antennal lobe: normalization and equalization, not decorrelation

Five distinct transformations are documented, and they should not be confused with one another.

**(a) Saturating intra-glomerular transfer.** Per glomerulus the PN against ORN curve is steep at
low rates and saturates at high rates. The fitted form is
PN = Rmax times ORN^1.5 / (ORN^1.5 + sigma^1.5), with Rmax of 170, 167, 163 and 144 spikes/s and
sigma of 16.3, 11.8, 12.4 and 44.8 spikes/s for DM4, DL5, VM7 and DM1
(Olsen, Bhandawat and Wilson 2010, Results Equation 1; Experimental Procedures) [in part]
(antennal_lobe.md). Odors that evoke under 20 spikes/s in ORNs can evoke over 100 spikes/s in PNs
(Kazama and Wilson 2008, Discussion) [in part] (antennal_lobe.md).

**(b) Divisive normalization by total input.** Lateral inhibition acts as input gain control:
PN = Rmax times ORN^1.5 / (ORN^1.5 + s^1.5 + sigma^1.5) with s proportional to total receptor
activity. This form fit better than a response-gain form and better than two subtractive models
(Olsen et al. 2010, Results Equations 2 to 4, Fig. 3) [in part] (antennal_lobe.md). With two
inputs only, the cognate ORN rate and a measure of total activity, the model predicted PN
responses to novel odors with r2 = 0.95 for VM7 and r2 = 0.88 for DL5
(Olsen et al. 2010, Fig. 4C and 4D) [in part] (antennal_lobe.md).

**(c) Histogram equalization.** Across 126 responses, seven glomeruli by eighteen odors, the ORN
response histogram has a large peak at low rates and a long tail, while the PN histogram is much
flatter (Bhandawat et al. 2007, Results, Fig. 6b) [in part] (antennal_lobe.md). PNs are less
selective than their own ORNs in all seven glomeruli (same paper, Fig. 3b) [in part].

**(d) Improved reliability.** PN responses have a lower coefficient of variation than ORN
responses (p < 10^-15, n = 779 ORN and 843 PN responses), consistent with pooling 10 to 40
receptor neurons (Bhandawat et al. 2007, Results, Fig. 1; Discussion) [in part]
(antennal_lobe.md).

**(e) High-pass filtering.** PN responses rise faster, peak earlier and decay faster than ORN
responses, so more of the PN spike count falls in the first 200 ms
(Bhandawat et al. 2007, Results, Fig. 2) [in part] (antennal_lobe.md).

**An important disagreement about decorrelation.** The simulated effect of divisive normalization
is large: mean pairwise correlation between glomeruli falls from 0.35 for ORNs to 0.09 with input
gain control (Olsen et al. 2010, Fig. 5B legend) [in part] (antennal_lobe.md). The measured effect
is small: the first principal component explains 54 percent of ORN variance and 51 percent of PN
variance, and the authors state that the antennal lobe does not substantially decorrelate
glomerular channels (Bhandawat et al. 2007, Results, Fig. 8) [in part] (antennal_lobe.md). Olsen
et al. reconcile these by noting that the saturating step tends to correlate channels while
normalization decorrelates them, and that the measured data cover a narrower intensity range
(Olsen et al. 2010, Discussion) [in part] (antennal_lobe.md). A modelling paper adds a third
point: divisive normalization lowers correlations between glomeruli but not between odors, and it
is inter-odor correlation that predicts discriminability
(Kennedy 2019, Fig. 2F; simulations.md).

**Inference.** A model should be scored on the measured quantities (a) to (e), which are
uncontested, and should treat channel decorrelation as a weak and contested effect rather than a
headline target.

## 2.3 Mushroom body: sparse expansion with gain control

**Sparseness.** A given odor evokes spiking in 6 plus or minus 5 percent of Kenyon cells (n = 71)
against 59 plus or minus 14 percent of projection neurons (n = 37). A given Kenyon cell responds
to 6 plus or minus 12 percent of tested odors against 53 plus or minus 39 percent for PNs
(Turner, Bazhenov and Laurent 2008, Results, Fig. 2A and 2B; mushroom_body.md). Population imaging
gives about 5 percent of Kenyon cells per odor, with the mean never above 0.1 for any odor and
single flies reaching 0.17 (Honegger, Campbell and Turner 2011, Fig. 5A) [second-hand]
(mushroom_body.md).

**Sparseness is robust.** It is nearly invariant across a decade of concentration and across
blends: components that each activate 9 percent of Kenyon cells activate only 11 percent when
presented together (Honegger et al. 2011, Figs. 6 and 7A) [second-hand] (mushroom_body.md). A
union of two independent 9 percent sets would be about 17 percent, so this is a strong constraint.

**Separation.** Angular separation of population vectors is larger in Kenyon cells than in
receptor neurons for 24 of 28 odor pairs (Wilcoxon signed-rank p = 10e-4; overall t-test
p < 10e-7) (Turner et al. 2008, Fig. 5A to C; mushroom_body.md).

**But overlap is large for similar odors.** 64.6 percent of pentyl-acetate-responsive Kenyon cells
also respond to butyl acetate and 63.1 percent the other way, with mean correlation r = 0.70,
while ethyl lactate is distinct at r = 0.15 and r = 0.11
(Campbell et al. 2013, Fig. 4B to D) [second-hand] (mushroom_body.md).

**APL is what keeps sparseness stable.** Activating APL almost abolishes Kenyon cell odor
responses; blocking APL output greatly increases them, lowers population sparseness and raises
inter-odor correlation. The effect is much larger for odors with broad input than for a
narrow-input odor (Lin et al. 2014, Figs. 4, 5 and 6; mushroom_body.md). Blocking APL also impairs
learned discrimination of a similar odor pair but not of dissimilar pairs, across 694
individually scored flies (Lin et al. 2014, Fig. 7c; mushroom_body.md).

**Where APL acts is contested.** Lin et al. place the loop at Kenyon cell output in the lobes
(Lin et al. 2014, Results "Feedback is from all Kenyon cells to all Kenyon cells";
mushroom_body.md). Prisco et al. show that in the calyx APL output scales with projection neuron
drive (Pearson r = 0.95 across three odors) and equalizes Kenyon cell claw responses across odors
that differ strongly at PN boutons; blocking APL makes claw responses track PN boutons again
(Prisco et al. 2021, Figs. 2 to 4; mushroom_body.md). Amin et al. show APL activity is spatially
restricted, decaying within about 100 micrometres, and that a connectome analysis with a
50 micrometre space constant predicts each Kenyon cell inhibits itself through APL more strongly
than it inhibits any other individual Kenyon cell, for 1,923 cells, p < 0.0001
(Amin et al. 2020, Results and Fig. 8K to M; mushroom_body.md).

**Inference.** The three results are compatible if APL has separable compartments. A model must
say which compartment it implements. A single global APL variable is the simplest choice and is
known to be wrong in detail.

**Structure in the PN to KC projection, and how much it matters.** Light-level tracing of 200
Kenyon cells found that glomerulus pairs, trios and quartets match a shuffle that keeps
per-glomerulus frequency and per-cell input count, with no structure by sensillum type, odor
response profile or lineage (Caron et al. 2013, Figs. 3 and 4; Methods "Statistical analyses";
anatomy.md). Later EM work finds real but modest structure. In FAFB, a core community of mostly
food-responsive PN types receives 1,916 claws against 1,421.7 plus or minus 35.7 expected under a
random-bouton null, z = 13.8; a local random null that assigns each claw to one of its five
nearest boutons reproduces the observation at 1,890.6 plus or minus 22.5
(Zheng et al. 2022, Figs. 3C and 5B; anatomy.md). In the hemibrain, three principal components of
the binary PN to KC matrix exceed a degree-preserving shuffle, mostly because alpha/beta and
alpha-prime/beta-prime cells are skewed toward DP1m and DM1, and the effect of spatial structure
on model Kenyon cell dimension is described as modest and minimal for gamma cells
(Li et al. 2020, Results "Randomness and structure", Figs. 13 and 14) [in part] (anatomy.md).

## 2.4 Output stage: valence, learning, and a readout that is not decorrelated

**Dopamine-gated depression.** One pairing of a 1 s odor with four 1 ms optogenetic pulses of the
single DAN PPL1-gamma1pedc cut MBON-gamma1pedc spiking to the paired odor from
118 plus or minus 8.3 to 24 plus or minus 7.4 spikes and reduced synaptic charge transfer by
90 plus or minus 3.7 percent, lasting at least 40 minutes
(Hige, Aso, Modi, Rubin and Turner 2015, Figs. 1D to F and 3D; mushroom_body.md).

**The rule is order-dependent and not Hebbian in the postsynaptic sense.** Odor starting 0.5 s
after the last light pulse produced no change. Depression occurred with postsynaptic spikes
blocked by QX-314 and with spikes suppressed by 83 plus or minus 4.5 percent during pairing
(Hige et al. 2015 Neuron, Figs. 1G to J, 3 and 4; mushroom_body.md).

**Compartments are independent and have different rules.** Inducing depression in gamma1pedc did
not change MBON-gamma2alpha-prime1, which shares Kenyon cell inputs. The alpha2 compartment needed
a 1 minute odor with 120 light pulses rather than the 1 second protocol
(Hige et al. 2015 Neuron, Figs. 5 and 6; mushroom_body.md).

**Generalization follows Kenyon cell overlap.** The depression of an unpaired odor scales with its
Kenyon cell overlap with the paired odor, Pearson r = 0.90, p < 0.005, and behaviour follows the
same pattern (Hige et al. 2015 Neuron, Fig. 7I to K; mushroom_body.md).

**The timing rule is bidirectional.** In explants, the gamma4 Kenyon cell to MBON signal is
potentiated when dopamine neuron activation precedes Kenyon cell activation and depressed when it
is simultaneous or later, with significant changes at interstimulus intervals of -1.2 s, 0 s and
0.5 s and minimal plasticity at 6 s. Behaviourally, shifting odor and dopamine timing by a few
hundred milliseconds switches avoidance to attraction
(Handler et al. 2019, Figs. 1 and 2) [in part] (language.md).

**The MBON population is not a decorrelated code.** MBON tuning curves are broad and highly
correlated with one another. Odor classification from the MBON population is worse than from
Kenyon cells, and artificially decorrelating MBON tuning raises accuracy, so the correlation
itself is the limit (Hige, Aso, Rubin and Turner 2015 Nature, Figs. 1d and 2d to f;
mushroom_body.md). Negative correlations between odor representations, rare in Kenyon cells,
become common in MBONs, and the most distant groups in MBON space were attractive food odors
against repellents (same paper, Fig. 2g and 2h; mushroom_body.md).

**MBON responses depend on what came before.** After pairing odor A with reinforcement, responses
to A and to a similar odor A-prime are both depressed. But when A is followed directly by
A-prime, the A-prime response is not depressed, while A after A-prime is. Kenyon cell responses do
not show this, and a linear readout of Kenyon cells trained on single pulses does not reproduce it
(Modi et al. 2023, Figs. 3 to 5; language.md).

**A caution for any connectome model.** MBON tuning is individual-specific: nearly identical
across the two hemispheres of one fly but very different across flies, and this individuality is
lost in rutabaga mutants (Hige et al. 2015 Nature, Figs. 3 and 5; mushroom_body.md). A model built
from one connectome reproduces one animal.

---

# 3. Models and simulations so far

Three traditions are visible in the literature, and they answer different questions. Normative
models ask what the architecture is for. Mechanistic models ask how a circuit produces a measured
response. Connectome-constrained models ask what the measured wiring does when you run it. Only
the third kind is a direct precedent for this project.

## 3.1 Normative models: what the architecture is for

**Random expansion with a fixed synapse budget.** The reference result is that a mixed layer of
M neurons, each sampling K of N input channels at random, has a code dimension that depends on K
with an optimum. With N = 50 glomeruli, M = 2,000 Kenyon cells and a total synapse budget of
S = 14,000, the dimension-maximizing K is 4 without inhibition and 8 with global inhibition,
against the observed value of about 7. By a separate combinatorial criterion, the smallest K at
which essentially all Kenyon cells receive distinct input sets is K = 7, with the probability
rising 0.88, 0.98, 0.996 for K = 6, 7, 8
(Litwin-Kumar et al. 2017, Results "Heterogeneous responses via random connectivity" and "Optimal
connectivity for random representations under resource constraints", Fig. 3A; normative_models.md).

The same paper gives global inhibition two distinct roles, normalization and decorrelation, and
shows a single global inhibitory neuron is enough to keep the mixed-layer coding level near 0.1
as input level varies, while decorrelation needs more than one inhibitory neuron
(Litwin-Kumar et al. 2017, Equation 5, Figs. 4B and 4C; normative_models.md). It also reports that
supervised learning of the input weights gives little benefit over random weights at K below
about 10 (same paper, Fig. 7B; normative_models.md).

**Hashing.** Treating the circuit as a locality-sensitive hash, sparse binary random projections
followed by a top 5 percent winner-take-all preserve nearest neighbours about as well as dense
Gaussian projections at about 20 times fewer operations, and the winner-take-all step matters: on
one benchmark at hash length 4, random tag selection gave 17.7 percent mean average precision
against 32.4 percent for winner-take-all
(Dasgupta, Stevens and Navlakha 2017, Figs. 2A and 2B) [in part] (normative_models.md).

**Statistics of the input layer.** A theory paper fits the distribution of peak projection neuron
rates across 126 glomerulus by odor pairs with an exponential of mean 162 spikes/s and argues this
is the maximum-entropy code given a fixed mean set by gain control
(Stevens 2015, Fig. 2; normative_models.md).

**Trained artificial networks converge on fly-like wiring.** A feedforward network of 50 odorant
receptors, 500 receptor neurons, 50 projection neuron types, 2,500 Kenyon cells and 100 outputs,
trained from all-to-all initialisation on a 100-class odor classification task, reaches 75 percent
accuracy and converges to one receptor per neuron, one glomerulus per projection neuron and
3 to 7 projection neuron inputs per Kenyon cell, reported as K = 5.0 with standard deviation 2.1
against a hemibrain value of about 6 (Wang et al. 2021, Results "ANNs converge with biological
structures", Figs. 1H to 1K; normative_models.md). In that network a single subtractive inhibitory
unit standing for APL moderately raised K and had no clear effect on accuracy, while trained
divisive normalization at the projection neuron layer was needed when odor concentration varied
widely (same paper, Figs. 1M, 1N, 2D, 2E; normative_models.md).

**Noise sets a floor on sparseness.** Expansion with random weights amplifies input variability,
and the amplification grows as the expanded code gets sparser
(Babadi and Sompolinsky 2014, abstract) [abstract only] (normative_models.md). The same effect
appears as a noise term in the dimension analysis above
(Litwin-Kumar et al. 2017, Equation 6; normative_models.md).

**Heterogeneity hurts unless it is compensated.** Adding realistic spread in claw number, synaptic
weight and threshold to a 2,000-cell Kenyon cell model lowered valence-learning accuracy step by
step, because many cells fall silent and others become promiscuous. Equalizing each cell's average
activity, by setting weight from claw number or by homeostatic tuning of weight, inhibition or
threshold, restored performance while keeping realistic spreads
(Abdelrahman, Vasilaki and Lin 2021, Figs. 2B and 4B; normative_models.md).

**Structure in the projection can cost performance.** With measured receptor responses as input and
added noise, synthetic structure in the antennal lobe to Kenyon cell wiring degraded classification
relative to random wiring, more so as noise grew, because structured matrices have faster-falling
singular values (Krishnamurthy et al. 2022, Figs. 6C and 6D; normative_models.md).

**What the normative tradition does not do.** No paper in this group trains or evaluates a model on
a complete connectome projection neuron to Kenyon cell matrix. Two of them use the hemibrain only
to compare statistics (Wang et al. 2021, Methods "Analysis of synaptic connectivity data from the
hemibrain connectome"; Abdelrahman et al. 2021, Fig. 6; normative_models.md).

## 3.2 Mechanistic models not built from a connectome

**Spiking antennal lobe to mushroom body with adaptation.** A generic random network of 35 receptor
types, 35 projection neurons, 35 local neurons and 1,000 Kenyon cells with conductance-based
integrate-and-fire neurons and spike-triggered adaptation reproduced two things: Kenyon cell
responses confined to odor onset with 1 to 3 spikes, which required the adaptation current, and a
population sparseness of 9 percent with standard deviation 3 percent, which required antennal lobe
lateral inhibition. The dependence on inhibition strength is non-monotonic: Kenyon cell pattern
correlation is lowest at intermediate inhibition and rises again when inhibition correlates
projection neuron spike trains (Betkiewicz, Lindner and Nawrot 2020, Figs. 3, 4B, 5 and 6;
simulations.md).

**A dynamic model driven by real odors, and its warning.** A model with 23 receptor types driven by
measured receptor responses to 110 odors, a dynamic divisive-normalization antennal lobe and 2,000
integrate-and-fire Kenyon cells with claw counts drawn from measurements, calibrated so that
20 percent of Kenyon cells respond without APL and 10 percent with it, found that real odors
produce heavily overlapping Kenyon cell codes: 58 percent of odor pairs shared more than 20 percent
of their active cells, where a random 10 percent sparse code would put fewer than 0.01 percent of
pairs above 20 percent. Shuffling receptor responses across odors and glomeruli cut this to
27 percent. A uniform threshold left 33 percent of Kenyon cells silent across all 110 odors;
setting each cell's threshold so it responds to 10 percent of a sample panel cut both the silent
fraction and the overlap (Kennedy 2019, Figs. 2F, 4 and 5; simulations.md).

**Divisive normalization derived from circuit dynamics.** A three-local-neuron-type antennal lobe
model fitted to single-glomerulus recordings shows that pan-glomerular presynaptic inhibition makes
the steady-state output equal to the odorant affinity vector normalised by its L1 norm, so
concentration cancels, and that replacing the pan-glomerular input with a uniglomerular one
destroys the result (Lazar, Liu and Yeh 2023, Results 2.1, Equations 5 and 6; Fig. 9) [in part]
(simulations.md).

**Learning architecture from the larva.** A spiking larval model with 21 receptor neurons, 72
Kenyon cells, one APL, two MBONs and one DAN per compartment implements depression-only plasticity
with a per-synapse eligibility trace gated by dopamine neuron spikes, plus a homeostatic term that
pushes weights back toward their initial values on each MBON spike. Dopamine neurons receive
excitatory and inhibitory feedback from both MBONs, which makes their activity signal reward minus
expectation; without the feedback the learning curves run to their maximum instead of saturating
(Jurgensen et al. 2024, Results, Equations 2 and 3, Fig. 2A; simulations.md).

## 3.3 Connectome-constrained models

**Hemibrain antennal lobe, whole.** A leaky integrate-and-fire model of 3,062 antennal lobe
neurons, with connectivity taken directly from the hemibrain, 2,574 receptor neurons, 197 local
neurons, 166 multiglomerular and 130 uniglomerular projection neurons, signs from predicted
transmitters, and only four free parameters, one sensitivity multiplier per cell class, reproduced
four canonical antennal lobe properties: firing rates in the published ranges, a more uniform
distribution of projection neuron rates than receptor rates, greater separation of odor
representations in projection neuron space, and a sublinear receptor to projection neuron transfer
function. The fitted gains were 0.1 for receptor neurons, 0.04 for excitatory local neurons, 0.02
for inhibitory local neurons and 0.4 for projection neurons, and the authors report the model was
robust provided inhibitory local neuron gain is about equal to excitatory local neuron gain, which
is less than receptor gain, which is less than projection neuron gain
(Churgin, Lavrentovich et al. 2025, Results "Developmental stochasticity in a simulated AL";
Methods "AL model tuning") [in part] (simulations.md). Their stated failures are that model local
neurons were more heterogeneous in rate than real ones, with many silent across the odor panel,
which they attribute to the absence of homeostatic mechanisms (same Methods section) [in part].

**Hemibrain antennal lobe plus mushroom body, spiking.** A model of about 2,200 neurons, 121
projection neurons, 191 local neurons, Kenyon cells, one APL and two MBONs, with hemibrain
connectivity binarised at a 10-synapse cutoff and per-cell-type neuron models fitted to whole-cell
recordings, learned one odor out of six by depressing Kenyon cell to MBON weights, with an averaged
success rate of 84.0 percent over 100 trials per odor. Its projection neuron to Kenyon cell scaling
factor, 1.03125, was tuned by hand, and both raising and lowering it cut the success rate: too low
and Kenyon cells rarely fire, too high and sparseness is lost
(Nanami et al. 2024, Methods 2.1, Results 3.1, Discussion and Fig. 10; simulations.md).

**Hemibrain projection neuron to Kenyon cell, rate model.** A linear-threshold model,
A = max(0, s times A_PN times W - theta) with the synapse-count matrix normalised per Kenyon cell
column so each weight is a fraction of that cell's total input, s = 0.3 and theta = 1 chosen so
about 10 percent of Kenyon cells activate, predicted measured differences in calcium responses
between mushroom body lobe regions with r2 = 0.57, P < 0.01, with agreement between hemibrain and
FAFB predictions and no such agreement for shuffled networks
(Cheng, Charng et al. 2025, Methods Equations 11 and 14; Results Fig. 3C and 3D) [in part]
(simulations.md). The model has no APL, no spiking and no dynamics, which the authors list as a
limitation (same paper, Discussion) [in part].

**FlyWire whole brain, spiking, validated on other modalities.** A leaky integrate-and-fire model
of all 127,400 proofread neurons of FlyWire v630, with weights equal to synapse count times sign
times one global scale of 0.275 mV, matched 91 percent of 164 testable predictions about taste and
grooming behaviour. A shuffle control that kept the global weight distribution activated the target
motor neuron in 1 of 100 shuffles against 100 percent for the real wiring. Treating glutamate as
excitatory removed two inhibition results and raised the false positive rate of an optogenetic
screen from 1 percent to 16 percent. Every neuron has a 0 Hz baseline, so inhibition onto a silent
neuron has no effect (Shiu et al. 2024, Methods "Computational model" and "Neurotransmitter
predictions"; Main; Discussion; simulations.md). This model was not tested on olfaction.

**FlyWire as a linear operator.** A causal-model paper that builds the signed v783 matrix with a
5-synapse floor reports that among the top eigenvectors of that matrix there are anatomically
localised olfactory modes containing mushroom body neurons, and another containing antennal lobe
to lateral horn projection neurons. These were displayed, not analysed further
(Pospisil, Aragon et al. 2024, Fig. 3g and main text; simulations.md). The same paper warns that
the best linear model is proportional to the connectome only when neurons sit at similar average
voltages: in a conductance-based simulation the estimated linear operator converged to the Jacobian
at the operating point, which was close to proportional to the conductance matrix only in that
restricted case (same paper, Discussion and Extended Data Fig. 3; simulations.md).

**Connectome plus task training, in vision.** The template for training a connectome rather than
hand-tuning it comes from the visual system: 64 cell types, 45,669 neurons, 1,513,231 connections,
with synapse counts and signs fixed and only 734 free parameters trained on an optic-flow task, one
non-negative scale per type-to-type connection plus a time constant and a resting potential per
cell type. The ensemble median predicted the contrast preference of all 32 cell types with known
preference. Ablations showed that signs were needed for contrast preference, that cell-type-level
connectivity alone predicted poorly, and that a regulariser was needed to keep every cell type
active (Lappalainen et al. 2024, Methods "Neuronal dynamics" and "Model training"; Figs. 2b to 2d;
simulations.md).

## 3.4 Has anyone simulated the FlyWire olfactory pathway end to end?

Plainly: once, in a preprint that is not peer reviewed, by a single author.

Asis 2026 runs the whole FlyWire v783 brain, 139,248 neurons, as a leaky integrate-and-fire network
with the parameters of Shiu et al. 2024 and a 5-synapse floor, drives one receptor class at a time
with Poisson input at 80 Hz for 300 ms, and makes the Kenyon cell to MBON synapses plastic under a
dopamine-gated depression rule (Asis 2026, Methods "Connectome and neuron model", "Odour and
punishment", "Learning rules"; simulations.md).

Two things happened on the way, and both are warnings for this project.

**The antennal lobe collapsed.** The antennal lobe contains 44 excitatory cholinergic local
neurons. Treated as chemical excitatory synapses, they merged every odor into one response: driving
eight odor channels one at a time gave projection neuron sets overlapping with mean Jaccard index
0.961. The author negated those local neurons' outgoing weights, citing the electrical coupling
that a chemical-only connectome cannot express, and the overlap fell to 0.057
(Asis 2026, Methods "Authored components", Table 1; simulations.md). An independent unpublished
whole-brain codebase hit the same failure and fixed it by re-signing 151 cells
(Asis 2026, Discussion; simulations.md).

**Kenyon cells were barely recruited.** After that fix only 0.7 percent of Kenyon cells were active.
Multiplying the projection neuron to Kenyon cell weights by 8 brought single-glomerulus odors to
5.5 to 8.9 percent of Kenyon cells, with Jaccard overlap of 0.057 between two single-glomerulus
odors and no Kenyon cell firing without odor (Asis 2026, Methods; Table S2; simulations.md).

With those two hand-set components in place the model learned: an avoidance index for the paired
odor rose by 11.05 plus or minus 0.20 Hz in 5 of 5 seeds against 1.43 Hz for an unpaired odor and
0.56 Hz for a never-paired odor, a second odor paired afterwards was learned at 85.5 percent of the
naive strength while the first memory kept 88 percent, and a timing-dependent rule supported
unlearning and relearning over four cycles in a closed loop
(Asis 2026, Results, Figs. 2 to 4; simulations.md). The results are strongly sensitive to the two
authored choices: with a 1-synapse floor the paired shift was 2.67 times larger and the effect
moved to a different MBON class, and with a projection neuron to Kenyon cell gain of 6 instead of 8
the shift roughly halved (Asis 2026, Tables S1 and S2; simulations.md).

Everything else in the connectome-constrained literature is either the hemibrain
(Churgin et al. 2025 for the antennal lobe; Nanami et al. 2024 for antennal lobe plus mushroom
body; Cheng et al. 2025 for projection neuron to Kenyon cell) or FlyWire used for something other
than olfaction (Shiu et al. 2024 for taste and grooming; Pospisil et al. 2024 for linear modes;
Jin et al. 2026 for locomotion; simulations.md).

**Inference.** The gap this project can fill is a FlyWire olfactory model that is calibrated
against the physiology rather than hand-fixed, with the two problem parameters, local neuron sign
or gain and projection neuron to Kenyon cell gain, fitted to measured targets instead of chosen.
That is a small, well-defined scientific contribution, and it is also the cheapest way to find out
whether the project's neuron model can support any realistic computation.

## 3.5 What is missing from every model read

- No model read here contains the gap junctions that carry lateral excitation between glomeruli
  (Yaksi and Wilson 2010, Results, Fig. 4) [in part] (antennal_lobe.md). Connectomes hold only
  chemical synapses (Dorkenwald et al. 2024, "Synapses and connections"; anatomy.md).
- Short-term depression at the receptor to projection neuron synapse, which is the measured source
  of the saturating transfer function (Kazama and Wilson 2008, Fig. 9) [in part]
  (antennal_lobe.md), is absent from the connectome and is put in by hand or replaced by a static
  nonlinearity in the models that have it at all.
- Neuromodulation and neuropeptides. One of the two clear failures of the whole-brain FlyWire model
  was traced to neuropeptide signalling (Shiu et al. 2024, Main; Extended Data Fig. 1e;
  simulations.md).
- Spatial structure of APL. Every model treats APL as one unit, which the locality measurements
  contradict (Amin et al. 2020, Fig. 8; mushroom_body.md).
- A fitted value in such models carries little biological meaning, because many combinations of
  time constants, gains and synaptic scales give the same task performance. What can be interpreted
  is a property shared across an ensemble of good solutions
  (Jiang and Xu 2026, section 4.2) [in part] (simulations.md).

---

# 4. Fly-circuit models of language and sequences

Six lines of work put the mushroom body motif to work on words or documents, and three address
order and time. None is a language model in the sense this project uses the term.

## 4.1 What has been tried on words and documents

**Learned projection neuron to Kenyon cell weights, word embeddings.** The most cited attempt takes
a 2 times 20,000-dimensional binary input, a bag-of-words context block plus a one-hot target
block, and learns weights onto 400 Kenyon cells with a winner-take-all rule, then reads out a
binary hash. On word similarity benchmarks it is below GloVe and word2vec on every dataset, for
example MEN 56.6 against 69.5 and 75.5 Spearman times 100, and it wins only at very short hash
lengths (Liang et al. 2021, Tables 1 and 2; language.md). It drops two features of the fly: the
weights are learned rather than fixed, and the layer contracts 40,000 inputs to 400 units instead
of expanding (same paper, Appendix A; language.md).

**Random weights, word embeddings.** The random-projection version, which is the regime closest to
a fixed connectome, reaches MEN Spearman of about 0.345 raw and about 0.454 with a frequency
correction, against 0.600 for word2vec on the same 88 million words
(Preissner and Herbelot 2020, section 7; language.md). The authors found that a few very frequent
context words dominate Kenyon cell activity, and their fix deletes connections from over-connected
input words; the words most affected were "and" and "the", which lost 81 and 80 connections
(same paper, section 5.2 and Table 1; language.md).

**Documents.** Hashing whole documents to 32, 64 or 128 bits with a random fly reverses the
dimensionality, 10,000 inputs to at most 128 bits, and the raw fly loses to a supervised binary
network on most datasets; a PCA step before the fly recovers much of the gap
(Ceron, Truong and Herbelot 2022, Tables 2 to 7; language.md).

**Learned weights help, and expansion is what makes the rule work.** The learning rule behind the
word-embedding model was first shown on images: with the same rule but without expansion, mean
average precision on one benchmark at hash length 2 fell from 44.38 to 25.85
(Ryali et al. 2020, Tables 1 and 2; language.md). Learned weights beat random weights at every hash
length tested in that paper (same tables; language.md).

**Readout learning, continual learning.** A model of the Kenyon cell to MBON stage, with a fixed
sparse random expansion and updates only from active units to the target class, beat standard
continual-learning methods on class-incremental benchmarks, and its two ablations are the
informative part: sparse against dense code gave 0.64 against 0.07 average accuracy at the end of
one benchmark, and target-only updates against logistic regression on the same code gave 0.75
against 0.54 (Shen, Dasgupta and Navlakha 2023, sections 4.2 and 4.3; language.md).

**A whole connectome trained on language.** The closest published analogue to this project uses the
adult male central nervous system connectome, 166,700 nodes, as a leaky tanh rate network with one
trained scalar per edge, and trains next-symbol cross-entropy on a controlled English of 109
symbols describing leg sensory events. On held-out event pairs it scores 61.59 percent against
44.17 percent for degree-preserving rewires, with a 95 percent bootstrap interval on the difference
of 11.39 to 24.90 percentage points. Shuffling the sensory input drops the score to 19.27 percent,
training with no sensory input gives 0 percent, and a parameter-matched dense recurrent network
scores 8.72 percent (Cho, Kang and Kim 2026, sections 4.2 and 4.3, Tables 1 and 12 to 14;
language.md). The authors say their compact vocabulary and controlled grammar leave open the
question of scaling to natural language (same paper, Limitations; language.md).

## 4.2 Where order could come from

**Not from the Kenyon cells, in the fly.** When odor A is followed directly by a similar odor
A-prime, the MBON response to A-prime is not depressed by prior training on A, while A after
A-prime is depressed. Kenyon cell responses to an odor alone and as the second odor of a transition
are coarsely similar, and a linear readout of Kenyon cells trained on single pulses does not
reproduce the effect (Modi et al. 2023, Figs. 4 and 5; language.md). The behavioural effect
disappears with a 25 s clean-air gap (same paper, Fig. 6; language.md).

**From the plasticity rule, on a time scale of about one second.** Dopamine-gated plasticity is
bidirectional and order-sensitive: potentiation when the dopamine signal precedes Kenyon cell
activity, depression when it is simultaneous or later, with minimal plasticity at 6 s separation
(Handler et al. 2019, Fig. 2D and 2E) [in part] (language.md). The order detector is in the
dopamine receptor cascades, not in spike timing (same paper, Discussion) [in part].

**From slow recurrent excitation between Kenyon cells, in theory.** A locust model shows that if
Kenyon cell to Kenyon cell excitation is slower than the global inhibition cycle, the active
Kenyon cell set depends on the order of projection neuron groups and not only on their identity.
With a 40 ms time constant, three different orders of the same three input groups gave different
Kenyon cell maps while average projection neuron activity was identical
(Nowotny et al. 2003, section 5, Figs. 3 to 5; language.md). The authors note the regime that
separates sequences best is already inside a propagating-wave regime, which may conflict with
sparse coding (same section; language.md).

**A fact about the project's own matrix.** Counting on `data/W.npz`, there are 293,762 Kenyon cell
to Kenyon cell pairs carrying 379,338 synapses, all cholinergic and so excitatory under the
project's sign rule, but only 2,133 of those pairs survive the 5-synapse cutoff. The cutoff removes
about 97 percent of Kenyon cell to Kenyon cell synapses, and 1,297 Kenyon cells keep any Kenyon
cell input, with a median of one partner (language.md, reader's own count on project data, not from
a paper).

## 4.3 What this suggests for adapting an olfactory model to language

These are inferences, drawn from the papers above.

1. Every working text application of the fly motif is a static encoder. None predicts a next token
   and none represents word order inside its window. Order has to be added, and the fly literature
   offers three candidate places: recurrence among MBONs and dopamine neurons, the plasticity rule
   itself, or Kenyon cell to Kenyon cell excitation.
2. The fly evidence points to the output stage, not the Kenyon cell layer, as the place where order
   information appears (Modi et al. 2023). If this project wants a sequence model, the recurrent
   machinery downstream of the Kenyon cells is where to look, and the olfactory model should be
   built in a way that keeps it.
3. Input frequency is the language analogue of antennal lobe gain control. Two independent text
   papers found that frequent tokens dominate the Kenyon cell code unless the input is reweighted
   (Preissner and Herbelot 2020, Table 1; Liang et al. 2021, section 2.1; language.md). The
   olfactory system solves the same problem with divisive normalization by total input
   (Olsen et al. 2010) [in part].
4. Expansion matters in the fixed-random-weight regime (Ryali et al. 2020, Tables 1 and 2) and the
   project's wiring is an expansion, 685 projection neurons onto 5,177 Kenyon cells in the local
   data. A character-level language input delivered to 2,281 receptor neurons is not obviously in
   that regime, which is worth checking rather than assuming.
5. The grounded result is the informative one: the connectome language model works only because
   real sensory input drives it, and collapses to zero without it
   (Cho et al. 2026, section 4.3; language.md). An olfactory model that drives real receptor
   neurons with real odor data is the same kind of setup, and success there would be the
   precondition for believing anything about the language case.

---

# 5. A recommended olfactory model on the real FlyWire wiring

This section is a design, not a result. Where a choice follows from a paper, the paper is cited.
Where it is a judgement call, it is marked as inference.

The guiding principle comes from the connectome-constrained literature: keep what the connectome
measures fixed, which is who connects to whom, the sign, and the relative synapse counts; and fit
a small number of shared parameters, grouped by cell class, against measured physiology
(Lappalainen et al. 2024, Methods "Model training"; Churgin et al. 2025, Methods "AL model
tuning") [the latter in part]. The two parameters that previous connectome olfactory models had to
set by hand, the sign or gain of the excitatory antennal lobe local neurons and the projection
neuron to Kenyon cell gain (Asis 2026, Table 1; Nanami et al. 2024, Discussion; simulations.md),
should be fitted to the physiological targets of section 5.7 instead of chosen.

## 5.1 Which neurons and which connections

Take the olfactory subnetwork out of the whole-brain matrix and keep every connection among its
members. In the project's local tables that is, with per-side counts where the readers recorded
them:

| Population | Local count | Role |
| --- | --- | --- |
| Olfactory receptor neurons | 2,281 in 53 primary types | input, one type per glomerulus |
| ALPN (projection neurons) | 685 (344 right, 341 left) | antennal lobe output |
| ALLN (local neurons) | 427 | antennal lobe gain control |
| Kenyon cells | 5,177 (2,597 right, 2,580 left) | sparse expansion layer |
| APL | 2, one per side | mushroom body inhibition |
| MBON | 96 in 35 types | learned readout |
| DAN | 331 | reinforcement |
| LHLN and LHCENT | 514 and 42 | lateral horn, innate pathway |

(anatomy.md, local annotation check, plus the lead's own extraction in the project NOTES.md for the
local neuron and lateral horn counts; these are observations of project data, not papers.)

Five specific decisions.

**Build one hemisphere first, then both.** The physiology this model is checked against was all
measured in one hemisphere, and most receptor neurons project bilaterally
(Wilson 2013, part 2 "Convergence"; antennal_lobe.md), so the bilateral version is the more
realistic one but the harder one to compare. Inference: run both and report both.

**Exclude the non-olfactory Kenyon cells from the sparseness statistics.** KCab-p and KCg-d are
identifiable by cell type in the local data, 128 and 295 cells, and receive almost no projection
neuron input (anatomy.md, local annotation check; Li et al. 2020, Results "Segregation of
information flow") [in part]. Including them will make any sparseness number look better than it
is.

**Vary the synapse cutoff deliberately.** The project's default is 5 synapses. Edges of 5 to 10
synapses are the least reproducible across brains (Schlegel et al. 2024, "Interpreting
connectomes"; anatomy.md), and the cutoff removes about 97 percent of Kenyon cell to Kenyon cell
synapses (language.md, reader's count on project data) and, by the lead's own extraction,
33.8 percent of Kenyon cell to MBON synapses (project NOTES.md, 27 December, observation of
project data). Run the main model at 5, and repeat the headline checks at a cutoff of 1 and at a
cutoff of more than 10 synapses or 0.9 percent of target input.

**Decide explicitly about Kenyon cell to Kenyon cell edges.** They are about 12 percent of calyx
Kenyon cell input in the hemibrain (Li et al. 2020, Fig. 9A) [in part] and were removed as false
positives in one hemibrain graph analysis (Schlegel et al. 2021, Methods "Graph traversal model";
anatomy.md). They are also the one mechanism by which the Kenyon cell layer itself could carry
order (Nowotny et al. 2003; language.md). Inference: keep them, report the result with and
without.

**Note what cannot be in the model.** Gap junctions between excitatory local neurons and
projection neurons, and between sister projection neurons, are absent from any chemical connectome
(Yaksi and Wilson 2010, Results, Fig. 4) [in part]; so is presynaptic inhibition as such, which in
a point-neuron model has to be approximated by local neuron to receptor neuron edges reducing the
receptor's rate (Olsen and Wilson 2008, Results, Figs. 3 to 5) [in part]. Both substitutions
should be stated in any writeup.

## 5.2 Neuron and synapse model

**Weights.** Use input-normalized weights: each incoming weight is the signed synapse count
divided by the neuron's total input synapse count, times one gain per postsynaptic cell class.
Three independent reasons. Normalized weights are more robust to the technical noise of
reconstruction than raw counts (Schlegel et al. 2024, Methods "Connectivity normalization";
anatomy.md). Mushroom body completion differs between FlyWire and the hemibrain, 57 to 61 percent
against 81 percent (Schlegel et al. 2024, Extended Data Fig. 7; anatomy.md). And unitary
potentials are equal across glomeruli even though synapse number scales with glomerulus volume
(Kazama and Wilson 2008, Results, Figs. 3 and 4) [in part], so raw counts would over-drive
projection neurons of large glomeruli. The one published rate model of the projection neuron to
Kenyon cell stage normalizes exactly this way (Cheng et al. 2025, Methods Equation 11) [in part].

**Class gains.** One scalar per postsynaptic class, as in the hemibrain antennal lobe model, which
used four and reported the ordering inhibitory local neuron gain about equal to excitatory local
neuron gain, less than receptor gain, less than projection neuron gain
(Churgin et al. 2025, Methods "AL model tuning") [in part]. Here that means about eight scalars:
receptor neurons, projection neurons, local neurons, Kenyon cells, APL, MBONs, DANs, lateral horn
neurons.

**Nonlinearity and threshold.** Keep the project's saturating rate, y = r / (1 + r) with
r = max(u, 0), but give each class its own threshold, and set the Kenyon cell threshold from the
sparseness target rather than from first principles. The evidence supports a hard threshold on a
linear or mildly sublinear sum: dendritic integration in Kenyon cells is linear for two claws and
sublinear for three and five, with no voltage-dependent boosting and no coincidence sensitivity
(Gruntman and Turner 2013, Results, Fig. 4c to e; mushroom_body.md). The threshold should be in
absolute units of summed input, not a fraction of each cell's in-degree, because manipulating claw
number changes the fraction of responding cells in the direction a constant absolute threshold
predicts and against what a proportional threshold predicts
(Ahmed et al. 2023, Discussion "Claw number and strength"; mushroom_body.md).

**Why a threshold is needed, in this project's own numbers.** With the language model's settings,
zero bias and weights summing to a fixed gain per neuron, a first forward run of the olfactory
subnetwork gave 70.5 percent of Kenyon cells active per odor, rising to 93.5 percent with APL
silenced, and Kenyon cell codes more correlated across odors than receptor codes
(project NOTES.md, 27 December 17:21; observation of project data, not a paper). The opposite
failure, 0.7 percent of Kenyon cells active, appeared in the whole-brain FlyWire spiking model
because it used an absolute voltage per synapse rather than per-neuron normalization
(Asis 2026, Methods; simulations.md). Inference: the two results bracket the answer. Neither
weight convention fixes the operating point by itself. The Kenyon cell threshold and gain must be
set against the 5 to 6 percent target, and that is a calibration step, not a free result.

**Per-cell threshold as the second variant.** A uniform threshold on heterogeneous in-degrees
leaves many cells silent and others promiscuous: 33 percent of model Kenyon cells never fired
across 110 odors in one study, and setting each cell's threshold so it responds to 10 percent of a
sample panel removed both that problem and much of the excess inter-odor overlap
(Kennedy 2019, Fig. 5; simulations.md). The same conclusion was reached from the learning side,
where equalizing each Kenyon cell's average activity restored performance lost to realistic
parameter spread (Abdelrahman et al. 2021, Fig. 4B; normative_models.md). Inference: run uniform
first, report the silent fraction, then run per-cell homeostatic thresholds and report both.

**Receptor baseline.** Give receptor neurons a tonic drive so their resting rate is near
8 spikes/s (Wilson 2013, part 1 "Some Fundamental Principles"; antennal_lobe.md). Without it,
inhibitory odor responses cannot be represented, and inhibition onto a silent neuron does nothing,
which is a stated limitation of the whole-brain FlyWire spiking model
(Shiu et al. 2024, Methods "Computational modelling limitations"; simulations.md).

**APL.** Start with the real APL edges in the matrix, which is one node per hemisphere receiving
from and projecting to nearly every Kenyon cell. Then run two variants: a global pool, and two or
three spatial pools built from the project's neuron positions in `results/positions.npz`, because
APL activity decays within about 100 micrometres and a 50 micrometre space constant predicts
self-inhibition stronger than inhibition of any other individual cell
(Amin et al. 2020, Results and Fig. 8K to M; mushroom_body.md). State which compartment is being
modelled, because the calyx result and the lobe result come from different papers
(Prisco et al. 2021, Figs. 2 to 4; Lin et al. 2014, Fig. 2; mushroom_body.md).

**Dynamics.** A static model, driven to steady state over 10 to 20 ticks, is enough for every
check in section 5.7 except the transient ones. If timing is wanted later, the minimum additions
are a spike-triggered adaptation variable, which is what produced onset-only Kenyon cell responses
in a spiking model (Betkiewicz et al. 2020, Figs. 3 and 4A; simulations.md), and a two-stage
receptor front end, a low-pass transduction stage of about 100 ms followed by a differentiating
stage (Nagel and Wilson 2011, Results, Figs. 3 and 4) [in part].

## 5.3 Driving the receptors with real odor responses

Two datasets, used for different purposes.

**Primary, absolute rates: the Hallem and Carlson 2006 columns inside DoOR.** The DoOR package
holds the original per-study response tables, and the column `Hallem.2006.EN` exists in 24
receptor files with 111 entries each, one spontaneous-rate row plus 110 odors
(antennal_lobe.md, reader's inspection of the downloaded package). 23 of those 24 receptors map
one to one onto a FlyWire ORN type, for example Or22a to DM2, Or7a to DL5, Or47b to VA1v; Or33b
maps to two types because it is co-expressed (antennal_lobe.md, reader's own mapping script). The
lead's own check agrees: the Hallem columns map to 23 FlyWire glomeruli one to one
(project NOTES.md, 27 December 17:20; observation of project data). These are the values every
quantitative antennal lobe model in this review used as input
(Olsen et al. 2010, Experimental Procedures) [in part]; (Kennedy 2019, Methods) ;
(Krishnamurthy et al. 2022, section 2.1); (Abdelrahman et al. 2021, Results).

Caveat, and it is a real one: nobody in this study read Hallem and Carlson 2006, so the units of
that column are inferred, not confirmed. The reader who inspected the file records the spontaneous
value for Or22a as 4 and infers spikes/s (antennal_lobe.md). Olsen et al. describe the same data
as 500 ms averages with a colour-scale maximum of 290 spikes/s
(Olsen et al. 2010, Fig. 5A legend; Experimental Procedures) [in part], which is consistent.
Before any number from this matrix is reported as a firing rate, the source paper should be read.

**Secondary, broad coverage: the DoOR 2.0 consensus matrix.** 78 responding units by 693 odorants,
7,381 data points, values rescaled to 0 to 1 by rank-preserving monotonic merging
(Münch and Galizia 2016, Abstract and Results "Merging algorithms"; antennal_lobe.md). The lead's
mapping finds 55 of the 78 units map to a FlyWire glomerulus, covering 47 of the 53 FlyWire ORN
types, with no data for DL2d, DL2v, VA7m, VM6l, VM6m and VM6v
(project NOTES.md, 27 December 17:20; observation of project data). The independent name check in
the antennal lobe notes agrees that 48 of the 53 FlyWire names match a DoOR glomerulus exactly,
with the same five FlyWire-only names (antennal_lobe.md).

Four limits of the consensus matrix, all stated in its own paper: it contains no concentration
information, no temporal dynamics and no mixtures, and it systematically underestimates newly
found single strong ligands of narrowly tuned units, with the geosmin receptor as the worked
example, lifetime kurtosis -1.53 in the default matrix against 89.35 when only the studies
including geosmin are merged (Münch and Galizia 2016, Results "Broadly and narrowly tuned
responding units"; Discussion; antennal_lobe.md). There is also an internal inconsistency to watch:
the text assigns Or47b to VA1d while Table 1 and the mapping file assign Or47b to VA1v and Or88a
to VA1d (same paper, Results and Table 1; antennal_lobe.md).

**Recommended usage.** Inference, built on the above. Use Hallem rates for the 23 glomeruli they
cover, in spikes/s, with the spontaneous row as the baseline and other glomeruli held at the
8 spikes/s resting rate; this gives a physically interpretable input that can be compared directly
with the Olsen equation. Use the DoOR consensus as a second input set for breadth, scaled so the
maximum is about 250 to 300 spikes/s above an 8 spikes/s baseline, which is where measured
receptor rates sit (Wilson 2013, part 2; Hallem, Ho and Carlson 2004, Discussion; antennal_lobe.md).
Treat missing entries as the spontaneous rate, not as zero, since zero means full inhibition.

**Mixtures and concentration.** Build mixtures as weighted sums of single-odor receptor responses,
as the compressed-sensing study did (Krishnamurthy et al. 2022, section 2.1; normative_models.md),
and remember that this is an assumption, not a measurement. Do not model concentration as one
odor vector times a scalar: higher concentration recruits different receptors, not only stronger
ones (Hallem, Ho and Carlson 2004, Fig. 7C; antennal_lobe.md). The concentration series lives in
the unread Hallem and Carlson 2006 supplement, so until it is obtained, concentration experiments
should use the receptor-level saturating curve explicitly or be flagged as approximate.

## 5.4 What is trained and what is fixed

**Fixed in all conditions.** The set of connections, each connection's sign from the predicted
transmitter, and the relative synapse counts within each neuron's input.

**Fitted in stage A, by grid search against physiology, not by gradient descent.** The eight class
gains and class thresholds, plus the receptor tonic drive. This is the hemibrain antennal lobe
recipe, which used a grid over four multipliers against a panel of 18 odors
(Churgin et al. 2025, Methods "AL model tuning") [in part]. A grid of this size is cheap and its
result is interpretable.

**Learned in stage B.** Only the Kenyon cell to MBON weights, under a dopamine-gated depression
rule. The measured rule is: the weight change is negative, proportional to presynaptic Kenyon cell
activity times dopamine neuron activity in that compartment, with no dependence on MBON output,
and with the dopamine signal following the Kenyon cell activity within a sub-second window
(Hige et al. 2015 Neuron, Figs. 1, 3 and 4; mushroom_body.md). One pairing should be a large step,
not a small increment: the measured reduction is about 90 percent of the synaptic current (same
paper, Fig. 3D). Add the homeostatic term that pushes weights back toward their initial value on
each MBON spike, which is what keeps repeated training from collapsing the weights
(Jurgensen et al. 2024, Results Equation 3; simulations.md). Use one learning rate per compartment,
since gamma1pedc depresses after a single 1 s pairing while alpha2 needs 1 minute and 120 pulses
(Hige et al. 2015 Neuron, Fig. 6; mushroom_body.md). Compartment identity has to be parsed from
MBON and DAN cell type names, for example MBON-gamma1pedc and PPL1-gamma1pedc, and checked against
the published type lists rather than assumed (mushroom_body.md).

**Not learned.** The projection neuron to Kenyon cell weights. Supervised learning of input weights
gives little benefit over random weights at K near 7
(Litwin-Kumar et al. 2017, Fig. 7B; normative_models.md), and leaving them fixed is what makes the
model a test of the connectome rather than of gradient descent.

**Optional stage C.** If a harder task is wanted, train the class gains, biases and leaks by
backpropagation with the wiring and signs fixed, in the style of the visual-system model, which
used 734 parameters for 45,669 neurons and needed an activity regulariser to stop whole cell types
going silent (Lappalainen et al. 2024, Methods; simulations.md). Train several seeds and report the
ensemble, since different seeds there found different mechanisms with similar task error (same
paper, Fig. 3).

## 5.5 Tasks

Three, in this order. The first is the real deliverable.

**Task 1, physiology replication, no training.** Drive the receptors with the odor panel and
measure every check in section 5.7. Success means the model reproduces the antennal lobe and
mushroom body measurements with one gain and one threshold per class. This is the experiment that
answers the lead's question: if the olfactory model works, then the failure of the language model
is about language, not about the implementation.

**Task 2, associative learning.** Pair one odor with dopamine neuron activation and test the
MBON response to the paired odor, a similar odor and a dissimilar odor. The targets are the
single-pairing depression of about 90 percent and the correlation of about 0.90 between
generalization and Kenyon cell overlap (Hige et al. 2015 Neuron, Figs. 3D and 7I;
mushroom_body.md). A simpler version with two MBONs, approach and avoid, and depression-only
plasticity is an established baseline (Abdelrahman et al. 2021, Results; normative_models.md), and
the same thing has been done on FlyWire already, with hand-set gains (Asis 2026, Results;
simulations.md).

**Task 3, discrimination under load.** The 100-class classification task with 50-dimensional
uniform receptor vectors and two prototypes per class, where a trained artificial network reaches
75 percent against 1 percent chance (Wang et al. 2021, Results first section; normative_models.md),
and the nearest-neighbour preservation measure, mean average precision of the top 2 percent of
neighbours, from projection neuron space to Kenyon cell space
(Dasgupta et al. 2017, Figs. 2 and 3) [in part]. The project has already begun here: with 96
classes it reports a linear probe accuracy of 0.378 from Kenyon cell rates against 0.344 for a
textbook random expansion of the same size, while its trained readout extracted only 0.223
(project NOTES.md, 27 December 17:39; observation of project data). Inference: that gap between
what a probe can read and what the training extracts is an optimisation problem in the readout,
and it should be resolved before any conclusion is drawn about the wiring.

## 5.6 Baselines and controls

Six, in rough order of importance.

1. **Degree-preserving shuffle of the projection neuron to Kenyon cell block**, keeping each Kenyon
   cell's number of inputs and each glomerulus's total output. This is the null the measurement
   literature uses (Caron et al. 2013, Methods "Statistical analyses"; Li et al. 2020, Results
   "Randomness and structure") [the latter in part] (anatomy.md).
2. **A local-random null**, assigning each claw to one of the five nearest boutons, which reproduces
   the observed over-convergence of food projection neurons where the plain random null does not
   (Zheng et al. 2022, Fig. 5B; anatomy.md). This is the fair null for any claim that the real
   wiring is special, and it needs synapse positions, which the project has.
3. **Degree-preserving shuffle of the whole olfactory submatrix**, which is the control the
   whole-connectome training papers run (Jin et al. 2026, Table 1: 8.29 degrees of angle error for
   the real wiring against 13.55 for the rewire) [in part]; (Cho et al. 2026, section 4.2:
   61.59 percent against 44.17 percent; language.md). The project already has this machinery and a
   second, distance-preserving shuffle.
4. **The Olsen equation as the antennal lobe baseline.**
   PN = 165 times ORN^1.5 / (ORN^1.5 + 12^1.5 + (10.63 times sum ORN / 190)^1.5), in spikes/s
   (Olsen et al. 2010, Experimental Procedures "Simulating PN responses") [in part]. If the wired
   model does not beat this two-parameter formula on the antennal lobe checks, the wiring detail is
   not buying anything at that stage.
5. **A random expansion as the mushroom body baseline**: K = 6 random glomeruli per Kenyon cell with
   a top 5 percent winner-take-all (Stevens 2015, section "Structure and Function";
   Dasgupta et al. 2017, Fig. 1A) [the latter in part] (normative_models.md).
6. **Lesions**: APL removed, local neurons removed, Kenyon cell to Kenyon cell edges removed. Each
   has a measured counterpart in section 5.7.

## 5.7 Biological checks, with target numbers and sources

Antennal lobe stage.

| Check | Target | Source |
| --- | --- | --- |
| Projection neuron tuning broader than receptor tuning | lower lifetime sparseness in all 7 glomeruli measured | Bhandawat et al. 2007, Fig. 3b [in part] |
| Response histogram across odors | projection neuron histogram flatter than receptor histogram, 126 responses | Bhandawat et al. 2007, Fig. 6b [in part] |
| Receptor to projection neuron transfer | saturating, Rmax 144 to 170 spikes/s, sigma 11.8 to 44.8 spikes/s | Olsen et al. 2010, Equation 1 and Experimental Procedures [in part] |
| Effect of total odor drive | rightward shift of the curve (input gain), not a change of maximum | Olsen et al. 2010, Equations 2 to 4, Fig. 3 [in part] |
| Silencing local neurons | most odor responses disinhibited, 18 of 20 odors in VM7 and 13 of 20 in VC1; tuning broadens further | Olsen and Wilson 2008, Fig. 1 [in part] |
| Reliability | projection neuron coefficient of variation below receptor, p < 10^-15 | Bhandawat et al. 2007, Fig. 1 [in part] |
| Channel correlation | falls only weakly in data: first component 54 percent of receptor variance, 51 percent of projection neuron variance | Bhandawat et al. 2007, Fig. 8 [in part] |
| Projection neuron patterns stay distinct | Jaccard overlap near 0.057 between single-glomerulus odors, not 0.961 | Asis 2026, Methods "Authored components", Table 1 |
| Convergence | about 40 receptor neurons onto about 4 projection neurons per glomerulus | Bhandawat et al. 2007, Results first section [in part] |

Mushroom body stage.

| Check | Target | Source |
| --- | --- | --- |
| Population sparseness | 6 plus or minus 5 percent of Kenyon cells per odor; about 5 percent by imaging, never above 0.1 on average | Turner et al. 2008, Fig. 2A; Honegger et al. 2011, Fig. 5A [second-hand] |
| Lifetime sparseness | 6 plus or minus 12 percent of odors per Kenyon cell | Turner et al. 2008, Fig. 2B |
| Projection neuron sparseness, for contrast | 59 plus or minus 14 percent of projection neurons respond per odor | Turner et al. 2008, Fig. 2A |
| Concentration invariance | sparseness roughly stable over a decade of concentration | Honegger et al. 2011, Fig. 6 [second-hand] |
| Blend invariance | two 9 percent components give 11 percent together, not about 17 percent | Honegger et al. 2011, Fig. 7A [second-hand] |
| Separation | Kenyon cell separation of odor pairs greater than receptor separation, 24 of 28 pairs | Turner et al. 2008, Fig. 5A to C |
| Similar-odor overlap | pentyl acetate and butyl acetate share about 64 percent of responders, r = 0.70; ethyl lactate 21.8 percent, r = 0.15 and 0.11 | Campbell et al. 2013, Fig. 4B to D [second-hand] |
| Removing APL | active fraction roughly doubles, 10 percent to 20 percent; sparseness falls and inter-odor correlation rises, more for broad-input odors | Lin et al. 2014, Figs. 5 and 6; calibration as in Kennedy 2019, Methods |
| Silent Kenyon cells | small fraction; a uniform threshold gave 33 percent silent across 110 odors, which is a failure mode | Kennedy 2019, Fig. 5 |
| Inputs per Kenyon cell | median 5 to 6 distinct projection neuron partners; K of 5.74 and 5.89 for KCg-m in FlyWire | Schlegel et al. 2024, Fig. 5f; project NOTES.md |
| Threshold behaviour | 50 percent more claws should roughly double responders; median one claw should leave about 60 percent unresponsive | Ahmed et al. 2023, Figs. 3E to F and 5D to E |

Output stage.

| Check | Target | Source |
| --- | --- | --- |
| Single-pairing depression | about 90 percent reduction of the paired odor's synaptic drive | Hige et al. 2015 Neuron, Fig. 3D |
| Generalization | depression of an unpaired odor scales with Kenyon cell overlap, r = 0.90 | Hige et al. 2015 Neuron, Fig. 7I |
| Compartment specificity | inducing depression in one compartment leaves a neighbouring compartment sharing the same Kenyon cells unchanged | Hige et al. 2015 Neuron, Fig. 5 |
| MBON code | broad, mutually correlated tuning; decoding worse than from Kenyon cells | Hige et al. 2015 Nature, Figs. 1d and 2d to f |
| Effective Kenyon cell to MBON connectivity | functional connection probability below 30 percent in paired recordings | Hige et al. 2015 Nature, Fig. 4 |
| Order sensitivity | after training on A, the response to A-prime following A is not depressed, while A following A-prime is | Modi et al. 2023, Fig. 4 |

Specificity of the wiring.

| Check | Target | Source |
| --- | --- | --- |
| Shuffled wiring fails | in the whole-brain spiking model, 1 of 100 synapse-shuffled networks reproduced the real result | Shiu et al. 2024, Main, after Fig. 1 |
| Real wiring beats a degree-preserving rewire | 8.29 against 13.55 degrees of error in locomotion; 61.59 against 44.17 percent in a language task | Jin et al. 2026, Table 1 [in part]; Cho et al. 2026, Table 1 |

## 5.8 What would count as success, and what would not

Inference, stated so it can be argued with before the work starts.

Success at Task 1 means the model hits the antennal lobe checks and the mushroom body sparseness
and separation checks with class-level parameters fitted once, and fails the shuffled-wiring
controls. That is a result worth reporting on its own, because nobody has done it on FlyWire with
calibration rather than hand fixes.

It would not be success if the Kenyon cell gain has to be tuned per check, or if the excitatory
local neurons have to be re-signed by hand to keep odors apart, as in the one existing FlyWire
attempt (Asis 2026, Table 1; simulations.md). If those hand fixes turn out to be unavoidable, the
honest conclusion is that the chemical connectome plus a point-neuron rate model is missing a
mechanism the real antennal lobe has, most likely the electrical coupling
(Yaksi and Wilson 2010) [in part], and that conclusion is itself informative for the language
work.

It would also not be success if the model matches the physiology only after per-neuron parameters
are fitted. At that point the network is connectome-initialised rather than connectome-constrained,
a distinction the review literature makes explicitly
(Jiang and Xu 2026, section 4.2) [in part] (simulations.md).

---

# 6. Open questions and the limits of this reading

**Limits of the reading itself.** 43 of 63 papers were read in full, 16 in part and 4 only in
abstract. No figure images were viewed for any paper, so values that exist only inside a panel are
missing throughout. Most supplementary files could not be downloaded. Two mushroom body papers,
Honegger et al. 2011 and Campbell et al. 2013, were read second-hand through a fetch tool, and
they are the source of the concentration-invariance, blend-invariance and odor-overlap targets in
section 5.7. Those numbers should be re-checked against the papers before they are quoted in a
writeup.

**The missing input paper.** Hallem and Carlson 2006 is the source of the receptor spike-rate
matrix that four of the models in this review use, and it could not be reached from this machine.
Its units, stimulus protocol and response window are therefore unconfirmed, and its concentration
series, which Olsen et al. describe as 19 odors at three concentrations
(Olsen et al. 2010, Results "Gain control reformats population codes") [in part], was not
obtained. A manual download would remove a real uncertainty from the model's input.

**Where APL acts.** The calyx result (Prisco et al. 2021), the lobe result (Lin et al. 2014) and
the locality result (Amin et al. 2020) are mutually compatible only if APL has separable
compartments. No paper read here tests a compartmentalised APL model against data.

**How random the projection neuron to Kenyon cell map is.** Light-level tracing found no structure
beyond non-uniform sampling frequency (Caron et al. 2013), EM found a real but modest
over-convergence of food-responsive types explained by local spatial sampling
(Zheng et al. 2022, Fig. 5B) and three principal components above a shuffle
(Li et al. 2020, Figs. 13 and 14) [in part], and one modelling paper reports that structure of
this kind costs classification accuracy under noise
(Krishnamurthy et al. 2022, Figs. 6C and 6D). Whether the real FlyWire wiring helps or hurts for
odor coding is open, and it is directly testable with the baselines of section 5.6.

**Signs.** The project treats GABA and glutamate as inhibitory and everything else as excitatory
(`build.py`). The whole-brain FlyWire spiking model uses the same rule and shows it matters:
treating glutamate as excitatory removed two inhibition results and raised a false positive rate
from 1 percent to 16 percent (Shiu et al. 2024, Methods "Assessment of model robustness";
simulations.md). A second FlyWire paper puts serotonin and octopamine negative as well
(Pospisil et al. 2024, Methods; simulations.md), and a third counts glutamate and histamine as
excitatory (Jin et al. 2026, Method 3.1) [in part]. There is no consensus, and glutamatergic local
neurons in the antennal lobe have an unresolved action
(Wilson 2013, part 2 "Lateral Excitation"; antennal_lobe.md).

**Whether a connectome model can be interpreted at all.** Many combinations of gains and time
constants give the same task performance, so a fitted parameter value carries little biological
meaning; what can be interpreted is a property shared across an ensemble of good solutions
(Jiang and Xu 2026, section 4.2) [in part]. A separate warning points the same way: the best linear
approximation to a nonlinear network is proportional to the connectome only when neurons sit at
similar operating points (Pospisil et al. 2024, Extended Data Fig. 3; simulations.md).

**Individuality.** MBON tuning is nearly identical across the two hemispheres of one fly and very
different across flies (Hige et al. 2015 Nature, Fig. 3; mushroom_body.md). A model built from one
brain reproduces one animal, so a mismatch with published mean MBON tuning is expected and is not
by itself a model failure.

**Not covered by any reader.** Mixture coding and concentration invariance beyond the papers above,
temporal coding and oscillations, the ionotropic receptor and pheromone subsystems in detail, and
the larval mushroom body connectome, which was found but set aside as off-topic
(anatomy.md and antennal_lobe.md, candidates not read).

---

# 7. Key claims, numbered for a verifier

1. The adult antennal lobe has 58 glomeruli, 51 olfactory and 7 thermosensory or hygrosensory,
   and the hemibrain right lobe holds about 2,600 receptor neurons, 338 projection neurons and 196
   local neurons (Schlegel et al. 2021, Results "Antennal lobe receptor neurons" and "Antennal lobe
   local neurons"; Methods "Antennal lobe glomeruli"; anatomy.md).
2. In the hemibrain, 43 percent of receptor neuron output synapses go to local neurons and
   34 percent to projection neurons, so a model wiring only receptors to projection neurons omits
   most receptor output (Schlegel et al. 2021, Results "Antennal lobe receptor neurons";
   anatomy.md).
3. Receptor neurons fire spontaneously at about 1 to 30 spikes/s, averaging 8 spikes/s, with most
   odor-evoked rates below 50 spikes/s against a maximum near 300 spikes/s
   (Hallem, Ho and Carlson 2004, Results "Spontaneous Firing Rate"; Wilson 2013, parts 1 and 2;
   antennal_lobe.md).
4. The measured projection neuron transfer function is
   PN = Rmax times ORN^1.5 / (ORN^1.5 + sigma^1.5), with Rmax of 170, 167, 163 and 144 spikes/s and
   sigma of 16.3, 11.8, 12.4 and 44.8 spikes/s for DM4, DL5, VM7 and DM1
   (Olsen et al. 2010, Equation 1 and Experimental Procedures) [in part] (antennal_lobe.md).
5. Lateral inhibition acts as input gain control scaling with total receptor activity, and in a
   population simulation it lowers mean inter-glomerular correlation from 0.35 to 0.09; but in
   paired recordings the antennal lobe does not substantially decorrelate channels, with the first
   principal component at 54 percent of receptor variance and 51 percent of projection neuron
   variance (Olsen et al. 2010, Fig. 5B; Bhandawat et al. 2007, Fig. 8) [both in part]
   (antennal_lobe.md).
6. Lateral excitation between glomeruli is carried by gap junctions, not acetylcholine, so it
   cannot be represented in a chemical-synapse connectome
   (Yaksi and Wilson 2010, Results, Fig. 4) [in part] (antennal_lobe.md).
7. FlyWire has 2,597 Kenyon cells on the right and 2,580 on the left, which sum to the 5,177 in the
   project's local data, and about 30 percent more per hemisphere than the hemibrain
   (Schlegel et al. 2024, "Variability in the mushroom body"; anatomy.md).
8. Kenyon cells sample about 5 to 7 projection neurons each: 2 to 11 claws with mean 7 by light
   microscopy, 5.2 plus or minus 1.6 by EM in FAFB, and K of 5.74 and 5.89 for KCg-m in FlyWire
   against 8.76 in the hemibrain (Caron et al. 2013, Fig. 1; Zheng et al. 2022, Fig. 1F;
   Schlegel et al. 2024, Fig. 5f; anatomy.md).
9. A given odor evokes spiking in 6 plus or minus 5 percent of Kenyon cells against 59 plus or
   minus 14 percent of projection neurons, and a given Kenyon cell responds to 6 plus or minus
   12 percent of odors (Turner et al. 2008, Results, Fig. 2A and 2B; mushroom_body.md).
10. Kenyon cell sparseness is nearly invariant across concentration and blends: two components that
    each activate 9 percent of Kenyon cells activate 11 percent together
    (Honegger et al. 2011, Figs. 6 and 7A) [second-hand] (mushroom_body.md).
11. Blocking APL raises Kenyon cell responses, lowers population sparseness, raises inter-odor
    correlation, and selectively impairs learned discrimination of similar odors across 694 scored
    flies (Lin et al. 2014, Figs. 4, 5 and 7c; mushroom_body.md).
12. APL activity is spatially restricted, decaying within about 100 micrometres, and a connectome
    analysis with a 50 micrometre space constant predicts each Kenyon cell inhibits itself through
    APL more strongly than any other individual Kenyon cell, for 1,923 cells, p < 0.0001
    (Amin et al. 2020, Fig. 8K to M; mushroom_body.md).
13. Kenyon cell dendritic integration is linear for two claws and sublinear for three and five,
    with no voltage-dependent boosting, and the spike threshold behaves as a constant absolute
    number of coactive claws rather than a fraction of claw number
    (Gruntman and Turner 2013, Fig. 4c to e; Ahmed et al. 2023, Discussion; mushroom_body.md).
14. One pairing of odor with a single dopaminergic neuron depresses the Kenyon cell to MBON
    synaptic charge by 90 plus or minus 3.7 percent, requires forward order, needs no postsynaptic
    spiking, is confined to one compartment, and generalizes in proportion to Kenyon cell overlap
    with r = 0.90 (Hige et al. 2015 Neuron, Figs. 1, 3, 4, 5 and 7I; mushroom_body.md).
15. Effective Kenyon cell to MBON connectivity is sparse, with a functional connection probability
    below 30 percent in paired recordings, and MBON tuning is broad and mutually correlated, giving
    worse odor classification than Kenyon cells
    (Hige et al. 2015 Nature, Figs. 1d, 2d and 4; mushroom_body.md).
16. Theory puts the optimal number of inputs per Kenyon cell at 7 by a combinatorial criterion and
    at 4 to 8 by code dimension under a fixed synapse budget, matching the measured value
    (Litwin-Kumar et al. 2017, Results and Fig. 3A; normative_models.md).
17. A hemibrain antennal lobe model of 3,062 leaky integrate-and-fire neurons with only four free
    parameters, one gain per cell class, reproduced four canonical antennal lobe properties
    (Churgin et al. 2025, Methods "AL model tuning") [in part] (simulations.md).
18. A rate model of the hemibrain projection neuron to Kenyon cell stage, with weights normalised
    per Kenyon cell and a single scale and threshold giving 10 percent activation, predicted
    measured lobe calcium differences with r2 = 0.57, and shuffled networks did not
    (Cheng et al. 2025, Methods Equations 11 and 14, Results Fig. 3C and 3D) [in part]
    (simulations.md).
19. Exactly one study in this reading simulates the FlyWire olfactory pathway end to end with odor
    input and learning: an arXiv preprint by a single author, not peer reviewed
    (Asis 2026; simulations.md).
20. That study needed two hand-set fixes. Cholinergic antennal lobe local neurons merged all odors
    into one projection neuron pattern, mean Jaccard 0.961, until their outgoing weights were
    negated, giving 0.057; and only 0.7 percent of Kenyon cells were active until the projection
    neuron to Kenyon cell weights were multiplied by 8, giving 5.5 to 8.9 percent
    (Asis 2026, Methods "Authored components", Table 1 and Table S2; simulations.md).
21. The same projection neuron to Kenyon cell gain appears as a hand-tuned knob with a narrow
    working window in an independent hemibrain spiking model
    (Nanami et al. 2024, Discussion and Fig. 10; simulations.md).
22. With real receptor responses to real odors, a dynamic antennal lobe and mushroom body model
    found 58 percent of odor pairs sharing more than 20 percent of their active Kenyon cells, far
    above the random-code expectation, and a uniform threshold left 33 percent of Kenyon cells
    silent across 110 odors (Kennedy 2019, Fig. 5; simulations.md).
23. The whole-brain FlyWire spiking model matched 91 percent of 164 testable predictions on taste
    and grooming, and 1 of 100 weight-shuffled networks reproduced its key result, but it was never
    tested on olfaction (Shiu et al. 2024, Discussion and Main; simulations.md).
24. Every published application of the fly motif to language produces a static or bag-of-words
    encoder with no word order, no next-token prediction and no recurrence
    (Liang et al. 2021; Preissner and Herbelot 2020; Ceron et al. 2022; language.md).
25. The closest connectome language model, on the male central nervous system connectome, scores
    61.59 percent against 44.17 percent for degree-preserving rewires on a controlled 109-symbol
    language, and drops to 0 percent when trained without sensory input
    (Cho et al. 2026, sections 4.2 and 4.3; language.md).
26. In the fly, order information about an odor sequence appears at the MBON level and not in the
    Kenyon cell responses, and a linear readout of Kenyon cells trained on single pulses does not
    reproduce it (Modi et al. 2023, Figs. 4 and 5; language.md).
27. The project's 5-synapse cutoff removes about 97 percent of Kenyon cell to Kenyon cell synapses,
    which is the one route by which the Kenyon cell layer itself could encode order
    (language.md, reader's count on project data; Nowotny et al. 2003 for the mechanism).
28. The DoOR consensus matrix covers 47 of the 53 FlyWire receptor types but holds no concentration,
    no dynamics and no mixtures, and underestimates strong single ligands of narrowly tuned units;
    the Hallem and Carlson spike-rate columns inside it map one to one onto 23 FlyWire types but
    their source paper was not read by anyone in this study
    (Münch and Galizia 2016, Results and Discussion; antennal_lobe.md; project NOTES.md).
