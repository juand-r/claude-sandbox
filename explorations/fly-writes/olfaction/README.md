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

Notes in `olfaction/NOTES.md`.
