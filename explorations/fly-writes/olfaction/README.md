# Olfactory model on the FlyWire wiring

Started 27 December 2026 at the user's request: read the neuroscience and the existing models of
the fly olfactory system, then build an olfactory model on the real FlyWire wiring. If such a
model works (reproduces known olfactory physiology and learns odor tasks), the failure of the
language network is a problem of adapting the brain to language, not of the implementation or
the neuron model.

- Literature notes: `docs/olfaction_lit.md` (synthesis) and `docs/olfaction_lit/*.md` (per topic).
- `extract.py`: pulls the olfactory pathway (receptor neurons, antennal lobe, mushroom body with
  APL, MBONs, DANs, lateral horn) out of `data/fafb_connections.csv.gz` with exact synapse counts
  into `data/olfaction/` (not committed). Run: `python olfaction/extract.py`.
- `anatomy.py`: counts and connectivity of that pathway, for checking against the literature.
  Writes `results/olfaction/anatomy.json`. Run: `python olfaction/anatomy.py`.

- `forward.py`: the first forward test, odors through the network at the language model's settings.
- `calib.py`: stage A calibration (class gains, KC thresholds) and the physiology checks, with
  wiring and sign variants. Example: `python olfaction/calib.py data=door g_kc=8 g_apl=8 ticks=30 percell=2`.
- `odor_task.py`: odor tasks (DoOR identification, the Wang et al. 2021 task) trained with FlyNet's
  training step; `grid*.sh` are the runs made with it.
- `probe.py`: softmax regression fitted to convergence on each layer's rates, to separate what a layer
  holds from what training extracts.

Notes in `olfaction/NOTES.md`. Status, fixes and next steps as of 28 December: `docs/status_2026-12-28.md`.
