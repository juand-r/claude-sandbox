"""Standard cell library of the Glass chip.

This file is the single source of truth for what a cell does and which
transistors it is made of. The gate-level simulators, the transistor-level
simulator, the Verilog export and the layout check all read it.

A static CMOS stage is written as (output, expression) and means
    output = NOT expression
where an expression is a pin or node name, ("and", e1, e2, ...) or
("or", e1, e2, ...). The pull-down network follows the expression (and =
series, or = parallel); the pull-up network is its dual.

All sizes are in lambda. Every ordinary NMOS is WN wide and every ordinary
PMOS WP wide; both have gate length LG.
"""
from dataclasses import dataclass, field

WN, WP, LG = 8, 16, 2          # ordinary logic transistors
W_DRIVE = 8                    # pull-down of a storage pair and read stacks
W_ACCESS = 4                   # access transistor of a storage cell
W_WEAK, L_WEAK = 4, 4          # pull-up of a storage pair
W_LOAD, L_LOAD = 4, 8          # always-on load on a shared line

VDD, GND = "vdd", "gnd"


@dataclass(frozen=True)
class Fet:
    """One transistor. kind is 'n' or 'p'; g, s, d are node names."""
    kind: str
    g: str
    s: str
    d: str
    w: int
    l: int


@dataclass(frozen=True)
class Cell:
    name: str
    inputs: tuple
    outputs: tuple
    stages: tuple = ()         # static CMOS stages, in signal order
    extra: tuple = ()          # transistors that are not static CMOS stages
    fingers: dict = field(default_factory=dict)   # stage output -> parallel copies
    inout: tuple = ()          # shared lines this cell pulls on
    seq: str = ""              # "", "dff", "latch" or "regbit"
    desc: str = ""

    @property
    def pins(self):
        return self.inputs + self.outputs + self.inout


def _dual(e):
    if isinstance(e, str):
        return e
    op, *args = e
    return ("or" if op == "and" else "and", *[_dual(a) for a in args])


def _network(e, top, bottom, kind, w, fresh, out):
    """Emit the transistors of a series/parallel network between two nodes."""
    if isinstance(e, str):
        out.append(Fet(kind, e, bottom, top, w, LG))
        return
    op, *args = e
    if op == "or":
        for a in args:
            _network(a, top, bottom, kind, w, fresh, out)
        return
    nodes = [top] + [fresh() for _ in args[1:]] + [bottom]
    for a, hi, lo in zip(args, nodes, nodes[1:]):
        _network(a, hi, lo, kind, w, fresh, out)


def stage_fets(output, expr, copies=1):
    """Transistors of one static CMOS stage: output = NOT expr."""
    out = []
    for c in range(copies):
        for kind, e, rail, w in (("n", expr, GND, WN), ("p", _dual(expr), VDD, WP)):
            count = iter(range(1, 99))
            tag = f"{output}.{kind}" + (f"{c}_" if copies > 1 else "")
            _network(e, output, rail, kind, w, lambda: f"{tag}{next(count)}", out)
    return out


def fets(cell):
    """All transistors of a cell, with node names local to the cell."""
    out = []
    for o, e in cell.stages:
        out += stage_fets(o, e, cell.fingers.get(o, 1))
    return out + list(cell.extra)


def storage_pair(q, qb):
    """Two cross-coupled inverters with weak pull-ups: one bit of memory."""
    return (Fet("n", qb, GND, q, W_DRIVE, LG), Fet("p", qb, VDD, q, W_WEAK, L_WEAK),
            Fet("n", q, GND, qb, W_DRIVE, LG), Fet("p", q, VDD, qb, W_WEAK, L_WEAK))


def _cells():
    A, B, C, D, S = "A", "B", "C", "D", "S"
    xor = ("or", (("and"), A, B), ("and", "an", "bn"))
    xnor = ("or", ("and", A, "bn"), ("and", "an", B))
    yield Cell("INV", (A,), ("Y",), (("Y", A),), desc="inverter")
    yield Cell("INV4", (A,), ("Y",), (("Y", A),), fingers={"Y": 4}, desc="inverter, four times the drive")
    yield Cell("BUF4", (A,), ("Y",), (("n", A), ("Y", "n")), fingers={"Y": 4}, desc="buffer")
    yield Cell("NAND2", (A, B), ("Y",), (("Y", ("and", A, B)),), desc="low only when both inputs are high")
    yield Cell("NAND3", (A, B, C), ("Y",), (("Y", ("and", A, B, C)),), desc="low only when all three inputs are high")
    yield Cell("NAND4", (A, B, C, D), ("Y",), (("Y", ("and", A, B, C, D)),), desc="low only when all four inputs are high")
    yield Cell("NOR2", (A, B), ("Y",), (("Y", ("or", A, B)),), desc="high only when both inputs are low")
    yield Cell("NOR3", (A, B, C), ("Y",), (("Y", ("or", A, B, C)),), desc="high only when all three inputs are low")
    yield Cell("AND2", (A, B), ("Y",), (("n", ("and", A, B)), ("Y", "n")), desc="high only when both inputs are high")
    yield Cell("OR2", (A, B), ("Y",), (("n", ("or", A, B)), ("Y", "n")), desc="high when either input is high")
    yield Cell("AOI21", (A, B, C), ("Y",), (("Y", ("or", ("and", A, B), C)),), desc="NOT (A and B, or C)")
    yield Cell("AOI22", (A, B, C, D), ("Y",), (("Y", ("or", ("and", A, B), ("and", C, D))),), desc="NOT (A and B, or C and D)")
    yield Cell("OAI21", (A, B, C), ("Y",), (("Y", ("and", ("or", A, B), C)),), desc="NOT ((A or B) and C)")
    yield Cell("XOR2", (A, B), ("Y",), (("an", A), ("bn", B), ("Y", xor)), desc="high when the inputs differ")
    yield Cell("XNOR2", (A, B), ("Y",), (("an", A), ("bn", B), ("Y", xnor)), desc="high when the inputs are equal")
    yield Cell("MUX2", (A, B, S), ("Y",),
               (("sn", S), ("yn", ("or", ("and", A, "sn"), ("and", B, S))), ("Y", "yn")),
               desc="chooses A when S is low, B when S is high")
    # Edge-triggered flip-flop from six NAND gates: takes D at the rising edge of CK.
    yield Cell("DFF", (D, "CK"), ("Q", "QN"),
               (("n1", ("and", "n4", "n2")), ("n2", ("and", "n1", "CK")),
                ("n3", ("and", "n2", "CK", "n4")), ("n4", ("and", "n3", D)),
                ("Q", ("and", "n2", "QN")), ("QN", ("and", "n3", "Q"))),
               seq="dff", desc="flip-flop: copies D to Q when the clock rises, then holds it")
    # Transparent latch from four NAND gates: Q follows D while G is high.
    yield Cell("LAT", (D, "G"), ("Q", "QN"),
               (("sb", ("and", D, "G")), ("rb", ("and", "sb", "G")),
                ("Q", ("and", "sb", "QN")), ("QN", ("and", "rb", "Q"))),
               seq="latch", desc="latch: Q follows D while G is high, holds while G is low")
    # One bit of the register file: a storage pair, one write port, two read ports.
    yield Cell("REGBIT", ("WL", "RA", "RB", "W", "WN"), (), inout=("BA", "BB"),
               extra=storage_pair("q", "qb") + (
                   Fet("n", "WL", "W", "q", W_ACCESS, LG), Fet("n", "WL", "WN", "qb", W_ACCESS, LG),
                   Fet("n", "RA", "ra1", "BA", W_DRIVE, LG), Fet("n", "q", GND, "ra1", W_DRIVE, LG),
                   Fet("n", "RB", "rb1", "BB", W_DRIVE, LG), Fet("n", "q", GND, "rb1", W_DRIVE, LG)),
               seq="regbit", desc="one register bit: pulls a read line low when selected and holding a one")
    yield Cell("LOAD", (), (), inout=("Y",),
               extra=(Fet("p", GND, VDD, "Y", W_LOAD, L_LOAD),),
               desc="always-on weak pull-up: holds a shared line high until something pulls it low")


CELLS = {c.name: c for c in _cells()}


def evaluate(expr, values):
    """Value (0 or 1) of an expression, given the values of its names."""
    if isinstance(expr, str):
        return values[expr]
    op, *args = expr
    vals = [evaluate(a, values) for a in args]
    return int(all(vals)) if op == "and" else int(any(vals))


def logic(cell, inputs):
    """Outputs of a combinational cell for a dict of input values."""
    assert not cell.seq, f"{cell.name} is not combinational"
    v = dict(inputs)
    for o, e in cell.stages:
        v[o] = 1 - evaluate(e, v)
    return {o: v[o] for o in cell.outputs}


if __name__ == "__main__":
    for c in CELLS.values():
        print(f"{c.name:7s} {len(fets(c)):3d} transistors  pins {' '.join(c.pins):16s} {c.desc}")
