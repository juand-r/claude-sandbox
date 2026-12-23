# Lab notebook

Chronological log of runs, decisions and findings. Times are UTC.

## 2026-12-22

23:45 Start. Hardware: 4 CPU cores, 15 GB RAM, no GPU. torch 2.16.0+cpu, Python 3.13.

Literature check (web search, limited depth). Closest prior work:
- Chang et al., "Reversible Architectures for Arbitrarily Deep Residual Neural Networks",
  AAAI 2018 (arXiv 1709.03698): Hamiltonian and leapfrog networks, reversible.
- Haber and Ruthotto, "Stable Architectures for Deep Neural Networks", 2017 (arXiv 1705.03341).
- Sander, Ablin, Blondel, Peyre, "Momentum Residual Neural Networks", ICML 2021 (arXiv 2102.07870).
- Geshkovski, Letrouit, Polyanskiy, Rigollet, "A mathematical perspective on Transformers"
  (arXiv 2312.10794): tokens as interacting particles; clustering.
- Wright et al., "Deep physical neural networks trained with backpropagation", Nature 2022.
- Xu, Liu, Tegmark, Jaakkola, "Poisson Flow Generative Models", NeurIPS 2022 (arXiv 2209.11178).
- Kang, Tran, De Sterck, "Fast Multipole Attention" (arXiv 2310.11960): FMM ideas for softmax attention.
- Jin et al., "SympNets" (arXiv 2001.03750).
- "Attention's Gravitational Field" (arXiv 2603.04805): gravity as an analogy for positional decay.
- "On Transformer Dynamics" (arXiv 2607.13295): tokens as particles with a two-body law.
I did not find work that uses a literal Newtonian N-body system as a trained classifier,
or inverse-square gravity as the token-mixing operation of a language model. The search
was shallow; this is "not found", not "does not exist".

Note: the timestamps below up to 00:08 were first written from my estimate and were wrong;
they are corrected to the approximate real times (from `date` at 00:08).

23:52 Physics core (orrery/gravity.py, orrery/fields.py). 10 physics tests pass in float64:
force = -grad(potential), momentum conservation, energy drift < 1e-6 (2000 steps,
dt = 1e-3), leapfrog reversibility to 1e-9, Kepler's third law, causal mask, Spitzer
sheet field vs direct integration.

23:55 Fused gravity kernel `plummer_accel` (custom autograd, hand-derived backward,
saves only positions and masses). gradcheck passes (float64) incl. per-head G and eps,
masks, and targets = sources.

23:57 Level 0 benchmark (64 probes, 30 steps, batch 256, 4 threads): 0.95 s forward,
2.5 s backward. MNIST images have 147 nonzero pixels on average (max 251); only those
are used as sources (exact).

23:59 Pilot `pilot_nc`: 32 test-particle probes, 20 steps of dt 0.15, 50 gradient steps
on 6400 images. val 79.5%, test 76.3%; with dt/4 (80 steps) test 76.26% (same);
median relative energy error 2.4e-4.

## 2026-12-23

00:01 Launched (2 threads each, 4 epochs, 64 probes, 30 steps, dt 0.1, eps 1):
- `nc_mnist_h64_free`: test-particle probes.
- `nc_mnist_h64_inter`: probes with mass 0.5 that attract each other.

00:03 Benchmarks. My fused custom-backward kernel is slower than plain autograd
(139/364 ms vs 101/183 ms fwd/bwd at B=32, H=16, N=128), and torch.compile of the plain
version is faster again (46/87 ms). Lesson: measure before hand-optimizing. Fused softmax
attention (SDPA, 4 heads of 32) is 3/7 ms, so gravity heads are expensive on CPU.
Newtonian computer compiled: 0.57 s vs 2.1 s per batch of 128 (2 threads).
Restarted both Level 0 runs with torch.compile and a fixed source count of 352 per image
(largest nonzero count over all splits; zero-mass padding is exact).

00:06 Compiled whole-LM benchmark (d 128, 4 layers, ctx 128, batch 32, 2 threads, contended):
softmax 4 heads 0.25 s/step (816k params); grav nbody 8 heads 0.62 s (583k); grav
restricted 8 heads 0.53 s (595k); restricted + values (8 heads, d_value 13) 0.28 s (701k);
restricted + values (4 heads, d_value 29) 0.23 s (693k).

00:12 Level 1 Hamiltonian LM (orrery/hamiltonian.py): tied output projection = P^T makes
the gravity force a gradient; masses fixed from the input embedding; sheet fields as MLP;
no LayerNorm inside the dynamics. Test: layer force equals -grad U per unit mass
(my first test omitted the mass weighting of the external potential; the test was wrong,
not the model). Reversible backprop (orrery/reversible.py): gradients equal autograd to
1e-9 (float64) and 1e-4 (float32) through 6 causal Hamiltonian layers.

00:14 Bug: experiments/queue.py shadowed the stdlib `queue` module (scripts put
experiments/ on sys.path; torch.compile imports queue). All queued jobs crashed.
Renamed to jobqueue.py. Rule: never name a script after a stdlib module.

00:15 Pixel baselines (MNIST, Adam 10 epochs): logistic regression val 93.8%, test 92.3%
(7,850 params); MLP 784-5-10 val 90.3%, test 88.1% (3,985 params).
Level 0, 64 test-particle probes (4,235 params) is at val 96.4% after 600 of 1718 steps.

00:18 n-gram baselines on TinyShakespeare val (additive smoothing, fit on train), nats/char:
1-gram 3.347, 2-gram 2.484, 3-gram 2.050, 4-gram 1.784.

## 00:27 UTC, Dec 23: page, particle mesh, analysis tools, evaluation fix

- Interactive page (web/template.html + web/build.py -> web/index.html). The JS port of the
  Level 0 model was checked in headless Chromium against PyTorch on 10 test digits (one per
  class) from a mid-training checkpoint: same predicted classes, probabilities equal within
  the display rounding (max difference 0.0005). No console errors.
- Particle-mesh gravity (orrery/pm.py): CIC deposit, zero-padded FFT convolution with the
  softened force kernel, CIC gather. Against direct summation on 4000 bodies (eps 0.5):
  median relative force error 11.6% (16^3 grid, cell 2.25), 4.5% (32^3, cell 1.09),
  1.7% (64^3, cell 0.54). tests/test_pm.py: accuracy on a 48^3 grid and gradcheck pass.
- Newtonian LM (orrery/newtonian_lm.py): each token is a constellation of K bodies; causal
  through the restricted problem (body of token i feels tokens j <= i). Causality test passes.
  7,209 parameters at K = 8, ctx 64; 1.42 s per step (batch 32, 2 threads, compiled). Queued.
- Reversible backprop for the Hamiltonian LM (flag reversible=True). Depth 4, batch 16,
  ctx 128: same loss and same gradient norm (0.2970779240) as ordinary backprop; peak memory
  605 MB vs 425 MB. Full depth sweep queued (experiments/bench_reversible.py).
- FTLE code (experiments/analyze_newtonian.py): the tangent map from forward-mode JVPs agrees
  with central finite differences to 2.4e-9 (float64), and is exactly block diagonal for test
  particles (other probes' response 0.0). Mid-training checkpoint: median FTLE 0.47 per unit
  time, i.e. a typical small launch error grows about 4x over the 3 time units of flight.
- Evaluation CNN: test accuracy 98.69%. The Frechet distance between the first and last 5000
  MNIST test images is 44.7, but between two random class-balanced sets of 2000 it is 3.5.
  So the two halves of the MNIST test set differ in style. Verification of the cause: the
  Hugging Face card for ylecun/mnist says the test set holds 5,000 digits from Census Bureau
  employees and 5,000 from high-school students. It does not say which half is which. LeCun's
  own page (which I remember as saying the first 5000 are "cleaner and easier") returned
  HTTP 503 and the Wayback Machine is blocked here, so that ordering is unverified. I will
  measure error rates on each half directly instead of citing it. Fixes: generator evaluation now
  compares 2000 samples (200 per class) with a random balanced set of 2000 real test images
  and reports the real-vs-real floor (3.54) next to it. frechet_distance now uses the
  eigenvalues of S1^(1/2) S2 S1^(1/2) (same value as sqrtm on a well-conditioned check,
  186.587070 both; stable when 57 of 128 ReLU features are dead).

## 00:48 UTC: first queue results, baselines made reproducible

- lm_softmax (d 128, 4 layers, 4 heads, 816k params, 3000 steps of 32 x 128 chars):
  final validation loss 1.566 nats/char, 935 s of training (contended CPU).
- Pixel baselines rerun with two more models (experiments/baselines_pixels.py --hidden 5 100 --cnn):
  logreg test 92.24% (7,850 params); MLP 784-5-10 88.12% (3,985); MLP 784-100-10 97.04%
  (79,510); tiny CNN 97.84% (2,202 params). logreg and MLP-5 differ from the first run by
  0.02 and 0.01 points (CPU nondeterminism between identical runs).
- n-gram baselines now come from a script (experiments/baselines_ngram.py, Lidstone smoothing,
  alpha chosen on validation from a grid, which favours the baseline). Validation loss in
  nats/char: 1-gram 3.347, 2-gram 2.482, 3-gram 2.046, 4-gram 1.779, 5-gram 1.750 (best),
  6-gram 1.979. The earlier inline numbers (fixed alpha) were 0.002 to 0.005 higher.
- Literature check: RevNet = Gomez, Ren, Urtasun, Grosse, NeurIPS 2017, arXiv 1707.04585
  (verified by search).
- Level 0 generator (orrery/newtonian_flow.py): noisy image = masses, stars launched per
  class, photograph of the final star field = clean-image estimate. Tests pass. A first
  pilot used EMA 0.999 over 300 steps, which leaves the averaged weights 74% at their
  initial values; restarted with EMA 0.9 (pilot only).

## 00:56 UTC: Level 0 generator pilot works

pilot_flow_stars: 64 stars, 400 steps of batch 32 (12,800 images, a quarter epoch), EMA 0.9,
20 Euler steps, guidance 2.0, 200 samples. Conditional class accuracy 77.0% (eval CNN),
CNN-FD 540 against a real-vs-real floor of 44 at this sample size (200; not comparable with
the 2000-sample numbers). The sample grid (results/pilot_flow_stars/samples_grid.png) shows
recognisable digits drawn as dotted star fields for every class. Training 0.5 s/step at batch
32 on 1 thread. Queued: flow_mnist_newtonian (128 stars, batch 128, 4000 steps, EMA 0.999,
the standard 50-step, 2000-sample evaluation) and the no-motion control
flow_mnist_newtonian_field. Sampling now uses a compiled copy of the EMA model.
- Literature verified by search (00:58): Liu, Gong, Liu, "Flow Straight and Fast" (rectified
  flow), arXiv 2209.03003, ICLR 2023. Lipman, Chen, Ben-Hamu, Nickel, Le, "Flow Matching for
  Generative Modeling", arXiv 2210.02747. Ho and Salimans, "Classifier-Free Diffusion
  Guidance", arXiv 2207.12598.
- Idea (not yet run): GravMix with Gauss's law in the full head space. In D dimensions the
  Newtonian force falls as r^-(D-1), so the weight is m_j (r^2 + eps^2)^(-D/2). For the
  restricted + values variant D = 3 + 29 = 32: a far sharper, more selective kernel than the
  3-D law, still physical in its own dimension. Worth one LM run if the 3-D variants trail
  softmax badly (they do at step 2000: 1.85 vs 1.63).
- Abstracts read (01:07; full texts not read): Zhang, "Attention's Gravitational Field: A
  Power-Law Interpretation of Positional Correlation", arXiv 2603.04805 (Feb 2026): separates
  positional encoding from semantic embedding with a power-law positional term, and reports an
  empirical match with Newton's law; from the abstract it reads as an interpretation of
  positional decay, not gravity as the attention computation. Latifi Jebelli, "On Transformer
  Dynamics", arXiv 2607.13295 (Jul 2026): tokens as interacting particles on a Riemannian
  manifold with a two-body interaction law; a universal family of laws that realise any
  attention graph. Not specific to gravity.

## 01:27 UTC: main Level 0 result; page created

nc_mnist_h64_free final (results/nc_mnist_h64_free/final.json): 4,235 learned numbers,
val 97.66%, test 97.12%, test with dt/4 (120 steps) 97.11% (one image of 10,000 changes),
relative energy change over the flight: median 2.5e-4, 95th percentile 6.5e-4, max 1.0e-3
(500 test images). 82 min of training on a contended CPU (4 epochs, 1718 steps).
Comparison: logreg 92.24%, MLP-5 88.12%, MLP-100 97.04% (79,510 params; the 0.08-point
difference is 8 images, within seed noise, so "matches"), tiny CNN 97.84% (2,202 params).

Page: web/index.html rebuilt from the final model; web/verify_page.py confirms the JS port
(same predictions on the 10 example digits, max probability difference 0.0005 = display
rounding, no console errors). The first test "5" is read as a 6 by the final model; the page
says the examples are the first test image of each class, not picked. Mouse-drawn 1, 7, 0
are read correctly (99.8%, 99.9%, 100.0%). Fixed a race where Clear during an animation threw.
Artifact created (private): https://claude.ai/artifact/AaN4q56ZZnto7vC2pCPYYm
(slug 4d8ac655-8166-4531-a9b8-22d7c97fd0ce).

## 01:32 UTC: the two halves of the MNIST test set

Measured error rates contradict what I remembered from LeCun's page ("the first 5000 are
cleaner and easier"): on this copy of the data both models find the first half harder.
- Newtonian computer (64 probes): first 5000 96.14%, last 5000 98.10%.
- Evaluation CNN: first 5000 98.06%, last 5000 99.32%.
Either my memory is wrong or reversed; I could not reach the page to check. The report
states only the measurement. (This is why nothing gets cited from memory.)
FTLE of the final model (200 test images x 64 probes): median 0.48 per time unit, 90th
percentile 0.61, max 1.02; a small launch error grows by a median factor 4.2 over T = 3.

## 01:40 UTC: container restart; every training script now resumes

At about 01:33 the container restarted (uptime reset, new kernel build) and killed every
process. Files on disk survived (repo, data, .venv, LaTeX). Losses:
- flow_mnist_newtonian: at step 600 of 4000, no checkpoint. Restarted from scratch at 01:39.
- nc_mnist_h64_inter: killed during its final evaluation, 18 steps before the end of training.
  Its step-1700 checkpoint survived; final.json comes from evaluating it (--eval_only), and
  says so in a "note" field. The missing 18 steps had learning rates below 0.1% of the peak.
- analyze_nc_mnist_h64_free: rerun.

Fix (experiments/ckpt.py): every trainer saves results/<name>/ckpt.pt (model, EMA model,
optimizer, torch RNG state, loop variables; atomic rename) every 100-250 steps and resumes
from it when started again with the same name; the log is trimmed back to the checkpoint.
The Level 0 and vision trainers now draw each epoch's permutation from a generator seeded by
(seed, epoch), so a resumed run sees the same data order. (This changes the data order
relative to runs made before this commit; the finished runs keep their recorded configs.)
Verified: for train_lm.py, train_newtonian.py and train_flow.py, a run killed with SIGKILL
right after its first checkpoint and restarted gives exactly the same final numbers as an
uninterrupted run (LM val losses at steps 20/40/60 identical to all digits; Level 0 test
accuracy 0.1944 both; flow final loss 1.788727432647859 both). train_vision.py uses the same
pattern but was not tested separately.
The queue runner (experiments/jobqueue.py) now counts a job as done only once it is in
finished.txt, relaunches started-but-unfinished jobs whose process is gone, adopts live ones
(pid files in jobs/running/, checked against the command line to guard against pid reuse).

## 01:46 UTC: the page also draws digits

Added a second panel to the page: the Level 0 star-field generator runs in the browser.
- experiments/export_flow.py writes results/<run>/export.json (launch tables Q, R, V, S for 11
  classes x H stars, the mass law, photograph parameters, cfg weight) plus a reference sample
  (class 3, seed 0, 25 Euler steps) computed in PyTorch.
- web/template.html: one Euler step = two star simulations (asked class and null class) and two
  photographs; guided velocity v = v_u + w (v_c - v_u) with v = (photo - x) / (1 - t). Runs in a
  separate script block, so a failure cannot break the reader.
- verify_page.py now also re-generates the reference sample in the page from the same noise:
  max |x_page - x_torch| = 9.95e-5 over 784 pixels (the export rounds parameters to 5 digits).
- One generation (25 steps, 64 stars) takes about 0.9 s in headless Chromium.
- Currently built with the pilot (64 stars, 400 steps; 77% of 200 samples read as the asked
  class). The page states that number and its sample size. Rebuild with the main run
  (flow_mnist_newtonian, 128 stars, 4000 steps) when it finishes.
Artifact updated (still private): "Gravity reads and draws digits", version 1797990388-6699.

Queue: reordered at 01:46 so that the controls for the main claim (field readout, reservoir)
run first; two jobs at a time (2 threads each). Generator comparisons now all use 4000 steps
(train_flow.py's default is 8000; the Newtonian generator was launched with 4000).

## 01:54 UTC: correction about nc_mnist_h64_inter; field control result

Correction to the 01:39 entry: nc_mnist_h64_inter had finished all 1718 training steps
before the restart. Evidence: the old loop saved model.pt at each eval before writing the
log line, and once more after the loop; the last log line (step 1700) was written at
01:28:40.3 and model.pt at 01:29:00.8, 20.5 s later; the run took 1.24 s per step (steps
1680 to 1700), so the remaining 18 steps take about 22 s; and step 1718 writes no log line
(only multiples of 20 do). So model.pt holds the final weights, and the restart killed the
final evaluation, which --eval_only reruns. (Also: the source count is 351, not 352 as
written at 00:03; final.json records 351.)

Field control (nc_mnist_h64_field): probes do not move; read-out of the field at the trained
launch points. Test 91.89% (val 93.54%), 2,123 effective learned numbers (the 192 launch
velocities are unused; final.json says 2,315 because it counts them). Logistic regression on
all pixels: 92.24%. The moving version: 97.12%. The field is linear in the image, so this
control is a linear classifier; the 5-point gain is the motion. (Its dt/4 and energy entries
in final.json are meaningless for this read-out and are not reported.)

Added flight-time runs nc_mnist_h64_T1 (10 steps) and nc_mnist_h64_T2 (20 steps) to the
queue: with the field control as T = 0 and the main model as T = 3, accuracy against flight
time. Report draft restructured; Figure 1 (orbits through a 1 and a 0) made.

## 01:57 UTC: all generators sample with 20 Euler steps

train_flow.py's default --sample_steps is 50, not 20 as I had assumed; the pilot set 20
explicitly. For the 128-star generator, sampling 2,000 images with 50 steps and guidance
would take about 3 hours (estimate scaled from the pilot's 215 s for 200 images, 20 steps,
64 stars). All generator jobs in the queue now pass --sample_steps 20, so the comparison uses
one sampler (20 Euler steps, guidance weight 2, n_eval 2,000, EMA weights).
flow_mnist_newtonian is restarted from its step-250 checkpoint with the new flag (the
training part is unchanged and resumes exactly; only the evaluation differs). The watcher
script kills the python process itself, not its /bin/sh wrapper: killing the wrapper would
leave the python child running next to its relaunched copy.

## 01:59 UTC: reflection

In the last half hour I caught five of my own errors before they reached a result: a wrong
inference about the interacting run (corrected from file times), an assumed default of 20
sampling steps (it is 50), a watcher that would have killed a shell wrapper instead of the
job, a citation with the wrong author (removed), and two report sentences that stated
numbers I had not measured (removed). The common cause: I wrote from memory and checked
afterwards. Rule from now on: look up every default, number and citation in its source
file at the moment I write it, and write nothing about an unmeasured quantity except
"not measured".

## 02:19 UTC: citations checked (web search, abstracts and bibliographic records only)

- Greydanus, Dzamba, Yosinski, "Hamiltonian Neural Networks", NeurIPS 2019 (arXiv 1906.01563).
- Maclaurin, Duvenaud, Adams, "Gradient-based Hyperparameter Optimization through Reversible
  Learning", ICML 2015 (PMLR 37): exact reversal of SGD with momentum; naive reversal fails in
  finite precision; they store the bits lost at each step.
- Hockney and Eastwood, "Computer Simulation Using Particles", McGraw-Hill 1981 (reprinted
  1988); covers NGP, CIC and P3M. Report now cites 1981.
- Spitzer, "The Dynamics of the Interstellar Medium. III. Galactic Distribution", ApJ 95, 329
  (1942). The sech^2 profile is attributed to it by secondary sources; I did not read the
  original. Field check: rho = (Sigma/2H) sech^2(z/H) gives g = -2 pi G Sigma tanh(z/H), as in
  the report.
- Chen, Rubanova, Bettencourt, Duvenaud, "Neural Ordinary Differential Equations", NeurIPS 2018.
Also: the earlier draft cited "MacKay et al. (2015)" for exact reversal; that was wrong (it is
Maclaurin et al.) and was removed before any build was shared.
Analysis so far (nc_mnist_h64_free): launch-position noise sigma = 0.01/0.03/0.1/0.3 pixel
-> test accuracy 97.11/97.12/97.11/96.60% (mean of 3 draws; 97.12% without noise).

## 02:23 UTC: analysis of nc_mnist_h64_free complete (results/nc_mnist_h64_free/analysis.json)

- Launch-position noise (all 3 coordinates, all probes, 3 draws): sigma 0.01/0.03/0.1/0.3/1.0
  pixel -> 97.11/97.12/97.11/96.60/89.53% (worst draw at sigma 1: 86.75%). No noise: 97.12%.
- Probe importance (one probe's 6 numbers replaced by their test-set mean): max drop 0.89
  points (probe 42), median 0.12, 35 of 64 probes above 0.1 point.
- Figure 2 (docs/figures/level0_launch_precision.png) shows the noise curve with the field
  control as a reference line.

## 02:34 UTC: dt/4 check counted directly

Counted the test predictions that change when the main model runs with 120 steps of 0.025
instead of 30 of 0.1 (scratchpad script count_changes.py, eager, float32): exactly 1 of
10,000 for nc_mnist_h64_free (accuracy 97.12% -> 97.11%). The report's "one test image
changes class" was first inferred from the accuracies; it is now measured.
Also added to the report: a design recipe (Section 2) with a code snippet that was run as
printed (extracted from report.md and executed on an MNIST batch), and a word-level check of
the LM samples (experiments/sample_words.py: share of sample words found in the training text;
softmax 90.4%, gravity rv 75.4%).

## 02:52 UTC: when does the digit become readable? (experiments/probe_over_time.py)

Fresh logistic regression (standardised features, L-BFGS, L2 1e-4, fitted on the first 10,000
training images) on the trained nc_mnist_h64_free probe states at t = 0, 0.5, ..., 3 (exact
leapfrog states; the chunked flight ends exactly where the model's flight ends, max difference
0). Test accuracy: t=0 11.35% (the share of 1s in the test set: every image gives the same
state), 0.5 91.73%, 1.0 92.94%, 1.5 95.39%, 2.0 96.41%, 2.5 96.89%, 3.0 96.60%.
Reading: after a short flight the read-out is about as good as a linear model (displacement
~ a t^2 / 2 is linear in the image); the nonlinear gain accrues over the next two time units.
The dip from 2.5 to 3.0 (0.29 points) is not interpreted: I did not measure how much a
10,000-image fit varies. Figure: docs/figures/level0_flight_time.png (T1, T2 runs will add the orange series).

## 03:07 UTC: N-body gravity LM finished; page LM band built

lm_grav_nbody (mixer grav, mode nbody, 8 heads, d_head 3, no value dims): final val 1.890
(582,624 params, 3,761 s). Curve: 2.494 / 2.447 / 2.360 / 2.268 / 2.105 / 1.993 / 1.930 / 1.890
at steps 250 / 500 / 750 / 1000 / 1500 / 2000 / 2500 / 3000. Worse than restricted with values
(1.740) and softmax (1.566). Still falling at the end (0.04 nats over the last 500 steps).

Page: added a band for the Level 0 LM (web/template.html, third script block), hidden until
built with --lm. experiments/export_lm.py exports it and computes the reference in float64
from the exported (rounded) numbers; the page reproduces it to 1.2e-14 (smoke model) and
the greedy continuation matches. Export also compares the validation loss of the trained
float32 model with the exported float64 model (smoke: 2.509143 vs 2.509140).
Caveat for the report: the Level 0 LM is trained and evaluated with 64-character windows,
the transformers with 128, so their losses are not exactly comparable (positions early in a
window have less context). Comparisons with the n-gram models are unaffected.

## 03:10 UTC: Gauss-law test now tests the library

The old test checked a formula written inside the test, not the code. Moved the kernel into
gravity.gauss_kernel (same expression as before: exp(-p log1p(r2/eps^2))), used by GravMix,
and the test now calls it: force r*k(r) ~ eps^D r^-(D-1) at large r (D = 7), and
k = eps^3 * plummer_kernel in D = 3. 41 tests pass. No run has used law="gauss" yet
(lm_grav_rv_gauss is queued), so no result depends on the old code path.
Report: fixed the description of that test; Table 2 now says "pairwise forces equal and
opposite (N-body variant)" instead of the imprecise m_i a_i = -m_j a_j.

## 03:12 UTC: MNIST test-set halves; documentation not checked

Our MNIST test set is in the original IDX order (first test labels 7, 2, 1, 0, 4, 1, 4, 9, 5, 9;
first training labels 5, 0, 4, 1, 9, ...). The first 5,000 test images are harder for both
models measured (Newtonian 96.14% vs 98.10%; eval CNN 98.06% vs 99.32%). I wanted to compare
this with the MNIST web page's description of how the test set was assembled from NIST SD-1 and
SD-3, but could not read it: yann.lecun.com returned 503 to WebFetch and reset the connection to
curl, and web.archive.org is refused by WebFetch. I did not cite the page from memory. The
report states only the measurement, limited to the two models.
Also removed "which is the scale of a stroke" (unmeasured) from the launch-precision paragraph.

## 03:15 UTC: correction: momentum ResNets and leapfrog networks

Checked the update rules in the full texts (methods sections, via a fetch of the arXiv HTML):
- Sander et al. 2021, Eq. (2): v_{n+1} = gamma v_n + (1 - gamma) f(x_n), x_{n+1} = x_n + v_{n+1}.
  With gamma = 1 the force disappears, so my claim "kick-drift = momentum ResNet with gamma = 1"
  was wrong. Their Section 3.3: as gamma -> 1, rescaling f -> f/(1 - gamma) gives a symplectic
  scheme. The kick-drift step is that limit. Fixed in report 3.2 and 7 and in the
  orrery/transformer.py docstring.
- Chang et al. 2018, Eq. (16)-(17): leapfrog network Y_{j+1} = 2Y_j - Y_{j-1} - h^2 K^T sigma(K Y + b).
  That is our kick-drift step for one particular force, so their network is a special case of
  ours, not the reverse as I had written. With sigma = tanh the force is that of isothermal
  sheets with unit density factor (our SheetMLP has an extra non-negative scale per sheet).
Lesson: a claim about another paper's equations needs those equations in front of me.
Also verified by web search (abstract level): Wright 2022 (optical, mechanical, electronic;
fixed "acoustic"), Haber & Ruthotto 2017/2018, Jin 2020, Xu 2022, Gomez 2017, Liu 2022,
Lipman 2022, Ho & Salimans 2022, Geshkovski 2023, Kang 2023, Latifi Jebelli 2026
(arXiv 2607.13295), Zhang 2026 (arXiv 2603.04805).

## 03:16 UTC: reflection

Errors so far today, all caught by checking rather than by luck: a misattributed citation
(MacKay for Maclaurin), an inferred cause of death for a run, an assumed default
(sample_steps), a test that tested its own formula, a wrong reading of two papers' update
rules, and two statements about seed variation that I never measured. Common cause: writing
from memory or from inference at the moment of writing. Fix in practice: (1) the rule from
02:00 (look up at the moment of writing), (2) a claims audit as a separate pass before the
final PDF (added to PLAN.md), (3) for any claim about another paper's content beyond its
abstract, read the relevant section first or drop the claim.

## 03:23 UTC: queue changes

- Reordered (backups in trash/queue_before_reorder_0310.txt and _0325.txt): after the Level 0
  LM come the classifier controls (reservoir, T = 1, T = 2), the moons read-out and a second
  seed of the main classifier, then the Level 1 LM, the generator comparisons, the MNIST ViTs,
  the two benchmarks, the CIFAR ViTs, the LM ablations, the H scan and Fashion-MNIST.
- Added lm_newtonian_T0: the Level 0 LM with 0 leapfrog steps. Without motion the read-out
  sees only the current character, so this model can be at best a bigram model; the gap to
  lm_newtonian measures what gravity contributes.
- Rough finishing estimate for the whole queue (my inference from step times so far): early
  afternoon UTC.

## 03:31 UTC: restricted gravity LM (no values) finished

lm_grav_restr (8 heads, d_head 3, no value dims): 1.924 (594,912 params, 2,097 s).
Curve 2.497 / 2.413 / 2.282 / 2.218 / 2.169 / 2.126 / 2.072 / 2.027 / 1.992 / 1.963 / 1.940 / 1.924
every 250 steps. Report 6.2 now interprets the four rows: values matter most (1.924 -> 1.740,
confounded with heads 8 -> 4 and size); N-body vs restricted 0.034 nats, not interpreted.
lm_newtonian started 03:30.

## 03:40 UTC: dropped the generator field control; added LM second seeds

flow_mnist_newtonian_field would decode the gravitational field at 128 launch points with a
learned linear map to 784 pixels (about 301,000 numbers), while the star generator decodes with
a 3-number camera. So it does not isolate the contribution of the motion; it is a bottlenecked
linear denoiser. The motion question has an analytic answer: with no motion the photograph is a
function of (t, class) only, so every sample of a class would converge to the same image.
The sample diversity of the main run (to be measured from samples_grid.npy: pairwise distances
within a class against real test images) is the direct evidence that the estimate uses the
noisy image. Dropped the run (commented out in jobs/queue.txt; backup
trash/queue_before_drop_0342.txt).
Added lm_softmax_s1 and lm_grav_rv_s1 (seed 1; validation windows are fixed by their own seed,
so the evaluation set is identical) to measure seed-to-seed variation for the headline LM
comparison.

## 03:51 UTC: loss by position (how much history the LMs use)

experiments/loss_by_position.py evaluates a run on train_lm's validation windows (seed 1234,
40 x 32 windows) and records the mean loss at each window position; its overall mean matches
final_val_loss to 1e-4 (asserted; matched to 4 decimals for all four runs). Old configs lack
later options (law); filled from train_lm.get_args() defaults, which equal the old behaviour.
Binned by history h = position + 1 (1, 2, 3, 4, 5-8, 9-16, 17-32, 33-64, 65-128):
  softmax     2.593 2.156 1.907 1.724 1.632 1.542 1.555 1.537 1.549
  grav rv     2.589 2.193 1.947 1.840 1.799 1.720 1.733 1.720 1.726
  grav nbody  2.582 2.247 2.016 1.939 1.928 1.889 1.891 1.874 1.876
  grav restr  2.585 2.215 2.087 1.988 2.000 1.929 1.916 1.902 1.913
  n-gram at h = 1..5: 2.482 2.046 1.779 1.750 1.979
Findings: no model improves beyond the 9-16 bin; count models beat all trained models at
h <= 3 (my guess: short histories are 3/128 of training predictions); gap softmax vs grav rv
grows with history: 0.04 at h = 2-3, 0.12 at h = 4, ~0.18 from h = 9. Per-position noise
about +-0.04 (one position over 1,280 windows), smaller in wide bins.
Figure docs/figures/lm_history.png; report 6.2 updated.

## 03:55 UTC: physical time scale of the classifier (report 4.4)

Model units: G = 1, pixel spacing 1, fully inked pixel mass = upsilon = 1.4282 (trained,
model.pt log_upsilon). With spacing L and a full pixel of mass rho L^3 (a cube of density rho
filling its cell), one time unit = sqrt(L^3/(G M)) with M = rho L^3/upsilon, i.e.
sqrt(upsilon/(G rho)), independent of L. Flight T = 3: water 13,878 s = 3.85 h; osmium
(22.59 g/cm^3, Guinness and Wikipedia via web search) 2,920 s = 48.7 min. G = 6.674e-11.

## 04:12 UTC: preview of the main star generator from checkpoints

Small checks on flow_mnist_newtonian's EMA weights (100 samples, 10 per class, evaluation CNN,
same sampler as train_flow; scratch script, 1 thread):
  step 1750, guidance 2: 70%    step 2000, guidance 2: 80%    step 2000, guidance 1: 85%
  (the last two share weights and noise; 100 samples, so differences of ~5 points are noise)
Pilot (64 stars, 400 steps) for comparison: 77.0% of 200 samples. Samples look like thick
blobs: camera at step 1750 b = 1.45, s = 0.92, s_z = 0.62 (EMA); pilot b = 0.95, s = 1.18,
s_z = 0.69. My guess: more stars and a brighter exposure saturate. No change to the run.
To do after the run: evaluate the final model with guidance 1 as well as 2.

Observation (exact): the last Euler step starts at t = 1 - 1/K, so its step length equals
1 - t and the finished image is the guided estimate itself: x_1 = 2 x1_hat(class) -
x1_hat(no class), clipped to [-1, 1]. Without guidance every sample is literally one
photograph of the star field.

## 04:17 UTC: generator evaluation refactor; guidance-1 evaluations queued

- The sampler (velocity, sample) moved from experiments/train_flow.py to orrery/flow.py;
  data loading and model building became functions (load_data, build_model); the
  end-of-training evaluation moved to experiments/eval_flow.py (evaluate()), which can also
  run on a finished run's ema.pt at another guidance weight (eval_w<w>.json).
- Checked: the old script (git HEAD) and the new one on the same tiny config (8 stars, 20
  steps, n_eval 20) give identical final.json numbers and an identical sample grid; eval_flow
  on the saved weights reproduces them exactly; export_flow.py output for the pilot is
  byte-identical; 41 tests pass. Smoke files in trash/smoke_flow_refactor/. The running
  flow_mnist_newtonian process keeps the old code in memory; a resume would use the new code,
  which is equivalent.
- Queued guidance-1 evaluations of all four generators (backup of the queue:
  trash/queue_before_evals_0430.txt): the star generator's after lm_hamiltonian, the other
  three after vit_cifar_grav_rv, so that each starts after its training run has finished.
  eval_flow.py fails loudly if ema.pt is missing.

## 04:51 UTC: Level 0 language model finished; page and artifact updated

- lm_newtonian: final 2.1009 (best 2.0993), 7,209 params, 3,382 s (slowed by my own analyses).
  Curve 2.238 2.179 2.166 2.146 2.115 2.124 2.117 2.112 2.109 2.101 2.099 2.101.
  Export: float32 vs float64 val loss 2.100865 / 2.100866; greedy text identical.
- lm_newtonian_T0 (0 leapfrog steps): 2.4799 in 12 s of training; the bigram level (counts
  2.482), as it must be. Gravity is worth 0.38 nats.
- Loss by position (binned): 2.894 2.510 2.262 2.129 2.099 2.042 2.089 2.078; control
  2.510 2.489 2.473 2.438 2.487 2.470 2.489 2.477. At h = 1 worse than the control (my guess:
  the shared read-out rarely sees an unpulled constellation).
- lm_reach.py (trained model, pull of characters more than k back switched off): k = 0: 4.384,
  1: 3.013, 2: 2.456, 3: 2.260, 4: 2.180, 6: 2.127, 8: 2.112, 12: 2.104, 16: 2.102, 32: 2.101,
  63: 2.101 (equals the recorded loss). Trained launch points stayed ~1 apart (0.84-1.03);
  softened point pull at distance 8 is 46 times weaker than at distance 1 (eps 0.5).
- lm_masses.py: total masses 1.49 (&) to 8.16 (Z), initial 2.40; no pattern I can explain,
  so not in the report.
- sample_words: softmax 90%, grav rv 75%, nbody 73%, restr 69%, Level 0 71%, Level 0 without
  motion 36% (one sample each, ~120 words; favours short common words).
- Page: built with --lm lm_newtonian (title "Gravity reads, draws and writes"); verify_page:
  LM logp within 3.5e-14 of float64 PyTorch, greedy identical, no console errors; writing 300
  characters takes 6.8 s. Artifact 4d8ac655 updated: version 1798001466-786e (generator still
  the pilot; swap in flow_mnist_newtonian when it finishes).
- Report 6.4, 6.5, summary point 3 and the history figure updated. Text samples in the PDF
  set in footnotesize so 95-character lines fit.

## 04:54 UTC: reservoir control finished

nc_mnist_h64_reservoir (random launch conditions of seed 0, upsilon fixed at 0.5, only the
3,850 read-out numbers trained): test 93.14% (val 94.86%), dt/4 93.14%, energy error median
7.6e-5; 1,534 s. Logistic regression on pixels 92.24%, field control 91.89%, trained 97.12%.
Report 4.2 filled; Tanaka et al. 2019 (Neural Networks 115, 100-123, arXiv 1808.04962)
verified by web search. nc_mnist_h64_T1 started 04:52.

## 05:15 UTC: the user's inference rule; new direction

User message (verbatim): "All computations should run at inference time by evolving the dynamical
system forward in time from some initial condition. Training can be done any way you want. Major
Bonus points if training is ALSO done with celestial mechanics, but it's not required." (The
message was cut off after "use as many agents as you need b"; I asked whether more followed.)

My reading (stated to the user): a model's answer must come from one forward evolution of the
gravitational system, followed only by reading the final state (which body is highest; a
photograph of the stars). Linear read-outs, neural layers and outer loops of arithmetic around
the simulation do not qualify.

Where the existing models stand:
- Classifier (97.12%): linear read-out. Does not qualify. The moons read-out (class = highest
  of 10 moon bodies) does; queued next (nc_mnist_h64_moons, trainable masses, backprop).
- Star generator: 20 Euler steps of flow matching around the flights, plus guidance arithmetic.
  Does not qualify. New: a single-flight generator (noise = initial state of K heavy bodies,
  stars launched from trained class-dependent positions, sample = photograph at the end).
- Level 0 LM (2.101): linear read-out. Does not qualify. New: moons read-out (65 moons per
  position, score = final height), trained on 8 random positions per window for cost.
- Level 1 / Level 2 models (LayerNorm, linear maps, MLPs): do not qualify. Their queued jobs
  are held (commented out with a "held 05:15" prefix in jobs/queue.txt; backup in
  trash/queue_before_physical_0515.txt).

Training by celestial mechanics ("echo"): for a Hamiltonian system with fixed masses and a
static external field, kick-drift-kick leapfrog is exactly symplectic (J^T Omega J = Omega) and
reversible (R Phi R = Phi^-1). Hence dL/dz0 = Omega R J(R z_T) R Omega^-1 g: the gradient with
respect to the initial state is measured by running the same physics forwards from the
time-reversed final state with a small injected error, and comparing the arrival with the
time-reversed initial state. In (q, p): inject q_e = q_T - delta g_p, p_e = -p_T - delta g_q;
dL/dq0 = -u_p, dL/dp0 = -u_q, u = d(arrival)/d delta (central difference of +delta and
-delta). Check by hand on a 1-D free particle (H = p^2/2, L = q_T): gives dL/dq0 = 1,
dL/dp0 = T, correct. Parameters of H that enter V linearly (Upsilon) become frozen coordinates
whose momentum collects the gradient. Exact for the discrete map, not only as dt -> 0. Does not
hold for the causal (restricted) LM: a non-symmetric mask breaks the symplectic structure.

Literature: this is Hamiltonian Echo Backpropagation (V. Lopez-Pastor and F. Marquardt,
"Self-learning machines based on Hamiltonian echo backpropagation", Phys. Rev. X 13, 031020
(2023), arXiv 2103.04992). I read Sections I-VI.B (pages 1-16 of arXiv v2). Their scheme:
forward pass; inject the error by a brief "cost-function Hamiltonian"; time-reverse (phase
conjugation); let the echo run; time-reverse again; the deviation of the echo from the initial
state is the gradient (their eq. 22); a dissipative "decay step" turns it into an SGD update.
Their proof is in continuous time with Green's functions of the linearised dynamics. In the
1-D example above, their recipe (inject before the flip, with epsilon) and mine (inject after
the flip, with -delta) give the same update. Differences in my version: discrete leapfrog map
(exact), central difference of two echoes, Adam outside the physics instead of a decay step,
and the trainable parameters are the bodies' own launch states.

Build workflow wf_ea2a9fdf-52c launched 05:14: echo trainer (orrery/echo.py, train_echo.py),
LM moons read-out, single-flight generator, each independently verified.

## 05:24 UTC: flight-time ablation finished

nc_mnist_h64_T1 (10 steps of 0.1): test 95.38%, val 96.42%, dt/4 95.33%, Upsilon 5.07, 521 s.
nc_mnist_h64_T2 (20 steps): test 97.00%, val 97.50%, dt/4 97.01%, Upsilon 2.45, 920 s.
(T = 3, the main model: 97.12%, Upsilon 1.43; T = 0, field read-out: 91.89%.)
Upsilon T^2: 5.1, 9.8, 12.9: shorter flights compensate partly with stronger gravity.
Figure 2 redrawn; report 4.2 filled. nc_mnist_h64_moons started 05:17.

## 05:23 UTC: my own check of the echo identity (independent of the agents' code)

Scratch script /tmp/claude-0/s/090941981747/scratchpad/my_echo/check.py: 5 bodies with fixed
masses, mutual Plummer gravity (eps 0.7), 7 static sources of mass Upsilon * b, 40 leapfrog
steps of 0.1, loss = random linear function of (q_T, p_T) plus a term nonlinear in q_T.
Echo (float64, central difference, delta 1e-5) against autograd: relative errors 5.4e-9
(dL/dq0), 1.6e-9 (dL/dp0), 8.1e-9 (dL/dUpsilon: -0.57401635 vs -0.57401635). Unperturbed
echo returns to (q0, -p0, pi = 0) within 2e-15.

## 05:25 UTC: page template split into parts

web/template.html is now web/parts/{head,classifier,generator,lm,foot}.html plus
{classifier,generator,lm}.js and tail.html; web/build.py assembles them (assemble()). The
reassembled template equals the old one exactly (asserted). Reason: a page workflow can give
each band to a separate agent without edit conflicts. Old template in
trash/template_before_split_0525.html. The rebuilt page differs from the previous build only
by the new reservoir row (93.14%) in the comparison table.
Also: fig_moons_classifier added to make_figures.py (moons' heights over time; runs when
nc_mnist_h64_moons has final.json).

## 05:26 UTC: mistake, timestamps

I headed a NOTES entry "05:33 UTC" when the clock said 05:25: I had estimated the time
instead of reading it. Corrected (and the trash file name). Rule added to the 02:00 rule:
every time stamp in NOTES, file names and the report comes from `date -u`, run right then.

## 05:43 UTC: the echo also trains masses; a closed-system language model

Trainable masses do not break the echo. In the extended phase space (q, m, Upsilon; p, pi_m,
pi_U) the drift q += h p/m, pi_m += h p^2/(2 m^2) is the exact flow of T(p, m) = p^2/2m and the
kick p -= h dV/dq, pi_m -= h dV/dm is the exact flow of V, so kick-drift-kick is still
symplectic and reversible and its (q, p) part is the ordinary leapfrog. Hence dL/dm = -u_{pi_m}
at fixed momenta; at fixed launch velocity add v0 . dL/dp0. pi_m accumulates v^2/2 - phi along
the flight: the action of the body per unit mass.
Check (scratch check_mass.py; 6 bodies, 7 static sources, 40 steps, float64, delta 1e-5; loss
with q_T and v_T terms): relative error against autograd 9.4e-10 (q0), 1.2e-9 (v0), 1.4e-9 (m).
The docstring of orrery/echo.py (agent build) says trainable masses break the method; that is
wrong and must be corrected when the build is done.

Consequence for the language model. The causal mask (earlier characters do not feel later ones)
exists only so that one flight can train 64 predictions. If one flight predicts one character
(the next one), no mask is needed: the last n characters' constellations and the moons form a
closed N-body system with Newton's third law intact, and the echo is exact for it. The slots no
longer need to lie on a line either: the constellations can surround the moons, so that older
characters are not 46 times weaker (see the reach ablation). Window of about 16 characters.
Plan: build this ("closed LM") after the current build workflow; extend the echo to masses.

## 05:56 UTC: one flight function, three machines, a C simulator

- orrery/flight.py: fly(q0, v0, m, src, msrc, ..., grad="autograd"|"echo"). A flight is
  differentiable by backpropagation or by two further flights (a torch.autograd.Function whose
  backward pass is the echo). Gradients for launch positions, velocities, masses of the moving
  bodies and masses of the pinned sources. Blocks: the first n_massive bodies interact with
  everything, light bodies (moons, stars) do not see each other; all pulls mutual.
- tests/test_flight.py: accelerations and potential slopes against the plain formulas; echo
  against autograd (float64, relative 1e-7) for n_massive = 0, 3, N, with and without sources;
  for independent test particles the mass gradient is zero (equivalence principle), which the
  echo reproduces; momentum conservation; C engine against PyTorch to 1e-11.
- Mistake found while testing: my timing script reported the echo 100% off. The script reused
  the same float32 leaves (t.to(float32) returns t itself), so gradients of two runs added up.
  With copies: echo 6.6e-8 and 2.6e-8 from float64 autograd; float32 autograd 1.7e-5 and 4.0e-7.
- The error signal must be scaled by velocity, not momentum: with moons of mass 0.01 a momentum
  step threw them 100 times farther and the central difference lost a digit (1.2e-6 against a
  1e-6 tolerance).
- orrery/nbody.c (compiled on first use by orrery/nbody.py): the simulator as a black box. The
  echo never differentiates it. One loaded thread, forward + gradient per flight: reader (250
  moons, ~200 inked pixels, 30 steps) 8.9 ms against 47 ms for PyTorch autograd; writer (160
  massive bodies, 260 moons, 8 steps) 4.7 against 22 ms.
- orrery/machines.py: DigitReader (10 swarms of moons fall through the image; highest centre of
  mass), DigitPainter (heavy bodies with random launch deflect light stars; photograph),
  TextWriter (last 16 characters' constellations, hidden bodies, 65 swarms of moons; highest
  swarm; no causal mask, so the system is closed). tests/test_machines.py: the echo matches
  autograd for every trained parameter of all three; no flight means no dependence on the input;
  Gumbel noise on the height readings samples exactly from the softmax.
- experiments/train_machine.py: one training script for the three, --grad echo|autograd, data of
  step s depends only on (seed, s).
- Pilots at 14x14 (300 steps, validation): one moon per class with 64 probes 43.5% / 57.4% at
  steps 100 / 200 (stopped there); 25 moons per class, no probes 68.2% / 81.3% / 82.6% at 100 /
  200 / 300. So: swarms. nc_mnist_h64_moons5 taken off the queue.
- First single-flight generator (agent build, 400 steps, 3.5 min): 95.5% of 200 samples read as
  intended, diversity 0.37 of real digits; no flight: 90.0%, diversity 0.

## 06:07 UTC: a faster echo; fair baselines for the writer; two runs stopped

- Memory mistake: train_machine.py compared the two gradients on the reader's full first batch.
  Backpropagation stored every step of 128 flights and took 7.4 GB; the kernel killed the pilot
  (exit 137). The comparison now uses 8 examples. The echo itself stores only launch and final states.
- Echo variants on partly trained machines, 16 flights, one loaded thread, error relative to
  float64 backpropagation:

  | variant | writer: error | time | reader: error | time |
  |---|---|---|---|---|
  | backpropagation, float32 | 2.8e-6 | 0.58 s | 6.6e-7 | 1.06 s |
  | 2 echoes, float64 | 1.9e-7 | 0.062 s | 8.8e-7 | 0.30 s |
  | 1 echo, float64 (step x10) | 1.7e-6 | 0.056 s | 9.4e-7 | 0.21 s |
  | 2 echoes, float32 | 6.3e-3 | 0.024 s | 3.9e-4 | 0.11 s |
  | 1 echo, float32 (step x10) | 3.7e-2 | 0.018 s | 3.2e-3 | 0.06 s |

  Times are from a machine shared with other runs, so only the ratios mean something. Training
  will use float32 (two echoes for the writer, one for the reader); evaluations use float64.
- My first version of this measurement fed the reader raw 0..255 pixels (gradient size 3e9,
  every variant 100% wrong). load_mnist returns raw pixels; train_newtonian.load scales them.
- Baselines that see the same 16 characters as the writer (experiments/baselines_window.py),
  validation loss over all 111,524 predictions: log-linear model (67,665 numbers) 2.186; one hidden
  layer with 6,017 numbers 2.130.
- Stopped nc_mnist_h64_moons at step 1,180 of 1,716 (validation 75.1% at step 1,000): one moon
  per class is far behind swarms of 25.

## 06:33 UTC: the writer's time step was too coarse; pilots; page parts for the three machines

- The reviewers of the flight core (workflow wf_460a7674-eeb, still running) flew my writer pilots with
  finer time steps. The writer was exploiting the integrator's error. Trained with 8 steps of 0.25
  and softening 0.5 it had a validation loss of 2.40; flown with 16, 32 and 64 steps of the same total
  time the same launch gave 2.81, 2.90 and 2.90, and the highest swarm differed in 61% of the cases.
  Its answers were a property of the coarse map, not of gravity. The reader, the painter and the XOR moon do
  not have this problem at their steps.
  - Rule from now on: every machine is also evaluated with a four times finer step, that number is
    the one to report, and the writer is trained with a step that resolves the motion (pilots:
    softening 1.0; or 16 steps; or half the flight time).
- The reviewers also found that the pulls between moons, which the writer left out, are not
  negligible (260 moons of mass 0.01 were a tenth of the total mass). The writer now is a full
  N-body system: everything attracts everything.
- Pilots, validation, all trained by the echo in single precision (28 x 28 reader: 1 epoch, 430 steps of
  128; writer: 800 steps of 256, loss on 4,000 positions, unresolved step, so only for comparison
  among themselves):

  | pilot | trained numbers | result |
  |---|---|---|
  | reader, 25 moons per class, learning rate 0.1 | 1,502 | 95.2% |
  | reader, 100 moons per class, learning rate 0.1 | 6,002 | 96.0% |
  | writer, one table of constellations for all places, rate 0.03 / 0.1 | 5,521 | 2.393 / 2.323 |
  | writer, own table for each of the 16 places, rate 0.03 / 0.1 | 60,121 | 2.242 / 2.158 |

- Baseline with as many numbers as the second writer: one hidden layer on the same 16 characters
  (59,065 numbers, 5.1M examples) reaches 1.797.
- Painter: giving every training digit its own guessed launch, started at random, collapsed within an
  epoch: random guesses teach the machine to ignore the launch (nearest-sample error 0.196 against
  0.202 for the average sample). The guesses now start from the nearest of 16 random launches.
- Linux groups processes by session for scheduling, so `nice` compares only within a session. Each
  background run now starts with setsid.
- web/parts/flight.js: the flight and the one-sided echo in JavaScript, checked against
  orrery/flight.py by web/verify_flight.py (states agree to 1.5e-15, gradients to 4.3e-6). The page
  is rebuilt around the machines that follow the inference rule: XOR, reader, painter, writer, and
  a small reader that learns in the browser. The parts for the older models are in trash/.
- Stopped workflow wn2k1f7pz (its remaining checks were of superseded code).

## 06:46 UTC: main runs started; first review findings; a scripting mistake

- Mistake: I edited sweep.sh while four instances of it were running. Bash reads a script as it
  runs it, so the old instances resumed at shifted offsets: they wrote "ne.py: command not found"
  over their stdout logs and recorded each run twice in done.txt. The training runs had finished
  normally and their results/<name>/log.jsonl files are complete; only the stdout copies were lost.
  Rule: never edit a shell script that has running instances; write a new file (launch.sh).
- First reviewer (machines and the inference rule) of workflow wf_460a7674-eeb, ten findings. Fixed in
  the development copy: the writer's coarse step (now resolved, see below); moons now attract each
  other (full N-body writer); dt=0 was treated as "not given"; negative pixels now raise an error
  in the reader (they would be repelling masses); the painter's final evaluation now also flies
  with a 4x finer step; corrected text: the launch scales the input (brightness times one
  mass-to-light ratio; noise times one width per body and axis), the read-out is an observation
  (an average height per swarm, or a photograph), "depth of field" is a sheet of light of trained
  thickness, the camera has three trained numbers, and kappa matters for the writer's sampled
  text and its loss in nats. Also found by me while drawing samples: DigitPainter.draw_launch drew
  float32 noise for a float64 machine.
- The reviewer measured that the average over a swarm matters: one reader gets 92.2% from the
  mean height of 25 moons, 25.8% from the single highest moon. And that the painter's look-up
  table alone (no flight) draws 7 of 10 classes recognisably; the flight improves them and gives
  all the variation. Both belong in the report.
- Reader at its step: 999 of 1,000 validation answers unchanged at dt/4 (r_m25_lr1), 300 of 300 (r_m100_lr1).
- Writer pilots, full N-body, 800 steps (validation loss on 4,000 positions; at the training step, at
  a 4x finer step):

  | flight | loss | finer step |
  |---|---|---|
  | softening 1.0, 8 steps of 0.25 | 2.192 | 2.212 (gap growing: 0.005, 0.016, 0.019) |
  | softening 0.5, 16 steps of 0.125 | 2.233 | 2.256 |
  | softening 0.5, 8 steps of 0.125 (flight time 1) | 2.219 | 2.220 |

- Painter pilots (validation, 1,000 samples): IMLE (nearest of 16 samples) at step 860: nearest-sample
  error 0.161, class accuracy 99.2%, CNN-FD 651.6; guessed launches with 3 Langevin moves at step 1,290:
  0.167, 98.1%, 658.6. IMLE is chosen: as good, and it launches from standard normal noise, without
  the per-class covariance matrix that the other objective puts before the flight.
- Main runs (development copy, exact code under scratchpad/snapshots/<name>, hashes in
  results/<name>/code.sha256), all trained by the echo in single precision:
  - reader_main: 100 moons per class, 8 epochs (3,432 steps of 128), one echo, rates 0.1 / 0.03.
  - writer_main: own constellation table for each of 16 places, 2 moons per character, 8 steps of
    0.125, 20,000 steps of 256 (5.1M examples), two echoes, rates 0.1 / 0.03, 2 threads.
  - painter_main: IMLE, 10 epochs (4,290 steps of 128), two echoes.

## 06:58 UTC: the writer's main run broke down; cause and test of a fix

- writer_main (20,000 steps, learning rate 0.1, softening 0.5, 8 steps of 0.125) was stopped at step
  2,800. Training loss (running mean): 2.42 at step 800, 2.60 at 2,000, 2.78 at 2,800. Validation
  loss on 4,000 positions: 2.440 at step 1,000, 2.581 at step 2,000. kappa fell from 3.1 to 0.68.
- Measured on the checkpoint of step 2,700 (scratch diag/writer_diag.py, 8 windows): the echo's
  gradient differs from float64 backpropagation by 214% (relative, all parameters; 0.1 to 0.2% for
  the moons' launch states). Median energy error of a flight 5.9%, largest 1,900%. Heaviest body
  3,215, against 0.1 at the start; launch speeds 9 (rms).
- Trained masses in the 800-step pilots: heaviest body 4.3 to 15.6 (diag/masses.py). They had begun to
  grow there too, but the cosine schedule ended the pilots before it did harm. The pilots were
  therefore no test of a long run. That was my mistake in choosing the main run from them.
- Explanation (inferred): near a body of mass M the softened pull gives oscillations of frequency
  sqrt(M / eps^3), so omega dt = 0.35 sqrt(M) here; leapfrog is unstable above 2, that is M > 32.
  Heavier bodies make the flight unresolved and sensitive, and in sensitive flights the echo fails
  (found by the mathematics reviewer on small chaotic systems). Not separated: how much of the damage
  came from the wrong gradients and how much from the learning rate.
- The dt/4 check did not see it: at step 2,000 the losses at dt and dt/4 were 2.581 and 2.576.
  A check of the echo against backpropagation during training is needed as well.
- Test of a fix: every trained mass is kept at or below 1 (omega dt <= 0.35) by clamping after each
  step. Two runs on the full 20,000-step schedule, learning rates 0.1 and 0.03 (code:
  scratch snapshots/writer_cap), with the echo compared to backpropagation at every validation.
- The core review is complete (4 reviewers, 4 skeptics). Of 46 reported defects the skeptics refuted
  9, all of them about cases that cannot occur here or statements that are not false. The fix list is
  being applied by a separate workflow (wf_2204ae33-f8b).

## 07:10 UTC: capped writer holds; painter is blurred; next pilots queued

- Writer with every mass kept at or below 1, 20,000-step schedule, validation on 4,000 positions
  (training step / quarter step): learning rate 0.03: 2.377, 2.275, 2.240, 2.242 / 2.247 at steps 500,
  1,000, 1,500, 2,000. Learning rate 0.1: 2.488, 2.476 at 500 and 1,000, stopped there. The echo
  differs from backpropagation by 1 to 3% (0.03) and 4 to 6% (0.1). Launch speeds still rise (3.3 rms).
- A cap of 4 instead of 1 is being tried at learning rate 0.03 (snapshots/writer_cap4).
- Memory for one gradient on four windows of the writer: backpropagation 86 MB at 8 steps, 1,510 MB at
  128; echo at most 0.25 MB at any length (results/echo_memory).
- Step-size check repeated with my own script: first writer 2.758 at its own step, 3.215 with 64
  steps; its answer agrees with the resolved flight in 23% of cases. Present setting: 2.305 and
  2.304, 96% (results/writer_pilot_first, writer_pilot_present).
- Painter at step 2,145 of 4,290: all classes recognisable, but blurred (28% of pixels are grey, 9% in
  real digits). Guess: each digit is matched to the nearest of only 16 launches. Test: all digits of
  a class in a batch share one pool of 200 launches (same number of flights). Queued after the
  reader (snapshots/painter_pool, pilots_b.sh).
- Writer pilots queued after the painter (pilots_a.sh): 2,000 steps with complete decay; base,
  6 moons per character, twice the flight time, 16 bodies per character.

## 07:17 UTC: the single-precision echo used too small an error signal

- The echo's error in the capped writer grew from 1.4% to 5% between steps 500 and 3,000. In double
  precision two echoes agree with backpropagation to 7e-8 on the same checkpoint, so the flights are
  healthy and the error is rounding in single precision (scratch diag/echo_error.py).
- Relative error of the launch and mass gradients, two echoes, single precision, against the size of
  the error signal in units of the present one (diag/signal_size.py; 8 examples each):

  | size | writer, step 3,000 | writer, untrained | reader, step 1,500 | painter, step 2,600 |
  |---|---|---|---|---|
  | 1 | 4.9% | 1.2% | 0.05% | 23% |
  | 4 | 1.2% | 0.30% | 0.13% | 6.9% |
  | 8 | 0.6% | 0.17% | 0.12% | 4.4% |
  | 16 | 1.1% | 0.13% | 0.48% | 2.0% |
  | 32 | not measured | 0.39% | 1.9% | 1.4% |

- Decision: 16 for two echoes in single precision. Double precision and one echo stay as they are
  (one echo: the reader's error is 2.1% at the present size, its best).
- painter_main is training with the old size, so its flight gradients carry an error of about 23%.
  The logged agreement (0.2%) hid this, because three camera numbers dominate the gradient's norm.
  The protocol reviewer had pointed this out. The final painter is to be trained with the new size.
- cap_lr03 reached 2.189 at step 3,000 (quarter step 2.194). Cap 4: 2.374, 2.265, 2.217 at steps
  500, 1,000, 1,500, against 2.377, 2.275, 2.240 with cap 1.

## 07:20 UTC: launch speeds drift; what the writer has learned about old characters

- cap_lr03 at step 3,500: 2.205 at the training step, 2.220 at a quarter step; the gap jumped from
  0.005 to 0.015 while launch speeds rose to 3.8 (rms). Stopped at about step 3,900 (log in
  results/writer_cap1_lr03); cap4_lr03 continues as the long-run test.
- Bodies of the checkpoint at step 3,500 (scratch diag/speeds.py, 200 windows), newest slot first:
  mass per slot 6.4 5.4 3.6 2.4 1.3, then 0.8 to 1.0 for all older ones (0.8 at the start); launch
  distance 1.8 for the newest, 4 to 7 for the oldest; launch speed 2.6 for the newest, 4 to 6 for
  the older ones. The writer has put its mass into the newest characters.
- Guess: the speeds of the old slots are drift. Adam gives every number an update of about the size
  of the learning rate, so numbers whose gradient is mostly noise make a random walk. Test: pilot
  a_decay, decoupled weight decay 0.1 on launch velocities only, against a_base without it.
- Pilots (2,000 steps, complete cosine decay, learning rate 0.03, cap 1, larger error signal; code
  scratch snapshots/writer_sig): a_base, a_decay now; a_moons6 (6 moons of 0.0033 per character),
  a_K16 (16 bodies of 0.05 per character), a_long (twice the flight time) after the painter.

## 07:23 UTC: paused at the user's request

All trainings and agents stopped. State, checkpoints, unmerged code and next steps: wip/README.md.
