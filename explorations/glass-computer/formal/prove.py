"""Proves the claims of theorem.v about the circuit in build/glass_netlist.v.

    .venv/bin/python formal/prove.py              everything, about two minutes
    .venv/bin/python formal/prove.py --abc        then all claims again with a second prover
    .venv/bin/python formal/prove.py --only pc    only groups of claims with "pc" in the name

How it goes:

1. cut.py takes the storage out of the netlist.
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
import subprocess
import sys
import time
from pathlib import Path

from cut import BUILD, HERE, OUT, cut, named_buses

MODULES = ("clock_low", "clock_high")
NICE = ["nice", "-n", "10"]
SATISFIABLE, UNSATISFIABLE = 10, 20                  # exit codes of a SAT solver
# Literals of an and-inverter graph, as in the AIGER format: 2 * node, plus 1 if inverted.
FALSE, TRUE = 0, 1


# ------------------------------------------------------------------ translation
def translate(modules, files):
    """Verilog -> one and-inverter graph per module, as a file: name -> path. Stops with an
    error if a net has no driver or several, if there is a loop of gates, or if undefined
    bits are left."""
    OUT.mkdir(exist_ok=True)
    paths = {module: OUT / f"{module}.aig" for module in modules}
    script = [f"read_verilog {file}" for file in files] + ["design -save all"]
    for module, path in paths.items():
        script += ["design -load all", f"hierarchy -check -top {module}", "proc", "setundef -anyseq", "opt_expr",
                   "techmap", "opt_expr", "aigmap", "flatten", "clean", "check -assert", f"write_aiger -symbols {path}"]
    run = subprocess.run([*NICE, "yosys", "-q", "-p", "; ".join(script)], capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(f"yosys failed on {modules}:\n{run.stdout[-3000:]}{run.stderr[-3000:]}")
    return paths


class Graph:
    """An and-inverter graph. inputs and outputs: name -> literal; ands: (gate, left,
    right), sorted, so that a gate comes after what it uses."""

    def __init__(self, path):
        data = path.read_bytes()
        head, position = self.line(data, 0)
        kind, _, inputs, latches, outputs, ands = head.split()
        if kind != "aig" or latches != "0":
            raise ValueError(f"{path}: {head}")
        inputs, outputs = int(inputs), int(outputs)
        literals = []
        for _ in range(outputs):
            text, position = self.line(data, position)
            literals.append(int(text))
        self.ands = []
        for gate in range(inputs + 1, inputs + 1 + int(ands)):
            first, position = self.number(data, position)
            second, position = self.number(data, position)
            left = 2 * gate - first
            self.ands.append((2 * gate, left, left - second))
        names = {"i": {}, "o": {}}
        for text in data[position:].decode().splitlines():
            if text[:1] not in names:
                break                                             # the comment section
            number, name = text[1:].split(" ", 1)
            names[text[0]][int(number)] = name
        # Inputs without a name are undefined bits of the Verilog text.
        self.inputs = {names["i"].get(k, f"undefined{k}"): 2 * k + 2 for k in range(inputs)}
        self.outputs = {names["o"][k]: literal for k, literal in enumerate(literals)}

    @staticmethod
    def line(data, position):
        end = data.index(b"\n", position)
        return data[position:end].decode(), end + 1

    @staticmethod
    def number(data, position):
        value = shift = 0
        while True:
            byte = data[position]
            position += 1
            value |= (byte & 0x7F) << shift
            shift += 7
            if byte < 0x80:
                return value, position

    def group(self, name):
        """Bits of a port, lowest first: name[2], name[3], ... or just name."""
        if name in self.outputs:
            return [name]
        bits = [n for n in self.outputs if n.startswith(name + "[")]
        return sorted(bits, key=lambda n: int(n[len(name) + 1:-1]))

    def groups(self):
        return list(dict.fromkeys(n.split("[")[0] for n in self.outputs))

    def evaluate(self, values, wanted):
        """Values of outputs. values: name -> 0/1, or numbers with one case in each bit
        and the key None for the number that has all these bits set."""
        ones = values.get(None, 1)
        node = [0] * (self.ands[-1][0] // 2 + 1 if self.ands else len(self.inputs) + 1)
        for name, literal in self.inputs.items():
            node[literal >> 1] = values[name]
        for gate, left, right in self.ands:
            a = node[left >> 1] ^ ones if left & 1 else node[left >> 1]
            b = node[right >> 1] ^ ones if right & 1 else node[right >> 1]
            node[gate >> 1] = a & b
        out = {}
        for name in wanted:
            literal = self.outputs[name]
            out[name] = node[literal >> 1] ^ (ones if literal & 1 else 0)
        return out


class Reduced:
    """The same graph with equal gates merged and constants worked in. fixed gives
    inputs a constant value."""

    def __init__(self, graph, fixed=()):
        self.graph = graph
        fixed = dict(fixed)
        self.new = {0: FALSE}                                     # node -> literal in this graph
        for name, literal in graph.inputs.items():
            self.new[literal >> 1] = fixed.get(name, literal)
        self.ands, known = {}, {}
        for gate, left, right in graph.ands:
            a, b = sorted((self.literal(left), self.literal(right)))
            if a == FALSE or a == b ^ 1:
                result = FALSE
            elif a == TRUE or a == b:
                result = b
            elif (a, b) in known:
                result = known[a, b]
            else:
                result = known[a, b] = gate
                self.ands[gate >> 1] = (a, b)
            self.new[gate >> 1] = result

    def literal(self, old):
        return self.new[old >> 1] ^ (old & 1)

    def output(self, name):
        return self.literal(self.graph.outputs[name])

    def cone(self, literals):
        """All nodes that the literals depend on."""
        seen, todo = set(), [x >> 1 for x in literals]
        while todo:
            node = todo.pop()
            if node in seen or node == 0:
                continue
            seen.add(node)
            if node in self.ands:
                todo += [x >> 1 for x in self.ands[node]]
        return seen

    def support(self, names):
        """Names of the inputs that the outputs depend on."""
        cone = self.cone([self.output(n) for n in names])
        return {name for name, literal in self.graph.inputs.items() if literal >> 1 in cone}


# ---------------------------------------------------------------------- solving
def clauses(reduced, literals):
    """The question "can one of these literals be true?" in the DIMACS format, and the
    variable of every node. A gate g = a AND b gives (not g or a), (not g or b) and
    (g or not a or not b)."""
    variable = {node: i for i, node in enumerate(sorted(reduced.cone(literals)), 1)}

    def number(literal):
        return -variable[literal >> 1] if literal & 1 else variable[literal >> 1]

    lines = []
    for node in variable:
        if node in reduced.ands:
            g, (a, b) = variable[node], map(number, reduced.ands[node])
            lines += [f"-{g} {a} 0", f"-{g} {b} 0", f"{g} {-a} {-b} 0"]
    lines.append(" ".join(str(number(x)) for x in literals) + " 0")
    return "\n".join([f"p cnf {len(variable)} {len(lines)}", *lines, ""]), variable


def can_be_one(reduced, names):
    """None if no input makes one of the outputs 1, otherwise such inputs, name -> 0/1."""
    literals = {reduced.output(n) for n in names} - {FALSE}
    if not literals:
        return None
    if TRUE in literals:
        return {name: 0 for name in reduced.graph.inputs}
    text, variable = clauses(reduced, sorted(literals))
    run = subprocess.run([*NICE, "cadical", "-q"], input=text, capture_output=True, text=True)
    if run.returncode == UNSATISFIABLE:
        return None
    if run.returncode != SATISFIABLE:
        raise RuntimeError(f"cadical ended with code {run.returncode}: {run.stdout[-500:]}{run.stderr[-500:]}")
    true = {int(x) for line in run.stdout.splitlines() if line.startswith("v ") for x in line.split()[1:]}
    values = {name: int(variable.get(literal >> 1) in true) for name, literal in reduced.graph.inputs.items()}
    if not any(reduced.graph.evaluate(values, names).values()):
        raise RuntimeError(f"cadical gave a counterexample for {names[0]}... that is none")
    return values


def abc_proves(path, graph, output):
    """The same question for one output, answered by ABC from the file that yosys wrote.

    The output has to be chosen by its number. Chosen by its name, this version of ABC
    drops an inversion at the output and then answers the opposite question.
    """
    commands = f"read_aiger {path}; cone -O {list(graph.outputs).index(output)}; strash; iprove"
    run = subprocess.run([*NICE, "yosys-abc", "-c", commands], capture_output=True, text=True)
    if not re.search(r"^(UN)?SATISFIABLE", run.stdout, re.M):
        raise RuntimeError(f"ABC gave no answer:\n{run.stdout[-1000:]}")
    return "UNSATISFIABLE" in run.stdout


# ---------------------------------------------------------------------- reports
def numbers(values):
    """Input bits put together again: port name -> number."""
    out = {}
    for name, bit in values.items():
        port, _, index = name.partition("[")
        out[port] = out.get(port, 0) | bit << int(index[:-1] or 0 if index else 0)
    return out


def describe(graph, values, group):
    """A counterexample for people."""
    wrong = [n for n, v in graph.evaluate(values, graph.group(group)).items() if v]
    out = [f"    not true: {', '.join(wrong[:8])}{' ...' if len(wrong) > 8 else ''}  when"]
    for port, value in numbers(values).items():
        if port == "x":
            port, value = "registers", " ".join(f"x{r}={value >> 32 * r & 0xFFFFFFFF:x}" for r in range(1, 16))
            out.append(f"      {port}: {value}")
        elif value:
            out.append(f"      {port} = 0x{value:x}")
    return "\n".join(out + ["      (all other inputs 0)"])


def prove(graph, only="", report=print, stop=False):
    """Solves all groups of claims of one module. Returns the names of the groups that are
    not true. With stop, the first one is enough."""
    reduced, failed = Reduced(graph), []
    for group in graph.groups():
        if not group.startswith("wrong_") or only not in group:
            continue
        names, start = graph.group(group), time.time()
        same = sum(reduced.output(n) == FALSE for n in names)
        counterexample = can_be_one(reduced, names)
        report(f"  {group[6:]:18s}{len(names):5d} claims {same:5d} plain {time.time() - start:7.1f} s   "
               f"{'NOT TRUE' if counterexample else 'proved'}")
        if counterexample:
            report(describe(graph, counterexample, group))
            failed.append(group)
            if stop:
                return failed
    for name in graph.group("possible") if not only else []:
        if can_be_one(reduced, [name]) is None:
            report(f"  {name} can never be 1: claims that begin with \"if\" are empty")
            failed.append(name)
    return failed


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
    parser.add_argument("--netlist", type=Path, default=BUILD / "glass_netlist.v")
    parser.add_argument("--only", default="", help="only groups of claims with this in the name")
    parser.add_argument("--abc", action="store_true", help="prove everything a second time with ABC")
    options = parser.parse_args()
    check_summary()
    text = options.netlist.read_text()
    print(f"{options.netlist.name}: SHA-256 {hashlib.sha256(text.encode()).hexdigest()}")
    OUT.mkdir(exist_ok=True)
    (OUT / "glass_cut.v").write_text(cut(text, named_buses()))

    failed, begin = [], time.time()
    for module in MODULES:
        start = time.time()
        path = translate([module], [HERE / "storage.v", OUT / "glass_cut.v", HERE / "spec.v", HERE / "theorem.v"])[module]
        graph = Graph(path)
        print(f"{module}: {len(graph.inputs)} free input bits, {len(Reduced(graph).ands)} AND gates, "
              f"translated in {time.time() - start:.0f} s", flush=True)
        failed += prove(graph, options.only, lambda text: print(text, flush=True))
        if options.abc:
            start, proved = time.time(), abc_proves(path, graph, "wrong")
            print(f"  ABC, all claims in one question: {'proved' if proved else 'NOT TRUE'}, {time.time() - start:.0f} s")
            failed += [] if proved else [f"{module}: ABC"]
    print(f"{'NOT TRUE: ' + ', '.join(failed) if failed else 'All claims are proved.'} {time.time() - begin:.0f} s")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
