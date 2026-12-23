# Prior-art note: connectome-constrained networks trained on language, arithmetic and code

Prepared 23 December 2026 for the authors of the report.

## How to read this note

- Basis. This note uses only the reading entries and verifier verdicts collected for it. One reviewer read each source and a second reviewer (the verifier) checked it. Where the verifier corrected a claim, this note uses the correction. Where the verifier could not confirm a claim, the claim is dropped or flagged.
- Labels. "Computed" marks a number from our own analysis of the data files, not from a publication. "Inferred" marks a conclusion that the source does not state. "Self-report" marks a GitHub repository, Hugging Face card or web page that has not been peer reviewed. Self-report numbers were checked against the project's own text (and code, where noted). Nobody reran the experiments.
- Peer review. None of the works below that train a connectome-based network on language, arithmetic or code is peer reviewed. The closest one (Cho et al.) is an arXiv preprint. All the others are self-reports (inferred from the entries).

Our experiment, for reference. FlyWire v783 adult fly brain; neuron pairs with at least 5 synapses kept (about 2.7 million); signs fixed from the predicted transmitter (GABA and glutamate inhibitory, all others excitatory). Trained by BPTT: all connection strengths, per-neuron bias and leak, an input embedding into ORNs and a linear readout from DNs. Task: one character-level model of a mixture of TinyStories, arithmetic, short Python functions and small logic puzzles. Controls: frozen reservoir (readout only), degree-preserving shuffle, GRU of similar parameter count.

Abbreviations. ACh: acetylcholine. ALPN: antennal lobe projection neuron. BPB: bits per byte. BPC: bits per character. BPE: byte-pair encoding, a subword tokenizer. BPTT: backpropagation through time. CI: confidence interval. CNS: central nervous system. DN: descending neuron. DP: degree-preserving. EM: electron microscopy. ER: Erdos-Renyi random graph. ESN: echo state network, a fixed recurrent network with a trained readout. FAFB: Full Adult Fly Brain, the EM volume behind FlyWire. GABA: gamma-aminobutyric acid. Glu: glutamate. GRU: gated recurrent unit. HF: Hugging Face. KC: Kenyon cell. LIF: leaky integrate-and-fire. LLM: large language model. MaleCNS: the Janelia male fly central nervous system connectome, v1.0. MBON: mushroom body output neuron. MLP: multilayer perceptron. NT: neurotransmitter. ORN: olfactory receptor neuron. pp: percentage points. RNN: recurrent neural network. WS: Watts-Strogatz small-world graph. 5-HT: serotonin. DA: dopamine. OA: octopamine.

## 1. Closest prior work

### 1.1 Connectome networks whose connection strengths are trained, on language or arithmetic

| Work | Wiring | What is trained | Tasks | Controls | Real vs shuffled result | What was read |
|---|---|---|---|---|---|---|
| Cho, Kang, Kim 2026, arXiv:2610.10014 (preprint, no venue) | MaleCNS v1.0, whole CNS of one male fly: 166,700 nodes, 25,582,938 directed edges, no synapse threshold. No transmitter signs. Leaky tanh rate units. | Only one scalar per edge (initialised N(0,1), sign free). Input maps, readout and word codebooks fixed; no per-neuron bias; the readout has no learned weight. | Two separate models. Bounded addition (a+b at most 100, 101-way classification). Grounded relational language: 109 word-level symbols; leg sensory events drive 24 afferent channels; words enter as fixed codes on sampled nodes; scored by teacher-forced forced choice, chance 1/6. No free generation reported (inferred). | Directed DP rewires (double-edge swaps); parameter-matched dense RNN (language only); sensory shuffle; training without sensory input. No frozen reservoir, no GRU, LSTM or Transformer. | Real wins. Addition 92.77% (4 runs) vs 67.93% (8 fits on 3 rewires). Language 61.59% vs 44.17% over 4 interfaces (+17.42 pp, 95% CI [11.39, 24.90]); at interface I1, 71.35% vs a 20-rewire mean of 46.56%. Dense RNN 8.72%. Caveats: the gap is largest on I1, the interface chosen during method development (26.43 pp vs 11.59 to 16.28 pp); the I1 anatomical value is one run; rewiring cuts reciprocal edges from 29.89% to about 0.5% and shortens sensory-to-output paths from 2.55 to 1.38 steps. | Full text (PDF, LaTeX source, figures). Repository README, and a code search confirming the edge scalar is the only trained parameter. |
| FlyGPT (QuixiAI), GitHub 2026, self-report | MaleCNS v1.0 central-brain core: 5,000 neurons, 524,324 directed connections. No signs. One extra whole-CNS run: 160,514 neurons, 10,402,842 connections (at least 3 synapses). | Every edge weight (random init, sign free, no synapse-count init), per-neuron bias and leak, input and readout: 578,197 parameters. BPTT, context 64. | Character-level Tiny Shakespeare. | Directed DP scramble with 5 paired seeds and a pre-registered rule (all deltas of one sign and a mean of at least 0.05 nats). Frozen reservoir. GRU, transformer and dense RNN of about 578k parameters (3 seeds). | No detectable wiring effect. Final validation 1.609 (real) vs 1.613 (scrambled) nats/char, per-seed deltas of mixed sign; best-validation deltas all positive but with a mean of +0.004. Best validation: GRU 1.522, transformer 1.548, dense RNN 1.581, real 1.587. Training the edges gains 0.28 nats over the frozen reservoir. Whole CNS 1.596, one seed, no paired null. | README, conclusions.md, scoreboard, part of model.py. Verifier checked a clone equal to the remote. |
| fly-connectome-lm (alexbuildstech), GitHub Sep 2026, self-report | Whole MaleCNS v1.0: 211,577 bodies, 26,028,386 connections. Signed variants treat GABA and histamine as inhibitory and glutamate as excitatory. | Frozen campaign: readout only. Plastic campaign: BPTT on all synapse values, or on a random 20% of them; no sign clamp found (inferred). | Character-level Tiny Shakespeare. | Weight permutation on the real wiring (called "shuffled"; not a topology shuffle); configuration-model random graph with the same per-row counts; bigram; 6.25M-parameter transformer. One seed in the plastic campaign. | Mixed and confounded. Frozen: real 3.644 BPC vs shuffled 3.629 and random 3.546 (transformer 2.266); frozen signed real is worst. Plastic: the matched pair (`fly_rand` vs `rand_rand`) differs by 0.086 BPC on one seed; the headline gap compares unmatched conditions (inferred). Later finding (timing check, docs/prior_timing.json; read again in the code at 184d3a6): activity runs against the synapses, since `scripts/build_adjacency.py` stores A[pre, post] and `kaggle/kaggle_run_plastic.py` multiplies A by the state without transposing it (lines 217-219, 278-279), so each neuron sums its postsynaptic partners' states. | README, experiment.md Sec. 10, parts of the code. |
| nanoFLY / nanofly-decoder-en (igorktech), GitHub and HF 2026, self-report | MaleCNS v1.0 central brain: 49,393 neurons, 9,055,280 signed edges (ACh +1; GABA, Glu and histamine -1; modulatory and unknown dropped). Tokens enter 11,434 sensory-facing neurons; ORNs held out. | Main model: synapses frozen; embedding, input projection, per-neuron gain, leak and bias, readout (16.25M). Variant: synapse strengths also trained (25.30M), initialised at measured values, sign and mask frozen. | TinyStories, BPE vocabulary of 1,024. | DP shuffle keeping signs and Dale's law (frozen only). One seed each. No GRU, no dense baseline, no shuffled-and-trained run. | Small, unreplicated advantage. Validation loss: shuffled frozen 1.979, real frozen 1.933, real trained 1.913. No run converged. | HF card, README, code search. |
| FLM (Kuber Mehta), GitHub and 12-page report, Sep 2026, self-report | MaleCNS v1.0 subset: 1,024 `cb_intrinsic` neurons, 76,130 signed edges. | Positive per-edge gains with the sign fixed from the source transmitter, embedding, time constants, readout: 600,003 parameters. BPTT. | BPE-4096 next-token prediction on WikiText-2 and BabyLM. | 3 rewired graphs keeping degrees and signs, 2 seeds each; GRU (595,408 parameters); transformer (607,468). | No wiring advantage. Measured minus rewired is +0.001559 BPB on average and positive in all six fits (rewired better), but 3 of 6 intervals include zero and the fits share references; the test was an extension run after inspecting test scores. WikiText-2 test BPB: FLM 1.9744, GRU 1.9049, transformer 1.8767. | README sections; report pp. 1-3. |
| FLY AS A LANGUAGE MODEL (leetae9yu), GitHub Sep 2026, self-report | MaleCNS v1.0 subgraphs: 16,384 neurons with 1,187,999 edges (optic-lobe biased), and 5,600 central-brain neurons with 1,187,928 pairs. Random input and readout ports. | Edge weights (magnitudes from log contact counts; signs random and learned without constraint), biases, readout, later the sensory codes. Topology fixed. | Character-level WikiText-2 slice; BPE WikiText-2; BPE TinyStories; bAbI Task 1. | DP rewire that permutes targets and keeps weights in edge order, so weights lose their endpoints; frozen core; n-grams; GRU and transformer (about 2.25M parameters); anatomical vs random ports. | Mixed. Character pilot, 1 seed: 2.8057 vs 2.8253 BPC (trigram 2.8048). TinyStories central brain, 6 seeds of only 1,000 updates: real better in 6 of 6 (median 0.6587 nat/token, sign test p = 0.03125). WikiText BPE perplexity: fly 187.04, GRU 56.53. Anatomical ports (ALPN in, MBON out) worse than random ports. bAbI Task 1 60.2%, with no wiring comparison. | README and CENTRAL_BRAIN_REPLICATION.md; other reports only as summarised in the README. |
| FlyMind (prajak002), GitHub Dec 2026, self-report | MaleCNS v1.0 whole CNS: 166,700 neurons, 6,242,085 connections of at least 5 synapses, Dale signs; input via 18,926 sensory and ascending neurons, readout from 1,314 DNs. The December results use a different model (FlyFormer-S): 64 coarse populations and 521 signed pathways used as a mask on a transformer. | Per-edge strength with sign and existence fixed; also token embedding, attention layers and output head. | Multi-domain next-token prediction (FineWeb, Dolma, PMC, Hindi). | Shuffle keeping degrees, synapse counts and signs (one graph, degenerate after collapse to 64 populations); dense state; transformer. | Null. FineWeb BPB: real 2.108, shuffled 2.114, dense 2.084, plain transformer 2.116. The attention layers outside the connectome do part of the work (inferred). | README. Verifier also read the results report and a specification. |
| flyscope (Immanuel Lam), GitHub 2026, self-report | MaleCNS subgraph of 512 cells, 28,452 connections. | Connection strengths (sign learned), biases, embeddings, readout: 554,788 parameters. | BPE-1024 conversation data. | Row shuffle of the source mask (keeps in-degree only); untuned dense RNN; 3 seeds. | Shuffled better in all 3 seeds: held-out loss 2.8321 vs 2.9166. | README and comparison report. |
| Math-Fly (hughdwill-byte), GitHub Sep 2026, self-report | MaleCNS v1.0 subgraphs of 1,200 or 5,000 neurons, Dale signs, synapse-count magnitudes. | Four modes: ridge readout, digit heads, BPTT on per-edge gains with fixed signs, reinforcement learning. The headline calculator is an MLP decoder on a frozen reservoir. | Single-digit arithmetic, comparison, a calculator. | A same-size random network (apparently synthetic, inferred; no seeds or protocol given). | Real loses: "roughly +16% vs +43% on single-digit addition". The 100% calculator score is training accuracy on the complete tables; held-out 3-digit addition and subtraction reach about 91 to 93%. Short BPTT matches but does not beat the reservoir. | README, GUIDE.md, calc_fly.py. |

### 1.2 Frozen or masked connectomes used for language, arithmetic or symbolic tasks

| Work | Wiring | What is trained | Tasks | Controls | Real vs shuffled result | What was read |
|---|---|---|---|---|---|---|
| Fly Brain LeetCode (pragyaangaur), GitHub Dec 2026, self-report | FlyWire v783: 138,639 neurons, 2.7 million connections of at least 5 synapses, signed by predicted transmitter, rows normalised. Symbols drive groups of 40 among 5,577 non-visual sensory neurons; readout from 1,303 DNs. | Ridge readout only, fitted per problem. Connectome frozen. | 12 scaled-down LeetCode Easy problems. The outputs are answers, not code. | Configuration-model shuffle keeping in- and out-degree, outgoing weights and sign; lookup ceiling; chance. | Shuffled as good or better: real solves 3 of 12; shuffled ties on those 3 and beats real on the other 9. | README, code search. |
| fly-arithmetic (krezio), GitHub Oct 2026, self-report | FlyWire v783 (connectivity file from Shiu et al.), at least 5 synapses; subgraph of 1,997 neurons grown from 341 olfactory projection neurons, 86,137 connections, 35% inhibitory. | Readout only. | Single-digit addition, subtraction, multiplication; XOR. | Random graph with the same neuron and connection counts and the real weights shuffled on (not degree-preserving); 10 seeds. | Random much better on held-out pairs: addition 48 ± 6 vs 98 ± 2%; subtraction 49 ± 7 vs 97 ± 3%; multiplication 22 ± 12 vs 22 ± 13%. XOR has only 4 problems, so its score is not held-out accuracy. The author's interpretation: fly readout neurons sit 2 to 3 synapses from the input, random ones 1. | README, methods and results documents. |
| fly-hf / fly-llm-hf (ngxson), HF Sep 2026, self-report | MaleCNS v1.0 central brain: 49,393 neurons, 9,050,172 signed edges (ACh +1, GABA and Glu -1, others 0). | Synapses frozen. Embedding, input projection, per-neuron gain, recurrent gain, bias, LayerNorm and output head (52.8M parameters, 50.6M of them in the readout). | Next-token prediction on 1,000 TinyStories, BPE-1024. | Permuted wiring with the same in-degrees and weights (one comparison); a DN-only readout variant. | Slight: at 30 epochs, validation 3.84 (real) vs 4.27 (permuted), but training loss 1.02 vs 0.77, so the gap may reflect slower overfitting (inferred). The DN-only readout could not memorise the stories. | Model card, code search. |
| Fly Wordbrain (fernando-neto-ai), GitHub Sep 2026, self-report | Same graph as fly-hf, frozen. | Encoder, per-neuron gains and bias, and a full or low-rank readout (rank 64: 3,956,469 parameters). | Next-token prediction on TinyStories (1,000 and 10,000 stories). | One global permutation of presynaptic indices (keeps in- and out-degree); one seed, one shuffle. | Real better by a negligible amount: cross-entropy 2.9493 vs 2.9593 (+0.0100 nats, CI [+0.0026, +0.0175]), inside a pre-declared ±0.10 equivalence margin. The gains come from the readout. | README sections. |
| fly-distill (M. Romero Chisco), self-published PAPER.md 2026 | Larval fly connectome: 2,952 neurons, 38,401 edges (at least 3 synapses), positive weights only (all excitatory, inferred). LIF neurons. | About 782k adapter parameters (input drive, gains, readout). Substrate frozen. | Byte-level TinyStories. | DP shuffle; ER graph; uniform-weight and hub-capped variants. 4 seeds at 150M bytes. Pre-registered. | No difference: 3.9572 (real) vs 3.9171 BPB (shuffle), paired t = 0.90. ER is best at every scale (3.5234 at 150M bytes). | PAPER.md, README, parts of the code. |
| Flies Are All You Need (Codex agent and A. Wormuth), web preprint Sep 2026 | MaleCNS v1.0, 166,700 nodes, 25,582,938 edges, unsigned, frozen. | A 278,528-parameter readout that corrects the output of a frozen pretrained LLM of about 1.2 billion parameters. | Conversation next-token loss. | Parameter-matched readout without the fly graph; relabelling; no edges. No rewired control. | No fly-specific gain: +0.000488 nats/token relative to the direct-input readout. The language ability comes from the pretrained LLM. | Full page, README, model code. |
| GPT-Fly (HF card 2026; author name inferred) | FlyWire whole-brain connectome turned into frozen binary masks (about 0.69% dense) on the MLP blocks of a GPT-2-small-shaped transformer. | The transformer, including dense glue layers. | TinyStories. | Dense model. No shuffled-mask control. | Masked model far worse than dense (validation loss 1.82 vs 1.14). Not a wiring test. | Model card only. |

### 1.3 Other close work: whole fly connectomes trained on other tasks, and the methodology of wiring nulls

| Work | Wiring | What is trained | Tasks | Controls | Real vs shuffled result | What was read |
|---|---|---|---|---|---|---|
| FLYNN, Wang and Chen 2026, arXiv:2607.00025 | FlyWire v783, connections of at least 5 synapses: 139,255 neurons and 5,342,445 connections by the paper's count, about twice the 2,700,513 pairs in Dorkenwald et al. (plausibly per-neuropil rows, inferred). No transmitter signs. Leaky RNN. | All recurrent weights, biases and per-class leak rates, by imitation learning. Inputs to visual and mechanosensory neurons; MLP readout from DNs. | Simulated robot navigation. | One WS graph with uniform weights and random edge orientation (weights not matched); two CNNs. One seed (inferred). No DP shuffle. | Near tie in the training environment (92.9 vs 89.0% success); far more robust out of distribution (42.1 vs 3.2%). | Full text and code README; verifier read the code. |
| Correig-Fraga, Guimera, Sales-Pardo 2026, arXiv:2610.10023 | FlyWire v783 whole brain, 139,255 neurons; 3 message-passing steps. | One gain per connection (bounded by tanh, multiplied by the synapse count, sign learnable); linear readout from KCs. | Colour, shape and numerosity from a compound-eye model. | One graph per null: unconstrained (out-degree kept), connection-pruned (wiring length matched), two spatially binned nulls; untrained model. No seed statistics. | Real loses on raw accuracy (shape 64% vs 70% for the unconstrained graph) and to the length-matched pruned graph. It beats only the two binned nulls, by small margins. | Full text and library README. |
| Fly Self Driving (suanmiao), GitHub Sep 2026, self-report | MaleCNS v1.0: 165,122 neurons, 25,563,197 edges, signed rates. | One gain per edge and one leak per neuron (25,728,319 parameters), truncated BPTT, then DAgger rounds. | Closed-loop steering from camera frames. | Presynaptic relabelling (keeps in-degree, not out-degree); linear and MLP baselines. One seed per condition. | Task-dependent. Streets with traffic: 20/19/19 of 20 (real) vs 16/20 (rewired), but the rewired training recipe cannot be verified. Flat road: rewired as good or better, and the MLP best. | README, method and results documents; verifier checked the code. |
| Mosca (ddaikodaiko), GitHub Oct 2026, self-report | FlyWire v783 subgraphs of 500 or 4,000 neurons, Dale signs fixed. | Every weight inside the connectome mask, plus encoder and decoder. | 2D fluid prediction and two games. | Pre-registered: ER (same density and inhibitory fraction), DP rewire, dense, no connections, MLP, Fourier neural operator, persistence. One random graph and one rewiring, 3 seeds each. | The fly wiring never beats random wiring across six tasks. Fluids rollout error: 0.787 (fly) vs 0.770 (random) vs 0.766 (rewired). The fly graph has a reciprocal core (35% reciprocal edges vs 9% and 4%), so scaling to a fixed spectral radius shrinks its remaining eigenvalues. Platformer vs rewired: unresolved. | English README from a local clone, not compared with the remote. |
| FlyGM, Jin, Zhu, Zhang, Sui 2026, arXiv:2602.17997 | FlyWire whole brain (v783 inferred), signed synapse counts with glutamate excitatory. | Not the synaptic weights: encoder, gate, per-neuron descriptors, shared MLP and decoder. | Whole-body walking and flight control. | DP rewiring and ER (both unweighted); MLP, spiking and graph-network baselines; unweighted FlyGM. | Real wins: angle error 4.96 vs 7.84 (DP) vs 12.11 (ER) vs 6.76 (MLP) in the first setting. Unweighted FlyGM still beats the unweighted nulls. | Full text, v3. |
| Costi et al. 2025, Biomimetics 10(5):341 | FlyWire whole brain filtered to 104,909 neurons; GABA negative, ACh and glutamate positive; reservoirs of 50 to 1,500 neurons plus the whole graph. | Readout only (ridge regression). | Chaotic three-body trajectory forecasting. | Sparsity-matched ER ESN; hybrids (connectome topology with random weights, and the reverse); weights permuted over the real topology. No DP control. | Regime-dependent. The connectome wins only under weak regularisation, mainly by overfitting less, and has the highest error under strong regularisation. Permuting the weights over the real topology performs the same as a random topology carrying connectome weights. | Full text (Europe PMC XML). |
| Bertamini et al. 2026, arXiv:2611.01213 (NeurIPS 2026 workshop) | Human region-level connectomes (83 regions in adults, 90 in newborns), undirected, unsigned. | Readout only. | NARMA-10 system identification (linear memory as a check). | Three rewired null families, with the real wiring also scored under each null's weight rule; non-brain graphs matched in size, edges, weights and strength. | The usual statistic mixes wiring with weight placement. Weight placement accounts for 28% (DP null) to 75% (rank-matched null) of the adult effect, leaving a small wiring term (+0.70 ± 0.43). A matched WS graph equals or beats the newborn connectome. | Full text. |
| Liu 2026, arXiv:2611.14508 | Three fly circuit models: mushroom body (from FlyWire v783), head direction, flyvis. | Unmeasured physiological parameters, under three tuning protocols. | Associative learning, bump persistence, motion vision. | Identity shuffles, DP swaps, mirrored and spatially shuffled connectomes, placebo nulls. | The verdict depends on how the physiology is tuned. Mushroom-body wiring beats a shuffle by 0.09 when tuned on the real wiring or on each wiring separately, and loses by 0.09 under data-constrained tuning. | Abstract, introduction, protocol definitions and main results; appendices partly. |
| Dhiman 2026, arXiv:2604.04033 | flyvis visual connectome mask (45,669 nodes, 1,513,231 edges). | The 734 flyvis parameters, for only 5 or 10 Adam steps. | Moving-edge direction decoding. | Naive random graph; DP rewiring (about 0.17 swaps per edge); shared random initialisation vs a checkpoint. | The apparent advantage comes from reusing parameters pretrained on the connectome. From a shared random initialisation the difference is -0.0020; against DP rewiring it is +0.0003. | Full text. |

### 1.4 Further related work (less close; one line each)

- Lappalainen et al. 2024, Nature. Fly optic-lobe connectome (45,669 neurons); 734 parameters, shared within cell types, trained by BPTT on optic flow. The constraint improved agreement with neural recordings. There is no shuffled or rewired connectome, and by eye less-constrained variants reach equal or lower task error, so the constraint helped biological fidelity, not task accuracy (inferred).
- Shiu et al. 2024, Nature. FlyWire v630 LIF model with nothing trained. With 100 Hz sugar-neuron input, the real wiring drove the proboscis motor neuron MN9 in every simulation, against 1 of 100 weight shuffles. The shuffle's structure is not specified, so it is not a DP control (inferred).
- Morra and Daley 2022, arXiv:2201.09359. Right lateral horn of the hemibrain as an ESN for Mackey-Glass prediction. Lower error than a random ESN in 2 of 4 conditions and lower variance in all 4. No shuffled control.
- Qian et al. 2025, bioRxiv (abstract only). Fly, mouse, rat and macaque connectomes as ESNs beat "randomly shuffled controls", "particularly the macaque connectome". How the fly network did on its own is unknown.
- Yu et al. 2026, arXiv:2609.06093. MICrONS mouse microcircuits encoded by a generative model and decoded into ESN reservoirs. No real vs random wiring test.
- Yu et al. 2025, arXiv:2507.10951 (BPU). Frozen larval fly connectome with trained input and output projections; MNIST 98% vs 97% and CIFAR-10 58% vs 52% for an MLP with a fixed random hidden layer. No wiring null.
- Pandey and Chang 2026, arXiv:2612.16211 (FlyRouter). flyvis retrained for every wiring; optic-flow end-point error 5.24 vs 5.36 for 12 rewirings (p = 0.002). The gain does not carry through to object detection.
- Kuklev 2026, arXiv:2609.24565. Frozen flyvis; rewiring costs 0.271 to 0.356 accuracy, probably with parameters fitted on the real graph (inferred). The circuit does not beat its own photoreceptor input (0.857 vs 0.891).
- Fly-Racer (supat-roong), self-report. 3,350-neuron MaleCNS subgraph trained by reinforcement learning; no reliable difference (fly 903.2, DP shuffle 883.7, a second fly run 885.0).
- Darnapuk et al. 2026, Neuroinformatics (abstract only). MaleCNS masks for blood-pressure forecasting; no advantage when weights are trainable; a small advantage over a single rewire when relative synapse counts are held fixed.
- Li et al. 2026, bioRxiv (abstract only). FlyWire whole-brain model fitted to spontaneous calcium activity. Body details, including a GRU comparison, were seen only second-hand and are not used here.
- Zhou and Hasler 2026, bioRxiv (abstract only). flyvis: after training, real and random wiring become indistinguishable on a biology-based metric once size-matched.
- Yad and Nabila 2026, arXiv:2610.29205. Fly compass circuit; in a pilot, maximally shuffled wiring held a heading as well as the real wiring over 40 steps, but not on a ring. The often-cited "29 of 30 rewirings" result belongs to an earlier study by the first author, not this paper.
- worm-graph-dynamics (rohit-ravi2), self-report. C. elegans graph network forecasting calcium activity: connectome R squared 0.5776 vs 0.5770, 0.5783 and 0.5771 for three DP shuffles; a nearest-physical-neighbour graph is significantly better.
- Mi et al. 2022, ICLR. C. elegans: the connectome constraint helps prediction of held-out neurons but not of held-out worms (the paper's main text and appendix disagree on the latter). No wiring null.
- boltzmann-fly, flycircuit-atlas, FruitFly, ENSOphilia (self-reports). Small fly circuits on non-language tasks; none shows a reliable advantage of real wiring over DP nulls or GRUs.
- Chen, Scherr, Maass 2022, Science Advances. Mouse V1 model built from connection statistics (not an EM connectome) trained by BPTT; beats random controls.
- Shakiba et al. 2026, arXiv:2606.14975. MICrONS-derived functional initialisation of RNNs; the EM wiring is not a fixed mask; permuted weights perform comparably.
- ai-fruit-fly (flujo-app), self-report. FlyWire LIF model with dopamine-like plasticity choosing among hand-made code blocks and grammatically legal tokens; 6 of 6 runs passed 8 tests (2 after one restart). No gradient training, no wiring control.
- Text-adjacent self-reports. flytegral and flyspeare report no numbers or controls. fly_ocr is character recognition from pixels, where raw pixels with a linear readout (99%) beat the fly front end (89%). bioreservoir's untrained output is flat (mean p(yes) 0.5001), like its no-brain control (0.4999). In NEMA the language comes from a separate LLM. ConnectomeGPT-Worm has training runs but no summarised results.
- URCHIN (arXiv:2609.13899) and PhysLM fly-4k. Language models whose "connectome" is designed or random, not measured.
- Model Connectomes (Kotar and Tuckute 2025, arXiv:2504.21047), FlyLoRA (arXiv:2510.08396) and FlyVec (arXiv:2101.06887). Fly-inspired or pruning-derived structure, not a measured connectome. FlyLoRA covers math and code benchmarks.
- FLY-SFLY (HF). Unreliable: its claimed score is contradicted by its own configuration file. Do not cite.
- fly-connectome-forecast (kwwaleszczynski-del). Could not be read; no claim is made.

### 1.5 Claims that rest on unverified or partial reading

- Abstract only: Qian et al.; Darnapuk et al.; Li et al.; Zhou and Hasler; Mitra et al. (Section 3); Betancourt et al. (Section 3). Effect sizes from these are not available.
- Partial full text: Liu (appendices partly); Pandey and Chang (appendix skimmed); Kuklev (parts); Chen et al. (parts); Shakiba et al. (parts); Darnapuk et al. (subscription preview only).
- Disputed: for Lappalainen et al., one verifier confirmed the verbatim Methods sentence "We created 50 DMNs with random Gaussian-distributed parameters, and task-optimized only their decoding network". A second verifier, working from a partial reading, said the text does not say that only the decoder is trained. Treat that description of the random control as unsettled.
- Read from a copy: Mosca was read from a local clone that was not compared with the remote repository.
- Search snippet plus verifier additions: FlyLoRA and FlyVec (the verifier's reading basis is not recorded); Model Connectomes (the verifier read pp. 1-4).
- By eye: task-error values for Lappalainen et al. were read from the medians in Extended Data Fig. 2a.
- Self-reports: every GitHub, Hugging Face and web entry. Their numbers match their own documents, and in several cases their code, but none was reproduced.

## 2. Has anyone trained a connectome-based network on language, arithmetic or code?

Short answer. Yes for language and for arithmetic. For code, only in toy forms that involve no gradient training of a connectome. No work found trains one connectome model on a mixture of text, arithmetic, code and logic.

### 2.1 Evidence

- Language, with trained connection strengths. Seven self-reports train the connection strengths of a MaleCNS-derived network on natural text: FlyGPT, fly-connectome-lm, nanoFLY (variant), FLM, FLY AS A LANGUAGE MODEL, FlyMind and flyscope. Three of them work at the character level (FlyGPT, fly-connectome-lm and the FLY AS A LANGUAGE MODEL pilot). Cho et al., the only arXiv preprint among them, trains a whole MaleCNS network on a controlled, word-level, grounded language of 109 symbols, scored by forced choice rather than free generation.
- Language, with a frozen or masked connectome. fly-hf, Fly Wordbrain and nanoFLY (main model) read TinyStories out of a frozen MaleCNS central brain; fly-distill does so at the byte level on the larval connectome; GPT-Fly uses FlyWire-derived masks inside a transformer; Flies Are All You Need corrects a pretrained LLM.
- Logic-like question answering. FLY AS A LANGUAGE MODEL reports 60.2% on bAbI Task 1, with no wiring comparison. Cho et al.'s relational language is a controlled reasoning-like task. No entry uses logic puzzles of the kind in our mixture.
- Arithmetic. Cho et al. (bounded addition, trained edges); fly-arithmetic (FlyWire subgraph, readout only); Math-Fly (MaleCNS subgraphs, readout and short BPTT); Fly Brain LeetCode (counting-like problems, frozen FlyWire v783).
- Code. No entry trains a connectome network to write code. In ai-fruit-fly, "The fly doesn't understand code. We wrote the blocks and the tests." (README). Fly Brain LeetCode states "The fly produces answers rather than code" (README, Limits). FlyLoRA reports code benchmarks, but its structure is a fly-inspired random projection, not a connectome.
- Mixtures. None found. Cho et al. train each task as its own model.

### 2.2 What these results show so far

Observation. Real wiring beat its null in Cho et al. (both tasks), FLY AS A LANGUAGE MODEL (central brain, 1,000 updates), nanoFLY (frozen, one seed), Fly Wordbrain (negligible margin) and fly-hf (one comparison). Real wiring was no better, or worse, in FlyGPT, FLM, FlyMind, flyscope, fly-distill, fly-connectome-lm (frozen), Fly Brain LeetCode, fly-arithmetic and Math-Fly. In FlyGPT, FLM, FLY AS A LANGUAGE MODEL and fly-connectome-lm, a GRU or transformer beat the connectome model. In FlyMind's December results a plain transformer matched it (2.116 vs 2.108 BPB).

Interpretation. On open-ended text with trained edges and a DP null, the self-reports mostly find no wiring advantage. The clearest positive result (Cho et al.) comes from controlled tasks with unsigned wiring, and its rewiring also removes most reciprocal edges and shortens input-to-output paths. The nulls differ in what they preserve (both degrees; in-degree only; a configuration model; weights only), so the results are not directly comparable.

### 2.3 Limits of this evidence

- A search can show that work exists. It cannot show that other work does not exist. The works here are those the search found.
- Most entries are unreviewed self-reports, and almost all date from September to December 2026, so more such work probably exists or will appear soon (inferred).
- Some sources could not be read in full (rate-limited bioRxiv pages, a paywalled article, one repository not read at all).
- Most studies use one or a few seeds and a single shuffle, so small reported margins in either direction are weak evidence.

## 3. Facts for the report

Each fact gives a short verbatim quote, its location and a URL. Page numbers are journal pages; where the verifier corrected a location, the corrected one is given.

### 3.1 The FlyWire graph

1. FlyWire v783 has 139,255 neurons. "Our reconstruction of an entire adult brain contains 139,255 neurons" (Dorkenwald et al. 2024, main text, p. 125). https://www.nature.com/articles/s41586-024-07558-y. Computed: our files hold 139,255 unique neuron IDs; 138,639 of them appear in the connection table, and 134,181 take part in a pair with at least 5 synapses.
2. It has 54.5 million synapses between proofread neurons. "and 54.5 million synapses between these neurons" (Dorkenwald, p. 125). Same URL. Computed: the synapse counts in our connection file sum to 54,492,922.
3. Pairs with at least 5 synapses number 2,700,513. "We observed 2,700,513 such connections between 134,181 identified neurons." (Dorkenwald, p. 129). Same URL. Computed: summing over neuropils per pair and thresholding gives exactly 2,700,513 pairs; thresholding raw per-neuropil rows would give 2,710,038. The kept pairs carry 34,153,566 of the 54,492,922 synapses (62.7%).
4. The 5-synapse threshold is a convention. "the choice of 5 synapses per connection is a reasonable but arbitrary one" (Dorkenwald, Methods, 'Connection threshold'). Same URL. The paper uses it for all analyses except synapse distributions, and notes that the optic-lobe paper "found a threshold of two synapses appropriate for analysing connections in the optic lobes" (p. 126).
5. Without a threshold the graph has about 15.1 million edges. "a graph with 139,255 nodes and around 15.1 million weighted edges" (Schlegel et al. 2024, main text, p. 139). https://www.nature.com/articles/s41586-024-07686-5. Computed: 15,091,983 unique pairs; the minimum count is 1.
6. Strong edges replicate across hemispheres, but this was shown for cell types. "any edge of more than ten synapses in any hemisphere can be reproducibly (>90% of the time, rounded) found in the other two hemispheres" (Schlegel, main text, p. 144). Same URL. Inferred: this does not directly validate a 5-synapse cut on neuron pairs.
7. The analysed release is v783. "(the analysis presented here is from version 783)" (Dorkenwald, main text, p. 126). The official deposit, Zenodo 10676866, is CC BY 4.0: https://doi.org/10.5281/zenodo.10676866.

### 3.2 Signs from predicted transmitters

8. The FlyWire sign rule covers three transmitters. "As a rule, we assume that cholinergic neurons are excitatory and GABAergic and glutamatergic neurons are inhibitory" (Dorkenwald, main text, p. 130). https://www.nature.com/articles/s41586-024-07558-y. No sign is given for serotonin, dopamine or octopamine, so our excitatory assignment for them is our own simplification (inferred).
9. Shiu et al. made the same choice for the modulatory transmitters. "Neurons predicted to be dopaminergic, octopaminergic or serotonergic are assigned to the excitatory category." (Shiu et al. 2024, Methods, 'Neurotransmitter predictions'). https://doi.org/10.1038/s41586-024-07763-9. In their robustness check, treating glutamate as excitatory raised the false-positive rate of one screen from 1% to 16%.
10. Glutamate can act either way. "while acetylcholine excites and GABA inhibits, glutamate can perform either function in the fly" and "most reported examples for glutamate are of inhibition via GluClAlpha channels" (Eckstein et al. 2024, Discussion). https://pmc.ncbi.nlm.nih.gov/articles/PMC11106717/. Prior models differ here: Costi et al., fly-connectome-lm and FlyGM treat glutamate as excitatory.
11. Transmitter predictions are good but imperfect. "achieves an accuracy of 87% for individual synapses, 94% for neurons, and 91% for known cell types" (Eckstein, abstract). Same URL. Serotonin is the least reliable class.
12. The classifier always picks one of six transmitters. "(viii) Our model is forced to select one of the six classes, even if there is no evidence for any of them." (Eckstein, STAR Methods, 'Advice for resource users'). Same URL. Kenyon cells are mispredicted as dopaminergic; under our rule dopamine maps to excitatory, so their signs are unaffected (inferred).
13. The predictions were computed on an earlier release. "All FAFB-FlyWire data is from the 630 materialization" (Eckstein, STAR Methods, 'Chosen neuronal reconstructions'). Same URL. Inferred: the per-neuron labels in our file are keyed to v783 IDs, but how they were mapped to v783 is not documented.
14. One in seven neurons has no transmitter label. Computed: 19,658 of 139,255 neurons (14.1%) have an empty label. Our build script makes them excitatory, along with serotonin, dopamine and octopamine neurons, which leaves 25.6% of neurons inhibitory. "# GABA and glutamate inhibit in the fly brain; the others are treated as excitatory" (project build.py, line 14). Data: https://zenodo.org/records/23427197. Also computed: the classification file lists 1,303 descending and 16,981 sensory neurons.

### 3.3 Data provenance

15. Our files are a third-party copy. "These are the unmodified source files consumed by the paper's analysis pipeline" (Zenodo 23427197, description). https://zenodo.org/records/23427197. The deposit is CC BY 4.0 with open access. Computed: our four FAFB files have the deposit's MD5 checksums. The deposit does not state a FlyWire version; the files reproduce the published v783 counts exactly, so they are almost certainly v783 (inferred).
16. The Codex count is undefined. The FlyWire Codex page lists "3,732,460 connections" for FAFB v783 (landing page). https://codex.flywire.ai/. This matches none of our computed counts, so do not cite it without a definition.

### 3.4 Mouse connectome status

17. No whole-mouse synaptic connectome exists. "given that a whole-mouse-brain synaptic-resolution connectome is not yet achievable" (da Costa et al. 2026, Science Advances, review). https://doi.org/10.1126/sciadv.aej6508. Mitra et al. 2026 (abstract only) list "whole-mouse synaptic-level mapping" among future milestones: https://www.nature.com/articles/s41586-026-11366-x.
18. The largest mouse EM connectome covers about a cubic millimetre. "co-registered with an electron microscopy reconstruction containing more than 200,000 cells and 0.5 billion synapses" (MICrONS Consortium 2025, abstract), with "(in vivo dimensions 1.3 × 0.87 × 0.82 mm3)" (p. 435). https://www.nature.com/articles/s41586-025-08790-w. The same paper: "In the mammalian system, there is currently no EM dataset that contains a complete area, let alone a complete brain." (p. 445).
19. The mouse is a much larger problem. "A mouse brain contains ∼75 million neurons" and "Scaling from the ∼0.05-mm3 volume of the fly brain to ∼500 mm3 of the mouse brain entails an expansion of ∼10,000-fold" (da Costa, 'Toward dense connectomes of whole brains'). https://doi.org/10.1126/sciadv.aej6508. Inferred: a "fully scanned" mouse brain is probably a memory of MICrONS or of a whole-brain morphology dataset, neither of which is a synaptic connectome.

### 3.5 TinyStories

20. What TinyStories is. "a synthetic dataset of short stories that only contain words that a typical 3 to 4-year-olds usually understand, generated by GPT-3.5 and GPT-4" (Eldan and Li 2023, abstract) and "we collected a vocabulary consisting of about 1500 basic words" (Sec. 2). https://arxiv.org/abs/2305.07759.
21. Its small-model results are for subword tokens. "We use GPT-Neo tokenizer but only keep the top 10K most common tokens." (footnote 2, p. 2). Same URL. The paper's fluent models are below 10 million parameters. Inferred: these results do not carry over directly to a character-level, connectome-constrained recurrent model.
22. The V2 file must be cited to the dataset card. "Is a new version of the dataset that is based on generations by GPT-4 only (the original dataset also has generations by GPT-3.5 which are of lesser quality)." (HF dataset card). https://huggingface.co/datasets/roneneldan/TinyStories. License cdla-sharing-1.0. Inferred from file sizes: our validation file is TinyStoriesV2-GPT4-valid.txt.

### 3.6 Methodology of wiring nulls

23. A DP rewire does not isolate the wiring. "That control is used to isolate the wiring, and it cannot." (Bertamini et al. 2026, Introduction) and "Reading a wiring term off one draw is reading noise" (Sec. 3.2). https://arxiv.org/abs/2611.01213.
24. How the free parameters are tuned can decide the verdict. "A credible structural claim needs matched optimisation, data-constrained physiology and a model that still works there." (Liu 2026, abstract). https://arxiv.org/abs/2611.14508.
25. Normalising the spectrum can treat graphs unequally. "Equal spectral radius is not equal treatment." (Mosca README, self-report). https://github.com/ddaikodaiko/Mosca.
26. Matching parameter count leaves other things unmatched. "Its dense control matches recurrent parameter count rather than state dimension or sparsity." (Cho et al., Sec. 6). https://arxiv.org/abs/2610.10014. This applies to our GRU control too.
27. Where weights sit matters as much as the topology. "shuffling the weights extracted from the connectome has the same effect on the performance as randomizing the topology of the reservoir" (Costi et al. 2025, Sec. 3.3). https://pmc.ncbi.nlm.nih.gov/articles/PMC12109256/.

### 3.7 Key result statements from the closest work

28. "The anatomical graph reaches 92.77% mean accuracy on held-out addition, compared with 67.93% for directed degree-preserving rewires." (Cho et al., abstract). https://arxiv.org/abs/2610.10014.
29. "The compact vocabulary, authored semantics, and controlled grammar make relational generalization measurable but leave open scaling to natural language." (Cho et al., Sec. 6). Same URL.
30. "at 5,000 neurons its specific wiring does not measurably beat a degree-matched scramble" (FlyGPT README, Status; self-report). https://github.com/QuixiAI/FlyGPT.
31. "No anatomical language advantage was demonstrated for this selected subset and setup." (FLM README; self-report). https://github.com/Kuberwastaken/flm.

## 4. What our experiment adds, stated narrowly

### 4.1 The combination that appears new

No work found combines all five of the following.

1. Wiring: the FlyWire v783 whole brain at neuron level, pairs with at least 5 synapses. Every gradient-trained text model found uses MaleCNS or a subgraph of it. The FlyWire-based text or symbolic works are frozen (Fly Brain LeetCode), readout-only (fly-arithmetic) or masks inside a transformer (GPT-Fly).
2. Signs fixed from predicted transmitters, with glutamate inhibitory, while magnitudes are trained. Cho et al., FlyGPT and FLY AS A LANGUAGE MODEL use no transmitter signs.
3. BPTT training of all connection strengths plus per-neuron bias and leak, with input into ORNs and readout from DNs.
4. One character-level model trained on a mixture of children's stories, arithmetic, Python code and logic puzzles.
5. All three controls in one study: frozen reservoir, DP shuffle, and a GRU of similar size.

### 4.2 What is not new

- A fly connectome trained as a character-level language model: FlyGPT, fly-connectome-lm, FLY AS A LANGUAGE MODEL.
- Gradient training of per-edge strengths on a whole fly connectome: Cho et al. and Fly Self Driving (MaleCNS); FLYNN (FlyWire v783 at 5 or more synapses, with readout from DNs); Correig-Fraga et al. (FlyWire v783).
- Fixed transmitter signs with trained magnitudes: nanoFLY (variant), FLM, FlyMind, Mosca, Math-Fly (BPTT mode).
- Real vs DP-shuffled wiring on language: Cho et al., FlyGPT, FLM, FlyMind, nanoFLY.
- Frozen-reservoir and GRU controls for a fly text model: FlyGPT and FLY AS A LANGUAGE MODEL ran both.
- Readout from DNs: FlyMind, Fly Brain LeetCode, FLYNN, and a DN-only variant in fly-hf.
- Arithmetic on a connectome: Cho et al., fly-arithmetic, Math-Fly.

### 4.3 Suggested wording

"Among the works our search found (December 2026), this is the first study to train the connection strengths of the FlyWire whole-brain connectome, with signs fixed from predicted transmitters, as one character-level model of mixed stories, arithmetic, code and logic puzzles, and to compare it with a frozen reservoir, a degree-preserving shuffle and a GRU of similar size."

Avoid "the first connectome language model", "the first fly brain that does arithmetic", "the first test of real vs shuffled wiring on language", and any claim about code ability beyond what our evaluation measures. A positive wiring result on text would not be the first either: FLY AS A LANGUAGE MODEL reports one, after short training.

### 4.4 What prior work implies for reading our result

These are recommendations drawn from the evidence above.

- Expect a small or null wiring effect on text. The closest analogue (FlyGPT) found none, nor did FLM or FlyMind. Use several shuffles and seeds and fix the comparison rule in advance, as FlyGPT did.
- Report how the shuffle changes the graph. Reciprocity and input-to-readout path length changed strongly under rewiring in Cho et al. and Mosca. With ORN input and DN readout, path length may matter: the fly-arithmetic author attributes the random graph's advantage to shorter paths (an interpretation, by his own account), and in fly-distill the ER graph reached the outputs in about 1.1 hops against 3.4 for the fly.
- Tune hyperparameters for each wiring, or state that they were tuned on one (Liu; Dhiman).
- If the recurrent matrix is rescaled to a fixed spectral radius, check what this does to the reciprocal core (Mosca).
- Expect the GRU to be stronger on text (FlyGPT, FLM, FLY AS A LANGUAGE MODEL), and say what it matches: parameter count, not state size or sparsity.
- Check readout capacity. A DN-only readout could not memorise TinyStories in fly-hf, and anatomical ports were worse than random ports in FLY AS A LANGUAGE MODEL. Both are single self-reports.
- State whether the shuffle keeps each neuron's sign and whether anything else moves with the edges (Bertamini et al.; Costi et al.). Because our strengths are trained, weight placement is learned rather than inherited, which removes part of the weight-placement problem Bertamini et al. describe for fixed reservoirs (inferred).

## 5. Sources

Reading basis in brackets. "Self-report" means not peer reviewed.

Closest prior work (Section 1.1 to 1.3)
- Cho, Kang, Kim 2026. A Drosophila Whole-Connectome Network Can Learn Human-Designed Cognitive Tasks. https://arxiv.org/abs/2610.10014 ; code https://github.com/joonghui0926/drosophila-connectome-cognitive-tasks [full text; README and code search]
- FlyGPT (QuixiAI). https://github.com/QuixiAI/FlyGPT [README, conclusions, scoreboard, model code; self-report]
- fly-connectome-lm (alexbuildstech). https://github.com/alexbuildstech/fly-connectome-lm [README, experiment.md Sec. 10, code parts; self-report]
- nanoFLY (igorktech). https://github.com/igorktech/nanoFLY ; https://huggingface.co/igorktech/nanofly-decoder-en [card, README, code search; self-report]
- FLM (Kuber Mehta). https://github.com/Kuberwastaken/flm [README sections, report pp. 1-3; self-report]
- FLY AS A LANGUAGE MODEL (leetae9yu). https://github.com/leetae9yu/fly-as-a-lm [README, replication report; self-report]
- FlyMind (prajak002). https://github.com/prajak002/Flymind [README; self-report]
- flyscope (Immanuel Lam). https://github.com/immanuel-lam/flyscope [README, comparison report; self-report]
- Math-Fly (hughdwill-byte). https://github.com/hughdwill-byte/Math-Fly [README, GUIDE.md, calc_fly.py; self-report]
- Fly Brain LeetCode (pragyaangaur). https://github.com/pragyaangaur/Fly-Brain-LeetCode [README, code search; self-report]
- fly-arithmetic (krezio). https://github.com/krezio/fly-arithmetic [README, methods, results; self-report]
- fly-hf (ngxson; redirects to ngxson/fly-llm-hf). https://huggingface.co/ngxson/fly-hf [card, code search; self-report]
- Fly Wordbrain (fernando-neto-ai). https://github.com/fernando-neto-ai/fly-wordbrain [README sections; self-report]
- fly-distill (M. Romero Chisco). https://github.com/michelangeloromerochisco/fly-distill [PAPER.md, README, code parts; self-report]
- Flies Are All You Need (Codex agent and A. Wormuth). https://artificialscientific.com/papers/flies-are-all-you-need [full page, README, code; not peer reviewed]
- GPT-Fly. https://huggingface.co/eob/gpt-fly [model card only; self-report]
- Wang and Chen 2026, FLYNN. https://arxiv.org/abs/2607.00025 [full text, code README]
- Correig-Fraga, Guimera, Sales-Pardo 2026. https://arxiv.org/abs/2610.10023 [full text, library README]
- Fly Self Driving (suanmiao). https://github.com/suanmiao/fly-self-driving [README, docs; self-report]
- Mosca (ddaikodaiko). https://github.com/ddaikodaiko/Mosca [English README from a local clone; self-report]
- Jin, Zhu, Zhang, Sui 2026, FlyGM. https://arxiv.org/abs/2602.17997 [full text, v3]
- Costi, Hadjiivanov, Dold, Hale, Izzo 2025. Biomimetics 10(5):341. https://pmc.ncbi.nlm.nih.gov/articles/PMC12109256/ [full text]
- Bertamini, Calamita, Pascual, Picciano, Pagano 2026. https://arxiv.org/abs/2611.01213 [full text]
- Liu 2026. https://arxiv.org/abs/2611.14508 [key sections]
- Dhiman 2026. https://arxiv.org/abs/2604.04033 [full text]

Further related work (Section 1.4)
- Lappalainen et al. 2024. Nature 634:1132-1140. https://doi.org/10.1038/s41586-024-07939-3 [full text and Supplementary Information; disputed point in 1.5]
- Shiu et al. 2024. Nature 634:210-219. https://doi.org/10.1038/s41586-024-07763-9 ; code https://github.com/philshiu/Drosophila_brain_model [full text, code]
- Morra and Daley 2022. https://arxiv.org/abs/2201.09359 [full text]
- Qian et al. 2025. https://www.biorxiv.org/content/10.1101/2025.10.29.685101v1 [abstract only]
- Yu et al. 2026, Connectome-to-Function. https://arxiv.org/abs/2609.06093 [full text and supplement]
- Yu et al. 2025, Biological Processing Units. https://arxiv.org/abs/2507.10951 [full text]
- Pandey and Chang 2026, FlyRouter. https://arxiv.org/abs/2612.16211 [key sections]
- Kuklev 2026. https://arxiv.org/abs/2609.24565 [parts]
- Fly-Racer (supat-roong). https://github.com/supat-roong/fly-racer [README; self-report]
- Darnapuk et al. 2026. https://link.springer.com/article/10.1007/s12021-026-09841-x [abstract only]
- Li, Ping, Zhang, Wang 2026. https://www.biorxiv.org/content/10.64898/2026.08.21.745055v1 [abstract only]
- Zhou and Hasler 2026. https://www.biorxiv.org/content/10.64898/2026.06.10.731214 [abstract only]
- Yad and Nabila 2026. https://arxiv.org/abs/2610.29205 [parts of v1 and v3]
- worm-graph-dynamics (rohit-ravi2). https://github.com/rohit-ravi2/worm-graph-dynamics [README parts; self-report]
- Mi et al. 2022 (ICLR). https://www.janelia.org/sites/default/files/connectome_constrained_latent.pdf [parts]
- boltzmann-fly. https://github.com/jniimi/boltzmann-fly ; flycircuit-atlas. https://github.com/tuckedup/flycircuit-atlas ; FruitFly. https://github.com/alexgrossidev/FruitFly ; ENSOphilia. https://github.com/nicpittman/ENSOphilia [READMEs; self-reports]
- Chen, Scherr, Maass 2022. https://pmc.ncbi.nlm.nih.gov/articles/PMC9629744/ [parts]
- Shakiba et al. 2026. https://arxiv.org/abs/2606.14975 [parts]
- ai-fruit-fly. https://github.com/flujo-app/ai-fruit-fly ; flytegral. https://github.com/sphere-homotopy/flytegral ; flyspeare. https://github.com/owenautosport/flyspeare ; fly_ocr. https://github.com/jerryjliu/fly_ocr ; bioreservoir. https://github.com/igdigitallab/bioreservoir ; NEMA. https://github.com/Henryfud/nema ; ConnectomeGPT-Worm. https://huggingface.co/drmylesgarveylabs/connectome-gpt-worm [READMEs or cards; self-reports]
- URCHIN. https://arxiv.org/abs/2609.13899 [pp. 1-4] ; PhysLM fly-4k. https://huggingface.co/thekoshkin/physlm-fly-4k [card]
- Model Connectomes. https://arxiv.org/abs/2504.21047 ; FlyLoRA. https://arxiv.org/abs/2510.08396 ; FlyVec. https://arxiv.org/abs/2101.06887 [search snippets plus verifier additions]
- FLY-SFLY. https://huggingface.co/M1n1A1/FLY-SFLY [card; unreliable]
- fly-connectome-forecast. https://github.com/kwwaleszczynski-del/fly-connectome-forecast [not read]

Data and facts (Section 3)
- Dorkenwald et al. 2024. Neuronal wiring diagram of an adult brain. Nature 634:124-138. https://www.nature.com/articles/s41586-024-07558-y [full text]
- Schlegel et al. 2024. Whole-brain annotation and multi-connectome cell typing of Drosophila. Nature 634:139-152. https://www.nature.com/articles/s41586-024-07686-5 [full text]
- FlyWire Consortium 2024. Connectivity data, v783. https://doi.org/10.5281/zenodo.10676866 [record metadata]
- Eckstein et al. 2024. Cell 187(10):2574-2594. https://doi.org/10.1016/j.cell.2024.03.016 ; https://pmc.ncbi.nlm.nih.gov/articles/PMC11106717/ [full text]
- Betancourt 2026. Zenodo 23427197. https://zenodo.org/records/23427197 [record metadata; files analysed]
- Betancourt, Varanasi, Clark, Lynn 2026. https://doi.org/10.64898/2026.10.21.760834 [abstract only] ; code https://github.com/jbetancourt015/robust_communication [README, data_processing.py]
- FlyWire Codex. https://codex.flywire.ai/ [public landing page]
- MICrONS Consortium 2025. Nature 640:435-447. https://www.nature.com/articles/s41586-025-08790-w [full text]
- da Costa et al. 2026. Science Advances 12(51):eaej6508. https://doi.org/10.1126/sciadv.aej6508 [full text]
- Mitra et al. 2026. Nature 660:659-667. https://www.nature.com/articles/s41586-026-11366-x [abstract only]
- Eldan and Li 2023. TinyStories. https://arxiv.org/abs/2305.07759 [full text]
- TinyStories dataset card. https://huggingface.co/datasets/roneneldan/TinyStories [card and file list]
