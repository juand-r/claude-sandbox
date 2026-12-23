"""Verilog as an and-inverter graph, and two ways to ask a solver about it.

Used by prove.py, blocks.py, mutate.py and the tests. A graph has only AND gates and
inverters. A question is always "can one of these outputs be 1?". cadical answers it from
clauses written here, ABC from the file that yosys wrote.
"""
import re
import subprocess
from typing import NamedTuple

NICE = ["nice", "-n", "10"]
SATISFIABLE, UNSATISFIABLE = 10, 20                  # exit codes of a SAT solver
# Literals of an and-inverter graph, as in the AIGER format: 2 * node, plus 1 if inverted.
FALSE, TRUE = 0, 1


# ------------------------------------------------------------------ translation
def translate(modules, files, folder):
    """Verilog -> one and-inverter graph per module, as a file in the folder: name -> path.
    Stops with an error if a net has no driver or several, if there is a loop of gates, or if
    undefined bits are left."""
    paths = {module: folder / f"{module}.aig" for module in modules}
    script = [f"read_verilog {file}" for file in files] + ["design -save all"]
    for module, path in paths.items():
        script += ["design -load all", f"hierarchy -check -top {module}",
                   f"tee -q -o {path.with_suffix('.ports')} portlist {module}", "proc", "setundef -anyseq", "opt_expr",
                   "techmap", "opt_expr", "aigmap", "flatten", "clean", "check -assert", f"write_aiger -symbols {path}"]
    run = subprocess.run([*NICE, "yosys", "-q", "-p", "; ".join(script)], capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(f"yosys failed on {modules}:\n{run.stdout[-3000:]}{run.stderr[-3000:]}")
    return paths


class Port(NamedTuple):
    direction: str
    name: str
    low: int                                         # numbers of the lowest and highest bit, as declared
    high: int

    def bits(self):
        """Number of a bit -> its name in a graph."""
        if self.low == self.high:
            return {self.low: self.name}
        return {i: f"{self.name}[{i}]" for i in range(self.low, self.high + 1)}


class Graph:
    """An and-inverter graph. inputs and outputs: name -> literal; ands: (gate, left,
    right), sorted, so that a gate comes after what it uses; ports: as in Verilog."""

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
        # In this file the bits of a vector are counted from 0. Its declaration can begin
        # elsewhere, as in pc[31:2], and the names here are to be the declared ones.
        ports = re.findall(r"^(input|output) \[(\d+):(\d+)\] (\S+)$", path.with_suffix(".ports").read_text(), re.M)
        self.ports = [Port(direction, name, int(low), int(high)) for direction, high, low, name in ports]
        lowest = {port.name: port.low for port in self.ports}
        names = {"i": {}, "o": {}}
        for text in data[position:].decode().splitlines():
            if text[:1] not in names:
                break                                             # the comment section
            number, name = text[1:].split(" ", 1)
            if name not in lowest:
                vector, index = re.fullmatch(r"(.*)\[(\d+)\]", name).groups()
                name = f"{vector}[{lowest[vector] + int(index)}]"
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

    def claims(self):
        """The groups of outputs that theorem.v says are never 1."""
        return [port.name for port in self.ports if port.direction == "output" and port.name.startswith("wrong_")]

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
    inputs a constant value: name -> 0 or 1. base is another reduction of the same graph,
    whose gates are used again: an output with the same literal in both has the same logic."""

    def __init__(self, graph, fixed=None, base=None):
        self.graph, self.fixed = graph, fixed or {}
        self.last = graph.ands[-1][0] + (base.last if base else 0)
        shift = base.last if base else 0                          # new gates get numbers of their own
        self.new = {0: FALSE}                                     # node -> literal in this graph
        for name, literal in graph.inputs.items():
            self.new[literal >> 1] = self.fixed.get(name, literal)
        self.ands, self.known = (dict(base.ands), dict(base.known)) if base else ({}, {})
        for gate, left, right in graph.ands:
            a, b = sorted((self.literal(left), self.literal(right)))
            if a == FALSE or a == b ^ 1:
                result = FALSE
            elif a == TRUE or a == b:
                result = b
            elif (a, b) in self.known:
                result = self.known[a, b]
            else:
                result = self.known[a, b] = gate + shift
                self.ands[result >> 1] = (a, b)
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
        return {name: 0 for name in reduced.graph.inputs} | reduced.fixed
    text, variable = clauses(reduced, sorted(literals))
    run = subprocess.run([*NICE, "cadical", "-q"], input=text, capture_output=True, text=True)
    if run.returncode == UNSATISFIABLE:
        return None
    if run.returncode != SATISFIABLE:
        raise RuntimeError(f"cadical ended with code {run.returncode}: {run.stdout[-500:]}{run.stderr[-500:]}")
    true = {int(x) for line in run.stdout.splitlines() if line.startswith("v ") for x in line.split()[1:]}
    values = {name: int(variable.get(literal >> 1) in true) for name, literal in reduced.graph.inputs.items()} | reduced.fixed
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
