"""Do the tests notice a small mistake in the circuit?

    python tests/hw/mutation.py state [SEED COUNT]
    python tests/hw/mutation.py nets [SEED COUNT]

Changes one random cell or memory block pin in a copy of the netlist, many times:
another type of gate, two inputs exchanged, or one input connected to another net.
Changes that would make a loop of gates are not tried.

    state   The changed circuit becomes an engine G of its own and runs in lockstep
            with engine E (lockstep.mjs). Noticed means: some state word, register
            or RAM word was different after some cycle.
    nets    The changed circuit runs in the plain evaluator and is compared with
            the right engine G net by net (check_scalar.py).

Prints the detection rate and every change that was not noticed. Such a change is
either harmless, because the changed circuit does the same in every state that can
occur, or a hole in the tests. prove.py finds out which. Ends with an error if there
is a hole.
"""
import json
import os
import random
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hw")]
import gates  # noqa: E402
from cells import CELLS  # noqa: E402
from check_scalar import Mismatch, nothing_seen, run_case  # noqa: E402
from native import Gates  # noqa: E402
from netlist import load, order  # noqa: E402
from programs import cases  # noqa: E402
from prove import difference  # noqa: E402
from scalar import Scalar  # noqa: E402

# Gates with the same pins, so that one can stand in the place of another.
FAMILIES = [{"INV", "BUF4"}, {"NAND2", "NOR2", "AND2", "OR2", "XOR2", "XNOR2"}, {"NAND3", "NOR3", "AOI21", "OAI21"}, {"NAND4", "AOI22"}]
SWAPS = {"MUX2": [("A", "B")], "REGBIT": [("RA", "RB"), ("W", "WN")]}
OUTPUT_PINS = ("gbl", "rdl")           # of the memory blocks


def ranks(d):
    """net -> place in an order in which every net comes after the ones it depends on."""
    rank = {}
    for place, (kind, k) in enumerate(order(d)):
        if kind == "macro":
            outputs = [n for p, n in d["macros"][k]["pins"].items() if p.startswith(OUTPUT_PINS)]
        else:
            _, type_, nets, _, _ = d["cells"][k]
            outputs = nets[len(CELLS[type_].inputs):]
        for n in outputs:              # a shared line is as late as the last thing that pulls it
            rank[n] = place
    return rank


def replaced(d, what, k, entry):
    """A copy of the netlist in which one cell or memory block is another."""
    return {**d, what: [entry if i == k else old for i, old in enumerate(d[what])]}


def mutate(d, rng, rank):
    """A changed copy of the netlist, and what was changed."""
    names = d["nets"]
    while True:
        k = rng.randrange(len(d["cells"]) + 24 * len(d["macros"]))      # a block counts as 24 cells
        if k >= len(d["cells"]):
            m = rng.choice(d["macros"])
            place = d["macros"].index(m)
            pin = rng.choice([p for p in m["pins"] if not p.startswith(OUTPUT_PINS)])
            old, limit = m["pins"][pin], min(rank[n] for p, n in m["pins"].items() if p.startswith(OUTPUT_PINS))
            new = other_net(d, rng, rank, old, limit)
            if new is None:
                continue
            return replaced(d, "macros", place, {**m, "pins": {**m["pins"], pin: new}}), f"{m['name']} pin {pin}: {names[old]} -> {names[new]}"
        name, type_, nets, *where = d["cells"][k]
        cell, nets = CELLS[type_], list(nets)
        if not cell.inputs:
            continue
        how = rng.choice(["type", "wire", "wire"])
        if how == "type":
            family = next((f for f in FAMILIES if type_.replace("INV4", "INV") in f), None)
            if family:
                new = rng.choice(sorted(family - {type_, type_.replace("INV4", "INV")}))
                return replaced(d, "cells", k, [name, new, nets, *where]), f"{name}: {type_} -> {new}"
            if type_ not in SWAPS:
                continue
            a, b = rng.choice(SWAPS[type_])
            i, j = cell.pins.index(a), cell.pins.index(b)
            nets[i], nets[j] = nets[j], nets[i]
            return replaced(d, "cells", k, [name, type_, nets, *where]), f"{name} ({type_}): {a} and {b} exchanged"
        i = rng.randrange(len(cell.inputs))
        # The input of a flip-flop can come from anywhere, all others from earlier nets.
        limit = len(rank) + 1e9 if cell.seq == "dff" else min(rank.get(n, 0) for n in nets[len(cell.inputs):])
        new = other_net(d, rng, rank, nets[i], limit)
        if new is None:
            continue
        old, nets[i] = nets[i], new
        return replaced(d, "cells", k, [name, type_, nets, *where]), f"{name} ({type_}) pin {cell.pins[i]}: {names[old]} -> {names[new]}"


def other_net(d, rng, rank, old, limit):
    """Half of the time a neighbour, that is another net of the same bus."""
    if rng.random() < 0.5:
        pool = [n for b in d["buses"] if old in b["nets"] for n in b["nets"]]
    else:
        pool = range(2, len(d["nets"]))
    pool = [n for n in pool if n > 1 and n != old and rank.get(n, -1) < limit]
    return rng.choice(pool) if pool else None


def by_state(d, rng, count, seed):
    """Every mutant becomes a WASM engine; mutants.mjs runs them all. Returns a list
    of (changed netlist, what was changed, how it was noticed or None)."""
    rank, changes, refused = ranks(d), [], []
    with tempfile.TemporaryDirectory() as folder:
        for k in range(count + 1):
            # Number 0 is the circuit without a change. It must pass.
            m, what = mutate(d, rng, rank) if k else (d, "nothing")
            try:
                text = gates.source(m)
            except ValueError as e:    # the generator checks clocks and loops itself
                refused.append((m, what, f"generator: {e}"))
                continue
            os.mkdir(os.path.join(folder, str(k)))
            c_file = os.path.join(folder, str(k), "gates.c")
            with open(c_file, "w") as f:
                f.write(text)
            gates.compile_c(c_file, os.path.join(folder, str(k)), "gates", native=False, optimise="-O1")
            changes.append((k, m, what))
        out = subprocess.run(["node", os.path.join(HERE, "mutants.mjs"), folder, str(seed), *[str(k) for k, _, _ in changes]],
                             check=True, capture_output=True, text=True).stdout
    results = {int(k): v for k, v in json.loads(out).items()}
    if results[0] is not None:
        raise RuntimeError("the circuit without a change fails: " + results[0])
    return refused + [(m, what, results[k]) for k, m, what in changes[1:]]


def by_nets(d, rng, count, seed):
    rank, g, results = ranks(d), Gates(), []
    todo = sorted(cases(seed, 40, 2, 400), key=lambda c: not c["name"].startswith("fuzz"))      # fuzz cases find most
    for _ in range(count):
        m, what = mutate(d, rng, rank)
        s, found = Scalar(m), None
        for case in todo:
            try:
                run_case(case, g, s, *nothing_seen(s))
            except (Mismatch, RuntimeError) as e:      # RuntimeError: the evaluator's own rules
                found = str(e)
                break
        results.append((m, what, found))
    return results


def main(level, seed=1, count=100):
    start, d = time.time(), load()
    results = {"state": by_state, "nets": by_nets}[level](d, random.Random(f"mutation {level} {seed}"), count, seed)
    missed = [(what, difference(d, m, all_nets=level == "nets")) for m, what, found in results if found is None]
    holes = [what for what, state in missed if state is not None]
    print(f"{level}: {count} changes, {count - len(missed)} noticed ({100 * (1 - len(missed) / count):.1f} %), "
          f"{sum((found or '').startswith('generator') for _, _, found in results)} of them by the generator; "
          f"{len(missed) - len(holes)} proved harmless, {len(holes)} holes in the tests; {time.time() - start:.0f} s")
    for what, state in missed:
        print(f"  not noticed: {what}: " + ("harmless" if state is None else "A HOLE. " + state))
    if holes:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:]))
