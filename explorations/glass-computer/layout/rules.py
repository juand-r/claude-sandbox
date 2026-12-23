"""Layers and design rules of the Glass chip.

All lengths are in lambda (0.15 micrometres) and all coordinates are integers.

The rules are the MOSIS scalable CMOS rules, Revision 8.0, SUBM column, for a
process with five metals (technology code SCN5M_SUBM, which MOSIS used with this
same lambda of 0.15 for a 0.25 micrometre process). Sources:

  tables     https://www.eecis.udel.edu/~vsaxena/Cadence/SCMOS_rules/scmos-well.html
             and -active, -poly, -select, -contact, -metal1 ... -metal5
  Rev. 7.2   https://www.ece.iit.edu/~eoruklu/courses/ece429/tutorial/rules72.html
  GDS layers https://bears.ece.ucsb.edu/class/ece224a/scmos/lm-scmos_scn5m.html

docs/prior_work/layout-facts.md collects the same tables independently; all
values agree. It suggests the six-metal column. Ours is the five-metal one,
because the chip has five metals; the two differ only in m5, where ours is
stricter (26.1, 26.2, 26.4).

Contacts follow the "alternative" MOSIS set (rules ending in .b): only 1 of
overlap around a contact, paid for with larger distances to other shapes. That
is what makes 2 x 2 contacts in 4 x 4 pads on whole lambdas possible.

check.py has one check for every Rule below. Rules that are not here:
  1.2         wells at different potential: every well must be at vdd (lvs checks it)
  1.4         no p-well is drawn
  3.2.a       poly spacing over active: same value as 3.2 in the SUBM column
  4.2 to 4.4  no select layer is drawn; ndiff, pdiff, ntap and ptap say what the
              implant is. 4.2 (overlap 2 on each side) is contained in 2.5, 4.3 in
              6.2.b, 4.4 (selects must not overlap) in our rule "implants"
  5.2, 6.2    replaced by the alternative set
  5.4         poly contact to gate: contained in 5.6.b, because a gate is active
  6.6.b       contact to field poly, one contact: follows from 6.2.b, 3.5 and 6.4
  8.4, 8.5, 14.4   only for processes without stacked vias; SCN5M allows them
"""

LAMBDA_UM = 0.15

LAYERS = ("nwell", "ndiff", "pdiff", "ntap", "ptap", "poly", "cont",
          "m1", "v1", "m2", "v2", "m3", "v3", "m4", "v4", "m5")
DIFFUSIONS = ("ndiff", "pdiff", "ntap", "ptap")
METALS = ("m1", "m2", "m3", "m4", "m5")

# GDS (layer, datatype). MOSIS has one active layer, 43; the datatype says which kind.
GDS = {"nwell": (42, 0), "ndiff": (43, 1), "pdiff": (43, 2), "ntap": (43, 3), "ptap": (43, 4),
       "poly": (46, 0), "cont": (25, 0), "m1": (49, 0), "v1": (50, 0), "m2": (51, 0),
       "v2": (61, 0), "m3": (62, 0), "v3": (30, 0), "m4": (31, 0), "v4": (32, 0), "m5": (33, 0)}
LABEL_DATATYPE = 10            # node names of layer (n, d) are texts on (n, d + 10)

# A cut joins the layer below it to the metal above it.
CUTS = {"cont": (DIFFUSIONS + ("poly",), "m1"), "v1": (("m1",), "m2"), "v2": (("m2",), "m3"),
        "v3": (("m3",), "m4"), "v4": (("m4",), "m5")}

# How we draw: conventions, not rules of the process.
GRID = 8                       # wiring tracks at 4 + 8i in x and in y
WIRE = 4                       # width of a wire, and of the square pad around a cut
ROW_H = 80                     # height of a row of standard cells, rail centre to rail centre

RULES = {}                     # number -> Rule


class Rule(int):
    """A length in lambda that knows which design rule it is."""

    def __new__(cls, number, value, text):
        assert number not in RULES, f"rule {number} defined twice"
        self = super().__new__(cls, value)
        self.number, self.text = number, text
        RULES[number] = self
        return self


# Wells and diffusions. "Diffusion" means any of ndiff, pdiff, ntap, ptap.
WELL_WIDTH = Rule("1.1", 12, "n-well narrower than 12")
WELL_SPACE = Rule("1.3", 6, "n-wells closer than 6 (join them)")
DIFF_WIDTH = Rule("2.1", 3, "diffusion narrower than 3")
DIFF_SPACE = Rule("2.2", 3, "diffusions of the same kind closer than 3")
WELL_TO_DIFF = Rule("2.3", 6, "pdiff less than 6 inside an n-well, or ndiff less than 6 away from one")
WELL_TO_TAP = Rule("2.4", 3, "ntap less than 3 inside an n-well, or ptap less than 3 away from one")
IMPLANT_SPACE = Rule("2.5", 4, "tap closer than 4 to a diffusion of the other implant without touching it")

# Poly and gates.
POLY_WIDTH = Rule("3.1", 2, "poly narrower than 2")
POLY_SPACE = Rule("3.2", 3, "poly closer than 3 to poly")
GATE_END = Rule("3.3", 2, "poly does not reach 2 past the diffusion at the end of a gate")
GATE_SIDE = Rule("3.4", 3, "diffusion does not reach 3 past the gate")
POLY_TO_DIFF = Rule("3.5", 1, "poly closer than 1 to a diffusion it does not cross")
GATE_TO_TAP = Rule("4.1", 3, "gate closer than 3 to a tap")

# Contacts.
CONT_SIZE = Rule("5.1", 2, "contact is not exactly 2 x 2 (also rule 6.1)")
CONT_SPACE = Rule("5.3", 3, "contacts closer than 3 (also rule 6.3)")
CONT_IN_POLY = Rule("5.2.b", 1, "poly does not surround its contact by 1")
CONT_IN_DIFF = Rule("6.2.b", 1, "diffusion does not surround its contact by 1")
CONT_IN_M1 = Rule("7.3", 1, "m1 does not surround a contact by 1")
POLYCONT_TO_POLY = Rule("5.5.b", 5, "poly contact closer than 5 to another piece of poly")
POLYCONT_TO_DIFF = Rule("5.6.b", 2, "poly contact closer than 2 to a diffusion")
POLYCONTS_TO_DIFF = Rule("5.7.b", 3, "contact on a piece of poly with several contacts closer than 3 to a diffusion")
DIFFCONT_TO_GATE = Rule("6.4", 2, "diffusion contact closer than 2 to a gate")
DIFFCONT_TO_DIFF = Rule("6.5.b", 5, "diffusion contact closer than 5 to another diffusion")
DIFFCONTS_TO_POLY = Rule("6.7.b", 3, "contact on a source or drain with several contacts closer than 3 to field poly")
DIFFCONT_TO_POLYCONT = Rule("6.8.b", 4, "diffusion contact closer than 4 to a poly contact")

# Metals and vias, by layer.
METAL_WIDTH = {m: Rule(n, v, f"{m} narrower than {v}") for m, n, v in (
    ("m1", "7.1", 3), ("m2", "9.1", 3), ("m3", "15.1", 3), ("m4", "22.1", 3), ("m5", "26.1", 4))}
METAL_SPACE = {m: Rule(n, v, f"{m} closer than {v} to {m}") for m, n, v in (
    ("m1", "7.2", 3), ("m2", "9.2", 3), ("m3", "15.2", 3), ("m4", "22.2", 3), ("m5", "26.2", 4))}
WIDE = 10                      # a metal line wider than this needs more space around it:
WIDE_SPACE = {m: Rule(n, v, f"{m} wider than {WIDE} closer than {v} to other {m}") for m, n, v in (
    ("m1", "7.4", 6), ("m2", "9.4", 6), ("m3", "15.4", 6), ("m4", "22.4", 6), ("m5", "26.4", 8))}
VIA_SIZE = {v: Rule(n, 2, f"{v} is not exactly 2 x 2") for v, n in (
    ("v1", "8.1"), ("v2", "14.1"), ("v3", "21.1"), ("v4", "25.1"))}
VIA_SPACE = {v: Rule(n, 3, f"{v} closer than 3 to {v}") for v, n in (
    ("v1", "8.2"), ("v2", "14.2"), ("v3", "21.2"), ("v4", "25.2"))}
VIA_BELOW = {v: Rule(n, 1, f"{m} does not surround {v} by 1") for v, m, n in (
    ("v1", "m1", "8.3"), ("v2", "m2", "14.3"), ("v3", "m3", "21.3"), ("v4", "m4", "25.3"))}
VIA_ABOVE = {v: Rule(n, 1, f"{m} does not surround {v} by 1") for v, m, n in (
    ("v1", "m2", "9.3"), ("v2", "m3", "15.3"), ("v3", "m4", "22.3"), ("v4", "m5", "26.3"))}

# Our own rules: they keep every drawing readable as a list of plain transistors.
GATE_SHAPE = Rule("gate", 0, "poly over diffusion must be a plain rectangle that cuts the diffusion in two")
TAP_CLEAR = Rule("tap", 0, "poly crosses a tap")
IMPLANTS = Rule("implants", 0, "two kinds of diffusion overlap")
CONT_LANDING = Rule("landing", 0, "contact must sit on exactly one of poly, ndiff, pdiff, ntap, ptap")


if __name__ == "__main__":
    for number, r in RULES.items():
        print(f"{number:9s} {int(r):3d}  {r.text}")
