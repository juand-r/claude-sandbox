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

## Status (updated 03:57 UTC Dec 23)

- P2: main model 97.12%, interacting 97.08%, field control 91.89%. dt/4 changes exactly one
  test prediction for both models (counted). Probe read-out along the flight: 91.7% at
  t = 0.5 rising to 96.9% at t = 2.5 (Figure 2). Physical time scale estimate added (4.4).
  Queued: reservoir, T = 1 and 2, moons, second seed, then H = 16/32/128, Fashion-MNIST.
- P3: softmax 1.566, gravity restricted + values 1.740, N-body 1.890, restricted 1.924.
  Loss by position done for these four (gap to softmax grows with history; Figure LMH).
  Running: Level 0 LM (2.115 at step 1250, done about 04:25). Queued: Level 0 without
  flight, Hamiltonian, normalised, Gauss law, second seeds of softmax and grav rv.
- P4: queued after the generator comparisons (ViT MNIST softmax / grav rv, then CIFAR).
- P5: main star generator at step 1800 of 4000 (3.45 s/step, done about 06:15). Comparisons
  (softmax, grav rv, Hamiltonian) queued. Generator field control dropped (NOTES 03:42);
  within-class diversity measure instead (pilot 0.73).
- P6: benchmarks after the MNIST ViTs.
- P7: page order fixed (classifier, its explanation, comparison, generator, LM); header
  chosen by build.py from the machines present. LM band waits for the trained model.
- P8: fact-check pass done up to Section 9; summary claims tightened. Remaining: fill TODOs
  from runs, figures, renumber figures ("Figure LMH", "G", "R", "P" placeholders), final
  revision passes, PDF.
- [ ] Claims audit before the final PDF: every sentence with a number, a citation or a
  "because" is checked against its source file or paper; unmeasured things say "not measured".

## Rules for myself

- Log every run (command, config, result) in NOTES.md. Results as JSON in results/.
- Equal-budget comparisons only; report parameter counts and wall-clock.
- Commit and push after each working milestone.
- Training logs go to files, never to the chat.
