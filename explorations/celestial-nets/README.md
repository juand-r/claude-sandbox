# celestial-nets: neural networks made of celestial mechanics

What this is: a framework (`orrery/`) for building and training networks whose
computation is Newtonian gravity, and models built with it: image classifiers, an image
generator, and character-level language models. A 24-hour autonomous exploration
(started 2026-12-22 23:45 UTC) on a 4-core CPU with no GPU.

Status: in progress (runs still finishing). Report draft: `docs/report.md`
(PDF: `bash docs/build_pdf.sh` -> `docs/build/report.pdf`). Plan: PLAN.md. Lab notebook:
NOTES.md. Interactive page: `web/index.html` (open it in a browser; no server needed).

Results so far (single runs, seed 0):
- Level 0 classifier: 64 test particles falling through the gravity of an MNIST digit, read
  out by one linear map: 97.12% test accuracy with 4,235 learned numbers. With the probes held
  still (field read-out), the same setup gets 91.89%; logistic regression gets 92.24%.
- Level 0 generator: digits drawn as photographs of stars that fell through the gravity of
  the noisy image (flow matching). Main run in progress; a 4-minute pilot already draws
  recognisable digits.
- Character LM on TinyShakespeare, equal training budget, validation loss in nats per
  character (lower is better): softmax attention 1.566; gravity as the token mixer 1.740
  (restricted problem, with value dimensions), 1.890 (N-body), 1.924 (restricted, no values).
  The best 5-gram count model gets 1.750. Level 0 (pure gravity) and Level 1 (Hamiltonian)
  language models in progress.

## The idea in one paragraph

The acceleration of a body under softened Newtonian gravity,
a_i = G sum_j m_j (x_j - x_i) / (|x_i - x_j|^2 + eps^2)^(3/2), is a weighted sum over
other bodies: the same shape as attention. Masses and initial positions can be trained
by backpropagation through a leapfrog integrator. The time evolution of the system is
the depth of the network. Fields of fixed masses act as nonlinearities. The leapfrog
integrator can be run backwards (exactly in exact arithmetic, to rounding error in floating
point), so backpropagation can recompute activations instead of storing them.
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
      gravity.py       softened gravity, potentials, leapfrog
      pm.py            particle-mesh gravity (CIC deposit, FFT convolution, CIC gather)
      fields.py        isothermal sheets (tanh fields)
      newtonian.py     Level 0 classifier (the "Newtonian computer")
      newtonian_flow.py  Level 0 generator (stars falling through the noisy image)
      newtonian_lm.py  Level 0 language model (each character a constellation)
      mixers.py        softmax attention, gravitational mixing (GravMix), MLPs
      transformer.py   first/second-order backbones; LM, patch classifier, flow net
      hamiltonian.py   Level 1 Hamiltonian language model and flow net
      reversible.py    O(1)-memory backprop by time reversal
      data.py          dataset download and caching
    experiments/     training, evaluation, analysis and figure scripts; job queue; checkpoints
    tests/           physics and model tests (pytest)
    web/             interactive page (template, build and verification scripts)
    docs/            design notes, the report, figures, PDF build
    jobs/            the job queue (queue.txt) and its bookkeeping
    results/         per-run configs, logs and final metrics (JSON)

## Running

    python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
    # (torch from https://download.pytorch.org/whl/cpu)
    python -m pytest -q tests/
    python experiments/train_newtonian.py --name demo --probes 64 --epochs 4
    python experiments/train_lm.py --name lm_grav --mixer grav --mode restricted --heads 4 --d_value 29
    # every experiment of the report, in order: see jobs/queue.txt (run by experiments/jobqueue.py)
    python web/build.py --model nc_mnist_h64_free --gen flow_mnist_newtonian && python web/verify_page.py --model nc_mnist_h64_free
