"""The 0.25 micrometre process behind the delays: the numbers and their sources.

Lambda is 0.15 um, so a gate is drawn 0.30 um long. Supply 2.5 V.

  MIT    MIT OpenCourseWare 6.374, Fall 2003, "Process Parameters (0.25 um CMOS)".
         https://ocw.mit.edu/courses/6-374-analysis-and-design-of-digital-integrated-circuits-fall-2003/
         (file ..._processparam.pdf). A small transistor model for hand calculation.
  MOSIS  MOSIS parametric test results, run T7CZ, TSMC SCN025, 0.25 um.
         https://www.ee.iitm.ac.in/~nagendra/cadinfo/tsmc025_info.txt
         Measured capacitances and currents of one production run.
  WIRES  J. Rabaey, A. Chandrakasan, B. Nikolic, Digital Integrated Circuits, 2nd ed.,
         wire capacitances of a 0.25 um process, as shown in Cornell ECE 4740, lecture 9,
         slides 331 and 334.
         https://ocw.ece.cornell.edu/files/2019/06/4740_lecture09-wire-models.pdf
  BOOK   The SPICE model (BSIM3) of the same book for its 0.25 um process.
         https://icbook.eecs.berkeley.edu/resources/reader-student/device-models.html
         (file cmos25_level49.txt). tests/tsim/spice.py compares engine T with it.

Run this file to see how the resistances in tsim.c follow from the MIT model, and
how the model compares with the currents MOSIS measured.
"""
LAMBDA_UM = 0.15
SUPPLY = 2.5

# Transistor model (MIT): threshold, body effect, saturation voltage, gain in A/V^2, output slope.
MODEL = {"n": dict(vt=0.43, gamma=0.4, vdsat=0.63, k=115e-6, slope=0.06),
         "p": dict(vt=0.40, gamma=0.4, vdsat=1.0, k=30e-6, slope=0.10)}
SURFACE = 0.6                    # 2 phi_F in volts, the usual value in hand calculations

# MOSIS, in fF per square micrometre and fF per micrometre of edge.
GATE = {"n": 6.062, "p": 5.795}
JUNCTION = {"n": 1.727, "p": 1.894}
JUNCTION_EDGE = {"n": 0.501, "p": 0.359}
MOSIS_CURRENT = {"n": 599, "p": 260}       # saturation current, uA per um of width, length 0.24 um

# BOOK (cgso, cgdo): where source and drain reach under the gate, in fF per um of width, on each side.
OVERLAP = {"n": 0.311, "p": 0.268}

# WIRES, in aF: per um^2 over field oxide, per um of each edge, and per um towards a
# neighbour on the same layer at the smallest distance.
WIRE = {"poly": (88, 54, 40), "m1": (30, 40, 95), "m2": (13, 25, 85),
        "m3": (8.9, 18, 85), "m4": (6.5, 14, 85), "m5": (5.2, 12, 115)}
# A wire has two sides. We assume that half of them have a neighbour, and the tracks
# are 4 lambda apart instead of the smallest distance of 3.
NEIGHBOURS = 2 * 0.5 * 3 / 4


def gate_ff(kind, w, l):
    """Capacitance of the gate of one transistor; sizes in lambda."""
    return GATE[kind] * w * l * LAMBDA_UM ** 2 + 2 * OVERLAP[kind] * w * LAMBDA_UM


def diffusion_ff(kind, area, edge, gated):
    """Source or drain region: area in square lambda, outer edge and edge along gates in lambda."""
    return JUNCTION[kind] * area * LAMBDA_UM ** 2 + JUNCTION_EDGE[kind] * edge * LAMBDA_UM + OVERLAP[kind] * gated * LAMBDA_UM


def wire_ff(layer, length, width=4):
    """Wire of the given length and width in lambda."""
    plate, edge, side = WIRE[layer]
    return length * LAMBDA_UM * (plate * width * LAMBDA_UM + 2 * edge + NEIGHBOURS * side) / 1000


def strength(kind, w, l):
    """1 = weak pull-up, 2 = access transistor, 3 = ordinary. Depends on the size only,
    so that it can be read off a layout as well as off a schematic."""
    if kind == "p" and l > 2:
        return 1
    return 2 if kind == "n" and w == 4 else 3


def current(kind, vgs, vds, vsb):
    """Drain current of a transistor as long as it is wide, in A (all voltages positive)."""
    m = MODEL[kind]
    drive = vgs - m["vt"] - m["gamma"] * ((SURFACE + vsb) ** 0.5 - SURFACE ** 0.5)
    if drive <= 0 or vds <= 0:
        return 0.0
    v = min(drive, vds, m["vdsat"])
    return m["k"] * (drive * v - v * v / 2) * (1 + m["slope"] * vds)


def ohms(kind, value, steps=20000):
    """Time to move a capacitor through half the supply, divided by the capacitance.

    An n transistor passes a 0 with its source on the rail. When it passes a 1 its
    source is the rising output, so its gate voltage shrinks on the way. The p
    transistor is the mirror image.
    """
    good = value == (0 if kind == "n" else 1)
    dv = SUPPLY / 2 / steps
    total = 0.0
    for i in range(steps):
        moved = (i + 0.5) * dv
        left = SUPPLY - moved
        total += dv / (current(kind, SUPPLY, left, 0) if good else current(kind, left, left, moved))
    return total


if __name__ == "__main__":
    for kind in "np":
        amps = current(kind, SUPPLY, SUPPLY, 0) / 0.25 * 1e6
        print(f"{kind}: {ohms(kind, 0):6.0f} ohm per square passing 0, {ohms(kind, 1):6.0f} passing 1; "
              f"saturation current {amps:.0f} uA/um in the model, {MOSIS_CURRENT[kind]} measured by MOSIS")
    for layer in WIRE:
        print(f"{layer}: {wire_ff(layer, 1000):5.1f} fF per 1000 lambda of wire")
