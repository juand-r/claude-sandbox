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
