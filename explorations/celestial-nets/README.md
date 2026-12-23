# celestial-nets: neural networks made of celestial mechanics

What this is: a framework (`orrery/`) for building and training networks whose
computation is Newtonian gravity, and models built with it: image classifiers, an image
generator, and character-level language models. A 24-hour autonomous exploration
(started 2026-12-22 23:45 UTC) on a 4-core CPU with no GPU.

Status: in progress. See PLAN.md for the plan and NOTES.md for the lab notebook.
Results and the final report will be linked here.

## The idea in one paragraph

The acceleration of a body under softened Newtonian gravity,
a_i = G sum_j m_j (x_j - x_i) / (|x_i - x_j|^2 + eps^2)^(3/2), is a weighted sum over
other bodies: the same shape as attention. Masses and initial positions can be trained
by backpropagation through a leapfrog integrator. The time evolution of the system is
the depth of the network. Fields of fixed masses act as nonlinearities. The leapfrog
integrator is exactly reversible, so backpropagation needs no stored activations.
Causal masking becomes the restricted N-body problem: each body feels earlier bodies
but does not pull on them.

## Three levels of purity

- Level 0, Newtonian: point masses and gravity in 3-D, nothing else. Only masses and
  initial conditions are trained; a linear map reads out the measured final state.
- Level 1, Hamiltonian: every force is the gradient of a potential (gravity in learned
  3-D subspaces, fields of isothermal mass sheets); second-order, reversible dynamics.
- Level 2, Engineered: gravity as the token-mixing layer of a transformer, compared
  head-to-head with softmax attention.

## Layout

    orrery/          the library
      gravity.py       softened gravity, potentials, leapfrog, fused kernel
      fields.py        isothermal sheets (tanh fields)
      newtonian.py     Level 0 classifier (the "Newtonian computer")
      mixers.py        softmax attention, gravitational mixing (GravMix), MLPs
      transformer.py   first/second-order backbones; LM, patch classifier, flow net
      hamiltonian.py   Level 1 Hamiltonian language model
      reversible.py    O(1)-memory backprop by time reversal
      data.py          dataset download and caching
    experiments/     training and evaluation scripts, job queue
    tests/           physics and model tests (pytest)
    docs/            design notes and the report
    results/         per-run configs, logs and final metrics (JSON)

## Running

    python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
    # (torch from https://download.pytorch.org/whl/cpu)
    python -m pytest -q tests/
    python experiments/train_newtonian.py --name demo --probes 64 --epochs 4
    python experiments/train_lm.py --name lm_grav --mixer grav --mode restricted --heads 4 --d_value 29
