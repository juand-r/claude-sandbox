# Fly-circuit models applied to language and sequences (cluster "language")

Purpose: notes for the olfactory model on the FlyWire wiring, and for the later step of adapting it to language. Each entry keeps what the paper says apart from my own inferences ("Mine").

Reading method: full text downloaded to /tmp/claude-0/s/680265890166/scratchpad/lit/language/<short-name>/, text extracted with pdftotext -layout (or XML tags stripped), read in chunks to the end.

---

## 1. FlyVec: Can a fruit fly learn word embeddings?

### Reference
Yuchen Liang, Chaitanya K. Ryali, Benjamin Hoover, Leopold Grinberg, Saket Navlakha, Mohammed J. Zaki, Dmitry Krotov. 2021. "Can a Fruit Fly Learn Word Embeddings?" ICLR 2021 (conference paper). arXiv:2101.06887 (v2, 14 Mar 2021).

Correction to the candidate list: Cox and Strobelt are not authors. They appear only in the acknowledgements (section 6). The authors include Ryali, Hoover, Grinberg and Navlakha, who were missing from the candidate list.

### Read
Full text, all sections (16 pages, arXiv v2 PDF): main text, appendices A to F, tables 1 to 9, references. Figures 2, 3, 5 and 6 are images; I read their captions and the text that describes them, not the plotted values.

### Paper says
- Architecture (section 1, Fig. 1; section 2). A projection-neuron (PN) layer feeds a Kenyon-cell (KC) layer through learned weights W of size K x 2Nvoc. APL inhibition is modelled as a k-winners-take-all over KCs. MBONs are explicitly left out of the model (section 1).
- Input encoding (section 2, Fig. 2). Each sentence is cut into w-grams of consecutive words, w odd. The input vector has 2Nvoc entries in two blocks. The context block is a binary bag of words of the flanking words, with no positional information. The target block is a one-hot code of the centre word. Nvoc = 20000 most frequent tokens (appendix B).
- Training objective (section 2.1, eq. 1 to 3). An energy function is minimised. For each input the single most driven KC (argmax of the dot product, without the frequency weighting) is the only one updated. The update is a Krotov-Hopfield competing-hidden-units rule in which each input entry is divided by its word probability p_i. This boosts rare words and suppresses frequent ones. With equal word probabilities the objective reduces to spherical K-means, and the KC weight vectors are cluster centroids (section 2.1, page 5). The authors say empirically that the 1/p division beats plain spherical K-means (page 5).
- Learning is unsupervised and local. There is no output layer and no prediction target. The rule only clusters context-target pairs.
- Hash codes (section 2.2, eq. 4). After learning, a word or phrase gives a binary code with 1 for the k KCs with the largest input current and 0 for the rest. k is called the hash length. A static word embedding uses an empty context block and a one-hot target. A context-dependent embedding fills both blocks.
- Expansion versus contraction (appendix A, page 10). Unlike the fly and unlike FlyHash, the model contracts: K (200 to 600 KCs) is smaller than the number of PNs (2Nvoc = 40000). The authors say expansion is essential when weights are random, as in Preissner and Herbelot 2019, but their weights are learned.
- Biology stance (section 1, page 3). They cite the debate on whether PN-to-KC wiring is random (Caron et al. 2013) or structured (Zheng et al. 2020 bioRxiv). They choose learned weights because the goal is a useful AI system, not a copy of the fly.
- Data and training (section 3; appendix B). OpenWebText, 32GB, about 6B tokens. 15 epochs. Learning rate about 1e-4 to 5e-4, linearly annealed. K about 200 to 600, w about 9 to 15, minibatch about 2000 to 15000. Accurate solutions come after about 2 to 3 epochs (section 4, Fig. 5).
- Word similarity (Table 1; K = 400, w = 11, k = 51; Spearman correlation x100). Ours / GloVe / word2vec: MEN 56.6 / 69.5 / 75.5; WS353 63.7 / 64.0 / 66.5; SIMLEX 21.0 / 31.5 / 41.7; RW 39.4 / 46.8 / 61.3; RG 69.0 / 74.2 / 75.4; Mturk 56.1 / 57.5 / 69.8. So the fly codes are below GloVe and word2vec on every dataset in Table 1.
- Against binarized embeddings (Table 2 at k = 4; Tables 7 to 9 for k = 4 to 128). At k = 4 the fly codes are best on WS353 (43.2) and Mturk (44.0). The authors say the advantage is mainly at small hash lengths (k = 4, 8). At k = 64 and 128 several binarizations of GloVe and word2vec beat the fly codes on most datasets (Tables 7 to 9). The fly scores peak around k = 32 to 64 and fall at k = 128 (for example MEN 56.7 at k = 32, 51.3 at k = 128, Table 7).
- Word clustering (section 3.2, Fig. 3). Agglomerative clustering into 200 clusters gives tighter clusters for binary codes than for continuous GloVe.
- Context-dependent embeddings (section 3.3, Tables 3 and 4). WiC accuracy, mean over 5-fold cross-validation: Ours (w = 21) 57.7, BERT 61.2, Word2Sense (w = 7) 56.5, GloVe (w = 7) 54.9, word2vec (w = 5) 51.3. The fly score uses a mixed score J = alpha Jdot + (1 - alpha) Jnn, where Jnn counts shared nearest-neighbour words among the top q. On SCWS (Spearman) Ours (w = 0) 49.1 is below BERT 56.8, word2vec 56.7, GloVe 54.4 and Word2Sense 54.2.
- Document classification (Table 5; TextCNN on top of each embedding; fly hash length 30). Ours / GloVe / word2vec / BERT: 20Newsgroup 78.2 / 77.9 / 77.3 / 78.6; SST-2 77.1 / 78.3 / 80.7 / 90.8; WOS-11967 83.8 / 84.2 / 84.8 / 86.7; TREC-6 90.4 / 89.0 / 90.9 / 94.0.
- Compute (section 4, Table 6). Training time per epoch 8 to 24 minutes on three V100 GPUs, 25 to 76 minutes on 44 CPU cores, with 122MB to 267MB GPU memory. About 140GB CPU memory holds the input data (appendix D). GloVe retrained on the same corpus took about 10 hours on 16 threads (appendix F).
- Interpretability (appendix E, Fig. 6). Each KC weight vector, passed through a softmax over the target block, gives a word distribution. The top KCs for a query each pick out one concept in it, for example "stock market" and "weapon of mass destruction".
- Stated limits (section 5). They lose to BERT by 3.5% on WiC and say the gap is outweighed by the compute saving. They present the work as a "toy model" of reprogramming a natural circuit (section 1).

### Mine
- FlyVec models only one layer of the mushroom body (PN to KC with k-WTA). It has no MBONs, no DANs, no recurrence and no sequence order. It is a clustering or hashing model, not a predictor. It cannot generate text.
- The word encoding is a bag of words inside a window. Word order inside the window is thrown away by design. Any language model on the fly connectome that wants order needs another mechanism.
- FlyVec breaks the fly's anatomy in a way that matters for us: it uses 40000 inputs onto 400 KCs (contraction). The FlyWire counts in our local data (neurons.pkl, both hemispheres) are the reverse: 685 ALPNs and 5,177 Kenyon cells (expansion). So FlyVec's numbers do not transfer to a model on the real wiring.
- The learned weights are the whole trick here. With the real FlyWire PN-to-KC weights fixed, we are in the random-or-structured projection regime (Dasgupta et al. 2017), not the FlyVec regime. The authors say expansion is essential in that regime.
- The 1/p frequency weighting is a useful idea to carry over: word frequencies in text span many orders of magnitude, whereas the olfactory system normalises input with lateral inhibition in the antennal lobe. A frequency-normalised input layer may be the language analogue of antennal-lobe gain control (my inference, not tested).
- The benchmark numbers set a floor: a single sparse hashing layer gives word-similarity Spearman of about 0.2 to 0.7 and is near GloVe on document classification only when a CNN classifier is trained on top.

---

## 2. BioHash: Bio-inspired hashing for unsupervised similarity search

### Reference
Chaitanya K. Ryali, John J. Hopfield, Leopold Grinberg, Dmitry Krotov. 2020. "Bio-Inspired Hashing for Unsupervised Similarity Search." Proceedings of the 37th International Conference on Machine Learning (ICML 2020), PMLR 119. arXiv:2001.04907 (v2, 30 Jun 2020). PMLR listing: proceedings.mlr.press/v119/ryali20a.html. The candidate list was correct.

### Read
Full text, all sections (17 pages, arXiv v2 PDF): main text sections 1 to 4, supplementary sections 5 to 11, all tables. Figures 1, 2, 4, 5, 7 are images; I read captions and text only. Note: this paper is about images and GloVe vectors, not text sequences. I read it because it is the learning rule FlyVec builds on.

### Paper says
- Biology premise (section 1). About 50 projection neurons project to about 2500 Kenyon cells, a roughly 50x expansion, citing Turner et al. 2008. A stimulus activates about 50% of PNs and less than 10% of KCs. FlyHash (Dasgupta et al. 2017) uses random sparse weights and a k-WTA that keeps about the top 5% of units (section 1).
- Learning rule (section 2.1, eq. 1 to 3). Krotov-Hopfield rule: the top-ranked hidden unit gets a Hebbian update, the unit of rank r gets an anti-Hebbian update of strength Delta, all others none. The update depends only on pre- and post-synaptic activity. The dynamics decrease an energy function (eq. 4). For p = 2 and Delta = 0 it is online spherical K-means.
- Intuition (section 2.2, Fig. 2). Hidden units behave like particles attracted to peaks of the data density that repel each other. So representational resolution is high where data are dense. Similar inputs share active units, distant inputs share none.
- Hash code (eq. 6). The top k hidden units by input current are set to +1, the rest to -1.
- Sparsity matters (section 3.4, Fig. 4). Best activity was 5% for MNIST and 0.25% for CIFAR-10; they used 0.5% for CIFAR-10 because the gain from 0.5% to 0.25% was small. With denser activity, dissimilar clusters start to merge (Fig. 5). They link this to Lin et al. 2014, where removing APL feedback inhibition gave denser KC codes and flies lost fine but not coarse odor discrimination.
- Expansion matters (section 3.3, Tables 1, 2). "NaiveBioHash" uses the same rule without expansion (k dense units, sign binarised). It is far worse than BioHash (MNIST mAP@All at k = 2: 25.85 versus 44.38).
- Results. MNIST mAP@All (Table 1) at k = 2/4/8/16/32: BioHash 44.38/49.32/53.42/54.92/55.48; FlyHash 18.94/20.02/24.24/26.29/32.30; BioConvHash 64.49/70.54/77.25/80.34/81.23. CIFAR-10 mAP@1000 (Table 2) BioHash 20.47 at k = 2 to 24.02 at k = 32; FlyHash 14.62 to 21.40. On VGG16 fc7 features of CIFAR-10 (Table 5) BioHash 57.33 at k = 2 and 63.47 at k = 16.
- GloVe word vectors (supplement section 6, Tables 7, 8). 50,000 most frequent words, 10,000 as database, activity 1%. With cosine ground truth, mAP@100 at k = 2 is 38.13 for BioHash and 15.06 for FlyHash; at k = 64 it is 89.78 and 72.37.
- Learned versus random (Tables 1, 2, 5, 7, 8). BioHash beats FlyHash at every hash length tested.
- Implementation (supplement section 9). p = 2, Delta = 0 for BioHash; initial learning rate 2e-2 decayed linearly; minibatch 100; convergence in under 20 epochs. FlyHash baseline uses m = 10d with each KC sampling 0.1 of the inputs.
- Theory remark (section 4). A sparse expanded code lets a nonlinear function of the input be approximated as a linear function of the binary code: f(x) is about the sum of learned gamma values over the active units.
- Stated limits (sections 4, 5). Only linear-scan retrieval was tested. They suggest biological plausibility could be relaxed by training end-to-end through the k-WTA.

### Mine
- This is the single-layer PN-to-KC hashing story with learned weights. It says nothing about sequences or language directly.
- Two lessons carry over to the FlyWire model. First, expansion plus strong sparsity (activity of roughly 0.5% to 5%) is what makes the code useful; without expansion the same learning rule is poor (NaiveBioHash). Second, a linear readout on top of a sparse KC code can approximate nonlinear functions (section 4), which is the formal reason to put a trainable linear MBON layer on fixed KCs.
- On the real wiring we cannot freely learn PN-to-KC weights if we want to stay faithful to FlyWire. The FlyHash rows (random weights) are then the closer reference, and they are clearly weaker than learned weights in every table. Whether structured FlyWire PN-to-KC wiring behaves like FlyHash or better is an open question for our model.
---

## 3. DenseFly: Improving similarity search with high-dimensional locality-sensitive hashing

### Reference
Jaiyam Sharma, Saket Navlakha. 2018. "Improving Similarity Search with High-dimensional Locality-sensitive Hashing." arXiv:1812.01844 (v1, 5 Dec 2018). Preprint; the PDF gives no venue. Code: github.com/dataplayer12/Fly-LSH.

Correction to the candidate list: this paper is not about hashing documents. It hashes fixed vectors (GloVe word vectors, images, SIFT and GIST descriptors, random vectors) for nearest-neighbour search. GloVe is the only language-related dataset, and it is used as a set of 300-dimensional vectors, not as text.

### Read
Full text, all sections (12 pages): main text sections 1 to 6, supplementary sections 7 to 9, Tables 1 to 3. Figures 2 to 7 are plots; I read captions and the text numbers only.

### Paper says
- Fly circuit as described by the authors (section 2). 50 ORN types, 50 PNs whose mean rate is made odor-independent by lateral inhibition, 2000 KCs that each sample about 6 random PNs, APL feedback that keeps the top about 5% of KCs. They cite Caron et al. 2013 for random PN-to-KC wiring.
- Methods (section 3.3, Algorithm 1). Sparse binary random projection with sampling rate alpha = 0.1, expansion factor k = 20 (the "WTA factor"). FlyHash keeps the top m of mk KCs (global WTA). DenseFly instead sets every KC with activation of at least 0 to 1, so the number of active units varies.
- Pseudo-hashes (section 3.4). The mk-dimensional code is summed in m blocks of k to give a low-dimensional code for binning; the high-dimensional code is then used to rank candidates.
- Theory (section 4.1). Lemma 1: DenseFly approximates SimHash of dimension mk at k times lower cost. Lemma 2: FlyHash preserves rank similarity under any lp norm for small perturbations. Lemma 3: a global WTA encodes m times more pairwise orders than WTAHash's local WTA.
- Results (section 4.2, Fig. 2, Table 3). On GloVe with m = 64 and k = 20, AUPRC is DenseFly 0.395, FlyHash 0.212, SimHash 0.106, WTAHash 0.112. Kendall tau on GloVe at m = 64: WTAHash 0.183, FlyHash 0.243, DenseFly 0.311 (Table 3).
- Multi-probe (section 4.3, Table 2; k = 4, m = 16). On GloVe-10k, DenseFly reaches mAP 0.966 of SimHash's with 0.397 of the query time, 0.239 of the indexing time and 0.381 of the memory.
- Stated limits and future work (section 5). Only data-independent hashing is studied. They note that the fly can learn, but online and with reinforcement signals (citing Hige et al. 2015). The sampling rate alpha = 0.1 is fixed and its optimum is not studied.

### Mine
- Not a language model and not about sequences. Its relevance to us is narrow: a global k-WTA over an expanded random layer preserves rank order of inputs, and a threshold code (DenseFly) can separate inputs better than a fixed-k code at the same size.
- For the FlyWire model, this suggests trying APL-like inhibition that sets a threshold rather than a hard top-k, and measuring which gives better separation on the real PN-to-KC wiring (my inference).
---

## 4. FlyModel for continual learning (Shen, Dasgupta, Navlakha)

### Reference
Yang Shen, Sanjoy Dasgupta, Saket Navlakha. 2023. "Reducing Catastrophic Forgetting With Associative Learning: A Lesson From Fruit Flies." Neural Computation 35(11): 1797-1819. DOI 10.1162/neco_a_01615. Earlier preprint: "Algorithmic insights on continual learning from fruit flies," arXiv:2107.07617 (v2, 22 Dec 2021).

Correction to the candidate list: the paper is in Neural Computation, not PNAS, and the published title differs from the preprint title.

### Read
Full text of both versions, main text, all sections. Published version: 23-page PDF from the NSF public access repository (par.nsf.gov/servlets/purl/10517683), sections 1 to 5 and references. Preprint: 21-page arXiv v2, including its Methods section (datasets, architectures, hyperparameters, perceptron pseudocode). The supplement with the proofs (Lemmas 2 to 4, Theorems 5, 8, 9) and Figures S1 to S7 is not in either PDF; I did not read it. Figures 2 to 4 are plots; I read captions and text numbers only.

### Paper says
- Biology premise (published section 2.1). 50 PN types, about 2000 KCs, each KC samples about 6 PNs, APL keeps the top 5%, so about 100 of 2000 KCs are active per odor. Learning happens at KC-to-MBON synapses. A punishment dopamine neuron in the compartment of the "approach" MBON depresses synapses from the active KCs onto that MBON only. Compartments keep dopamine local (preprint, page 3 to 4).
- Model (section 2.2, eq. 2.1 to 2.3). Input x of dimension d. Fixed sparse binary random matrix to m about 40d units, each unit summing about 0.1d inputs. Keep the top l units, min-max normalise to [0, 1]. Output layer has one unit per class. On each example only the weights from active units to the target class grow: w = (1 - alpha) w + beta phi for the target, with alpha = 0 in experiments, weights capped to [0, 1]. They call this "partial freezing".
- Theory (section 3). Lemma 1 builds a case from a Hadamard matrix where the standard perceptron, trained one class at a time on linearly separable data, overwrites every earlier class. Under a gamma-separation condition, argmax over class-mean weight vectors is a perfect classifier, and partial freezing converges to class means (proofs in the supplement, not read). Theorem 1: sparse coding of separated prototypes makes the classes (1/No - f(xi))-separated.
- Experiments (section 4). Class-incremental learning with one pass. MNIST-20 (MNIST plus Fashion-MNIST, 20 classes, 10 tasks of 2 classes) with 84 features from a LeNet5 trained on KMNIST, 3200 hidden units. CIFAR-100 (25 tasks of 4 classes) with 512 ResNet18 features, 20000 hidden units (preprint Methods).
- Results (section 4.2). MNIST-20 after 10 classes: FlyModel 0.86 +- 0.0006, BI-R 0.77 +- 0.02, GEM 0.69 +- 0.02, EWC 0.58 +- 0.10, Vanilla 0.19 +- 0.0003. After all 20 classes the FlyModel is at least 0.19 above any other method and 0.11 below the Offline upper bound. Average memory loss: FlyModel 0.07, GEM 0.24, EWC 0.27, BI-R 0.42. On CIFAR-100 the FlyModel is at least 0.15 above the others and 0.13 below Offline.
- Ablations (section 4.3). Sparse versus dense code at the end of MNIST-20 training: 0.64 versus 0.07 average accuracy. Partial freezing versus logistic regression on the sparse code: 0.75 versus 0.54 (MNIST-20) and 0.41 versus 0.21 (CIFAR-100).
- Perceptron variants (section 4.4, Fig. 4). Learning on every example (not only on mistakes) helps; decreasing the weights of the wrongly predicted class hurts, because shared KCs get "hijacked" by the most recent class.
- Stated limits (section 5). Only simple two-layer architectures; representation learning is left to a pretrained network. Mushroom-body features left out: multiple MBONs per behaviour with different learning rates, extinction and reversal learning, DPM-dependent replay, feedback from the MB to the input layer. The preprint (page 5) also lists KC-KC and DAN-MBON recurrence, the multi-layer MBON network, and that each MBON contacts fewer than half of the KCs.

### Mine
- This is the cleanest statement of the "MBON as readout" half of the circuit. It does not touch sequences or language. Its relevance to a language model on FlyWire is the learning rule: a dopamine-gated, compartment-local, Hebbian update of KC-to-MBON weights, applied on every example and only to the target output.
- A next-token language task is a classification over a large vocabulary, learned online from a stream in which classes recur at very different rates. That is not the class-incremental setting tested here, so the forgetting results do not transfer directly. What does transfer is the ablation: sparse expanded codes plus target-only updates beat dense codes and beat logistic regression on the same code in a one-pass setting (my inference about relevance).
- The FlyWire MBON count is small (96 in our data), far fewer than a vocabulary. A FlyModel-style readout of characters or words would need either a small alphabet or an added output layer that is not in the connectome.
---

## 5. Whole MaleCNS connectome trained on grounded relational language (Cho, Kang, Kim)

### Reference
Joonghui Cho, Minchan Kang, Daeshik Kim. 2026. "A Drosophila Whole-Connectome Network Can Learn Human-Designed Cognitive Tasks." arXiv:2610.10014 (v1, 7 Oct 2026), cs.LG. KAIST. Preprint; no venue given. Code: github.com/joonghui0926/drosophila-connectome-cognitive-tasks.

Not in the candidate list. Found by search. It is a whole-connectome training paper, the category the lead already covers, but it is the only peer work I found that trains a fly connectome on a language task, so I read it in full.

### Read
Full text, all sections (14 pages): main text sections 1 to 7, limitations, appendices A to F including Tables 2 to 14. Figures 1 to 4 are images; I read captions and text numbers.

### Paper says
- Substrate (section 3.2, appendix A, Table 2). MaleCNS v1.0 (adult male CNS, Berg et al. 2026), not FlyWire. 166,700 nodes, 25,582,938 directed edges, 124,177,617 synaptic contacts, no synapse-count threshold. Synapse counts set only which edges exist; weights are learned.
- Dynamics (eq. 1). Leaky bounded rate recurrence h(t+1) = (1 - alpha) h(t) + alpha tanh(u(t) + W h(t)), with alpha = 0.5 (appendix B.2, B.5). Each edge weight is theta_e / sqrt(in-degree of target). theta (one scalar per edge, initialised N(0, 1)) is the only trained tensor. Input maps, readouts and codebooks are fixed. Synaptic signs and neurotransmitter identities are not used (Limitations).
- Language task (section 3.3, appendix B.3 to B.5, Tables 3 to 6). Scenes of one or two leg events: 6 leg locations x 4 signal kinds = 24 channels, each driving a disjoint group of annotated leg sensory neurons (2,837 neurons total: tactile bristles, gustatory bristles, chordotonal organs, campaniform sensilla). Answers in controlled English from a 100-word lexicon plus 3 punctuation marks and 6 control symbols (109 symbols).
- Word encoding (section 3.3, appendix B.5). Each symbol gets a fixed orthonormal 128-dimensional code. Each code dimension drives 8 token-input nodes; 8 output nodes per code dimension are read out. The readout is the mean of each output group, normalised, multiplied by the fixed output codebook, divided by temperature 0.1 (eq. 3). Each symbol gets four recurrent steps with a one-step input pulse. Each sensory event gets eight steps.
- Objective (section 3.3). Teacher-forced next-symbol cross-entropy on answers. Controlled text records give next-symbol training without sensory input. Training mixture after a report-only warm-up: 60% reports, 20% question answering, 20% text, by tokens. Budget 4 million tokens per run. AdamW, learning rate 1e-3, global batch 192 (appendix B.5).
- Generalisation split (section 3.3, appendix B.4). The 276 unordered channel pairs are split into 228 train, 24 validation and 24 test pairs before text is rendered.
- Primary metric (section 3.4, appendix C.1). For 192 held-out two-event groups, the original scene and its order reversal are scored against both descriptions. A group counts only if both matched log-probabilities beat both mismatched ones. Chance is 1/6 = 16.67%.
- Results (section 4.2, Table 1, Table 9). Mean over four input-output placements: anatomical 61.59%, degree-preserving rewires 44.17%, difference 17.42 percentage points, 95% crossed bootstrap interval [11.39, 24.90]. At the canonical placement the anatomical graph scores 71.35% against 20 rewires averaging 46.56% (range 36.98% to 58.85%) (section 4.2, Table 10).
- Controls (section 4.3, Tables 12 to 14). Shuffling the sensory input drops the anatomical score from 60.94% to 19.27%. Models trained with no sensory input score 0%. A parameter-matched dense recurrent net (5,058 units) scores 8.72%. On single-factor counterfactuals the anatomical graph gets 34.11% versus 8.66% for rewires; speed is near zero (4.17%), duration 59.38%, strength 46.35%, order 26.56% (Table 13).
- Addition (section 4.1, Table 8). Held-out bounded addition (a + b at most 100): anatomical 92.77% mean over four runs, rewires 67.93%; one anatomical run reached only 78.79%.
- Structure (section 4.2, Table 7). The anatomical graph has 29.893% reciprocal edges versus about 0.517% in rewires, and longer sensory-to-output paths (2.552 versus 1.378 steps).
- Stated limits (Limitations). One graph and two synthetic tasks. The compact vocabulary and controlled grammar "leave open scaling to natural language". No signs, transmitter identities, delays, cell dynamics or biological plasticity.
- Related work they cite (section 2): Yu et al. 2026 (larval connectome as reservoir, image classification and chess), Jin et al. 2026 (FlyWire-scale locomotion controller, arXiv:2602.17997), Wang and Chen 2026 (FLYNN, robot navigation), Dhiman 2026 (degree-preserving nulls remove much of an apparent advantage in a fly visual model, arXiv:2604.04033), McAllister et al. 2026 (fly subgraph reservoirs). I did not read these.

### Mine
- This is the closest published analogue to the project's setup: a whole fly connectome as a leaky tanh rate network, one learned scalar per edge, next-symbol cross-entropy on text. It works only on a tiny controlled language with 109 symbols and a 4-million-token budget. It is not evidence that the connectome can model natural language.
- Its task is grounded. Text alone does not drive the result: removing the sensory stream drops the score to 0%. The model enters through real sensory neurons and has to describe what came through them. For our olfactory step, the same design fits naturally: drive ORNs with odor patterns and read the response at MBONs or LH neurons.
- Encoding detail to copy: each symbol is spread over 8 nodes per code dimension and held for four recurrent steps, and each event for eight steps. The fly needs several recurrent steps per input before the readout sees it, which matches the timing questions the project already has.
- The rewire control is the right control. The paper finds that the anatomy helps, but Dhiman 2026 (cited, not read) reports that such advantages can vanish against stronger nulls. Our olfactory model should include degree-preserving rewires of the PN-to-KC and KC-to-MBON blocks.
- It ignores synaptic sign. Our W.npz is signed. Whether signs help or hurt trainability is a question this paper does not answer.
---

## 6. Odor transitions and MBON responses (Modi, Rajagopalan, Rouault, Aso, Turner)

### Reference
Mehrab N. Modi, Adithya E. Rajagopalan, Hervé Rouault, Yoshinori Aso, Glenn C. Turner. 2023. "Flexible specificity of memory in Drosophila depends on a comparison between choices." eLife 12: e80923. DOI 10.7554/eLife.80923. PMCID PMC10332810.

Found by search (sequence and timing in the mushroom body).

### Read
Full text, all sections, from the Europe PMC full-text XML (tags stripped): abstract, introduction, results, discussion, methods, figure and figure-supplement legends. Figures themselves are images and were not seen; I used the legends and text.

### Paper says
- Question (Introduction). How can one memory support both fine discrimination (A versus similar A') and generalisation (A' versus dissimilar B)? Odors: pentyl acetate and butyl acetate (similar, overlapping KC patterns) and ethyl lactate (dissimilar) (Results, first section; Fig. 1A).
- Behaviour (Fig. 1). Optogenetic punishment through the DAN PPL1-gamma2alpha'1 supports both hard discrimination and generalisation. Through PPL1-alpha3 it supports generalisation and easy discrimination but is poor at hard discrimination (Fig. 1D, p = 0.007, n = 12). Dopamine rescued only in PPL1-gamma2alpha'1 is enough for hard discrimination (Fig. 1I, p = 0.04, n = 8).
- KC codes (Fig. 2). Single-cell responses to the two similar odors correlate strongly (gamma KCs r = 0.74, alpha'/beta' r = 0.76, alpha/beta r = 0.63), and not for dissimilar odors (r near 0). Logistic-regression decoders read the similar odors from KC population activity as accurately as the dissimilar one, in all three KC subtypes (Fig. 2E).
- MBON after learning, single pulses (Fig. 3). After pairing A with reinforcement, MBON-gamma2alpha'1 responses to both A and A' are strongly depressed and not different from each other (p = 0.77, n = 11 flies). Responses to B are unchanged.
- MBON after learning, transitions (Fig. 4). When A is followed directly by A' (as at an odor boundary in the arena), the A' response is not depressed (p = 0.376, n = 13), while A after A' is depressed (p < 0.001). So the same odor gives a different MBON response depending on what came just before. MBON-alpha3 shows no such effect (Fig. 4E, F).
- Not in the KCs (Fig. 5). KC responses to an odor alone and as the second odor of a transition are coarsely similar. A linear readout of KC activity trained on single pulses, as the fly is trained, does not reproduce the transition effect (Fig. 5B). Trained on transitions, it can (Fig. 5C). The authors conclude the effect arises at or downstream of the KC-to-MBON synapses.
- Behaviour with sequences in time (Fig. 6). Flies move upwind more during A' when it directly follows A than in the reverse order (p = 0.004, n = 12). With a 25 s clean-air gap between the odors the order effect disappears (p = 0.85). The effect is larger than a linear sum of the offset and onset responses (Fig. 6, figure supplement 1G).
- Anatomy numbers (Discussion, citing Clements et al. 2020 and Li et al. 2020, hemibrain, per hemisphere). MBON-gamma2alpha'1 gets 2,959 synapses from 336 alpha'/beta' KCs and 3,773 synapses from 683 gamma KCs. MBON-alpha3 gets 11,360 synapses from 888 alpha/beta KCs.
- Proposed mechanisms (Discussion). (1) A downstream neuron that gets a real-time and a delayed copy of the MBON signal and feeds back positively, like delay lines; they say both motifs exist in the connectome. (2) KC odor-offset responses that are potentiated by reinforcement timing. (3) Training-reduced APL inhibition, with strong offset inhibition in alpha'/beta' KCs.
- Prior history effects they cite (Discussion). In rodent olfactory bulb, responses to odor sequences are linear sums. In locust KCs, transitions change representations nonlinearly. In Drosophila PNs, transitions change representations and innate preference (Badel et al. 2016).
- Methods detail of use to modellers (Methods, KC population decoders). Decoder weights were initialised from EM connectome KC-to-MBON synapse counts (Clements et al. 2020), taken as linear in weight and normalised to the maximum.

### Mine
- Real biology says the MBON readout is history dependent on the time scale of seconds, and that the KC layer alone does not carry the order information. A feedforward PN-KC-MBON model with a static readout would miss this. For our model, a test of order sensitivity at MBONs (A then A' versus A' then A) is a cheap biological check of whether the recurrent wiring downstream of KCs does anything.
- For language this is the only direct evidence I found that the mushroom body output carries information about stimulus order. It is a two-element sequence over seconds, not a long sequence. It supports the idea that sequence information, if present, comes from recurrence around the MBONs (MBON-MBON, MBON-DAN feedback, APL) rather than from KCs (my inference).
- The decoder initialisation from synapse counts is a precedent for using connectome counts as initial KC-to-MBON weights.
---

## 7. Timing-dependent bidirectional KC-to-MBON plasticity (Handler et al.)

### Reference
Annie Handler, Thomas G. W. Graham, Raphael Cohn, Ianessa Morantte, Andrew F. Siliciano, Jianzhi Zeng, Yulong Li, Vanessa Ruta. 2019. "Distinct dopamine receptor pathways underlie the temporal sensitivity of associative learning." Cell 178(1): 60-75. DOI 10.1016/j.cell.2019.05.040. PMCID PMC9012144 (author manuscript).

Found by search (timing in the mushroom body). Europe PMC full text returned HTTP 500 twice; I got the author manuscript XML through the PMC OAI interface.

### Read
Full text, in part. Read: summary, introduction, all results sections, discussion, all main and supplementary figure legends, and the methods on functional imaging, KC and DAN stimulation, second-messenger imaging and the chamber assay. Not read: fly genotype lists, closed-loop rig construction, immunohistochemistry and qRT-PCR methods. Figures not seen.

### Paper says
- Behaviour (Results, Fig. 1). One forward pairing (odor before optogenetic activation of punishment DANs, PPL) reduces upwind tracking of apple cider vinegar. One backward pairing (odor after the DANs) reverses it at once. Alternating the two for 50 trials gives a saw-tooth in odor attraction (Fig. 1D, F). The same holds with reward DANs (PAM) with opposite signs (Fig. 1E, G).
- Timing window (Fig. 2). Shifting odor-DAN timing by a few hundred milliseconds switches avoidance to attraction (Fig. 2A, B). In brain explants (KCs driven by acetylcholine iontophoresis, PAM DANs by ATP on P2X2), the gamma4 KC-to-MBON signal is potentiated when DAN activation precedes KC activation and depressed when it is simultaneous or after. Significant changes at ISI = -1.2 s, 0 s and 0.5 s; at 6 s there is minimal plasticity (Fig. 2D, E; ISI defined as DAN onset minus KC onset, Methods). The discussion summarises this as a shift of under 1 s switching memory valence.
- Several odors at once (Fig. 3). With one 1 s DAN pulse between two odors, the odor before is learned one way and the odor after the other way, both behaviourally and in gamma4 MBON responses. Swapping the order reverses both.
- Neural-behavioural link (Fig. 4). In a closed-loop walking assay with two-photon imaging, trial-by-trial changes in gamma4 MBON odor responses correlate with changes in upwind displacement (Fig. 4F).
- Mechanism (Figs. 5, 6). Dopamine release does not differ between forward and backward pairing. cAMP (through DopR1 and Gas) is produced in all pairings, maximal at synchrony, so it detects coincidence but not order. ER calcium release (through DopR2 and Gaq) occurs only in backward pairing. A linear difference of the normalised cAMP and ER calcium signals reproduces the biphasic plasticity curve (Fig. 5F). DopR1 mutants lose the depression; DopR2 mutants lose the potentiation, and both lose behavioural flexibility (Fig. 6, Fig. 7).
- Compartments (Results, Fig. S3, S6). The same bidirectional, timing-dependent rule is seen in gamma2, gamma4 and gamma5. Dopamine, cAMP and ER calcium are compartmentalised along KC axons.
- Their interpretation (Discussion). Order detection sits in the dopamine receptor cascades in KC axons, on the time scale of about a second, not the millisecond scale of spike-timing-dependent plasticity.

### Mine
- For a rate model on FlyWire, this gives a concrete learning rule for KC-to-MBON weights: the sign of the change depends on whether the DAN signal comes after the KC activity (depression) or before it (potentiation), within about 1 s. It is a two-factor rule with an order-sensitive kernel, not plain Hebbian learning.
- This is sequence sensitivity of the plasticity rule, not of the activity. The mushroom body can learn "odor then reward" differently from "reward then odor". For language, this is a mechanism for learning which token predicts which outcome in time, but only between a cue and a reinforcement, not between arbitrary tokens (my inference).
- If the project uses backpropagation, this rule is not needed. If the olfactory model is meant to learn like the fly, a dopamine-gated rule with this timing kernel is the documented biology.
---

## 8. Fruit Fly Algorithm for distributional semantics (Preissner and Herbelot, two papers)

### Reference
(a) Simon Preissner, Aurélie Herbelot. 2019. "To be Fair: a Case for Cognitively-Inspired Models of Meaning." Proceedings of the Sixth Italian Conference on Computational Linguistics (CLiC-it 2019), Bari, CEUR Workshop Proceedings, pages 325-331. ACL Anthology 2019.clicit-1.49.
(b) Simon Preissner, Aurélie Herbelot. 2020. "Biodiversity in NLP: modelling lexical meaning with the Fruit Fly Algorithm." Italian Journal of Computational Linguistics (IJCoL) 6(1): 11-28. DOI 10.4000/ijcol.609.

For (a), the place (Bari) and the page range come from the search result for the ACL Anthology listing; the PDF itself does not print them. The DOI for (b) is printed on its cover page.

Found as reference [37] in FlyVec (Liang et al. 2021), which discusses it in its appendix A. (b) is the extended journal version of (a). Code: github.com/SimonPreissner/semantic-fruitfly.

### Read
Both full texts, all sections: (a) 7 pages from the ACL Anthology PDF; (b) 19 pages from the OpenEdition PDF. Figures (learning curves) are images; I used the text numbers.

### Paper says
- Architecture (b section 5.1; a section 4). Dasgupta-style random two-layer hash. The PN layer has one node per context word; a target word is its vector of co-occurrence counts with those contexts, passed through ln. The PN layer grows as new context words appear. The KC layer has fixed size n; each KC samples c PNs uniformly without replacement; KC activation is the plain sum. A winner-take-all keeps the top fraction h of KCs as the word's binary code. No learned weights in the raw version.
- Encoding (b section 4). ukWaC subset of 87.8M words; context windows of plus or minus 2 and plus or minus 5 words; 10k most frequent words. This is a bag of co-occurrence counts; word order is not used.
- Best configuration (b section 6). f = ln, m starting at 50 and growing to 10k, n = 40000, c = 20, h = 0.08. The grid search found the expansion factor n/m "minimally important" (b footnote 4; a section 5).
- Evaluation: MEN similarity, Spearman rho (b section 7). Window plus or minus 5: raw counts 0.245, raw FFA 0.345, FFA with adaptation (t = 5) 0.454, word2vec 0.600. Window plus or minus 2: FFA 0.310, counts 0.210, word2vec 0.555. The FFA matches word2vec only at very small corpus sizes; the raw FFA falls behind after about 5M words (b) or about 10M words (a).
- Discrepancy between the versions. For window plus or minus 5, (a) section 5 gives raw counts rho = 0.100 and an FFA gain of +0.245; (b) section 7 gives raw counts rho = 0.245 and a gain of +0.100. The FFA value 0.345 is the same in both. I cannot tell which baseline is correct.
- With part-of-speech filtering of the input (nouns, verbs, adjectives only, m = 4000, n = 16000), the raw FFA reaches rho about 0.51 (b section 8; a section 6).
- Adaptation extension (b section 5.2). Every 5M tokens, find KCs whose firing frequency diverges from h (KL divergence above mean plus one SD), and delete connections from PNs that are over-connected to those KCs. Stop words are the most affected PNs; "and" lost 81 connections, "the" 80 (b Table 1). They state the mechanism is cognitively motivated but implemented with ordinary statistics.
- Interpretability (b section 8, Table 2). Each KC can be labelled by the context words that feed it, so a word's code can be traced back to its characteristic contexts.
- Stated limits (b section 9). Performance is below the state of the art; the minimal FFA "is insufficient to reach ideal performance in lexical acquisition".

### Mine
- This is the random-projection, expansion-plus-WTA version of the fly for words, the regime closest to a fixed FlyWire PN-to-KC matrix. It gives MEN rho of about 0.35 raw and about 0.45 with a frequency correction, against 0.60 for word2vec on the same 88M words.
- The single biggest problem they found is word frequency: a few very frequent context words dominate KC activity and make some KCs fire for everything. In the fly the antennal lobe normalises input (the authors note the fly has only about 50 receptor types). For a language model on FlyWire, the input stage must equalise token frequencies before the PN-to-KC expansion, or the KC code will be dominated by stop words and punctuation (inference supported by their Table 1 and the POS-filtering result).
- Their finding that the expansion ratio hardly matters (for this task) is worth testing on the real wiring rather than assuming expansion is what helps.

---

## 9. Fruit Fly Algorithm for document hashing (Ceron, Truong, Herbelot 2022)

### Reference
Tanise Ceron, Nhut Truong, Aurélie Herbelot. 2022. "Algorithmic Diversity and Tiny Models: Comparing Binary Networks and the Fruit Fly Algorithm on Document Representation Tasks." Proceedings of the Third Workshop on Simple and Efficient Natural Language Processing (SustaiNLP), pages 17-28, December 7, 2022. ACL Anthology 2022.sustainlp-1.4. Code: github.com/minimalparts/SemanticHashingFFA.

### Read
Full text, all sections and appendix A (12 pages, ACL Anthology PDF). The results tables were jumbled in the plain extraction, so I re-extracted pages 6 and 7 with pdftotext -layout and took the numbers from that.

### Paper says
- Task (section 1). Semantic hashing: turn a whole document into a binary code of 32, 64 or 128 bits; evaluate by precision at 100 nearest neighbours (same class) and by logistic-regression classification accuracy on the codes.
- Encoding (section 3.1). SentencePiece tokens, vocabulary of 10,000 word pieces. A document is its normalised token-frequency vector, reweighted by the token's log-probability raised to a power p, then cut to the top t tokens. They chose this over tf-idf so that a new document can be encoded without the whole collection. No word order.
- Architecture (section 4.2). The PN layer is the 10,000-dimensional document vector. Each KC sums a fixed small number of randomly chosen PNs; winner-take-all keeps the top KCs. No trained weights; only hyperparameters are tuned. For each setting they build 10 random flies and keep the best on the training set (section 6).
- The task forces compression, not expansion: 10,000 inputs to at most 128 bits (section 5). They note the real fly expands 50 PNs to 2000 KCs, a factor of 40, and treat the reversed ratio as the reason the raw FFA does poorly (section 7.1).
- Variants (section 6). Raw FFA; PCA+FFA (PCA on the input first, then the fly); FFA+PCA (PCA on the KC layer before winner-take-all). Baselines: a binary neural network (BNN, supervised, one hidden layer) and plain random-projection LSH.
- Numbers at 128 bits, from the layout tables (precision at 100 / accuracy):
  - 20news (Table 2): BNN 0.32 / 0.54; raw FFA 0.27 / 0.48; PCA+FFA 0.39 / 0.61.
  - Agnews (Table 3): BNN 0.80 / 0.86; raw FFA 0.67 / 0.45; PCA+FFA 0.72 / 0.84.
  - Reuters (Table 4): BNN 0.70 / 0.99; raw FFA 0.49 / 0.50; PCA+FFA 0.66 / 0.68.
  - TMC (Table 5): BNN 0.59 / 0.91; raw FFA 0.43 / 0.14; PCA+FFA 0.64 / 0.25.
  - Wiki (Table 6): BNN 0.69 / 0.85; raw FFA 0.27 / 0.54; PCA+FFA 0.68 / 0.86.
  - WoS (Table 7): BNN 0.22 / 0.58; raw FFA 0.26 / 0.50; PCA+FFA 0.40 / 0.71.
- Larger KC layer (section 8.1, Table 8). Letting the KC layer grow to 15,000 did not reliably raise precision. Classification rose, but with projection sizes of 2 inputs per KC, which they read as the code reverting to single words.
- Energy (Table 9, section 8.2). One run of the fly costs 7 to 81 minutes of a 40 W bulb; BERT fine-tuning costs 7 to 247 times the average of the small models.
- Stated limits (sections 8, 9). Classification and retrieval scores do not track each other; which method wins depends on the dataset; PCA preprocessing is costly on large data.

### Mine
- This is a text application with a random fly, but the dimensionality runs the wrong way for the fly (compression), so it says little about an expansion-based FlyWire model. Its useful lesson is the same as Preissner and Herbelot's: the input needs frequency reweighting (here log-probability to the power p, best p = 4 for the fly, appendix A.2) and a decorrelating step (PCA) before the random projection helps. In the fly, that role would fall to the antennal lobe (inference).

---

## 10. Order decoding by slow lateral excitation between Kenyon cells (Nowotny, Rabinovich, Huerta, Abarbanel 2003)

### Reference
Thomas Nowotny, Mikhail I. Rabinovich, Ramón Huerta, Henry D. I. Abarbanel. 2003. "Decoding temporal information through slow lateral excitation in the olfactory system of insects." Journal of Computational Neuroscience 15(2): 271-281. (Volume and pages from the DBLP record found by search; the preprint itself carries no journal details.)

### Read
Full text of the author's preprint (13 pages, users.sussex.ac.uk/~tn41/papers/mushroom.pdf): all sections, appendix A (model equations) and appendix B (connectivity analysis). Figures 3 to 6 are images; I used their captions. I did not see the published journal version.

### Paper says
- Question (section 1). In the locust, the antennal lobe produces a sequence of PN groups over time. Periodic global inhibition from lateral horn interneurons resets KCs every 50 ms, cutting this into snapshots. KCs have local axo-axonal connections, suspected excitatory, whose role was unknown. The hypothesis: if this lateral excitation is slower than one 50 ms cycle, it can carry information from one snapshot into the next and so encode order.
- Mechanism (section 3, Figure 1). A KC that fires raises the excitability of its lattice neighbours for the next cycle. Which neighbour then fires depends on which PN group is active next. So the set of active KCs depends on both identity and order of PN groups. No specific PN-to-KC wiring is needed.
- Model (section 4, Figure 2, appendix A). 158 x 316, about 50,000 leaky integrate-and-fire KCs on a hexagonal lattice; 830 Hodgkin-Huxley PNs; one inhibitory LHI neuron. Each PN connects to each KC with probability 600/50000. Groups of 30 PNs fire together every 50 ms; the active group switches every 250 ms. PN-to-KC synapses have time constant 1 ms (coincidence detection) with mean strength 0.16 µS and Gaussian jitter of SD 0.02 µS. Lateral KC-KC synapses have time constant 30 ms or 40 ms and strength 1.8 to 2.7 µS.
- Result (section 5, Figures 3 to 5). The sequences A then B then C, A then C then B, and B then A then C give different KC activity maps, while PN average activity is identical. With tau 40 ms and strength 2.5 µS, 544 KCs are active over 1000 ms, each firing about 1.2 spikes. With 2.7 µS, 3084 KCs are active. Forced propagating waves set in near 2.1 µS (tau 30 ms) and 2.6 µS (tau 40 ms). The normalised difference between sequences peaks near 2.75 µS (tau 40 ms), already inside the wave regime, which the authors note may conflict with sparse coding.
- Sequences that differ only in their last two groups are about as distinguishable as those that differ in the first group (section 5).
- Stated limits and predictions (section 6). No learning in the model; input is idealised synchronous groups, not a realistic antennal lobe model. Predictions: KC-KC EPSPs should outlast one inhibition cycle; downstream readers would need long integration windows.

### Mine
- This is the one mechanism I found in which the Kenyon cell layer itself carries order. It needs recurrent KC-KC excitation slower than the global inhibition cycle. In a rate network on FlyWire, the analogue would be KC-to-KC edges with a time constant longer than the APL feedback loop (inference). My own count in the local data (data/W.npz, rows postsynaptic, read only; not from the paper): among the 5,177 Kenyon cells there are 293,762 KC-to-KC pairs carrying 379,338 synapses, all labelled cholinergic, so excitatory in our sign convention. Only 2,133 of those pairs (12,157 synapses) have at least 5 synapses. So the 5-synapse cutoff used by the language model removes about 97% of KC-KC synapses, and the surviving KC-KC input is 2.6% of all KC input synapses at that cutoff; 1,297 KCs keep any KC input, with a median of 1 KC partner. If KC-KC excitation matters for order, the cutoff deletes most of it (inference).
- It is a locust model with an assumed lattice; the paper says the lattice neighbourhood does not match the visible spatial layout of KCs. The Drosophila evidence I read (Modi et al. 2023, entry 6) points instead to order effects at the MBON level. The two are not exclusive.

---

## Search log

Web searches (WebSearch, mode "standard"), as typed, in order:

1. "Can a fruit fly learn word embeddings?" ICLR 2021 Liang Ryali Hoover Grinberg Navlakha Zaki Krotov. Found FlyVec (arXiv:2101.06887).
2. "Bio-Inspired Hashing for Unsupervised Similarity Search" Ryali Hopfield Grinberg Krotov ICML 2020. Found BioHash (arXiv:2001.04907).
3. Shen Dasgupta Navlakha 2023 PNAS "Algorithmic insights on continual learning from fruit flies". Found the preprint (arXiv:2107.07617) and showed the published paper is in Neural Computation, not PNAS.
4. Sharma Navlakha "Improving Similarity Search with High-dimensional Locality-sensitive Hashing" arXiv 1812.01844 DenseFly. Found DenseFly.
5. fruit fly mushroom body model text classification natural language. Nothing new: only FlyVec and press coverage of it.
6. Drosophila connectome language model next token prediction FlyWire. Found arXiv:2610.10014 (Cho et al.), the FLM GitHub project, the fly-hf Hugging Face project, and a satirical page (ignored).
7. mushroom body odor sequence learning temporal order Kenyon cells Drosophila. Found Modi et al. 2023, Handler et al. 2019, a moth study (PMC3124899) and a 2024 review by Parnas and colleagues.
8. "A Drosophila Whole-Connectome Network Can Learn Human-Designed Cognitive Tasks" arXiv. Confirmed Cho et al.; also surfaced Biological Processing Units (arXiv:2507.10951) and arXiv:2610.10023.
9. insect mushroom body spiking model sequence learning spatio-temporal Arena Patanè. Found Arena et al. 2012 and 2013, Zhu et al. 2023, Ardin et al. 2016, and a 2024 paper by Jürgensen and colleagues.
10. Handler Distinct dopamine receptor pathways underlie the temporal sensitivity of associative learning Cell 2019. Confirmed Handler et al. 2019 (PMC9012144).
11. Preissner Herbelot "To be fair: a case for cognitively-inspired models of meaning" CLiC-it 2019 fruit fly. Found the CLiC-it paper and the IJCoL 2020 version.
12. fruit fly algorithm distributional semantics Herbelot "fruit fly" word vectors incremental. Confirmed the IJCoL paper; also found Herbelot and Baroni 2017 (not fly-related).
13. fruit fly inspired hashing text documents sentence embeddings retrieval FlyHash NLP. Found Ceron, Truong and Herbelot 2022 (SustaiNLP); the rest were already known.
14. Zhu Mangan Webb spatio-temporal memory navigation mushroom body model sequence. Found Zhu, Mangan and Webb 2020 (Living Machines) and 2023 (Science Robotics), plus Ardin et al. 2016. Visual route memory, not text; not read.
15. mushroom body model sequence recognition recurrent Kenyon cell temporal integration computational. Found the Nowotny et al. 2003 preprint, a 2015 PLoS Computational Biology model of odor decoding (PMC4599861), and reviews. Only Nowotny et al. was read.
16. Nowotny "Decoding temporal information through slow lateral excitation in the olfactory system of insects". Confirmed authors and venue (J Comput Neurosci 15(2): 271-281, per DBLP).

Europe PMC REST lookups (not web searches):
- search?query=DOI:10.7554/eLife.80923 gave PMC10332810 (Modi et al.).
- search?query=PMCID:PMC9012144 confirmed the Handler et al. metadata.
- fullTextXML for PMC10332810 worked. fullTextXML for PMC9012144 returned HTTP 500 twice, so the text came from the PMC OAI service instead.

Clusters not searched: language or sequence models in other insect brain areas (central complex, lateral horn); hippocampus-style sequence models that cite the mushroom body; reservoir computing on connectomes other than the informal fly-hf project.

---

## Candidates not read, and why

Whole-connectome training on non-biological tasks. The task said to note these briefly, because the lead already has notes on them. I found them through Cho et al. and search 8:
- Yu et al., "Biological Processing Units", arXiv:2507.10951 (listed as AGI 2025 by Cho et al.). Not read.
- Jin et al., FlyGM, arXiv:2602.17997. Not read.
- Wang and Chen, FLYNN, arXiv:2607.00025. Not read.
- Dhiman, arXiv:2604.04033. Not read.
- McAllister et al. 2026, bioRxiv. Not read.
- arXiv:2610.10023, a fly visual-system connectome paper. Not read.

Informal projects (not papers):
- FLM, github.com/nftechie/flm. A search snippet describes it as a frozen LFM2.5-1.2B language model with a MaleCNS readout. README not read.
- fly-hf on Hugging Face, described in search results as a connectome echo-state reservoir. Not read.

Mushroom-body sequence or navigation models, out of the text focus or found late:
- Arena, Patanè, Termini 2012, "Learning expectation in insects: A recurrent spiking neural model for spatio-temporal representation". Not read; I did not check open access.
- Arena et al. 2013, mushroom-body delayed match-to-sample. Not read.
- Ardin, Peng, Mangan, Lagogiannis, Webb 2016, PLoS Computational Biology, ant route memory with a mushroom-body model. Not read; visual, not sequence order.
- Zhu, Mangan, Webb 2020 (Living Machines) and 2023 (Science Robotics, doi 10.1126/scirobotics.adg3679). These store route sequences via KC-KC connections. Not read; found late, and visual input.
- The 2015 PLoS Computational Biology sequential odor decoding model (PMC4599861). Not read; found late, and an antennal-lobe decoding model.
- The moth study PMC3124899 and the 2024 Parnas review. Not read; the Drosophila primary papers (Modi, Handler) were preferred.
- Jürgensen et al. 2024 (found by search 9). Not read; not checked for topic.

Related learning or hashing work, not text-specific:
- Bricken et al. 2023, "Sparse distributed memory is a continual learner", arXiv:2303.11934. Not read; it is about continual learning, not language.
- Dasgupta, Stevens, Navlakha 2017 Science (FlyHash) and Dasgupta et al. 2018 PNAS (novelty detection). Not read; core biology-inspired hashing, probably covered by other clusters. All the text papers above build on the 2017 paper.
- Krotov and Hopfield 2019 PNAS (the learning rule behind BioHash and FlyVec). Not read; known only through BioHash and FlyVec.
- Herbelot and Baroni 2017, "High-risk learning", arXiv:1707.06556. Not read; not a fly model.
- The FlyModel variant attributed to Robinson et al. 2023. Not read; not confirmed by search.
