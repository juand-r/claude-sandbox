# Normative and machine-learning models of fly olfaction

Cluster: computational models that explain the olfactory architecture by its function.
Questions asked of each paper: what task the model solves, its architecture (expansion, sparsity,
random projection, winner-take-all, normalization), how many inputs per Kenyon cell (KC) it finds
optimal, whether it uses the real wiring or only statistics of it, how it measures performance and
what numbers it reports, and what code or data it publishes.

Reader: one subagent of the olfaction literature study. Downloads are in
/tmp/claude-0/s/680265890166/scratchpad/lit/normative_models/ (one directory per paper).

Abbreviations used throughout: ORN olfactory receptor neuron; PN projection neuron; KC Kenyon cell;
MBON mushroom body output neuron; APL anterior paired lateral neuron; LN local neuron;
K the number of inputs per KC (synaptic degree).

---

## 1. Litwin-Kumar, Harris, Axel, Sompolinsky and Abbott 2017, Optimal degrees of synaptic connectivity

### Reference
Ashok Litwin-Kumar, Kameron Decker Harris, Richard Axel, Haim Sompolinsky, L. F. Abbott (2017).
Optimal Degrees of Synaptic Connectivity. Neuron 93(5):1153-1164.e7.
DOI 10.1016/j.neuron.2017.01.030. PMCID PMC5379477 (author manuscript).

### Read
Full text, all sections of the main paper and STAR Methods, read from the PMC author manuscript
HTML (equations came through as flattened text). Not read: the supplementary text PDF
(Figures S1 to S9); the PMC link returned an HTML page instead of the PDF. Statements below about
Figures S1 to S9 come only from how the main text describes them.

### Paper says
- Task and measure. The model is a two-layer random expansion: N independent input channels
  project to M "mixed-layer" neurons, each receiving K excitatory inputs from a random subset of
  the N channels, plus optional global feedforward inhibition (Results, first paragraph;
  Figure 1A). The quality of the mixed-layer code is measured by its dimension,
  dim(x) = (sum of covariance eigenvalues)^2 / (sum of squared eigenvalues) (Equation 1), and
  by the error of a Hebbian readout that classifies P random input patterns of random valence
  (+1 or -1) after the patterns are corrupted by noise (section "Classification of mixed-layer
  responses"; Figure 6).
- Mushroom body numbers used. N = 50 (an estimate of the number of antennal lobe glomeruli,
  treating redundant channels as one input), M = 2000 KCs, expansion ratio 40 (Results, paragraph
  on expansion ratio; Figure 1B). Total PN-to-KC connections per hemisphere S = 14,000
  (Figure 3A legend).
- Combinatorial result. With N = 50 and M = 2000, the smallest K at which the probability that
  all KCs receive distinct input sets reaches 95% of its maximum is K* = 7, equal to the mean
  number of PN inputs per KC reported by Caron et al. 2013. The probability is 0.88, 0.98 and 0.996
  for K = 6, 7 and 8 (section "Heterogeneous responses via random connectivity"). For cerebellum
  (N = 7000, M = 209,000) the same criterion gives K* = 4.
- Input currents alone. With homogeneous weights and no inhibition, the dimension of the summed
  input currents h = Js is approximately N / (1 + N/M + (K-1)^2/N) (Equation 2). It never exceeds
  N and falls as K grows, because two neurons share on average K^2/N inputs (section "Dimension of
  mixed-layer inputs and responses").
- Thresholded output. With binary outputs m = step(h - theta) and coding level f (fraction of
  patterns that activate each neuron), dim(m) is approximately 1 / (1/M + mean(rho)^2 + Var(rho)),
  where rho is the pairwise response correlation (Equation 3). Dimension saturates as M/N grows;
  for f = 0.1 the paper says expansion ratios beyond 10 to 50 do not increase dimension (same
  section; Figure 2B).
- Optimal K without a resource limit. For N = 1000, f = 0.1, homogeneous weights, no inhibition,
  dimension peaks at K = 9 (Figure 2C). With global inhibition tuned to balance excitation, there
  is no peak at small K, but dimension reaches 95% of its maximum at K = 29, about 3%
  connectivity (Figure 2D and text).
- Optimal K with fixed total synapses. With S = MK fixed at 14,000, N = 50 and f = 0.1, the
  dimension-maximizing K is 4 without inhibition and 8 with inhibition, close to the observed 7
  (section "Optimal connectivity for random representations under resource constraints";
  Figure 3A). The conclusion "does not depend strongly" on coding level (Figure 3C and D).
- Heterogeneous (log-normal) weights. Weight heterogeneity slows the loss of dimension with K
  (Equation 4). With neocortex-like log-normal weights (mu = -0.702, sigma = 0.936) the peak moves
  to K = 19 for N = 1000 (Figure 4A). Under the fixed-synapse constraint the optimal K for the
  mushroom body and cerebellum stays at no more than 7 (Figure 4D and E).
- Roles of inhibition. With heterogeneous input weights onto the inhibitory neuron, one global
  inhibitory neuron decorrelates only partly (Equation 5); more inhibitory neurons decorrelate
  more (Figure 4B). One global inhibitory neuron is enough to widen dynamic range, that is, to keep
  the mixed-layer coding level near 0.1 when the input coding level varies (Figure 4C). The paper
  names the two roles "normalization and decorrelation".
- Classifier link. For random uncorrelated patterns and a fixed coding level, the Hebbian
  readout's signal-to-noise ratio is SNR = dim(m) (1 - Delta)^2 / P, where Delta = d / (2f(1-f))
  measures how much noise moves the mixed-layer pattern (Equation 6; Methods Equations 10 to 14).
  Error = 0.5 erfc(sqrt(SNR/2)) as cited from Babadi and Sompolinsky 2014. For Gaussian input
  noise Delta does not depend on K; for binary spike-count-like inputs, small K gives lower Delta
  (Figure 6B right). Very low coding levels raise Delta (text near Figure 6; Figure S3 as
  described).
- Learning the input weights. Unsupervised plasticity (weights normalized by a running estimate of
  input variance, thresholds adapted to a target coding level of 0.1; Methods Equations 15 and 16)
  lowers error, and small K still suffices (Figure 7A). Supervised Hebbian learning of the input
  weights toward target patterns helps only for large K; targets that mix input and valence help
  most, but benefits over random Gaussian weights appear only for K > 10 (Figure 7B). Gradient
  descent with Adam also gave little gain at small K (Discussion, Figure S9 as described).
- Limits stated by the authors. Inputs are assumed independent and normalized; correlated inputs
  and "parity"-like tasks may need larger K (Discussion, section "Neural representations for
  associative learning"). Temporal dynamics are not modeled. Unreliable synaptic release favors
  larger K (Figure S5 as described).
- Simulation details. Results are averaged over random input patterns, then over random network
  draws (Quantification and Statistical Analysis). Typical simulation sizes: N = 1000, M/N = 5,
  P = 1000, f = 0.1 (Figure 6 and 7 legends).
- Code. Julia and Python; code for dimension and error-rate calculations at
  http://www.columbia.edu/~ak3625/code/litwin-kumar_et_al_dimension_2017.zip (Data and Software
  Availability). The key resources table also lists TensorFlow and Adam.

### Mine
- The model uses only wiring statistics (N, M, K, total synapse count, weight distributions), not
  the real PN-to-KC matrix. On FlyWire we can compute dim(m) on the real ALPN-to-KC matrix and
  compare it to a degree-matched random shuffle. That is a direct, cheap test of whether the real
  wiring is "as good as random" for this measure.
- The paper's N = 50 glomeruli and M = 2000 KCs are per hemisphere. FlyWire has 5,177 KCs and 685
  ALPNs over both hemispheres, so the per-side numbers to use are roughly half; and the number of
  independent channels is the number of glomeruli (about 50), not the number of PNs. This is my
  inference about how to map the counts, not a statement in the paper.
- A target KC coding level of about 0.1 and a single global inhibitory unit (APL) are the
  paper's baseline. APL in our model should act as gain control (dynamic range), which the paper
  shows one neuron can do; decorrelation by APL matters less at K about 7.
- Readout quality depends on dim(m) and on noise robustness (Delta). For a rate network on
  FlyWire, the readout test should include input noise, not only clean patterns.
- The paper predicts that supervised learning of PN-to-KC weights brings little at K about 7.
  That suggests freezing the ALPN-to-KC weights and training only KC-to-MBON weights in a first
  olfactory model. This is an inference.

---

## 2. Stevens 2015, What the fly's nose tells the fly's brain

### Reference
Charles F. Stevens (2015). What the fly's nose tells the fly's brain. Proceedings of the National
Academy of Sciences of the USA 112(30):9460-9465. DOI 10.1073/pnas.1510103112. PMCID PMC4522789.

### Read
Full text, all sections, from the PMC HTML, including the Supporting Information text (sections
"Nonuniform Sampling of Glomeruli by KCs" and "Strength of PN Synapses onto Kenyon Cells", Figures
S1 and S2), which PMC shows inline. Figures were not viewed as images; their content is taken from
captions and text.

### Paper says
- Type of work. A theory paper with no new data and no simulation code. It re-analyzes published
  data (Bhandawat et al. 2007 PN rates; Caron et al. 2013 claw counts and glomerulus sampling
  frequencies; Gruntman and Turner 2013 EPSP amplitudes, the last two from raw data sent by the
  authors) (Results; Acknowledgments).
- Architecture assumed. About 50 glomeruli (best estimate 54 receptors) feed about 2,000 KCs, a
  40-fold expansion. Each KC has about six claws, so it samples about 10% of glomeruli, at random.
  One APL neuron per side collects KC output in the lobes and inhibits all KCs in the calyx. About
  5% of KCs that receive input fire reliably; the paper calls the APL circuit "winner-take-all"
  (section "Structure and Function of the Fly Olfactory System").
- Microglomerulus. Each holds one large PN bouton, claws of about 10 KCs, and GABAergic APL
  terminals (same section).
- Distributed code via random projection. The PN-to-KC map is written r = R s with R a 2,000 x 50
  binary matrix with six random ones per row. Any 50 KC input currents can be inverted to recover s,
  and, by compressed-sensing arguments, probably "one or two dozen" suffice (section "A Distributed
  Representation of Olfactory Information in the Mushroom Body"). As support, it cites Campbell et
  al. that behavior could be predicted from 25 randomly chosen KCs.
- PN code is maximum entropy. A histogram of peak PN rates (126 values: 7 glomeruli x 18 odors,
  from Bhandawat et al. figure S2) is fit by an exponential with mean 162 spikes per second
  (Figure 2). The paper argues gain control fixes the mean rate, which makes the exponential the
  maximum-entropy distribution, and that equal distributions across glomeruli maximize total
  entropy (section "Properties of the Combinatorial Odor Code").
- KC input distribution. Single-claw depolarization is v = a r with a = 5.4 x 10^-3 mV/Hz (from
  Gruntman and Turner figure S6), giving an exponential with lambda = 0.87 per mV. With six claws,
  KC depolarization follows a gamma density with shape 6, roughly Gaussian. APL lets only the most
  depolarized 5% fire, and two random odors rarely share these cells (section "Decoding the
  Maximum Entropy Code by Kenyon Cells").
- Claw-number variability. From Caron et al. supplementary table 1: non-gamma KCs (alpha/beta and
  alpha'/beta') average 5.75 claws (range 2 to 8); gamma KCs average 7.8 (range 5 to 11). Both fit a
  binomial with claw probability 0.715 (max 8 and 11). About 1/3 of KCs are gamma. The mixed
  depolarization distribution is near normal above about 5 mV; firing is restricted to cells above
  about 10 mV (section "Consequences of Variability in Kenyon Cell Properties"; Figure 3).
- KC counts used. 1,370 non-gamma (1,000 alpha/beta + 370 alpha'/beta') and 670 gamma KCs
  (Supporting Information, first paragraph).
- Unequal glomerulus sampling. Sampling frequency per glomerulus is fit by a normalized geometric
  distribution over 54 glomeruli with a = 0.07 (non-gamma) and a = 0.055 (gamma), from 278 + 35
  PN synapses onto 84 alpha/beta + 14 alpha'/beta' KCs and 354 onto 102 gamma KCs (SI, Figure S1).
- Synaptic strength. Mean first-EPSP amplitudes in 16 single-claw KCs range 0.588 to 1.76 mV and
  are fit by a uniform distribution over about a threefold range. Normalized per claw, all EPSPs
  fit a gamma distribution with shape 4 and scale factor 4 (the paper's wording), which it relates
  to about 4 active zones per claw (SI, Figure S2). The paper calls this account "unsatisfactory"
  as biophysics but accurate as description.
- No performance metric is computed; the claim that tags of two random odors rarely overlap is
  argued qualitatively ("the square of two small numbers").

### Mine
- This paper supplies input statistics for a model rather than a model to train: exponential PN
  rate distribution (mean 162 Hz), per-KC claw counts (about 6 non-gamma, about 8 gamma), and
  unequal glomerulus sampling. FlyWire gives the actual counts, so these can be checked directly:
  per-KC number of distinct ALPN partners by KC subtype, and per-glomerulus sampling frequency.
- For odor inputs in a rate model on FlyWire, drawing PN rates from an exponential distribution
  per glomerulus is a defensible synthetic-odor generator when real odor-response data are not
  used. This is an inference, and Stevens' fit rests on 126 values from 7 glomeruli.
- The "top 5% fire" rule is a k-winners-take-all on KC input. In a rate network, APL feedback
  should give a KC coding level near 5 to 10%; this is a measurable target.

---

## 3. Dasgupta, Stevens and Navlakha 2017, A neural algorithm for a fundamental computing problem

### Reference
Sanjoy Dasgupta, Charles F. Stevens, Saket Navlakha (2017). A neural algorithm for a fundamental
computing problem. Science 358(6364):793-796. DOI 10.1126/science.aam9868.
Preprint: bioRxiv 10.1101/180471, posted August 25, 2017 (same title and authors).

### Read
Full text, in part. I read two files completely: (a) the bioRxiv preprint v1 (19 pages: main
text, Figures 1 to 3, Table 1, references), and (b) the published 4-page Science report (from a
course-hosted copy of the publisher PDF). Not read: the Science supplementary materials
(Materials and Methods, Supplementary Text with the proofs, Figures S1 to S3); the publisher link
returned HTTP 403, and the preprint PDF does not contain them. So the proofs, the exact
operation-count bookkeeping, and the supplementary figures are known only from how the main text
describes them. Figures were not viewed as images.

### Paper says
- Task. Approximate nearest-neighbor (similarity) search. The fly circuit is cast as a
  locality-sensitive hash (LSH): similar inputs should get similar tags (both versions, opening
  sections).
- Architecture, three steps (Figure 1A in both versions). Step 1: about 50 ORN types to 50 PNs;
  PN rates across the 50 types are exponential with nearly the same mean for all odors and
  concentrations, which the paper calls centering the mean by divisive normalization. Step 2: a
  40-fold expansion, 50 PNs to 2000 KCs, by a sparse binary random matrix with about 6 PNs per KC.
  Step 3: APL feedback inhibition as winner-take-all (WTA) that leaves the top 5% of KCs active;
  their rates are the tag.
- Formal model. y = M x with M an m x d binary matrix, each entry 1 with probability p (p = 6/d
  gives about 6 ones per row); z keeps the k largest entries of y and zeros the rest (preprint
  pages 6 to 7). Lemma 1: E||y - y'||^2 = m p (1 - p) ||x - x'||^2, so the projection preserves
  squared L2 distance in expectation; the preprint also states concentration of ||y||^2 when m is
  O(d) (preprint page 7; proofs in the unread supplement).
- Benchmarks and protocol. SIFT (d = 128), GLOVE (d = 300; word vectors), MNIST (d = 784), each a
  10,000-item subset. 1000 random queries; for each, the true top 2% (200) nearest neighbors by
  Euclidean distance are compared with the top 2% in hash space by mean average precision;
  averaged over 50 trials with new random matrices and queries. The fly and LSH are matched for the
  number of operations needed to produce a hash of length k (Figure 1C example: LSH with 3 dense
  projections of a 5-dimensional input costs 30 operations, the same as the fly with 15 sparse
  projections of 2 additions each).
- Result 1, sparse binary vs dense Gaussian projections: near-identical precision on all three
  datasets and hash lengths, with about 20 times fewer operations (Figure 2A).
- Result 2, inputs per KC. The preprint says that varying the fraction of inputs each KC samples
  among 1%, 10% (6 of 50) and 50% gave the most consistent performance at 10%, with no gain at 50%
  (preprint page 8, Figure S1 of the preprint, which is not in the file). This sentence is absent
  from the published report's main text.
- Result 3, WTA vs random tag selection, both with 20k projections: WTA is much better; SIFT, k = 4:
  17.7% mean average precision for random selection vs 32.4% for WTA (Figure 2B; same numbers in
  both versions).
- Result 4, full fly algorithm with 10d KCs vs LSH: the fly wins on all datasets and hash lengths,
  most at short hashes; MNIST, k = 4: 16.0% for LSH vs 44.8% for the fly (Figure 3).
- Extensions mentioned: binary hashing using the indices of the top-k KCs beats sign-binarized
  LSH (preprint Figure S3; published figs. S2 to S3); GIST (d = 960) shows a similar trend.
- The authors frame the method as data-independent hashing, and list mouse piriform, rat
  cerebellum and rat dentate gyrus as possible analogs (Table 1; for example, piriform "top 10%",
  dentate "top 2%").
- Code and data: https://bitbucket.org/navlakha/flylsh (published version, acknowledgments).

### Mine
- Directly relevant to the language goal: the paper already applies the fly motif to GLOVE word
  vectors as a similarity-preserving hash. The fly code here is an encoder of a static vector, not
  a sequence model. Turning it into a language model needs a separate mechanism for order and
  context. This is my inference.
- Model components to copy into a FlyWire olfactory model: input normalization at the PN stage,
  a fixed ALPN-to-KC projection, and top-k (about 5%) KC sparsification. The measure to copy:
  nearest-neighbor preservation (mean average precision of the top 2% neighbors) between PN space
  and KC space. On FlyWire this can be run with the real ALPN-to-KC matrix in place of the random M.
- The k = 5% and 6-of-50 numbers are taken from the literature, not optimized in the main text.
  The one optimization claim about inputs per KC (10% best) is in a preprint supplementary figure I
  could not read; treat it as unverified.
- Caveat for interpretation: the fly beats LSH under an operation-count match that gives the fly
  20k or 10d units. A FlyWire model has a fixed KC count, so the comparison of interest is the
  real wiring against a degree-matched random matrix of the same size, not against LSH.

---

## 4. Wang, Sun, Axel, Abbott and Yang 2021, Evolving the olfactory system with machine learning

### Reference
Peter Y. Wang, Yi Sun, Richard Axel, L. F. Abbott, Guangyu Robert Yang (2021). Evolving the
olfactory system with machine learning. Neuron 109(23):3879-3892 (pages 1-14 and e1-e5 in the
in-press layout I read). DOI 10.1016/j.neuron.2021.09.010.
Preprint: bioRxiv 10.1101/2021.04.15.439917, posted April 16, 2021.

### Read
Full text, all sections of the published article including STAR Methods, from the NSF Public
Access Repository copy (par.nsf.gov/servlets/purl/10338021, 41 pages). Not in that file: the
published supplementary figures. For those I read only the supplementary figure legends (S1 to
S10) of the bioRxiv preprint (author copy hosted by MIT McGovern, 62 pages); these legends differ
in places from what the published main text cites (for example, the published text cites Figure
S4C to S4E for uniglomerular and stereotypy tests that the preprint S4 legend does not contain).
I did not read the preprint main text. Figures were not viewed as images; numbers come from text,
legends and the axis labels that extracted.

### Paper says
- Task. Classify odors into 100 classes. Each odor is a 50-dimensional vector of OR activations,
  each entry drawn from Uniform(0, 1). 200 prototypes are assigned two per class; an odor's class
  is that of its nearest prototype by Euclidean distance. Training set 1 million odors, test set
  8,192 (Results first section; Methods "Datasets"). One prototype per class makes the task
  linearly separable and solvable without the hidden layers (Figure S2A to S2D).
- Architecture. Feedforward 50 ORs, 500 ORNs (10 per type), 50 PN types (standing for about 150
  PNs, because sister PNs are nearly identical), 2,500 KCs, 100 linear output units (no MBONs
  modeled). ReLU units; all connections start all-to-all; ORN-to-PN and PN-to-KC weights are made
  non-negative with an absolute value; batch normalization on PNs by default; Adam, learning rate
  5e-4, 100 epochs, batch 256, softmax cross-entropy (Methods "Network architecture",
  "Training").
- Pruning. PN-to-KC weights below 1/N (N = number of inputs) are set to zero permanently. K is
  reported only when the surviving weights form a clear peak at least 2/N above threshold; other
  networks are excluded from K estimates (Methods "Weight pruning and connection sparsity
  estimation"). The paper states sparsity also appears without pruning (Figure S1D).
- Main result. Accuracy 75% (chance 1%). Each ORN ends up expressing one OR; each PN keeps about 10
  ORN inputs, all of one type (GloScore near 1). K plateaus at about 3 to 7 PN inputs per KC;
  The figure text that extracted reads K = 5.0 (SD 2.1) for the trained network (Figure 1I) and
  "Connectome K = 6.4 (2.7)" (Figure 1K); the assignment comes from extracted panel text, not
  from viewing the figure. The main text says K about 6 for the hemibrain (Results, "ANNs
  converge with biological structures"; Figure 1H to 1K).
- No structure in PN-to-KC input. Average cosine similarity between KC input-weight vectors
  matches a degree-preserving shuffle at every epoch (Figure 1L). KCs sample PNs uniformly and no
  glomerulus pair is over-represented (preprint Figure S3 legend).
- Necessity. Forcing multi-OR PNs or stereotyped PN-to-KC wiring "substantially" lowers accuracy
  (published text citing Figure S4C to S4E). Without the sign constraint on ORN-to-PN weights,
  glomeruli do not form but accuracy holds (Figure 2A).
- APL. A single inhibitory unit equal to mean KC activity, subtracting g times that from every KC,
  iterated 10 steps (Methods). It moderately raises K and has no clear effect on accuracy or
  GloScore (Figure 1M and 1N).
- Layer sizes. Fewer KCs lowers accuracy and GloScore; gains past 2,500 KCs are marginal. Fewer
  than 50 PNs makes PNs mix ORs and hurts accuracy; more than 50 PNs gives no gain (Figure 2B and
  2C; Results "Recurrent neural networks converge to biological structures").
- Concentration invariance. With odor magnitude varied, trained divisive normalization at the PN
  layer, r_i = r_max u_i / (sum_j u_j + rho + m r_j) in the paper's notation (Methods), rescues
  accuracy when concentration is highly variable; batch normalization does not (Figure 2D, 2E).
- RNN with 2,500 units unrolled 3 steps, 500 receiving OR input: it self-organizes into 500 to
  about 50 to nearly all units, with 5 to 10 PN-like inputs per expansion unit; accuracy 67%. With
  4 steps it copies the PN-like layer instead of adding computation (Figure 3).
- Ongoing plasticity (meta-learning, MAML-style). Inner loop: one delta-rule step on KC-to-output
  weights only, from 16 odors per class; outer loop trains the rest. Accuracy up to 80% on the
  16-shot task; K = 4.9 (SD 1.9) (Figure 4; Methods "Ongoing plasticity"). The published text
  says five classes per episode in Results, while Methods says N_eps,class = 2 classes remapped to
  2 outputs; I record both as written.
- K scaling with number of receptor types N (25 to 200, expansion size N^2): K about 0.37 N^0.82
  for fixed-class training, K about 2.84 N^0.12 for the plastic task, K about 1.16 N^0.31 for
  maximum dimension (Litwin-Kumar et al. 2017 measure, without feedforward inhibition and without a
  synapse budget, which gives K about 3 at N = 50). Predictions for mouse (N about 1,000): about
  106 vs about 7; mouse estimates are K about 40 to 100 (Figure 5; Methods "Analyzing networks of
  different numbers of OR types" and "Inferring connection sparsity ... in mouse").
- Innate pathway. With 10 of 50 ORs given innate valence (5 appetitive, 5 aversive), a shared
  2,500-unit third layer splits into a KC-like cluster (about 2,000 units, 5 to 7 random PN inputs,
  projecting to class outputs) and an LHN-like cluster (50 to 200 units, typically one strong PN
  input, projecting to valence outputs). Lesions dissociate class and valence performance
  (Figure 6; Methods "Analysis of identity/valence two-task networks").
- Connectome use. Hemibrain v1.2 compact connection matrix; uniglomerular PN to KC synapse counts
  as weights; multiglomerular PNs excluded because KCs sample 0.147 of them on average; thermo-,
  hygrosensory and SEZ PNs dropped (Methods "Analysis of synaptic connectivity data from the
  hemibrain connectome"). The connectome is used only for comparison, not to build the model.
- Discussion claim. Glomeruli emerge because, with non-negative weights, an identity map from OR to
  PN is the only way to avoid PN-PN correlations, which maximizes expansion-layer dimension
  (Discussion, last paragraph).
- Code: https://github.com/gyyang/olfaction_evolution, including a self-contained Jupyter notebook
  (Key Resources Table; Data and code availability).

### Mine
- This is the closest published precedent for "train the fly olfactory circuit with gradient
  descent". It trains all weights from dense random initialization and asks whether fly-like wiring
  emerges. Our case is the reverse: fixed real FlyWire wiring, trained or partly trained weights.
  Their task and dataset are simple to reproduce and give a ready baseline (75% on 100 classes
  with 2 prototypes per class, chance 1%).
- Practical training details to reuse: non-negative excitatory weights via absolute value;
  normalization at the PN layer (batch norm, or divisive normalization if concentration varies);
  APL as one subtractive unit equal to mean KC activity; train readout only, or readout plus
  upstream. These are their choices, not proof they are needed for ours.
- Their result that K = 5 to 7 emerges for both fixed and plastic tasks at N = 50 says the task
  does not pin down K at fly scale; the tasks only separate at mouse scale. So matching K on FlyWire
  is weak evidence of anything task-specific. This is my reading of Figure 5.
- For the language goal: the task here is static classification of i.i.d. vectors. There is no
  sequence or context. The olfactory model on FlyWire can follow their task first, and the language
  adaptation must add time.
- Their APL result (little effect on accuracy) and Litwin-Kumar's result (inhibition matters for
  dynamic range, little for dimension at small K) agree that APL is not needed for clean
  fixed-magnitude classification. If our odor inputs vary in strength, APL or PN normalization
  should matter more.

---

## 5. Endo, Tsuchimoto and Kazama 2020, Synthesis of conserved odor object representations in a random, divergent-convergent network

### Reference
Keita Endo, Yoshiko Tsuchimoto, Hokto Kazama (2020). Synthesis of Conserved Odor Object
Representations in a Random, Divergent-Convergent Network. Neuron 108(2):367-381.e5.
DOI 10.1016/j.neuron.2020.07.029. No PMC copy and no preprint found.

### Read
Abstract only (from Europe PMC). Full text not obtained: cell.com and sciencedirect.com returned
HTTP 403, Europe PMC lists no PMCID, and two web searches found no preprint or author copy.

### Paper says (abstract only)
- The study examines the transformation from the antennal lobe to the mushroom body in
  Drosophila and reports clustered representations for odor mixtures and odor groups in the
  mushroom body, at population and single-cell levels.
- Decoding analyses indicate that neurons selective for mixtures and groups enhance odor
  generalization.
- An "experimentally well-constrained model" with divergent-convergent random connectivity
  between the antennal lobe and the mushroom body produces the mixture-, group- and single-odor
  selective responses.
- Relative odor representations are conserved across animals despite random connectivity.
- Model details, data sizes, numbers and code are not known to me.

### Mine
- If obtainable, this is a direct experimental test of a random PN-to-KC model against recorded
  KC responses, and a natural validation target for a FlyWire olfactory model: mixture and group
  selectivity, and across-animal conservation of relative representations (for FlyWire, across
  the two hemispheres). Nothing here can be used for design until the full text is read.

---

## 6. Babadi and Sompolinsky 2014, Sparseness and expansion in sensory representations

### Reference
Baktash Babadi, Haim Sompolinsky (2014). Sparseness and Expansion in Sensory Representations.
Neuron 83(5):1213-1226. DOI 10.1016/j.neuron.2014.07.035. No PMC copy.

### Read
Abstract only (from Europe PMC). Full text not obtained: cell.com returned HTTP 403, Europe PMC
lists no PMCID, and the Hebrew University ELSC publication page has no PDF link. Some of its
results are quoted second-hand in Litwin-Kumar et al. 2017 (entry 1); those are marked there as
citations, not as my reading of this paper.

### Paper says (abstract only)
- Inputs are clustered: clusters are behaviorally distinct stimuli, within-cluster variability is
  sensory or neuronal noise. Analysis and simulation.
- Expansion with feedforward random weights amplifies the variability of incoming stimuli, and
  the amplification grows as the expanded code becomes sparser.
- The low dimension of the input layer creates overlaps between the expanded representations of
  different stimuli, which limits the benefit of expansion.
- Highly sparse expanded codes built with synapses that encode the cluster structure of the input
  reduce both within-stimulus variability and excess overlaps, and improve downstream
  classification and recognition.

### Mine
- The abstract's warning matters for a FlyWire model: with fixed random-like ALPN-to-KC weights,
  making KC activity very sparse amplifies input noise. Litwin-Kumar et al. 2017 (entry 1) report
  the same effect through the Delta term. So the KC coding level should not be pushed far below
  about 5 to 10% without checking noise robustness. This is an inference from two sources, one
  read only in abstract.

---

## 7. Liang, Ryali, Hoover, Grinberg, Navlakha, Zaki and Krotov 2021, Can a fruit fly learn word embeddings?

### Reference
Yuchen Liang, Chaitanya K. Ryali, Benjamin Hoover, Leopold Grinberg, Saket Navlakha, Mohammed J.
Zaki, Dmitry Krotov (2021). Can a Fruit Fly Learn Word Embeddings? International Conference on
Learning Representations (ICLR) 2021. arXiv:2101.06887 (v2, 14 March 2021).
Added to the candidate list by me because it is the published attempt to put the mushroom-body
motif to work on language.

### Read
Full text, all sections, from arXiv v2: main text, Appendices A to F, and the text of Tables 1 to
9. The large per-hash-length tables 7 to 9 extracted as number strings; I used only their
captions and the k = 4 summary in Table 2. Figures were not viewed as images.

### Paper says
- Model. Only the PN-to-KC-to-APL motif; MBONs are not modeled (Introduction, Figure 1). The input
  ("PN layer") is a 2 x N_voc binary vector: a bag-of-words context block (no word order) and a
  one-hot target block for the center word of a w-gram (Section 2, Figure 2). N_voc = 20,000 most
  frequent tokens (Appendix B).
- Learning. PN-to-KC weights W (K x 2N_voc) are learned without labels by minimizing an energy in
  which only the most activated KC for each input updates its weights (winner-take-all), with
  inputs divided element-wise by word frequency so rare words count more (Section 2.1, Equations
  1 to 3; the rule is from Krotov and Hopfield 2019). With equal word frequencies the objective
  reduces to spherical K-means. Dividing by frequency improved performance over plain spherical
  K-means (end of Section 2.1).
- Hashing. After learning, the hash code is binary: 1 for the top k KCs by input current, 0
  otherwise (Equation 4). Static embeddings use only the target block; context embeddings use both
  (Section 2.2).
- Important departure from the fly. K = 400 (range 200 to 600) KCs for a 40,000-dimensional input,
  so there is contraction, not expansion (Table 1 caption; Appendix A; Appendix B). The paper says
  learned weights beat random weights and that expansion is essential only for the random-weight
  approach of Preissner and Herbelot 2019 (Appendix A).
- Training data and cost. OpenWebText, about 6B tokens, 15 epochs; w about 9 to 15; learning rate
  about 1e-4 to 5e-4 (Section 3; Appendix B). Per-epoch time 8 to 24 minutes on 3 V100 GPUs, 25 to
  76 minutes on 44 CPU cores; 122 to 267 MB GPU memory (Table 6). Good solutions after about 2 to 3
  epochs (Section 4, Figure 5).
- Word similarity (Spearman, Table 1, K = 400, w = 11, k = 51): ours / GloVe / word2vec are MEN
  56.6 / 69.5 / 75.5; WS353 63.7 / 64.0 / 66.5; SIMLEX 21.0 / 31.5 / 41.7; RW 39.4 / 46.8 / 61.3;
  RG 69.0 / 74.2 / 75.4; Mturk 56.1 / 57.5 / 69.8. At hash length k = 4 the fly embeddings beat
  binarized GloVe and word2vec on WS353 and Mturk (Table 2), and the paper says the advantage is
  largest at small k (k = 4, 8).
- Word sense in context. WiC accuracy: ours 57.7 (w = 21), BERT 61.2, GloVe (w = 7) 54.9,
  word2vec (w = 5) 51.3, Word2Sense (w = 7) 56.5. SCWS Spearman: ours 49.1 (w = 0), BERT 56.8
  (Tables 3 and 4). Scoring for the fly model mixes hash-code dot product and shared nearest
  neighbors, with hyperparameters tuned on one fold of 5-fold cross-validation (Section 3.3).
- Document classification with a TextCNN on top of the embeddings (accuracy): 20Newsgroup 78.2
  (BERT 78.6), SST-2 77.1 (BERT 90.8), WOS-11967 83.8 (BERT 86.7), TREC-6 90.4 (BERT 94.0)
  (Table 5, hash length 30).
- Clustering. Binary embeddings give tighter clusters than continuous GloVe (Section 3.2,
  Figure 3).
- Biology stance. The paper notes debate on whether PN-to-KC wiring is random (citing Caron et al.
  2013 for random and Zheng et al. 2020 bioRxiv for structured sampling) and chooses learned
  weights because the goal is a useful AI system (Introduction).
- Code. The paper mentions an online exploration tool "planning to release" (Appendix E). It gives
  no code URL in the text I read. Implementation is CUDA with a Python interface (Appendix D).

### Mine
- This is the most direct precedent for "adapting the fly olfactory motif to language", and its
  result is modest: the KC code gives usable word and context embeddings, not a language model.
  It has no word order (bag of words), no recurrence, and no output stage that predicts the next
  token. Our project needs all three. This is my reading.
- It abandons two fly features to work: random fixed PN-to-KC wiring (it learns them) and
  expansion (it contracts 40,000 inputs to 400 KCs). On FlyWire the KC count is fixed at 5,177 and
  the wiring is given, so the closest analog would be a one-hot or hashed token input onto ALPNs or
  KCs, with KC-level top-k sparsity and learned MBON readout. Whether this works with fixed wiring
  is exactly what the paper does not test.
- The frequency normalization (dividing input by word frequency) is a useful trick for any
  language input layer built on this motif; it plays the role the paper assigns to centering at the
  PN stage. Inference.

---

## 8. Abdelrahman, Vasilaki and Lin 2021, Compensatory variability in network parameters enhances memory performance in the Drosophila mushroom body

### Reference
Nada Y. Abdelrahman, Eleni Vasilaki, Andrew C. Lin (2021). Compensatory variability in network
parameters enhances memory performance in the Drosophila mushroom body. Proceedings of the
National Academy of Sciences of the USA 118(49):e2102158118. DOI 10.1073/pnas.2102158118.
PMCID PMC8670477. Added by me: a functional (memory-performance) model of the KC layer that also
checks its predictions in the hemibrain connectome.

### Read
Full text, all sections of the main article (Significance, Abstract, Results, Discussion,
Materials and Methods, Data Availability) from the PMC HTML. Not read: the SI Appendix PDF, which
holds the full model equations (input nonlinearity, learning rule, softmax decision, homeostatic
update rules) and SI Figures S1 to S5. Downloads of the supplement through Europe PMC were cut off
twice and returned HTTP 500 once. Figures were not viewed as images.

### Paper says
- Task. Binary valence learning: odors randomly split into rewarded and punished halves; the model
  must approach rewarded and avoid punished odors on unseen noisy trials. Accuracy is the fraction
  of correct decisions (Results, first section; Figure 1).
- Inputs. PN activity is a saturating function of recorded ORN responses of 24 receptors to 110
  odors (Hallem and Carlson data, ref. 30), with Gaussian trial noise at measured coefficients of
  variation. Extra synthetic odors are made by sampling each PN's response independently from its
  responses across the 110 odors; results were similar with the real 110 odors (Results, first
  section; SI Figure S1A as described).
- Architecture. 2,000 KCs, each with N random PN inputs of strength w; response = excitation minus
  APL inhibition minus threshold theta, rectified. APL is "pseudofeedforward": its activity is the
  summed excitation of all KCs before their thresholds. Coding level 0.1. Inhibition is
  constrained to halve the active fraction, from 20% to 10% (Results; "Activity-dependent tuning"
  section). Two MBONs (approach, avoid); learning depresses KC-to-MBON synapses of active KCs onto
  the wrong-action MBON (Results, first section; Figure 1).
- Main result. Adding realistic inter-KC variability in N (claw counts), w (log-normal EPSP
  amplitudes) and theta (Gaussian thresholds) step by step lowers accuracy on 100 odors; the
  homogeneous model (all fixed, N = 6) is best and the all-variable "random" model worst
  (Figure 2B; n = 30 networks; Wilcoxon or Mann-Whitney tests with Holm-Bonferroni correction).
  The ordering holds across number of odors, learning rate, PN noise level and decision noise
  (Figure 2C).
- Boundary conditions. Variability helps instead when all KCs receive the same input (N = 24, all
  PNs) and under dense coding (coding level 0.7 to 0.9) (Figure 2D, 2E).
- Mechanism. Under sparse coding, variability makes many KCs silent (more than 50% undefined
  lifetime sparseness on the 20-odor task) and others promiscuous, so fewer KCs are
  valence-specific. Angular distance and dimension did not track performance in all conditions
  (Figure 3; text "Performance Depends on KC Lifetime Sparseness").
- Rescue. Equalizing each KC's average activity restores performance while keeping realistic
  parameter spreads: by setting w from N and theta (activity-independent), or by homeostatic
  tuning of w, of APL weight alpha, or of theta to a target activity A0 (tolerance 6%). The
  homeostatic versions match or beat the homogeneous model (Figure 4B). Tuning alpha alone needs
  negative (excitatory) inhibition unless coding level without inhibition is 99% (Figure 4F).
  Equalizing response probability instead of average activity works somewhat worse (SI Figure S4 as
  described).
- Novel odors. Activity-dependent tuning done on one chemical class transfers worse to other
  classes than the activity-independent rule, but still beats the random model (Figure 5).
- Connectome test (hemibrain v1.1, right mushroom body). Connections with 2 or fewer synapses are
  ignored because the synapses-per-connection histogram has a trough at 3 to 4 (Figure 6E). Across
  analyzed KC subtypes, more PN inputs per KC means fewer synapses per PN-KC connection, about 6 to
  15% fewer per extra PN (models predict -22% and -18%). KCs with more total PN synapses get more
  APL synapses in the calyx. In alpha/beta-c and gamma-main KCs, more PN inputs also means synapses
  farther from the putative spike initiation zone (Figure 6G to 6K). KC counts per subtype analyzed:
  588, 222, 350, 220, 127 and 119. KCs with substantial non-olfactory input (gamma-d, gamma-t,
  alpha/beta-p, alpha'/beta'-ap1) were excluded.
- Code. MATLAB, https://github.com/aclinlab/CompensatoryVariability; raw results in Dataset S1
  (Data Availability).

### Mine
- Directly actionable for a FlyWire rate model: if ALPN-to-KC weights are set from synapse
  counts, KCs will differ in total drive, and a single global threshold plus APL will silence many
  KCs and over-activate others. The paper's fix is per-KC normalization of average activity
  (threshold or input gain set per KC). In a trained model this is a per-KC bias or gain, set by
  homeostasis or learned. This is my inference.
- Their connectome finding (fewer synapses per connection when a KC has more PN partners; APL
  synapses scale with PN synapses) can be checked on FlyWire with W.npz in a few lines, and tells us
  whether raw synapse counts already carry part of this compensation.
- The 2-synapse cutoff they use for hemibrain is below our W.npz threshold of 5 synapses per pair.
  With a 5-synapse cutoff some real PN-to-KC connections may be dropped; counting distinct ALPN
  partners per KC on our matrix should be compared with the expected 5 to 7. This is a check to run,
  not a finding.
- Their valence task with two MBONs and depression-only learning is a simple, biologically shaped
  readout to replicate before a 100-class task.

---

## 9. Krishnamurthy, Hermundstad, Mora, Walczak and Balasubramanian 2022, Disorder and the neural representation of complex odors

### Reference
Kamesh Krishnamurthy, Ann M. Hermundstad, Thierry Mora, Aleksandra M. Walczak, Vijay
Balasubramanian (2022). Disorder and the Neural Representation of Complex Odors. Frontiers in
Computational Neuroscience 16:917786. DOI 10.3389/fncom.2022.917786. PMCID PMC9393645.
Earlier preprint: bioRxiv 10.1101/160382 (2017), "Disorder and the neural representation of
complex odors: smelling in the real world". Added by me as a normative model of the whole
ORN-to-KC pathway built on Drosophila data.

### Read
Full text, all sections of the main article from the PMC HTML (Abstract, Introduction, Results
2.1 to 2.4, Discussion 3.1 to 3.5, back matter). Not read: the Supplementary Material PDF
(3.7 MB), which holds the methods for the extended response matrices, divisive normalization,
classifier, structured projections and Figures 7 to 14. Figures were not viewed as images.

### Paper says
- Tasks. (1) Decode sparse odor mixtures from receptor responses by L1 (compressed-sensing)
  decoding; failure if mean squared error over components exceeds 0.01; error is failure
  probability over 500 mixtures (Section 2.1). (2) Similarity preservation: distortion theta such
  that 95% of pairwise distance ratios are within theta of 1 (Section 2.2, Equation 1). (3)
  Flexible valence learning: a linear classifier separating mixtures given random appetitive or
  aversive labels (Sections 2.3, 2.4).
- Data. Firing rates of 24 ORN types to 110 monomolecular odorants (Hallem and Carlson 2006);
  mixture responses assumed linear, y = R x; mixture components drawn uniformly in 0 to 2
  (Section 2.1).
- Receptor result. 67% of mixtures with 5 or fewer components (from 110 odorants) are decoded
  almost perfectly from 24 receptors. Measured ORNs approach a Gaussian random sensing matrix and
  beat a sparse sensor model; scrambling the measured matrix over odors and receptors gives the
  same performance, so only the response distribution matters (Figure 2). Keeping only the
  strongest responses hurts; most of the gain comes by diffuseness about 0.2 to 0.3 (Figures 3
  and 4).
- Glomeruli. Divisive normalization of ORN responses decorrelates them and lowers decoding error
  (Section 2.3; Figure 3C; Figure 5). But a linear classifier on ORN or glomerular responses fails
  at random valence labels as the number of mixtures grows (Figure 5).
- KC model. Each KC takes 8 randomly chosen glomeruli with weights Uniform(0, 1); "long range
  inhibition" is modeled by subtracting the mean response over an odor ensemble and thresholding
  to 15% active. Mixtures have 25 components. The paper says fewer or more than 8 inputs per KC
  gave worse performance (Supplementary Figure 14, not read) (Section 2.4).
- KC results. 230 mixtures are classified almost perfectly from any subset of 150 KCs (about 23
  active); any random subset works equally well (Figure 6B). With ORN noise (SD 0.1 or 0.3),
  structured AL-to-KC wiring (one third of KCs preferring one third of glomeruli, interpolated to
  random by a parameter p) degrades classification, more so as noise grows; without noise the
  penalty is small (Figure 6C, 6D). The stated reason: structured matrices have faster-falling
  singular values (Section 2.4).
- Discussion claims. They found no evidence that the expansion compresses or directly encodes odor
  composition, contra Stevens 2015 and Zhang and Sharpee 2016; the expansion supports learning from
  modest subsets of KCs (Section 3.2).
- Data and code. Data from Hallem and Carlson by request; no code link given (Data Availability).

### Mine
- A usable synthetic-odor generator for a FlyWire model: sparse mixtures over a monomolecular
  panel passed through a measured receptor response matrix (linear), then divisive normalization.
  This gives inputs with realistic correlations, unlike the i.i.d. uniform inputs of Wang et al.
  2021. FlyWire ORN types (53 primary types in our data) do not all have Hallem and Carlson
  responses; only 24 receptors are in that panel, so a mapping step is needed. Inference.
- Their structured-vs-random test is a ready template for asking whether the real FlyWire
  ALPN-to-KC wiring (known to have some structure in the literature they cite) costs or helps
  under noise. Run it with the real matrix and degree-preserving shuffles.
- The "any 150 KCs suffice" result implies that MBON readout from a subset of KCs (each MBON reads
  one lobe compartment) need not lose much. Inference.

---

## Cross-paper summary (mine, not a claim of any single paper)

Each line cites where its evidence sits. Everything here is my synthesis.

- Inputs per KC. Several independent arguments land on K of about 5 to 8 at fly scale:
  combinatorial uniqueness gives K* = 7, and dimension under a synapse budget gives K = 4 to 8
  (entry 1); trained networks give K about 3 to 7 (entry 4); the Krishnamurthy KC model uses 8 and
  reports worse results with fewer or more (entry 9, supplementary figure not read); Dasgupta's
  preprint reports 10% of inputs as most consistent (entry 3, supplementary figure not read).
  Wang et al. show this number does not separate tasks at N = 50 (entry 4, Figure 5).
- KC sparsity. Papers use coding levels of 5% (entries 2, 3), 10% (entries 1, 8) and 15%
  (entry 9). Very low coding levels raise noise sensitivity (entry 1; entry 6 abstract).
- Random vs real wiring. No paper in this cluster trains or evaluates a model on a complete
  connectome PN-to-KC matrix. Wang et al. and Abdelrahman et al. use the hemibrain only for
  comparison of statistics (entries 4, 8). Krishnamurthy et al. show synthetic structure hurts
  under noise (entry 9). Running these measures on the FlyWire ALPN-to-KC matrix against
  degree-preserving shuffles appears not to have been done in the papers I read.
- APL. Treated as global subtractive feedback or top-k. It barely changes accuracy for
  fixed-magnitude inputs (entry 4) and dimension at small K (entry 1), but it matters for dynamic
  range (entry 1) and is constrained by experiment to halve KC activity (entry 8).
- PN normalization. Divisive normalization at PNs is needed when odor concentration varies
  (entry 4), decorrelates receptor responses (entry 9) and is the "centering" step in entry 3.
- Per-KC excitability. Realistic spread in claw number, weights and thresholds hurts sparse-code
  learning unless each KC's mean activity is equalized (entry 8).
- Readout. Hebbian or delta-rule learning on KC-to-output weights only is the standard choice
  (entries 1, 4, 8, 9). Supervised learning of PN-to-KC weights gives little at small K (entry 1).
- Language. Two papers take the motif to language (entries 3 and 7). Both produce static or
  bag-of-words embeddings of words. Neither models word order, recurrence or next-token
  prediction.

### Suggested evaluation suite for a FlyWire olfactory model (mine)
1. Wang et al. 2021 task (100 classes, 2 prototypes per class, 50-dimensional uniform inputs;
   75% for their trained network; chance 1%).
2. Abdelrahman et al. 2021 valence task with two MBONs and depression-only plasticity.
3. Dasgupta et al. 2017 neighbor preservation (mean average precision of top 2% neighbors) from
   PN space to KC space.
4. Litwin-Kumar et al. 2017 dimension of the KC code and the Hebbian-readout error, with input
   noise.
5. Each of the above on the real ALPN-to-KC matrix and on degree-preserving shuffles, with and
   without input noise (after Krishnamurthy et al. 2022).

---

## Search log (in order, as typed)

1. Europe PMC: TITLE:"A neural algorithm for a fundamental computing problem" (found Science
   paper and bioRxiv PPR21674).
2. Europe PMC: TITLE:"Optimal degrees of synaptic connectivity" (found PMC5379477).
3. Europe PMC: TITLE:"Evolving the olfactory system with machine learning" (found Neuron paper
   and bioRxiv PPR312383; no PMCID).
4. Europe PMC: TITLE:"What the fly's nose tells the fly's brain" (found PMC4522789).
5. Europe PMC: TITLE:"Sparseness and expansion in sensory representations" (found Neuron paper;
   no PMCID).
6. Europe PMC: AUTH:"Endo K" AND AUTH:"Kazama H" AND PUB_YEAR:2020 (found Neuron paper; no
   PMCID).
7. Europe PMC: AUTH:"Kazama H" AND odor AND random (nothing new relevant except Nanami et al.
   2024, a spiking model, not read).
8. Europe PMC: AUTH:"Babadi B" AND AUTH:"Sompolinsky H" (only the 2014 paper).
9. Europe PMC: AUTH:"Dasgupta S" AND AUTH:"Navlakha S" (found related Navlakha-lab papers, listed
   below as not read).
10. Europe PMC: AUTH:"Litwin-Kumar A" AND olfactory (found related papers, listed below).
11. Europe PMC fullTextXML for PPR21674, PPR312383, PMC5379477, PMC4522789: all returned HTTP 500;
    switched to PMC HTML pages.
12. WebSearch: Dasgupta Stevens Navlakha "A neural algorithm for a fundamental computing problem"
    arXiv (no arXiv version; found CSHL repository page without PDF and a course-hosted copy).
13. WebSearch: "Evolving the olfactory system with machine learning" Wang Sun Axel Abbott Yang
    arXiv OR bioRxiv pdf (found NSF PAR copy and MIT McGovern preprint copy; bioRxiv direct gave
    HTTP 429).
14. WebSearch: Endo Tsuchimoto Kazama "Synthesis of conserved odor object representations in a
    random, divergent-convergent network" bioRxiv (no preprint found).
15. WebSearch: Endo Kazama 2020 Neuron odor object mushroom body divergent-convergent pdf (no full
    text found; cell.com and sciencedirect.com returned HTTP 403).
16. WebSearch: Babadi Sompolinsky "Sparseness and expansion in sensory representations" Neuron
    2014 pdf (no full text; found Dasgupta and Tosh 2020 arXiv 2006.03741 as a related lead).
17. WebSearch: "Can a fruit fly learn word embeddings?" Liang Ryali Hoover Grinberg Navlakha Zaki
    Krotov arXiv ICLR 2021 (found arXiv 2101.06887).
18. Europe PMC: TITLE:"Disorder and the neural representation of complex odors" (found
    PMC9393645; the paper is in Frontiers in Computational Neuroscience, not eLife).
19. Europe PMC: TITLE:"Connectivity patterns shape sensory representation in a cerebellum-like
    network" (nothing found).
20. Europe PMC: TITLE:"Compensatory variability in network parameters enhances memory performance
    in the Drosophila mushroom body" (found PMC8670477).
21. Europe PMC: TITLE:"structured sampling of olfactory input by the fly mushroom body" (found
    PMC9413950; not read, anatomy cluster).

Download problems: Litwin-Kumar supplement PDF and Science supplement for Dasgupta returned HTML
or HTTP 403; Abdelrahman supplement zip through Europe PMC was cut off twice, then HTTP 500.

## Candidates not read, and why

- Endo, Tsuchimoto and Kazama 2020 (Neuron): abstract only; no open full text found (entry 5).
- Babadi and Sompolinsky 2014 (Neuron): abstract only; no open full text found (entry 6).
- Supplements of entries 1, 3, 8 and 9: not obtained (see each entry).
- Ryali, Hopfield, Grinberg and Krotov 2020, Bio-Inspired Hashing for Unsupervised Similarity
  Search, arXiv:2001.04907 (cited by entry 7 as showing learned PN-to-KC weights beat random
  hashing): not read, time.
- Dasgupta and Tosh 2020, Expressivity of expand-and-sparsify representations, arXiv:2006.03741:
  seen only as a search result; not read, time.
- Preissner and Herbelot 2019, To be fair: a case for cognitively-inspired models of meaning,
  CLiC-it (random-weight KC hashing of words, cited by entry 7): not read, time.
- Dasgupta, Sheehan, Stevens and Navlakha 2018, A neural data structure for novelty detection,
  PNAS (PMC6304992); Shen, Dasgupta and Navlakha 2020, Habituation as a neural algorithm for
  online odor discrimination, PNAS (PMC7275754); Dasgupta, Hattori and Navlakha 2022, A neural
  theory for counting memories, Nature Communications (PMC9551066); Shen, Dasgupta and Navlakha
  2023, Reducing catastrophic forgetting with associative learning, Neural Computation: found in
  search 9; not read, time. All are open except the last.
- Xie, Muscinelli, Harris and Litwin-Kumar 2023, Task-dependent optimal representations for
  cerebellar learning, eLife (PMC10541175); Muscinelli, Wagner and Litwin-Kumar 2023, Optimal
  routing to cerebellum-like structures, Nature Neuroscience; Jiang and Litwin-Kumar 2021, Models
  of heterogeneous dopamine signaling in an insect learning and memory center, PLOS Computational
  Biology (PMC8354444): found in search 10; not read, time.
- Ellis et al. 2024, Evolution of connectivity architecture in the Drosophila mushroom body,
  Nature Communications (PMC11161526); Zheng et al. 2022, Structured sampling of olfactory input by
  the fly mushroom body, Current Biology (PMC9413950): anatomy-heavy, left to the anatomy cluster.
- Nanami et al. 2024, A lightweight data-driven spiking neuronal network model of Drosophila
  olfactory nervous system with dedicated hardware support, Frontiers in Neuroscience
  (PMC11238178): a simulation, not a normative model; left to the simulation cluster.
- Zhang and Sharpee 2016 (cited in entry 9 as a direct-encoding model, PLOS Computational
  Biology): not searched or read.
