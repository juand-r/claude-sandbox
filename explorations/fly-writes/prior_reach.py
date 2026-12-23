"""Count the routes the current symbol has to the readout in two earlier studies.

In both studies the symbol enters input units, the readout reads a disjoint set of units, and the
network makes too few updates per symbol for the symbol to cross more than one connection before its
prediction is read. So the symbol reaches a readout unit only through a direct connection from an
input unit. Neither study reports how many such connections there are; this script counts them in
the real graph and in the study's own control, rebuilt with the study's own code and seeds.

flyscope (immanuel-lam/flyscope, commit f4bee1f; refs.bib "flyscope"). scripts/language/model.py
runs two updates per token, adds the token only to the 128 input cells (line 20) and reads only the
384 output cells (line 24). The real mask is recovered from the exported checkpoint, whose recurrent
matrix is recurrent * mask (scripts/language/export.py:11). The control is every destination row
permuted by np.random.default_rng(71) (model.py:11-12); the draws do not depend on the row contents,
so the rebuilt mask is the one the study trained on.

Fly as a language model (leetae9yu/fly-as-a-lm, commit 8787647; refs.bib "flyasalm"), its six-seed
central-brain replication. flyrl/ar_model.py makes one update per token (lines 264-271) and adds the
token code to the signal before the connections act (lines 224-246), so the token can cross exactly
one. Ports: arange(5600) shuffled by default_rng(seed), the first 192 as inputs and the last 256 as
readout (lines 104-106, 63-66); checked here against the port lists the study recorded. Control: the
target array shuffled by default_rng(seed + 104729) (lines 131-133).

Usage: python prior_reach.py flyscope PATH_TO_CLONE
       python prior_reach.py flyasalm PATH_TO_CLONE
Writes results/analysis/prior_{study}_reach.json.
"""
import json
import sys

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching

OUT = "results/analysis/prior_{}_reach.json"
FLYSCOPE_GRAPH_SHA = "31fc438535a41aff55dffdc8ab01c92eeb021e081a5453daa8b5974fd1973869"
FLYASALM_RUNS = "results/central-brain-replication-t4-final"
FLYASALM_GRAPH = "data/central_connectome/malecns_v1_cb_intrinsic_n5600.npz"


def routes(block):
    """Routes through one connection, from a 0/1 block with rows = readout units, columns = inputs."""
    block = csr_matrix(block)
    block.data[:] = 1                                     # duplicate connections count once
    per_out = np.asarray(block.sum(1)).ravel()
    matching = maximum_bipartite_matching(csr_matrix(block.T), perm_type="column")
    return {"edges": int(block.sum()), "outputs_reached": int((per_out > 0).sum()),
            "inputs_per_output_mean": float(per_out.mean()), "inputs_per_output_median": float(np.median(per_out)),
            "structural_rank": int((matching >= 0).sum())}


def flyscope(repo):
    z = np.load(f"{repo}/models/malecns-chat/runtime.npz")
    manifest = json.load(open(f"{repo}/models/malecns-chat/manifest.json"))
    recorded = json.load(open(f"{repo}/docs/performance/language-topology-comparison.json"))
    assert manifest["graphSha256"] == FLYSCOPE_GRAPH_SHA, "checkpoint graph differs from the one checked"
    assert FLYSCOPE_GRAPH_SHA in json.dumps(recorded), "comparison does not record this graph"
    real = (z["recurrent"] != 0).astype(np.float32)       # [destination, source]
    assert int(real.sum()) == manifest["edges"], "nonzero entries do not match the edge count"
    rng = np.random.default_rng(71)
    shuffled = np.stack([rng.permutation(row) for row in real])
    inp, out = np.array(manifest["inputIndices"]), np.array(manifest["outputIndices"])
    assert len(inp) == 128 and len(out) == 384 and not set(inp) & set(out)
    return {"study": "flyscope", "commit": "f4bee1f", "inputs": 128, "outputs": 384,
            "real": routes(real[np.ix_(out, inp)]), "control": routes(shuffled[np.ix_(out, inp)])}


def flyasalm(repo):
    protocol = json.load(open(f"{repo}/{FLYASALM_RUNS}/protocol.json"))
    g = np.load(f"{repo}/{FLYASALM_GRAPH}", allow_pickle=False)
    ids, source, target = g["node_ids"], g["source"], g["target"]
    n = len(ids)
    assert n == protocol["graph_nodes"] and len(source) == protocol["graph_edges"]
    result = {"study": "flyasalm", "commit": "8787647", "inputs": 192, "outputs": 256, "seeds": {}}
    for pair in protocol["pairs"]:
        seed = pair["seed"]
        order = np.arange(n, dtype=np.int64)
        np.random.default_rng(seed).shuffle(order)
        inp, out = order[:192], order[-256:]
        for control in ("real", "shuffled"):              # the study's recorded ports, both conditions
            act = json.load(open(f"{repo}/{FLYASALM_RUNS}/seed-{seed}/{control}/activations.json"))
            assert list(ids[inp]) == act["sensory_node_ids"] and list(ids[out]) == act["readout_node_ids"]
        shuffled_target = target.copy()
        np.random.default_rng(seed + 104729).shuffle(shuffled_target)
        row = np.full(n, -1); row[out] = np.arange(256)     # readout unit -> block row
        col = np.full(n, -1); col[inp] = np.arange(192)     # input unit -> block column
        blocks = {}
        for name, t in (("real", target), ("control", shuffled_target)):
            keep = (row[t] >= 0) & (col[source] >= 0)
            blocks[name] = routes(coo_matrix((np.ones(keep.sum()), (row[t[keep]], col[source[keep]])), shape=(256, 192)))
        result["seeds"][seed] = blocks
    return result


if __name__ == "__main__":
    study, repo = sys.argv[1], sys.argv[2]
    result = {"flyscope": flyscope, "flyasalm": flyasalm}[study](repo)
    json.dump(result, open(OUT.format(study), "w"), indent=1)
    print(json.dumps(result, indent=1))
