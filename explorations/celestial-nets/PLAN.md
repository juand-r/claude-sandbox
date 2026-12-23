# Plan: neural networks built from celestial mechanics

Started 2026-12-22 23:45 UTC. Autonomous 24-hour run (user check-in the next day at 5:30).
Hardware: 4 CPU cores, 15 GB RAM, no GPU. Every experiment must fit this budget.

## Interpretation of the request (my inference, stated so it can be corrected)

"Networks that use the computations available in celestial mechanics" is read as:
the forward pass of the network is (or is built from) the dynamics of gravitating bodies.
Bodies are neurons/tokens, masses and initial conditions are weights, time evolution
under Newtonian gravity is depth, and training is backpropagation through a symplectic
integrator. Celestial-mechanics tools that become network components:

| Celestial mechanics                         | Network role                                      |
|---------------------------------------------|---------------------------------------------------|
| Plummer-softened Newtonian gravity          | pairwise interaction (token mixing, like attention)|
| Field of fixed masses / galactic sheets     | per-token nonlinearity (MLP replacement)          |
| Leapfrog (kick-drift-kick) integrator       | layers; exactly reversible, volume preserving     |
| Restricted N-body problem (test particles)  | causal masking, query/key asymmetry              |
| Time reversibility                          | O(1)-memory backpropagation                       |
| Particle-mesh Poisson solver (cosmology)    | sub-quadratic token mixing in 3-D head spaces     |
| Lyapunov exponents / chaos                  | exploding gradients, trainability                 |

## Three levels of "purity" (reported separately, never mixed silently)

- Level 0, Newtonian: only point masses and Newtonian gravity in 3-D. Trainable: masses and
  initial positions/velocities. Input enters as masses (pixel brightness times a
  mass-to-light ratio) or initial conditions. Output: a linear map of measured final
  positions/velocities (or a fully physical readout).
- Level 1, Hamiltonian: gravity plus learned linear coordinate maps and gravitational
  external fields; second-order (leapfrog) dynamics; reversible.
- Level 2, Engineered: gravity used as the mixing module inside a standard architecture
  (LayerNorm, MLP). Compared head-to-head with softmax attention at equal size.

## Phases

- [x] P0 Setup: venv, requirements.txt, data download (MNIST, Fashion-MNIST, CIFAR-10, TinyShakespeare), literature notes.
- [x] P1 Core physics library `orrery/`: softened accelerations, potentials, leapfrog,
      energy; tests (force = -grad potential, momentum and energy conservation,
      reversibility, Kepler period, causal mask, Spitzer sheet field).
- [~] P2 Level 0 "Newtonian computer" classifier on MNIST / Fashion-MNIST.
      Checks: accuracy; does accuracy survive a 4x finer time step (is it really the
      physics, or an artifact of the discretization)?; energy error.
- [~] P3 Gravitational attention (GravMix) + transformer family (first and second order).
      Char-level LM on TinyShakespeare: softmax vs gravity at equal size and budget.
- [ ] P4 Vision: ViT-style classifiers (MNIST, CIFAR-10), softmax vs gravity.
- [~] P5 Generator: flow matching on MNIST with a gravitational backbone; samples,
      classifier-based quality metric; compare to softmax backbone.
- [~] P6 Extras (as time allows): reversible O(1)-memory backprop; particle-mesh mixing;
      Lyapunov/gradient analysis; pure Level 0 language model.
- [~] P7 Interactive page: draw a digit, watch a gravitational system classify it (JS
      integration of the trained Level 0 model); second panel: the star generator draws digits.
- [~] P8 Report: docs/report.md -> LaTeX -> PDF; README; final push.

Legend: [x] done, [~] in progress (see Status below), [ ] not started.

## Phase 2 (from 05:05 UTC Dec 23): the inference rule

The user asked that all computation at inference be one forward evolution of the dynamical
system from an initial condition. Training can be anything; training by celestial mechanics
earns bonus points. Plan:

- [ ] Q1. Classifier with the moons read-out (class = highest moon), backprop, trainable masses
      (queued job nc_mnist_h64_moons).
- [ ] Q2. Echo training (Hamiltonian echo backpropagation on the leapfrog map): orrery/echo.py,
      tests against autograd, experiments/train_echo.py; runs with --grad echo and --grad
      autograd, fixed masses, same seed.
- [ ] Q3. LM with the moons read-out (65 moons per position); control with no flight (unigram).
- [ ] Q4. Single-flight generator (noise = initial state of heavy bodies; photograph of stars);
      control with no flight.
- [ ] Q5. Page: replace the three machines with the physical versions.
- [ ] Q6. Report: restructure around the rule. Level 1 and 2 results move to a secondary
      section, clearly marked as not meeting it.
- [ ] Q7. If time: Fashion-MNIST with the physical classifier; second seeds; echo for the
      generator.

## Status (updated 04:53 UTC Dec 23)

- P2: main model 97.12%, interacting 97.08%, field control 91.89%. dt/4 changes exactly one
  test prediction for both models. Probe read-out along the flight in Figure 2. Physical
  time scale estimate in 4.4. Running: reservoir. Queued: T = 1 and 2, moons, second seed,
  H = 16/32/128, Fashion-MNIST.
- P3: softmax 1.566, gravity restricted + values 1.740, N-body 1.890, restricted 1.924;
  Level 0 LM 2.101 (without motion 2.480, the bigram level); reach ablation: almost all
  of the gain comes from the 8 previous characters. Queued: Hamiltonian, normalised, Gauss
  law, second seeds of softmax and grav rv.
- P4: queued after the generator comparisons (ViT MNIST softmax / grav rv, then CIFAR).
- P5: main star generator at step 2800 of 4000 (done about 06:30 with evaluation).
  Comparisons (softmax, grav rv, Hamiltonian) queued; guidance-1 evaluations queued.
- P6: benchmarks (reversible backprop, particle-mesh) after the MNIST ViTs.
- P7: page with all three machines built and verified; artifact updated (version
  1798001466-786e). To do: swap in the main generator when it finishes; consider guidance 1
  on the page if it evaluates better.
- P8: 6.4 and 6.5 written. Remaining: fill TODOs from runs, renumber figures ("Figure LMH",
  "LMC", "G", "R", "P" placeholders) and tables, final revision passes, PDF.
- [ ] References section: full entries (authors, title, venue, arXiv id), each checked
  against a source; inline citations stay as they are.
- [ ] Claims audit before the final PDF: every sentence with a number, a citation or a
  "because" is checked against its source file or paper; unmeasured things say "not measured".

## Rules for myself

- Log every run (command, config, result) in NOTES.md. Results as JSON in results/.
- Equal-budget comparisons only; report parameter counts and wall-clock.
- Commit and push after each working milestone.
- Training logs go to files, never to the chat.
