# Cluster: mechanistic and connectome-constrained simulations

Reader notes for the olfactory-model design. Scope: simulations of the fly olfactory system, or of the whole fly brain, built from measured wiring. For each paper: neuron model, connectome, how weights and signs were set, what was predicted and validated, what failed, and whether code is public.

Downloads are in /tmp/claude-0/s/680265890166/scratchpad/lit/simulations/<short-name>/. Full texts came from Europe PMC fullTextXML unless stated otherwise.

Conventions. "Paper says" is what the paper states, with its location. "Mine" is my own inference, kept apart. Section names are those of the paper.

---

## 1. Shiu et al. 2024, whole-brain LIF model on FlyWire

### Reference
Shiu PK, Sterne GR, Spiller N, Franconville R, Sandoval A, Zhou J, Simha N, Kang CH, Yu S, Kim JS, Dorkenwald S, Matsliah A, Schlegel P, Yu SC, McKellar CE, Sterling A, Costa M, Eichler K, Bates AS, Eckstein N, Funke J, Jefferis GSXE, Murthy M, Bidaye SS, Hampel S, Seeds AM, Scott K. 2024. A Drosophila computational brain model reveals sensorimotor processing. Nature 634:210-219. DOI 10.1038/s41586-024-07763-9. PMCID PMC11446845. Preprint: bioRxiv 10.1101/2023.05.02.539144.

### Read
Full text, all sections (main text, Methods, Extended Data figure legends, data and code availability). Supplementary Tables 1-12 were not in the file and were not read.

### Paper says
- Model type (Methods, "Computational model"). Leaky integrate-and-fire with alpha-synapse dynamics, in Brian2. Equations: dv/dt = (g - (v - V_rest))/T_mbr; dg/dt = -g/tau; on a spike from j, g_i += w_ji.
- Parameters (Methods). V_rest = -52 mV, V_reset = -52 mV, V_threshold = -45 mV, R_mbr = 10 Kohm cm2, C_mbr = 2 uF cm-2, T_mbr = C x R, refractory 2.2 ms, synaptic decay tau = 5 ms, delay T_dly = 1.8 ms. These come from earlier fly models (Kakaria and de Bivort 2017; Lazar et al. 2021 FlyBrainLab; Jürgensen et al. 2021) and from electrophysiology.
- One free parameter (Methods). W_syn = 0.275 mV, the voltage change per synapse. It was set so that 100 Hz sugar GRN input gives about 80% of maximal MN9 firing.
- Weights and signs (Methods). w_ji = (FlyWire synapse count from j to i) x (+1 or -1) x W_syn. Connectome: FlyWire public materialization v630, all 127,400 proofread neurons.
- Sign rule (Methods, "Neurotransmitter predictions"). Per-synapse transmitter predictions from Eckstein et al.; cleft score cutoff 50; a neuron is inhibitory if more than half of its presynaptic sites are GABA or glutamate. Dopamine, octopamine and serotonin neurons are treated as excitatory. Each neuron is either fully excitatory or fully inhibitory. Excitatory and inhibitory synapses have the same magnitude.
- Brain-wide transmitter breakdown cited (Methods): about 55% cholinergic, 24% glutamatergic, 14% GABAergic, 7% dopamine, octopamine or serotonin.
- Baseline (Main; Methods "Computational modelling limitations"). Every neuron has 0 Hz baseline. So inhibition onto a silent neuron has no effect. The authors say absolute rates are unlikely to be accurate and they interpret only broad rate differences across a range of inputs.
- Stimulation protocol (Methods). Chosen sensory neurons get Poisson input at 10-200 Hz (sugar) or 20-260 Hz (water). 30 trials of 1,000 ms each. About 5 min of CPU per 1,000 ms trial per thread. Silencing means removing all outputs of a neuron. Left-hemisphere GRNs are used because their reconstruction is more complete.
- Specificity control (Main, after Fig. 1). With synapse weights shuffled (global weight distribution kept), 1 of 100 shuffled simulations activated MN9 at 100 Hz sugar input, against 100% for the real connectome.
- Size of activated network (Main). Of 127,400 neurons, 45 respond to 10 Hz sugar GRN input and 455 to 200 Hz.
- Validation, feeding (Fig. 1, Fig. 2). All 10 known sugar-responsive cell types were predicted to respond; 8 of 10 predicted sufficient for MN9. In an optogenetic screen of 106 SEZ split-GAL4 cell types at 50 Hz in silico, 11 were predicted to activate MN9, and 10 of those 11 did; of the 95 predicted not to, 4 did (Fig. 2c).
- Validation, other modalities (Fig. 3, Fig. 4). Bitter and Ir94e GRNs inhibit MN9 in the model; optogenetics confirmed both inhibit proboscis extension to 50 mM sucrose, and only bitter abolished it to 1 M sucrose, as predicted. Sugar and water pathways share 250 of 377 and 391 activated neurons.
- Validation, grooming (Fig. 5). Activating 147 JONs recovered aBN1, aBN2, aDN1, aDN2. JO-F neurons were predicted not to drive aBN1 despite 78 direct synapses, and calcium imaging agreed (Fig. 5g,h).
- Overall score (Discussion). 91% of 164 testable predictions matched experiment; 84% excluding the split-GAL4 screen.
- Failures (Main; Discussion). The model missed Phantom (predicted inhibitory) driving MN9, and missed Usnea, which the authors link to neuropeptide signalling (Amontillado knockdown phenocopied silencing, Extended Data Fig. 1e). Failures cluster on inhibitory and neuromodulatory neurons. No gap junctions, neuromodulation, non-spiking neurons, morphology or internal state.
- Robustness (Methods, "Assessment of model robustness"). W_syn changed by plus or minus 30%: predictions 90.2% and 95% consistent with default, accuracy 85% and 88%. Inhibitory:excitatory ratio changed by 50%: accuracy 88% and 89%. Treating glutamate as excitatory removed the bitter and Ir94e inhibition result and raised the false positive rate of the screen from 1% to 16%.
- Code (Code availability). https://github.com/philshiu/Drosophila_brain_model. Results data at edmond.mpdl.mpg.de doi:10.17617/3.CZODIW.
- Related approaches named (Discussion, "Connectome models"): graph traversal (Schlegel et al., hemibrain), signal cascade (Winding et al. 2023, larva), and task-trained networks with many free parameters (Lappalainen et al.).

### Mine
- This is the closest published template for a FlyWire olfactory model: one global gain, synapse counts as weights, per-neuron sign from predicted transmitter. It was validated on taste and grooming, not olfaction. The paper does not test the antennal lobe or mushroom body.
- The 0 Hz baseline is a known failure point. In the antennal lobe, ORNs and PNs have spontaneous firing and lateral inhibition (LN to PN) acts on active cells, so a zero-baseline model would under-use LN inhibition. A tonic input or a rate model with a nonzero operating point would address this. This is my inference.
- Glutamate treated as inhibitory is a choice with measurable consequences in their own tests. The project's W.npz already carries signs; I should check that its sign rule matches (GABA and Glu negative) and decide on DA, 5-HT and OA explicitly.
- The shuffle control (keep the weight distribution, permute) is a cheap specificity test worth copying for the olfactory model.

---

## 2. Lappalainen et al. 2024, connectome-constrained task-trained model of the visual motion pathway

### Reference
Lappalainen JK, Tschopp FD, Prakhya S, McGill M, Nern A, Shinomiya K, Takemura SY, Gruntman E, Macke JH, Turaga SC. 2024. Connectome-constrained networks predict neural activity across the fly visual system. Nature 634(8036):1132-1140. DOI 10.1038/s41586-024-07939-3. PMCID PMC11525180.

### Read
Full text, all sections (main text, Methods, Extended Data figure legends, data and code availability). Supplementary Notes 1-5 and Supplementary Figs. 1-9 were not in the file and were not read.

### Paper says
- Approach (Main, Fig. 1a). "Deep mechanistic networks" (DMNs): wiring fixed by the connectome, simple neuron and synapse models, and the few unknown parameters trained by backpropagation on a task (optic flow estimation on Sintel videos). No neural recordings are used for fitting.
- Connectome (Main, "DMN of the fly visual system"; Methods first section). Local FIB-25 and FIB-19 reconstructions (1,801 neurons) assembled into a consensus local connectome, then tiled over a hexagonal lattice of 721 columns assuming perfect periodicity. Result: 64 cell types, 45,669 neurons, 1,513,231 connections.
- Neuron model (Methods, "Neuronal dynamics", eq. 1-2). Passive, non-spiking, single compartment: tau_t dV_i/dt = -V_i + sum_j s_ij + V_rest_t + e_i. Synaptic release is threshold-linear: s_ij = alpha_titj x sigma_titj x N_titj(du,dv) x f(V_j), with f a rectifier. The authors state this is equivalent to a standard firing-rate model.
- What is fixed and what is learned (Methods). Fixed: synapse counts N and signs sigma. Learned: one non-negative scale alpha per type-to-type connection (604), plus a time constant and a resting potential per cell type (65 each). Total 734 free parameters. alpha is initialised at 0.01 divided by the mean synapse count of that filter; tau at 50 ms; V_rest from N(0.5, 0.05).
- Sign rule (Methods). Signs come from transcriptomic transmitter markers. Histamine, GABA and glutamate outputs are hyperpolarizing; acetylcholine depolarizing. Some exceptions follow receptor expression (for example R8 output depends on whether the target expresses the ort histamine receptor). Guesses were used for a minority of cell types with no data.
- Training (Methods, "Model training"). 19-frame clips (792 ms), Euler step 20 ms, Adam, learning rate 5e-5 to 5e-6, batch size 4, about 250,000 iterations. The network is first run 500 ms on grey to reach a steady state. A decoder (two conv layers) reads rectified voltages of 34 output cell types. A regulariser on resting potentials keeps every cell type's mean activity non-zero and not exploding (lambda_V = 0.1, a = 5).
- Validation (Fig. 2b,c). Across 26 published studies: the ensemble median predicts ON vs OFF contrast preference correctly for all 32 cell types with known preference; the single best model gets 30 of 32. T4 and T5 come out ON- and OFF-motion selective. Inputs to T4 and T5 come out not motion tuned.
- Ablations (Fig. 2d; Extended Data Fig. 2). Random parameters with full connectome predicted contrast but not direction selectivity. Cell-type-level connectivity alone predicted poorly. Contrast preference needed the signs. Merging all cell types into one E, one I and one mixed type performed as badly as random. Merging the four T4 subtypes into one had no cost.
- Ensemble use (Fig. 3). 50 models trained with identical constraints fell into clusters with different mechanisms (for T4c, two opposite direction tunings and one untuned). Lower task error went with more realistic tuning (r = -0.60, P = 2.6 x 10^-6; Extended Data Fig. 2e).
- Failures (Fig. 4e). Tm4 was predicted to depolarize to ON flashes, which is wrong.
- Sparsity result (Fig. 5; Methods "Training synthetic connectomes"). In synthetic MNIST networks, recovery of single-neuron tuning from connectivity alone was good when connectivity was sparse (median Pearson 0.85 at 10% connectivity vs 0.38 at 80%). With noisy strength estimates as a soft prior, recovery exceeded 0.9 at all densities.
- Limits (Discussion). No electrical synapses, nonlinear chemical synapses or neuromodulation.
- Code and data (Data and Code availability). https://github.com/TuragaLab/flyvis, with trained models and notebooks.

### Mine
- This is the strongest published argument for the project's general recipe: keep synapse counts and signs fixed, train only a small number of shared gains and per-type time constants and offsets on a task. An olfactory analogue would share parameters by FlyWire cell type (ORN glomerular type, uPN type, LN type, KC subtype, MBON type), not per neuron.
- Their ablation says signs matter more than counts for coarse tuning. For the olfactory model the sign of LN and glutamatergic connections is the decision that most needs care.
- They needed a regulariser to keep every cell type active. The analogous risk in a FlyWire olfactory rate model is that whole populations (for example KCs) go silent or saturate. This is my inference.
- The ensemble and clustering procedure is a useful check: train several seeds and see whether predictions agree.
- This model is non-spiking and graded, which suits the visual periphery. The olfactory system is mostly spiking, but the paper itself notes the threshold-linear form is the usual rate approximation of spiking networks.

---

## 3. Pospisil, Aragon et al. 2024, linear dynamics and eigencircuits of the FlyWire connectome (the "effectome")

### Reference
Pospisil DA, Aragon MJ, Dorkenwald S, Matsliah A, Sterling AR, Schlegel P, Yu SC, McKellar CE, Costa M, Eichler K, Jefferis GSXE, Murthy M, Pillow JW. 2024. The fly connectome reveals a path to the effectome. Nature 634(8032):201-209. DOI 10.1038/s41586-024-07982-0. PMCID PMC11446844. Preprint: bioRxiv 10.1101/2023.10.31.564922 ("From connectome to effectome: learning the causal interaction map of the fly brain").

### Read
Full text, all sections (main text, Methods, Extended Data figure legends, data and code availability). The Supplementary Information (five sections, including the conductance model derivation) was not in the file and was not read.

### Paper says
- Goal (Abstract; Main). Estimate a causal linear model of the fly brain ("effectome") from optogenetic white-noise perturbation used as an instrumental variable (IV), with the connectome as a Bayesian prior. The paper is a proposal validated in simulation; no new recordings.
- Connectome matrix (Methods, "Construction of fly connectome matrix"). FlyWire v783. W = synapse count x sign. Acetylcholine and dopamine positive; GABA, serotonin, glutamate and octopamine negative. Connections with fewer than five synapses set to zero, because proofreading did not cover them. Simulations used 121,327 connected neurons (Fig. 2a legend).
- Dynamics model (Methods eq. 3; Main eq. 1). VAR(1): r_t = W r_(t-1) + W_lx L_t + noise. For the eigencircuit simulations, continuous-time rectified dynamics with time step 10 ms, sampling 1 ms, membrane time constant hand-tuned to 0.5 ms, W scaled to maximum eigenvalue 1, step inputs of 0.01 for 150 ms (Methods, "Simulations to analyse eigencircuits"). The authors say the right scaling of synapse number to linear effect is unknown.
- Estimator results (Fig. 2). Plain IV is consistent but slow, most error sits on true-zero weights. IV-Bayes with prior mean proportional to signed count and variance |mean| plus a small constant converges at least an order of magnitude faster (Fig. 2f), and stays consistent even with a wrong prior (Extended Data Fig. 5).
- Nonlinear case (Discussion, "A broader definition of the effectome"; Extended Data Fig. 3). In a conductance-based simulation the IV estimate converges to the Jacobian at the operating voltage (r2 = 0.97). The Jacobian is close to proportional to the conductance matrix only when neurons sit at similar average voltages (r2 = 0.87); it is not proportional when voltages vary widely (Extended Data Fig. 3d). The authors state that only in a narrow set of situations is the best linear model proportional to the connectome.
- Spectrum (Fig. 3a,b). Eigenvalues decay slowly: the 1,000th is about 1/10 of the largest. Angle distribution has modes at 0, 90 and 180 degrees.
- Sparsity of modes (Fig. 3f). Neurons needed for 75% of eigenvector power: about 50 for the top 10 eigenvectors, about 500 for ranks 10-100, about 1,500 for ranks 100-1,000; never more than 10% of the brain.
- Olfactory modes (Fig. 3g, main text). Among the top eigenvectors, olfactory ones were anatomically localised and contained mushroom body neurons (one row) and antennal-lobe-to-lateral-horn projection neurons (another row). Extended Data Fig. 7 shows a non-local circuit spanning antennal lobe, lateral horn and lateral accessory lobe. These were displayed, not analysed further.
- Locality (main text after Extended Data Fig. 7). Only 10% of the top 1,000 eigencircuits were anatomically localised.
- Robustness (Extended Data Figs. 9, 10). Early eigencircuits robust to added noise and tanh saturation; later ones less so. Setting all weights to their sign (+1, 0, -1) gave similar dimensionality. Shuffling entries greatly raised dimensionality, so the low-dimensional structure is not explained by sparsity alone.
- Worked examples (Fig. 4). Eigenvector 1 is a lobula plate circuit (VCH, DCH, LPi15, Am1) that simulates opponent motion. Eigenvector 45 is mutual inhibition among R4d ring neurons that simulates winner-take-all.
- Code (Code availability). https://github.com/dp4846/conn2eff.

### Mine
- The sign table differs from Shiu et al. 2024: Pospisil puts serotonin and octopamine negative, Shiu puts all three monoamines positive. Neither choice is validated for the olfactory system. The project's W.npz sign rule should be stated and checked against both.
- The Jacobian result is a direct warning for a rate model on raw synapse counts: the effective weight depends on each neuron's operating point. A learned per-cell-type gain (as in Lappalainen et al.) is one way to absorb this. This is my inference.
- The paper shows that the mushroom body and the PN-to-lateral-horn projection form their own dominant, localised modes in the signed v783 matrix. That supports simulating the olfactory pathway as a sub-network carved out of the whole brain, at least for linear dynamics. The paper does not test this for olfactory stimuli.
- The five-synapse threshold used here is the same threshold the project's W.npz uses.

---

## 4. Betkiewicz, Lindner and Nawrot 2020, spiking AL-to-MB model: adaptation and lateral inhibition

### Reference
Betkiewicz R, Lindner B, Nawrot MP. 2020. Circuit and cellular mechanisms facilitate the transformation from dense to sparse coding in the insect olfactory system. eNeuro 7(2):ENEURO.0305-18.2020. DOI 10.1523/ENEURO.0305-18.2020. PMCID PMC7294456. Preprint: bioRxiv 10.1101/240671 (2017).

### Read
Full text, all sections (Introduction, Materials and Methods, Results, Discussion, extended-data figure legends, and the published review synthesis with author responses, skimmed).

### Paper says
- This is not connectome-based. Wiring is generic and random (Methods, "Spiking network model"; Fig. 1A).
- Network (Methods). Brian 1.4. 35 ORN types with 284 ORNs per type, 35 PNs, 35 LNs, 1,000 KCs. Each glomerulus has one PN and one LN. Every LN inhibits all PNs (global, unspecific lateral inhibition). Each KC receives on average 12 random PN inputs. All inter-layer connections are feedforward and excitatory.
- Neuron model (Methods, eq. 2-4, 10; Table 2). Conductance-based LIF with spike-triggered adaptation current, same parameters for PNs, LNs, KCs: C = 289.5 pF, g_L = 28.95 nS, E_L = -70 mV, V_reset = -70 mV, V_T = -57 mV, refractory 5 ms; E_E = 0 mV, tau_E = 2 ms; E_I = -75 mV, tau_I = 10 ms; adaptation increment 0.132 nA, tau_A = 389 ms, adaptation noise variance 87.1 pA2.
- Weights (Table 1). ORN-LN 1 nS; ORN-PN 1 or 1.12 nS; LN-PN 0 or 3 nS; PN-KC 5 nS. Lateral inhibition strength alpha sets w_LP = alpha x w_0, with alpha = 3 as the reference.
- Input (Methods, "Receptor input"). ORNs are Poisson at 20 Hz spontaneous; an odour adds up to 40 Hz with a half-sine profile over 11 of 35 receptor types. Odours are shifts of this profile, so overlap is controlled.
- Calibration targets (Methods, "Simulation conditions"; Results). Spontaneous PN and LN rates about 8 Hz. Spontaneous KC rate extremely low, 0.03 Hz (Fig. 3 legend).
- Result, temporal sparseness (Fig. 3, Fig. 4A). With adaptation, KCs fire mostly at odour onset, 1-3 spikes, mean slightly above one per responding KC. Without adaptation, KCs fire throughout the stimulus, which the authors call inconsistent with recordings. Lateral inhibition does not change temporal sparseness.
- Result, population sparseness (Fig. 4B, Fig. 5A). Lateral inhibition in the AL lowers the fraction of responding KCs to 9% (SD 3%), against 5-10% reported in Drosophila. Fewer PN inputs per KC (9 instead of 12) raised sparseness; more (15) lowered it (Extended Data Fig. 4-1B).
- Result, decorrelation (Fig. 5C, Fig. 6). PNs keep the input correlation; KCs decorrelate. With adaptation, KC pattern correlation is lowest at intermediate inhibition (alpha = 3) and rises again for alpha >= 4 because inhibition correlates PN spike trains (Extended Data Fig. 6-2). At the minimum about 10% of KCs respond (Extended Data Fig. 6-1A). Without adaptation and alpha > 4, almost no KCs respond.
- Result, PN dynamics (Fig. 2). Adaptation plus inhibition yields phasic-tonic PN responses, a biphasic onset, off-responding PNs, and an inhibitory post-odour period.
- Result, decoding (Fig. 7). Odour identity decodes from PN counts at onset and offset and stays above chance after offset. From KC spikes, only for about 100-150 ms after onset. From KC adaptation currents, for much longer, decaying with tau_A. The authors propose this as a calcium-based odour trace.
- Code (Methods, "Code accessibility"). https://github.com/nawrotlab/SparseCodingInSpikingInsectModel (Python 2.7, Brian 1.4).

### Mine
- Two calibration targets from this model are useful for a FlyWire olfactory model: about 5-10% of KCs active per odour, and KC responses confined to odour onset. They also give a mechanism budget: AL lateral inhibition sets how many KCs respond; a slow adaptation variable sets when they respond.
- A pure rate model on FlyWire without an adaptation term will likely give tonic KC responses for a step odour. If timing matters for the downstream task, a per-neuron adaptation state is a cheap addition. This is my inference.
- The non-monotonic dependence on inhibition strength means a single global inhibitory gain cannot simply be turned up to get sparser KCs; it has an optimum. On FlyWire the AL inhibition comes from real LN wiring (427 ALLNs in the local data) rather than all-to-all, so the optimum may differ.
- The model has no APL feedback inhibition, which the authors acknowledge is also a source of KC sparseness in Drosophila (Discussion).

---

## 5. Asis 2026, odour learning in the whole-brain FlyWire LIF model (arXiv preprint)

### Reference
Asis DF. 2026. Specific, cumulative and reversible odour learning in a whole-brain connectome model of Drosophila. arXiv:2611.09930 (submitted 29 September 2026). Single author, independent researcher. Not peer reviewed.

### Read
Full text, all sections (22-page PDF: Abstract, Introduction, Methods, Results, Discussion, references, figure legends, Supplementary Tables S1 and S2). Figures were read from their legends only; the plotted panels were not rendered.

### Paper says
- Model (Methods, "Connectome and neuron model"). Whole-brain FlyWire v783, 139,248 neurons, cell types from Schlegel et al. 2024. LIF with the Shiu et al. 2024 parameters: rest and reset -52 mV, threshold -45 mV, membrane time constant 20 ms, synaptic time constant 5 ms, refractory 2.2 ms, delay 1.8 ms, 0.275 mV per synapse, sign by predicted transmitter. GPU port, time step 0.1 ms.
- Synapse floor (Methods). Connections under 5 synapses dropped, unlike the released Shiu model which keeps all. With this floor and the paper's signs, the model reproduced 8 of 13 Shiu benchmarks fully, 3 partly, and failed 2. One failure is attributed to the floor weakening the response to weak sugar input (MN9 at 50 Hz sugar: 2.0 Hz at floor 5 vs 15.2 Hz at floor 1; Table S1).
- Antennal lobe failure and fix (Methods, "Authored components"; Table 1). The AL has 44 excitatory cholinergic local neurons. As chemical excitatory synapses they "merged every odour into one response": driving eight odour channels one at a time at 80 Hz, PN sets overlapped with mean Jaccard 0.961. The author negated their outgoing weights, citing electrical coupling (Yaksi and Wilson 2010) that a chemical-only model cannot express. Overlap fell to 0.057.
- KC recruitment failure and fix (Methods; Table 1). After that fix only 0.7% of KCs were active, "too few to tell odours apart". The PN-to-KC weights were multiplied by 8. With this gain each single-glomerulus odour activated 5.5-8.9% of KCs, DC2 and D shared few KCs (Jaccard 0.057), and no KC fired without odour (Methods, "Odour and punishment"; Table S2 gate rows: 0.060, 0.055, 0.089 for DC2, D, DA1).
- Odour stimulus (Methods). One ORN class driven with Poisson spikes at 80 Hz for 300 ms: DC2 (20 ORNs) paired, D (31) unpaired, DA1 (126) never paired (excluded because cVA is innate).
- Punishment and plasticity (Methods, "Learning rules"). The 12 PPL1 DANs driven at 100 Hz during the paired odour. Only the 18,674 KC-to-MBON synapses are plastic. MBONs labelled approach or avoid after Aso et al. 2014b; dopamine acts on approach synapses only, as one global signal (not routed by compartment). Depression rule: dw = -eta x KC rate x DA rate x w0, eta = 5 x 10^-6 per Hz^2, floor 0.1 w0, recovery toward w0 by lambda = 0.01 per update. A timing rule (after Handler et al. 2019) for the relearning test, weights in [0.1, 1.8] w0.
- Results, specificity (Results; Fig. 2). Avoidance index for paired DC2 rose 11.05 +/- 0.20 Hz (5/5 seeds); unpaired D 1.43 Hz; never-paired DA1 0.56 Hz. Approach MBONs to DC2 fell from 11.3 to 0.3 Hz. Rule off: -0.73 Hz. Rule reading randomly reassigned KCs: 0.54 Hz (4.9%). Swapping the paired odour gave the mirror result.
- Results, accumulation (Fig. 3). A second odour paired after the first was learned at 85.5% of the naive strength (9.66 vs 11.29 Hz). The first memory kept 88%.
- Results, closed loop (Fig. 4). Driving the NeuroMechFly v2 body, the timing rule unlearned and relearned in 4 of 4 cycles; the depression-only rule got stuck after one.
- Sensitivity to authored choices (Tables S1, S2). With floor 1 instead of 5, the paired shift was 2.67 times larger (+29.25 Hz) and avoid MBONs also changed (+4.16 vs +0.07 Hz), which the author labels a flip in which MBON class carries the effect. With PN-KC gain 6 instead of 8, the paired shift roughly halved (+5.10 vs +10.90 Hz, seed 0).
- Reward pathway failure (Discussion). With 0.275 mV and floor 5, none of the 307 PAM DANs fired to sugar input. Repeating the Christie et al. 2026 protocol at 0.37-0.39 mV, at most 17 of 307 PAMs responded (floor 1), against about 200 reported there.
- Independent corroboration of the AL failure (Discussion). An unpublished whole-brain codebase (TheMrRaGe 2026) met the same AL merging failure and fixed it by re-signing 151 cells as misclassified. The author concludes the failure comes from simulating the AL with chemical synapses only.
- Limits stated (Discussion). Seeds are noise replicates of one brain. eta was not swept. The relearning pipeline is not in the public release.
- Code (Methods, "Code and data availability"). https://github.com/AllMites/neuroplasticfly (release v0.1, MIT licence). The closed-loop pipeline is not included.

### Mine
- This is the most direct precedent for the project: same connectome version (v783), same five-synapse floor, the same olfactory classes. Its two failures are likely to recur in the project's olfactory model and should be checked first:
  1. With FlyWire signs as given, excitatory LNs in the AL can collapse all odours onto one PN pattern (Jaccard 0.961). Before trusting any AL result, measure PN pattern overlap across single-glomerulus inputs.
  2. With raw synapse counts and one global gain, KCs are under-recruited (0.7% active). A separate PN-to-KC gain (here x8) was needed to reach the 5-10% range.
- Both fixes are hand-set. In a trained rate model, these two quantities (LN sign or gain, and PN-to-KC gain) are natural candidates for per-cell-type learned scalars, in the style of Lappalainen et al. 2024. This is my inference.
- The 0.7% to 5.5-8.9% numbers give a concrete calibration target for KC sparseness on this exact wiring. They are for single-glomerulus stimuli at 80 Hz, which is not a realistic odour; real odours activate many glomeruli.
- Treat the paper with the caution its own text asks for: single author, not peer reviewed, one brain, several authored components.

---

## 6. Nanami et al. 2024, lightweight connectome-derived spiking model of the fly olfactory system on an FPGA

### Reference
Nanami T, Yamada D, Someya M, Hige T, Kazama H, Kohno T. 2024. A lightweight data-driven spiking neuronal network model of Drosophila olfactory nervous system with dedicated hardware support. Frontiers in Neuroscience 18:1384336. DOI 10.3389/fnins.2024.1384336. PMCID PMC11238178. Preprint: bioRxiv 10.1101/2023.10.12.560618.

### Read
Full text, all sections (Introduction, Methods, Results, Discussion, figure and table legends). Supplementary Tables S1-S10, Supplementary Figures S1-S8 and Supplementary Notes 1-4 were not in the file and were not read.

### Paper says
- Scope (Introduction; Table 1). About 2,200 neurons: ORNs (input only, not modelled as neurons), 121 PNs, 191 LNs, KCs, one APL, MBON-alpha1, MBON-alpha3 and one downstream neuron SMP354 (hemibrain bodyId 390003153).
- Connectome (Methods 2.1). Hemibrain v1.2.1, right hemisphere, via neuprint-python. A connection with more than ten synapses gets weight 1, otherwise 0. So the model uses binary weights, not graded synapse counts.
- LN wiring (Methods 2.1). The hemibrain does not say which LN subclass each LN belongs to, so LN connections were drawn at random from the per-glomerulus innervation probabilities of Seki et al. 2010, with four subclasses (Krasavietz_class1, Krasavietz_class2, NP1227_class1, NP2426_class1) of 47 or 48 cells each.
- Signs (Methods 2.1). ORNs, PNs, KCs and MBON-alpha3 excitatory. All LNs set inhibitory, APL inhibitory, MBON-alpha1 inhibitory (glutamatergic).
- Connectivity statistics from the model (Methods 2.1). Each ORN projects to 1.6 PNs on average; each PN receives from 24.0 ORNs. Each LN receives from 1,337.4 ORNs and inhibits 90.9 PNs. Each PN projects to 67.6 KCs; each KC receives 4.2 PNs.
- Neuron model (Methods 2.4). Piecewise quadratic neuron (PQN) model, fitted per cell type by differential evolution to whole-cell recordings. PN and MBON-alpha1 recordings were made for this paper; LN and KC data came from Seki et al. 2010 and Inada et al. 2017. No data for APL or SMP354, so those were not fitted. MBON-alpha3 used the MBON-alpha1 fit.
- Odour input (Methods 2.3). DoOR dataset. ORN rate r = c x k_j x r_ij + r_spo, with spontaneous rate 8 Hz, c = 192 so the maximum is 200 Hz, Poisson at 1 ms steps. Six odorants: 3-octanol, cis-3-hexenol, cyclohexanone, 2,3-butanedione, 2-hexanol, ethyl butyrate.
- Learning (Methods 2.1; Results 3.1). Only KC to MBON-alpha1 synapses change. A reward after an odour sets weight from 1 to 0.25 for synapses whose KC fired in the previous 5 s. The dopaminergic pathway itself is not modelled. Readout: SMP354 fires only for the learned odour. Success rate averaged 84.0% over 100 trials per odour.
- Oscillations (Results 3.2; Fig. 6). A virtual local field potential from mean synaptic currents oscillated in PNs and LNs with a peak at about 20-30 Hz, absent in KCs and much weaker with no odour. Silencing NP2426_class1 LNs cut the PN oscillation, silencing NP1227_class1 did not, matching Tanaka et al. 2009. The model's PN peak was about 24 Hz against 10-15 Hz measured, which the authors attribute to not modelling glomerular dynamics (Discussion).
- MBON dynamics (Results 3.3; Fig. 7). After learning, MBON-alpha1 fires for about 250 ms then stops. Silencing APL removed this, so the model predicts that delayed APL inhibition shapes the post-learning response.
- Parameter sensitivity (Discussion; Fig. 10). The PN-to-KC scaling p_PN_KC = 1.03125 was tuned by hand. Both raising and lowering it cut the learning success rate: too low and KCs rarely fire, too high and too many KCs fire and sparseness is lost. The authors call manual tuning of these parameters a limitation.
- Hardware (Results 3.4). Whole model on a Xilinx Artix-7 XC7A35T FPGA, real time at 100 MHz, about 0.37 W.
- Comparison with Kennedy 2019 (Discussion). Kennedy's model is not data-driven: PN and LN activity comes from Poisson processes, MBONs from nonlinear activation functions, KCs from LIF not fitted to data, and ORN-PN and PN-KC connections are drawn stochastically.
- Code (Data availability). https://github.com/tnanami/fly-olfactory-network-fpga.

### Mine
- This is the closest published connectome-based olfactory simulation before the FlyWire work, and it is on the hemibrain, not FlyWire. Its binarised weights (10 synapses as a cutoff, then weight 1) are a weaker use of the connectome than the project's signed counts.
- The same failure mode appears here as in Asis 2026: the PN-to-KC gain is a hand-tuned knob with a narrow window between silent and saturated KCs. Two independent groups needing this knob suggests it is a real property of connectome-only olfactory models, not a bug in one implementation. This is my inference.
- Useful validation targets that a FlyWire rate model could reproduce without spikes: the KC sparsening from ORN to PN to KC, the odour-specific depression of MBON responses, and the balance between an approach and an avoid MBON read out by a downstream neuron.
- The oscillation and APL timing results need spiking dynamics and fitted single-cell models, so they are out of reach for a plain rate model.

---

## 7. Lazar, Liu and Yeh 2023, antennal lobe as a divisive-normalization identity recovery processor

### Reference
Lazar AA, Liu T, Yeh CH. 2023. The functional logic of odor information processing in the Drosophila antennal lobe. PLOS Computational Biology 19(4):e1011043. DOI 10.1371/journal.pcbi.1011043. PMCID PMC10156017. Preprint: bioRxiv 10.1101/2021.12.27.474306.

### Read
Full text, all sections (Introduction, Results 2.1-2.3, Discussion, and the Methods section headings and the parts of Methods 4.1-4.4 summarised in the Results). The S1 Appendix with its supplementary figures and tables was not in the file and was not read; the detailed parameter tables in Methods 4.1 were skimmed rather than read line by line.

### Paper says
- This is not a connectome-based network model. It is a mechanistic circuit model with abstracted cell classes, informed by connectome and transmitter data rather than wired from it (Introduction; Discussion).
- Problem framing (Introduction). At the receptors, odour identity and concentration are multiplicatively coupled. Identity is defined by the binding and dissociation rate vectors b_o and d_o. The question is how the AL separates identity from concentration.
- Data (Fig. 1B, Fig. 2). Single-channel recordings of Or59b OSNs and DM4 PNs to acetone staircase waveforms, from earlier work. PN responses decompose into a piecewise constant, concentration-invariant part and transient parts that track concentration contrast.
- Cell classes used (Introduction). Three LN types distilled from adult and larval connectomes and transmitter profiles: pan-glomerular presynaptic inhibitory LNs (Pre-LN), uni-glomerular postsynaptic excitatory LNs (Post-eLN), and uni-glomerular postsynaptic inhibitory LNs (Post-iLN), plus uni-glomerular PNs. The authors state these three LN types plus PNs suffice for their result.
- Model (Results 2.1; eq. 1-5). Each LN pathway is a "differential divisive normalization processor" (DNP), a first-order ODE whose steady state is a divisive normalization. Spike generators are noisy Connor-Stevens point neurons. In the multi-channel model, all channels share parameters, so the multi-channel circuit has the same number of free parameters as the single-channel one.
- Fitting (Results 2.1.1; Methods 4.3). Parameters set by a two-step optimisation: random sampling then global fine-tuning, minimising angular distance between each DNP's output and the corresponding component of the synaptic current estimated from the DM4 recordings.
- Main theoretical result (eq. 5-6). With pan-glomerular Pre-LN inhibition and the fitted parameters (kappa much larger than alpha and beta), the steady-state output is the affinity vector normalised by its L1 norm, so concentration cancels. With only uni-glomerular inhibition the same expression collapses to 1 and the identity is lost.
- Validation (Fig. 9). Across 110 mono-molecular odorants and concentrations from 10 to 10,000 ppm, the angular distance between the PN population response and the affinity vector was smaller than for the OSN response. Recovery was worst at very low and very high concentrations and best at intermediate ones.
- Roles assigned (Results 2.3; Discussion). Pre-LNs recover identity. Post-eLNs and Post-iLNs signal onset and offset timing, synchronised across channels, and are robust to added white noise (Fig. 8).
- Architecture comparison (Discussion; Methods 4.4). Feedforward and feedback Pre-LN configurations both recovered identity. Changing the Pre-LN input from pan-glomerular to uni-glomerular badly degraded recovery.
- Limits stated (Discussion). 24 PN channels (Fig. 9B-D). No multi-glomerular PNs, no gap junctions, LNs only pan- or uni-glomerular although real LNs innervate subsets. Verification would need simultaneous recordings across many glomeruli.
- Code (Data availability). https://github.com/TK-21st/AntennalLobeLLY22.

### Mine
- The useful transferable claim is the role assignment: global, pan-glomerular inhibition gives concentration invariance by divisive normalisation; local LN pathways give onset and offset signals. On FlyWire the real ALLN population (427 cells in the project's data) is heterogeneous, and whether its wiring approximates pan-glomerular normalisation is a measurable question: compute, per LN, how many glomeruli it touches.
- Divisive normalisation is the AL computation Olsen, Bhandawat and Wilson established physiologically; this paper derives it from a dynamical model. For a rate model on FlyWire, a practical check is whether the modelled PN response to a glomerulus saturates with ORN drive and is suppressed by total ORN drive across glomeruli. This is my inference.
- This model would not transfer directly: it is fitted to one glomerulus's recordings and uses shared parameters across channels, not the measured per-connection weights.

---

## 8. Kennedy 2019, dynamic ORN-PN-KC-MBON model with real odour data

### Reference
Kennedy A. 2019. Learning with naturalistic odor representations in a dynamic model of the Drosophila olfactory system. bioRxiv 783191, posted 26 September 2019. DOI 10.1101/783191. Single author, Caltech. Not peer reviewed. Europe PMC record PPR93909 has no full text; the 36-page PDF was downloaded from bioRxiv.

### Read
Full text, all sections (Abstract, Introduction, Results, Discussion, Methods, figure legends). The supplementary figures S1-S5 are referenced in the text but their legends and panels were not in the extracted text and were not read.

### Paper says
- This is not a connectome-based model. Wiring statistics come from Caron et al. 2013 measurements, not a connectome.
- Input (Methods, "ORN inputs"). 23 OR-expressing ORN types, responses to 110 odours from Hallem and Carlson, 0.5 s presentations. Mixtures are weighted sums of single-odour responses. Membrane time constant 10 ms.
- AL model (Methods, "Construction of the dynamic PN model"). A static divisive-normalisation model after Olsen et al., with the hyperbolic ratio replaced by a thresholded tanh so PNs can go below baseline, then made dynamic by adding GABA_A and GABA_B kinetics. tau_GABA_A = 100 ms, tau_GABA_B = 400 ms, with weights 0.25 and 0.75 in PNs; LNs get GABA_A only. The LN population is one unit receiving equal input from all ORNs. Model PN spontaneous rate 14.5 Hz against 13.3 Hz in ORNs. R_max raised to 200 Hz for the dynamic model. PN spikes from an inhomogeneous Poisson process with a 3 ms refractory period, 5 PNs per glomerulus.
- AL results (Fig. 2). PN responses become more transient with higher concentration and when a narrow odour is mixed with a broad one, matching published recordings. Time-averaged PN rate is nearly concentration invariant over four orders of magnitude, but the peak rate tracks concentration like ORNs. Inter-glomerulus correlations fall from ORN to PN only after about 100 ms; at odour onset PNs are as correlated as ORNs.
- Key negative result (Fig. 2F). Divisive normalisation lowers correlations between glomeruli but not between odours. The paper states that inter-odour correlation, not inter-glomerulus correlation, predicts discriminability, so AL normalisation is not expected to improve odour discrimination at the KC level.
- MB model (Methods, "Construction of the spiking Kenyon cell model"). 2,000 LIF KCs. Claw counts drawn from 200 measured KCs (mean 6.8, range 2 to 11). Each claw draws a glomerulus from 342 measured PN-KC connections (mean 13.8 per glomerulus, max 33; glomerulus da3 had none). PN-KC weights uniform and normalised by claw count. APL takes equal input from all KCs and divisively inhibits all KCs equally.
- Sparsity calibration (Methods). KC thresholds set so 20% of KCs respond without APL, then APL strength raised until 10% respond, following the report that silencing APL roughly doubles the responding fraction.
- KC results (Fig. 4). Lifetime sparseness of model KCs matched published measurements. Raising odour concentration increased the number of responding KCs but lowered spikes per KC. The peak of the PN population response predicted the number of responding KCs better than the time-averaged response.
- Overlap result (Fig. 5). With random 10%-sparse codes, the mean intersection fraction between odour pairs would be 10% and fewer than 0.01% of pairs would exceed 20%. In the model with APL, 58% of odour pairs exceeded 20%. Shuffling ORN responses across odours and glomeruli cut this to 27%. Equalising PN-KC connection probabilities, or using the static PN model, changed little.
- Homeostatic fix (Fig. 5). Setting each KC's threshold so it responds to 10% of a sample odour panel cut correlation and overlap substantially. The uniform-threshold model left 33% of KCs silent across all 110 odours; the homeostatic model did not.
- Learning (Fig. 6). A perceptron MBON trained on random 10%-sparse codes could learn about 20 associations before overgeneralising; with model KC codes it overgeneralised after a few pairings. Two fixes: include unpaired odours during training, or use a two-part learning rule with an eligibility trace in which a dopamine-independent term also changes weights. Both cut overgeneralisation.
- Code (Code availability). github.com/annkennedy/mushroomBody.

### Mine
- This is the strongest warning in my cluster for the project. Real ORN responses to real odours are correlated, and the AL plus MB architecture alone does not remove that correlation: 58% of odour pairs shared more than 20% of their KCs. If the project's olfactory model is evaluated on odour discrimination, this sets the realistic baseline, not the idealised random-code expectation.
- The claim that AL normalisation decorrelates glomeruli but not odours is directly testable on a FlyWire model and worth checking: compute both correlation matrices at the ORN and PN stages. This is my inference.
- Kennedy's KC thresholds and APL gain are set by two calibration targets (10% active with APL, 20% without). Those are the same two numbers a FlyWire KC model could be calibrated against, with the advantage that APL's actual KC connectivity is in the connectome rather than assumed uniform.
- The 33% silent-KC result is a diagnostic to run on any FlyWire KC model: how many KCs never fire across an odour panel. A large silent fraction indicates a uniform threshold that does not suit the heterogeneous claw counts.

---

## 9. Lazar, Liu, Turkcan and Zhou 2021, FlyBrainLab platform and its antennal lobe circuits

### Reference
Lazar AA, Liu T, Turkcan MK, Zhou Y. 2021. Accelerating with FlyBrainLab the discovery of the functional logic of the Drosophila brain in the connectomic and synaptomic era. eLife 10:e62362. DOI 10.7554/eLife.62362. PMCID PMC8016480. PMID 33616035.

### Read
Full text, all sections (Abstract, Introduction, Results use cases 1-6, Discussion, Materials and methods, Data availability). The appendices (Appendix 1-3) and the peer review text in the same file were not read.

### Paper says
- This is a software platform paper, not a single model. FlyBrainLab combines a NeuroArch database of fly brain datasets, the Neurokernel GPU execution engine and a Jupyter front end, so a circuit visualised from connectome data can be turned into an executable model in the same session (Introduction; Fig. 2).
- Datasets held: FlyCircuit, Larva L1EM, Medulla 7 Column, hemibrain, plus physiology datasets including DoOR (Introduction).
- Use Case 5 (Results; Methods Use Case 5) compares two antennal lobe models, one from FlyCircuit and one from hemibrain. In the FlyCircuit model the LNs are split by assumption into a presynaptic group that takes input from all OSNs and projects to all OSN axon terminals, and a postsynaptic group that takes input from all OSNs and feeds the PNs of the same glomerulus. In the hemibrain model the split is made from the data: an LN is called presynaptically acting if most of its synapses target OSNs, otherwise postsynaptically acting. Multiglomerular PNs were excluded, contralateral LN connections ignored, all PNs assumed excitatory.
- Input model: DoOR affinity data, with physiological recordings for 23 of 51 receptor types; receptors with no data were given zero affinity. Stimuli were a 100 ppm ammonium hydroxide step from 1 s to 3 s of a 5 s run, and a uniform random waveform between 0 and 100 ppm low-pass filtered at 30 Hz (Methods Use Case 5).
- Result of the comparison (Fig. 7c,d). The two models give quantitatively different PN steady-state and transient activity. The FlyCircuit model's prediction is that PN activity grouped by glomerulus is proportional to the odorant-receptor affinity vector. The hemibrain-based model puts more emphasis on the start and the end of the odorant waveform.
- Use Case 6 (Results; Methods Use Case 6) compares adult (hemibrain) and larval (LarvaEM, 28 LNs) early olfactory system models on 13 odorants common to both physiology datasets, with 23 receptors for the adult and 14 for the larva. The two stages gave visibly different odour representations at both OSN and PN levels.
- Code and data (Data availability). github.com/FlyBrainLab/datasets, with notebooks for FlyCircuit (with inferred connectivity from Huang et al. 2018), hemibrain, Medulla 7-column and Larva L1EM.

### Mine
- The transferable method is their rule for assigning an LN a role from the connectome: count its synapses onto OSNs against those onto PNs and classify it. That is computable directly on the project's FlyWire matrix for the 427 ALLNs and gives a principled split between presynaptic gain control and postsynaptic inhibition without hand assignment. This is my inference about applicability.
- The paper shows the same AL circuit changes its behaviour when the wiring source changes from inferred to measured. That is a caution for the project: results will depend on the connectome version and on which neurons are excluded.
- The platform itself is probably not worth adopting here. The project already has the FlyWire matrix in a numpy file and a rate model; FlyBrainLab's value is its database and GUI.

---

## 10. Jurgensen, Sakagiannis, Schleyer, Gerber and Nawrot 2024, spiking larval model with prediction-error learning

### Reference
Jurgensen AM, Sakagiannis P, Schleyer M, Gerber B, Nawrot MP. 2024. Prediction error drives associative learning and conditioned behavior in a spiking model of Drosophila larva. iScience 27(1):108640. DOI 10.1016/j.isci.2023.108640. PMCID PMC10824792. Published online 26 December 2023.
Note on the candidate list. The candidate "Jurgensen et al. 2024 larval spiking model and sparse coding" conflates two papers. The sparse-coding paper is Jurgensen, Khalili, Chicca, Indiveri and Nawrot, "A neuromorphic model of olfactory processing and sparse coding in the Drosophila larva brain", bioRxiv 2021.06.29.450278, published in Neuromorphic Computing and Engineering. I read the 2024 iScience paper, which builds on that earlier olfactory pathway model.

### Read
Full text, all sections (Abstract and highlights, Introduction, Results, Discussion, STAR Methods including network model equations, sensory input, experimental protocols, locomotion model, data and code availability). The supplementary Table S1 with the numeric parameters and Figure S1 were not in the file and were not read, so I cannot give membrane constants or synaptic weights.

### Paper says
- Larva, one brain hemisphere, anatomy from published larval EM work, not from an adult connectome (Results, "Connectome-based circuit model"). 21 ORNs, each a different receptor type; one-to-one ORN to PN and ORN to LN; each LN inhibits all PNs; 72 mature KCs, each taking 2 to 6 randomly chosen PNs (KCs with a single PN input were excluded); one APL taking input from all KCs and inhibiting all KCs; two MBONs in two compartments, each receiving all KCs, one for approach and one for avoidance; one DAN per compartment.
- Neuron model (STAR Methods, "Network model"). Leaky integrate-and-fire with conductance-based synapses, 2 ms absolute refractory period, and spike-triggered adaptation conductance in ORNs, KCs, MBONs and DANs. Simulator Brian2.
- Input (STAR Methods, "Sensory input"). Receptor input as gamma point processes with shape k = 3. Model ORN spontaneous rate 8.92 Hz (SD 0.2 Hz); measured larval range quoted as 0.2 to 7.9 Hz. Odour-driven ORN rates capped at 150 Hz, justified by a measurement that larval ORNs never exceeded 200 Hz at a stronger dilution. Amylacetate and 3-octanol patterns were estimated from published calcium signals at 10^-4 dilution. Four artificial odours A to D with cosine distances from A of 0.21 (B), 0.77 (C) and 0.99 (D); amylacetate and 3-octanol differ by 0.16.
- Learning rule (Results, eq. 2). Two factors: a per-synapse eligibility trace set to 1 on each KC spike and decaying exponentially, and a DAN spike. Coincidence lowers the KC to MBON weight by an amount proportional to the eligibility, scaled by learning rate a. Weights are kept non-negative. Learning is depression only.
- Homeostasis (Results, eq. 3). Each MBON spike pushes each weight back toward its initial value, in proportion to the gap, scaled by a factor h. This is their forgetting and extinction mechanism, and it keeps capacity across the KC to MBON population.
- Prediction error motif (Results). DANs receive the external reinforcement signal plus direct excitatory and indirect inhibitory feedback from both MBONs. As learning shifts the MBON balance, the net feedback cancels more of the external drive, so DAN activity signals reward minus expectation.
- Behavioural readout (eq. 5). Behavioural bias is the difference in MBON+ and MBON- spike counts over a window, divided by the window length.
- Results. With the feedback motif, learning curves saturate; disabling it makes the bias run to its maximum (MBON- rate 0) (Fig. 2A). Reward intensity, set by the gamma input rate to the DAN (500 Hz or 550 Hz, giving DAN output 33.11 Hz or 39.14 Hz, SD 1.34 and 1.27), sets the asymptote. Learning rate values used were 0.6 nS and 0.8 nS. Extinction appears when the odour is given without reward (Fig. 2C). Generalisation falls with cosine distance between odours (Fig. 3A). Trace conditioning with 10 to 30 s between odour and reward onset gave a higher bias than full overlap; long gaps gave no learning (Fig. 3C), matching larval experiments although the authors note the real trace appears somewhat longer.
- Behaviour simulation. The bias feeds the Larvaworld locomotion model; 30 virtual larvae in a 100 mm dish for 3 min reproduce preference and performance indices from published paired and unpaired training experiments (Fig. 5), but only when a pre-training period gives the model a naive preference first.
- Code (Data and code availability). github.com/nawrotlab/PEcodingDosophilaMB and github.com/nawrotlab/larvaworld.

### Mine
- Two parts of this are directly reusable in a FlyWire adult model. First, depression-only plasticity at KC to MBON with an eligibility trace and a DAN gate, which is the same scheme Asis used on FlyWire. Second, the homeostatic term, which Asis does not have, and which is what stops weights from collapsing to zero across repeated training. If the project trains a connectome network with reward signals, the pair of opposing terms is the more stable recipe. This is my inference.
- The MBON to DAN feedback loop is the mechanistic part worth checking on FlyWire: the adult connectome has MBON to DAN connections directly and through interneurons, so the motif can be read off the wiring instead of assumed.
- The larval numbers (21 ORNs, 72 KCs) are two orders of magnitude smaller than the adult, so the sparseness and capacity results do not transfer; the learning architecture does.

---

## 11. Churgin, Lavrentovich et al. 2025, whole antennal lobe spiking model from the hemibrain

### Reference
Churgin MA, Lavrentovich DO, Smith MA-Y, Gao R, Boyden ES, de Bivort BL. 2025. A neural correlate of individual odor preference in Drosophila. eLife 13:e90511. DOI 10.7554/eLife.90511. PMCID PMC11896609. PMID 40067954.
Note on the candidate list. Shiu et al. 2024 cite this work as "Neural correlates of individual odor preference", eLife 2021. The published title and year are as given above.

### Read
Full text of the sections relevant to this cluster (Introduction, the AL modelling results section, Table 2, Materials and methods "Antennal lobe modeling" including AL model neurons, Voltage model, AL model tuning and circuit variation generation, Data availability). The behavioural and calcium-imaging and expansion-microscopy results that make up the first three quarters of the paper were skimmed, not read closely, because they are experiment, not simulation. Figure supplements were read only through their legends.

### Paper says
- Model scope (Results, "Developmental stochasticity in a simulated AL"). A leaky integrate-and-fire model of the whole antennal lobe, 3,062 spiking neurons, synaptic connectivity taken directly from the hemibrain.
- Cell counts (Methods, "AL model neurons"). Hemibrain release 1.2. ORNs and PNs of the seven non-olfactory glomeruli (VP1d, VP1l, VP1m, VP2, VP3, VP4, VP5) were dropped, leaving 51 glomeruli, 2,574 ORNs, 197 LNs, 166 multiglomerular PNs and 130 uniglomerular PNs.
- Signs. All ORNs excitatory. PN polarity from published neurotransmitter assignments; PNs with no assignment were given excitatory polarity at random with probability equal to the cholinergic fraction among assigned PNs of that group, then frozen. Of the 197 LNs, 31 were made excitatory, following a reported 1:5.4 ratio of excitatory to inhibitory LNs, chosen at random from the half of LNs innervating the most glomeruli.
- Neuron model (Methods, "Voltage model"; Table 2). Single-compartment leaky integrate-and-fire with a templated action potential and a templated postsynaptic current. Parameters from electrophysiology: resting potential -70 mV (ORN), -50 mV (LN), -55 mV (PN); threshold -50, -40, -40 mV; spike duration 2, 4, 2 ms; capacitance 73, 64, 73 pF; membrane resistance 1.8, 1.0, 0.3 GOhm.
- Weights. W_ji is the hemibrain synapse count from j to i; rows of inhibitory neurons are negated. Each postsynaptic class has one hand-tuned multiplier a_i.
- Odour input (Methods, "Voltage model"). ORN firing rate = FR_max x D(glomerulus, odour) x (f_a + (1 - f_a) exp(-t/t_a)), with FR_max 400 Hz, adaptation time constant t_a 110 ms decaying to 75%, so the functional maximum is 300 Hz. D comes from the DoOR database; 40% of the odour by glomerulus matrix was missing and was imputed by alternating least squares averaged over 1,000 runs. Spontaneous ORN spiking Poisson at 10 Hz. Odours were presented for 400 ms with 300 ms gaps.
- Free parameters and tuning (Methods, "AL model tuning"). Only four free parameters, one sensitivity multiplier per class. Grid search over a panel of 18 odours gave a_ORN = 0.1, a_eLN = 0.04, a_iLN = 0.02, a_PN = 0.4. The authors state the model was robust provided iLN is about equal to eLN, which is less than ORN, which is less than PN.
- Tuning targets. Four canonical AL properties: firing rates in the published ranges, a more uniform distribution of PN rates than ORN rates, greater separation of odour representations in PN space than in ORN space, and a sublinear ORN to PN transfer function.
- Sensitivity analysis (Fig. 4 supplement 3). Each multiplier scaled from 1/4x to 4x gave no effect size on mean PN odour responses above Cohen's d 0.9; a_PN was the most sensitive.
- Stated failures (Methods, end of "AL model tuning"). Model LNs were more heterogeneous in rate than real LNs, with many silent for the odour panel, which the authors attribute to the lack of homeostatic mechanisms. Some PNs had off-odour rates too high compared with real PNs.
- Individuality experiment (Results, Fig. 4E-K; Methods, "AL model circuit variation generation"). Two sources of variation: bootstrapping neurons within a cell type (ORNs and PNs per glomerulus, LNs as one pool of 197), and resampling PN input synapse density per glomerulus from the fitted relation log S_g = log(a V_g^d) + noise with a = 8.98, d = 0.73, sigma = 0.38. ORN bootstrapping and synapse-density resampling both produced PN response variation organised by glomerulus, resembling the measured principal components, and loaded on DM2 and DC2, the glomeruli that predicted behavioural preference. LN bootstrapping did not. Poisson input timing alone did not.
- Data and code (Data availability). Zenodo DOI 10.5281/zenodo.14252278, 7 GB of processed data with MATLAB and Python scripts.

### Mine
- This is the closest existing model to what the project needs for the AL stage, but on the hemibrain rather than FlyWire. The recipe is four numbers: one gain per cell class, on top of raw synapse counts with signs from transmitter. That is a very small parameter budget and it reproduced four AL benchmarks. A FlyWire version is a direct port: the project's data already has ORNs, ALPN and ALLN classes.
- The ordering constraint they report, iLN about equal to eLN, less than ORN, less than PN, is a useful prior for the project's own per-class gains. This is my inference; their numbers were tuned against the hemibrain matrix, so the FlyWire values would need retuning.
- Their four tuning targets are the right acceptance tests for an AL stage: rate ranges, PN rate uniformity relative to ORN, better odour separation in PN space, and a sublinear ORN to PN transfer. All four can be computed from the project's existing data plus a DoOR-style odour panel.
- The LN failure is worth noting against Asis 2026, who found cholinergic AL LNs merged odour representations in FlyWire. Churgin's model also had trouble with LNs, in a different way (silent, heterogeneous). AL local neurons look like the hard part of a connectome AL model in both datasets.

---

## 12. Cheng, Charng et al. 2025, PN to KC wiring preferences and a linear-threshold KC model

### Reference
Cheng LS, Charng CC, Chen RH, Feng KL, Chiang AS, Lo CC, Lee TK. 2025. Hybrid neural networks in the mushroom body drive olfactory preference in Drosophila. Science Advances 11, eadq9893. DOI 10.1126/sciadv.adq9893. PMCID PMC12124391. PMID 40446049.

### Read
Full text of the modelling parts (Introduction, the sections "Validating the prediction of odor responses from connectivity" and "Hybrid network architecture diversifies olfactory coding strategies", Discussion, and the Materials and Methods subsections on the MB lobe simulation, weight normalisation, artificial odours, KC representation, odour selection, spatial distribution and bouton/claw identification). The large anatomical analysis in the middle of the Results was skimmed. The supplementary figures S1 to S28 were not in the file and were not read.

### Paper says
- Data (Introduction). Hemibrain, 106 uniglomerular PNs and 1,745 KCs, with key analyses repeated on FAFB.
- Claim. PN to KC connectivity in the calyx is neither random nor fully structured, but hybrid: PN clusters and KC classes (gamma, alpha-prime beta-prime, alpha beta) show preferential connections in an L-shaped pattern, supported by the spatial arrangement of boutons and claws.
- KC model (Methods, eq. 11 and 14). The PN to KC synapse-count matrix is normalised per KC column, so each weight is the fraction of that KC's total input from that PN. KC activity is A_KC = max(0, s A_PN W - theta), a linear-threshold (ReLU) unit, with theta = 1 and scaling factor s = 0.3 chosen so that about 10% of KCs activate at the mid odour strength. No spiking, no APL, no dynamics.
- MB lobe prediction (Methods, eq. 5 and 6). Predicted lobe signal is the mean over KCs of glomerular activity times the fraction of that KC's claws from that glomerulus. Glomerular activity is taken proportional to ORN activity from DoOR.
- Validation (Results, Fig. 3C,D). Calcium imaging in MB lobe regions for 8 odorants, n = 10. Predicted and measured response differences (beta versus gamma lobes, beta-prime-m versus beta-prime-ap) correlated with r2 = 0.57, P < 0.01. Predictions from FAFB agreed with those from hemibrain; shuffled networks did not reproduce the differences.
- Artificial odour simulations (Results, Fig. 4; Methods). Odours activate 7 glomeruli drawn from one cluster, with PN activity set to a constant from 7 to 11 arbitrary units, 1,000 odours per type. Alpha beta KCs were best at detecting odours that activate cluster 3 glomeruli, gamma KCs best for cluster 1. Gamma KCs had the highest coding dimensionality of the three classes.
- Behaviour link (Fig. 3I). A weighted sum of glomerular activity ranked 46 odours and correlated with measured behavioural preference, Spearman r_s = 0.59, P < 0.001.
- Stated limitations (Discussion). APL inhibition of KCs is not modelled and whether its suppression is random is unknown. The acuity results hold for pure odours activating few glomeruli at low concentration; blends were not tested.
- Code (Data and materials availability). github.com/cluster159/-Hybrid-Neural-Networks-in-the-Mushroom-Body-Drive-Olfactory-Preference-in-Drosophila.

### Mine
- The important detail for the project is their weight normalisation: divide each KC's input weights by that KC's total input, so KCs with more claws are not simply louder. Combined with one global scale and one threshold, this gave 10% KC activation and matched imaging at r2 = 0.57. That is the cheapest working KC stage I have read, and it is a rate model, not spiking, so it maps onto the project's rate network directly. This is my inference about fit.
- Their finding that PN to KC wiring is not uniformly random matters for the project because it means a connectome-derived KC layer is not interchangeable with a random one: class-level odour preferences come from the wiring.
- No APL in this model. Kennedy, Betkiewicz and Asis all find the inhibitory feedback matters for the sparseness level, so a project model should include APL even though this paper got a reasonable match without it.

---

## 13. Wang et al. 2025, the FlyWire LIF model ported to Loihi 2 neuromorphic hardware

### Reference
Wang F, Theilman BH, Rothganger F, Severa W, Vineyard CM, Aimone JB. 2025. Neuromorphic Simulation of Drosophila Melanogaster Brain Connectome on Loihi 2. arXiv:2508.16792v1 [cs.DC], 22 August 2025. Sandia National Laboratories. Not peer reviewed as far as the preprint states.

### Read
Full text, all five pages of body text plus the tables and figure captions (Abstract, Introduction, Background, Methods including the FlyWire network model, STACS conversion and Loihi mapping, Results, Conclusion). Figures themselves were not rendered, so I read their captions and the numbers quoted in the text.

### Paper says
- This is an engineering paper, not new neuroscience. It takes the Shiu et al. FlyWire model and runs it on Intel Loihi 2 neuromorphic hardware, 12 chips (1,440 neurocores).
- Model (Methods 3.1). Two-state current-based leaky integrate-and-fire with refractory period: dv/dt = (v0 - v + g)/tau_m, dg/dt = -g/tau_g. tau_m 20 ms, tau_g 5 ms, refractory 2.2 ms, v0 = v_reset = 0, threshold 7 mV, weight scale 0.275 mV, synaptic delay 1.8 ms for all connections. These are the Shiu parameter values expressed with a zero baseline.
- Network size (Methods 3.1). About 140K neurons and 15M synapses after condensing all synapses between the same pair into one weighted connection, versus about 50M individual synapses. Integer weights ranged from -2,405 to 1,897, with most under 100 in magnitude. Fan-in reached 10,356 and fan-out 9,783.
- Pipeline. Brian 2 reference, then the STACS simulator as an intermediate, then Loihi 2 microcode. Forward Euler with 0.1 ms steps (and a 1 ms variant).
- Validation (Results, Fig. 12 and 13). Per-neuron mean spike rates over 10 trials of the Shiu sugar-neuron experiment (about 20 sugar neurons driven by 150 Hz Poisson input) were compared between platforms. STACS matched Brian 2 on the parity line. Loihi 2 deviated for two groups of neurons, explained by two approximations: Poisson input reaching only the conductance variable rather than the membrane potential, and capping weights to the 9-bit range -256 to 255, which clipped 454 negative and 637 positive weights, 0.007% of the total.
- Speed (Table 1). For 1 s of simulated time in the sugar experiment: Brian 2 4,419 ms, STACS 2,656 ms, Loihi 2 at 0.1 ms steps 53.76 ms, at 1 ms steps 12.40 ms. Across background rates from 0.5 to 40 Hz the speedup over Brian 2 ranged from about 3x to about 350x, largest at sparse activity.

### Mine
- The useful fact for the project is the cost scale: a 140K-neuron FlyWire spiking model takes about 4.4 s of Brian 2 time per simulated second on conventional hardware for a sparse stimulus. A rate model at a coarse time step will be far cheaper, which supports the project's choice of a rate network over spiking. This is my inference.
- The weight distribution they report (integer synapse counts from -2,405 to 1,897, most under 100, fan-in up to 10,356) is a description of the same matrix the project uses, and is worth comparing against the project's own W.npz as a sanity check on the sign and threshold conventions.

---

## 14. Jin, Zhu, Zhang and Sui 2026, FlyGM: the FlyWire graph trained as a locomotion policy

### Reference
Jin Z, Zhu Y, Zhang C, Sui Y. 2026. Whole-Brain Connectomic Graph Model Enables Whole-Body Locomotion Control in Fruit Fly. arXiv:2602.17997v3 [cs.LG], version of 14 June 2026. Tsinghua University. Preprint, not peer reviewed.

### Read
Full text of the 13-page preprint body (Abstract, Introduction, Related Work, Method 3.1 and 3.2, Experiments 4.1 to 4.3, Conclusion). Appendices A to G, which hold hyperparameters, observation and action definitions, the spiking baseline and the ablations, are referred to in the text but their content was not in the extracted body and was not read, so I report only the summary statements the main text makes about them.

### Paper says
- Aim. Use the FlyWire whole-brain connectome directly as the architecture of a reinforcement-learning controller for a simulated biomechanical fly (flybody in MuJoCo). This is the closest published precedent to training the connectome as a task network.
- Graph and signs (Method 3.1, eq. 1). Neurons are nodes; the signed weight W_vu is the excitatory synapse count minus the inhibitory synapse count. Acetylcholine, glutamate, aspartate and histamine are counted as excitatory; GABA and glycine as inhibitory. The authors say they follow the connectome-as-linear-operator view of Pospisil et al.
- Note on signs. This sign rule differs from the other papers in this cluster. Pospisil counted glutamate as negative, Shiu counted glutamate as inhibitory, and Lappalainen counted histamine and glutamate as hyperpolarizing. FlyGM counts both as excitatory.
- Node partition. FlyWire flow types give three disjoint sets: afferent (sensory input), intrinsic, efferent (motor output).
- Dynamics (eq. 2 to 7). Each neuron holds a latent vector h of width C (latent dimension 32 for all graph models) plus a trainable per-neuron descriptor eta for properties not in the connectome. Each step: encode the observation to 32 dimensions, inject it into the afferent nodes through a gate, compute M = W H (one message-passing step with the fixed connectome operator), update every neuron with a shared MLP conditioned on its own descriptor, then decode the efferent states to motor commands. The connectome weights are fixed; the encoder, decoder, shared update MLP and the per-neuron descriptors are trained.
- Training (Method 3.2). Two stages: imitation of a pre-trained MLP expert using a KL plus annealed MSE loss, then PPO fine-tuning.
- Tasks (Experiments). Gait initiation, straight walking at 3 cm/s, turning, and flight at 20 cm/s, with proprioception, mechanosensation and added binocular vision.
- Baselines and result (Table 1). Angle error in degrees after the full pipeline, at v = 3 cm/s and yaw 7 rad/s: FlyGM 8.29 (SD 0.21), degree-preserving rewiring 13.55 (0.69), MLP with four 512-unit layers 13.90 (0.45), Erdos-Renyi random graph 125.36 (8.96). FlyGM was best in every condition tested, and converged faster during imitation despite the MLP having more parameters.
- Ablations as stated in the main text. An unweighted FlyGM, with no synapse counts and no transmitter signs, still beat every non-connectome baseline. A spiking network baseline failed to learn a usable gait.
- Representation analysis (Experiments 4.3). Neuron activity grouped by superclass showed class-specific response patterns across behavioural phases; the same analysis on a random-graph model showed no such structure.
- Stated limitations. Per-step computation and memory are higher than for an MLP. Only locomotion was tested. Better synapse detection and cell typing could improve the model.
- Code. Project page lnsgroup.cc/research/FlyGM and sites.google.com/view/flygm.

### Mine
- This is the most direct evidence for the project's premise that the FlyWire graph is a useful architectural prior for a trained network. Two results matter. First, the connectome beat a degree-preserving rewiring, so it is the specific wiring, not the degree distribution, that helps. Second, the unweighted ablation still beat the baselines, which suggests the benefit came from topology rather than from synapse counts or signs. If the project's own training finds that scaling or re-signing weights matters a lot, that would be a point of disagreement worth examining.
- Their architecture is one message-passing step per time step with a shared update MLP, which is a graph neural network, not a biophysical model. The project's rate network is closer to the biology than this. The transferable part is the training setup: fixed W, trainable per-neuron parameters, trainable encoder and decoder, imitation before reinforcement.
- The failure of their spiking baseline supports the project's use of a rate network. This is weak evidence, since that baseline was not connectome-structured.

---

## 15. Jiang and Xu 2026, review of connectome-as-prior models

### Reference
Jiang W, Xu L. 2026. Connectomes as Structural Priors for Embodied Control: Lessons from Digital Drosophila. Biomimetics 11(11):835. DOI 10.3390/biomimetics11110835. PMCID PMC13801036. PMID 43082688. This is a review, not primary work.

### Read
Abstract, Introduction, and sections 4.2 (from anatomical edges to trainable dynamics), 4.3 and 5.3 (large-scale graph policies). The rest of the review, on imaging, segmentation, body simulators and sim-to-real transfer, was skimmed through its section headings only.

### Paper says
- Framing. A connectome should be used as a testable structural prior, not as a blueprint, because behaviour also depends on synaptic strengths, dynamics and the body.
- Formalisation (section 4.2, eq. 1 and 2). A hard topological prior is h_{t+1} = f(h_t, (A elementwise W) h_t, E(o_t)), a_t = D(h_t), where A is the anatomical adjacency. A soft prior instead adds a penalty lambda times the L1 norm of the non-anatomical weights to the task loss. Cell-type parameter sharing is a third kind of constraint.
- They state the key caution: sign constraints, sparsity, cell-type sharing and individual anatomical edges are separate contributions and should be tested separately.
- Non-identifiability (section 4.2). Many combinations of time constants, gains and synaptic scales give the same task performance, so a fitted value carries little biological meaning; what can be interpreted is a property shared across an ensemble of good solutions, as in Lappalainen et al.
- Omitted mechanisms (section 4.2). A model without gap junctions or neuromodulation will push their work onto the chemical weights or the decoder. A successful controller shows the topology is sufficient under the chosen assumptions, not that the fly uses that mechanism.
- Readout choice (section 5.3). Three options for turning a whole-brain graph into a policy: map descending or motor populations to actions, treat the graph as a recurrent latent state with a small trained decoder, or aggregate by cell type into a lower-dimensional system. The same connectome gives very different controllers depending on the choice.
- Recommended controls (section 5.3). Remove or randomise one pathway with the parameter count preserved; shuffle edges with in-degree and out-degree matched; replace the graph with a modular random graph of the same community sizes; freeze topology and retrain dynamics, and the reverse. Then test under noise, delay and perturbation.

### Mine
- The controls listed in section 5.3 are the experimental design the project needs if it wants to claim the connectome helps: degree-matched rewiring and a parameter-matched baseline. FlyGM ran two of them.
- Their non-identifiability point applies directly: if the project's trained weights drift far from the measured synapse counts, the resulting network is a connectome-initialised network, not a model of the fly. Worth stating explicitly in any writeup. This is my inference.

---

## Search log

Queries in the order I ran them. Europe PMC queries were run through the REST search API.

Europe PMC:
1. `Shiu computational brain model sensorimotor` (access test).
2. `TITLE:"computational brain model reveals sensorimotor processing"` - found Shiu 2024.
3. `TITLE:"Connectome-constrained networks predict neural activity across the fly visual system"` - found Lappalainen 2024.
4. `TITLE:"naturalistic odor representations" Kennedy` - found only the bioRxiv record PPR93909, whose fullTextXML endpoint returned HTTP 500.
5. `Betkiewicz Lindner Nawrot dense sparse olfactory` - found Betkiewicz 2020.
6. `Jurgensen larval olfactory spiking model sparse` - found the 2024 iScience paper and established that the 2021 neuromorphic paper is a separate work.
7. `TITLE:"effectome"` - found Pospisil 2024.
8. `TITLE:"Neural correlates of individual odor preference"` - 0 hits. The candidate title was wrong.
9. `AUTH:"Lazar AA" antennal lobe` - found Lazar 2023 and other Lazar lab papers.
10. `TITLE:"neuromorphic model of olfactory processing and sparse coding"` - found the Jurgensen 2021 preprint record.
11. `Churgin de Bivort odor preference` - found the correct Churgin 2025 title.
12. `"single-cell level and connectome-derived computational model"` - no useful hit.
13. `Kennedy "naturalistic odor representations"` - no full text.
14. `(FlyWire OR hemibrain) AND (olfactory OR "mushroom body" OR "antennal lobe") AND (simulation OR "computational model" OR "network model") AND PUB_YEAR:[2023 TO 2026]` - 67 hits, mostly anatomy; yielded Cheng 2025.
15. `TITLE:"Accelerating with FlyBrainLab"` - found the 2021 eLife paper (my earlier download under the name lazar2021fbl was in fact Schlegel et al. 2021, an anatomy paper; corrected).
16. `EXT_ID:11896609 OR PMCID:PMC11896609` - confirmed the Churgin reference.
17. `TITLE:"Hybrid neural networks in the mushroom body drive olfactory preference"` - confirmed the Cheng reference.
18. `(FlyWire) AND ("spiking network" OR "leaky integrate-and-fire" OR "rate model" OR simulation) AND PUB_YEAR:[2024 TO 2026]` - 36 hits; yielded the Jiang and Xu review, which in turn named FlyGM.

Web search:
A. `connectome-constrained model antennal lobe mushroom body FlyWire simulation odor responses 2025` - found arXiv 2611.09930 (Asis), a Hugging Face model card (not a paper), a workshop abstract on a larval model (abstract only), and the Churgin paper.
B. `hemibrain connectome spiking model Drosophila olfactory pathway projection neurons Kenyon cells lateral horn simulation` - found Nanami 2024; the rest were anatomy papers.
C. `FlyWire whole-brain simulation leaky integrate-and-fire 2025 2026 olfactory antennal lobe Kenyon cell model paper` - found arXiv 2508.16792 (Loihi 2 port) and re-found Asis.

Direct fetches outside search: bioRxiv PDF for Kennedy 2019 (10.1101/783191v1.full.pdf, succeeded on the first try), arXiv PDFs for 2508.16792 and 2602.17997.

## Candidates not read, and why

- Jurgensen, Khalili, Chicca, Indiveri, Nawrot 2021, neuromorphic model of olfactory processing and sparse coding in the larva (bioRxiv 2021.06.29.450278, published in Neuromorphic Computing and Engineering). Not downloaded. The 2024 iScience paper I did read uses the same olfactory pathway model and describes its architecture, and the larval scale limits its transfer to an adult FlyWire model.
- Lazar et al. 2024 on the mushroom body calyx (PMC11521939) and Lazar and Zhou 2026 (PMC13616012). Not read. Same group as entry 7; I stopped after one paper from that modelling line because its models are not connectome-wired.
- Huang et al. 2018, Front Neuroinformatics, inferred connectivity for FlyCircuit. Not read. It supplies a dataset used by FlyBrainLab rather than an olfactory simulation.
- Kao and Lo 2020, cited by Churgin for the ORN adaptation time constant. Not read.
- Costi et al. 2025, Biomimetics, reservoir computing with a fly-inspired network (PMC12109256). Not read; from the record it does not appear to use measured wiring.
- Schlegel et al. 2021, "Information flow, cell types and stereotypy in a full olfactory connectome" (eLife, PMC8298098). Downloaded by mistake while looking for FlyBrainLab, then set aside. It is an anatomy paper with a graph-traversal information-flow model, so it belongs to the anatomy cluster.
- Supplementary materials: Shiu Supplementary Tables, Lappalainen Supplementary Notes, Pospisil Supplementary Information, Nanami supplements, Betkiewicz supplements, Jurgensen Table S1 (which holds all numeric model parameters), Churgin figure supplements, Cheng figures S1 to S28, FlyGM Appendices A to G. None were in the downloaded files. Where a number lives only in a supplement, I have said so in the entry.
- Hugging Face model card MIRE-org/flywire-olfactory-snn. Not a paper; a trained artefact with no methods write-up.
- A larval olfactory model abstract from an IPAB workshop found in search A. Abstract only, no full text.

