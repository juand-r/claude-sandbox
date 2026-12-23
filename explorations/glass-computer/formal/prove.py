"""Proves the claims of theorem.v about the circuit in build/glass_netlist.v.

    .venv/bin/python formal/prove.py              everything, about two minutes
    .venv/bin/python formal/prove.py --abc        and all claims again with a second prover
    .venv/bin/python formal/prove.py --only pc    only groups of claims with "pc" in the name
    .venv/bin/python formal/prove.py --netlist F  for another netlist, for example a broken one

How it goes:

1. wiring.py checks that this is the circuit from which the chip is drawn, and that it can
   be cut at its storage. cut.py does that.
2. yosys translates theorem.v, with the circuit and the specification in it, into
   and-inverter graphs: only AND gates and inverters. An undefined bit (x), should there
   be any, becomes one more free input.
3. For each group of claims, all gates that matter are written as clauses, and one more
   clause says "at least one of these claims is wrong". cadical then either finds
   values of the inputs that do it, or proves that there are none.

A counterexample is worked out again on the graph before it is shown.
"""
import argparse
import hashlib
import re
import sys
import time
from pathlib import Path

from aig import FALSE, Graph, Reduced, abc_proves, can_be_one, translate
from cut import BUILD, HERE, OUT, cut, named_buses
from wiring import check_wiring

MODULES = ("clock_low", "clock_high")
NETLIST = BUILD / "glass_netlist.v"


def describe(graph, values, group):
    """A counterexample for people."""
    wrong = [n for n, v in graph.evaluate(values, graph.group(group)).items() if v]
    out = [f"    not true: {', '.join(wrong[:8])}{' ...' if len(wrong) > 8 else ''}  when"]
    for port in graph.ports:
        if port.direction == "output":
            continue
        value = sum(values[bit] << i for i, bit in port.bits().items())
        if port.name in ("x", "shown"):
            registers = " ".join(f"x{r}={value >> 32 * r & 0xFFFFFFFF:x}" for r in range(1, 16))
            out.append(f"      registers {'' if port.name == 'x' else port.name}: {registers}")
        elif value:
            out.append(f"      {port.name} = 0x{value:x}")
    return "\n".join(out + ["      (all other inputs 0)"])


def prove(graph, only=""):
    """Solves all groups of claims of one module and prints what comes out. Returns the
    number of claims that are proved, and the names of the groups that are not."""
    reduced, proved, failed = Reduced(graph), 0, []
    for group in graph.claims():
        if only not in group:
            continue
        names, start = graph.group(group), time.time()
        same = sum(reduced.output(n) == FALSE for n in names)
        counterexample = can_be_one(reduced, names)
        print(f"  {group[6:]:18s}{len(names):5d} claims {same:5d} plain {time.time() - start:7.1f} s   "
              f"{'NOT TRUE' if counterexample else 'proved'}", flush=True)
        if counterexample:
            print(describe(graph, counterexample, group), flush=True)
            failed.append(group)
        else:
            proved += len(names)
    for name in graph.group("possible") if not only else []:
        if can_be_one(reduced, [name]) is None:
            print(f"  {name} can never be 1: claims that begin with \"if\" are empty")
            failed.append(name)
    return proved, failed


def check_summary():
    """The output "wrong" in theorem.v, used for the second prover, leaves nothing out."""
    for module in re.findall(r"^module \w+ \(.*?^endmodule", (HERE / "theorem.v").read_text(), re.S | re.M):
        ports, body = module.split("\n);", 1)
        claims = set(re.findall(r"wrong_\w+", re.sub(r"//.*", "", ports)))
        summary = set(re.findall(r"wrong_\w+", re.search(r"assign wrong = \|\{(.*?)\};", body, re.S)[1]))
        if claims != summary:
            raise ValueError(f"theorem.v: missing in the summary: {claims ^ summary}")


def main():
    parser = argparse.ArgumentParser(description="Proves the claims of theorem.v.")
    parser.add_argument("--netlist", type=Path, default=NETLIST)
    parser.add_argument("--only", default="", help="only groups of claims with this in the name")
    parser.add_argument("--abc", action="store_true", help="prove everything a second time with ABC")
    parser.add_argument("--folder", type=Path, default=OUT, help="for the files on the way")
    options = parser.parse_args()
    check_summary()
    text = options.netlist.read_text()
    print(f"{options.netlist.name}: SHA-256 {hashlib.sha256(text.encode()).hexdigest()}")
    check_wiring(text, BUILD / "netlist.json" if options.netlist == NETLIST else None)
    options.folder.mkdir(exist_ok=True)
    circuit = options.folder / "glass_cut.v"
    circuit.write_text(cut(text, named_buses()))

    claims, failed, begin = 0, [], time.time()
    for module in MODULES:
        start = time.time()
        path = translate([module], [HERE / "storage.v", circuit, HERE / "spec.v", HERE / "theorem.v"], options.folder)[module]
        graph = Graph(path)
        print(f"{module}: {len(graph.inputs)} free input bits, {len(Reduced(graph).ands)} AND gates, "
              f"translated in {time.time() - start:.0f} s", flush=True)
        proved, wrong = prove(graph, options.only)
        claims, failed = claims + proved, failed + wrong
        if options.abc:
            start, agrees = time.time(), abc_proves(path, graph, "wrong")
            print(f"  ABC, all claims in one question: {'proved' if agrees else 'NOT TRUE'}, {time.time() - start:.0f} s")
            failed += [] if agrees else [f"{module}: ABC"]
    print(f"{claims} claims proved, {f'NOT TRUE: {failed}' if failed else 'none wrong'}, {time.time() - begin:.0f} s")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
