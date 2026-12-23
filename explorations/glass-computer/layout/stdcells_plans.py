"""The plan of every standard cell: a stick diagram in words. stdcells.py draws them.

All positions are "x,y" in lambda. Gates stand at x = 8, 16, ..., sources and
drains at x = 4, 12, ...

REGBIT and LOAD were drawn by hand. The others are copied from what
stdcells_search.py prints. In the small cells it tried every order of the gates:

    python layout/stdcells_search.py NAND2

The large cells have too many orders for that. These commands wire the best order
that was found; on the right, how many were tried:

    python layout/stdcells_search.py XOR2  --gaps 2 --orders 10 11 1      120 of 8736
    python layout/stdcells_search.py XNOR2 --gaps 2 --orders 9 10 1       5 of 7656
    python layout/stdcells_search.py MUX2  --gaps 2 --orders 65 66 1      120 of 11040
    python layout/stdcells_search.py LAT   --gaps 1 --orders 3 4 1        all 256
    python layout/stdcells_search.py DFF   --gaps 2 --orders 100 101 1 --landing 2 --sideways
                                                                          120 of 138816

Every pin has three landing points for the router in a vertical line. Only in the
flip-flop, the tightest cell, two in any direction had to do.
"""
from typing import NamedTuple


class Plan(NamedTuple):
    w: int              # width of the cell
    n: str = ""         # the NMOS row from left to right: node gate node gate ... node; a gate "-" is left out
    p: str = ""         # the PMOS row
    m1: dict = {}       # node -> metal 1: a list of paths "x,y x,y ..."
    cont: dict = {}     # node -> contacts "x,y x,y ...", down to diffusion or to the nearest gate of the node
    bars: dict = {}     # node -> poly between two gates of the same node: a list of "x,y x,y"
    fets: tuple = ()    # transistors of other sizes: (kind, x, y0, y1, gate, left, right, l) as for shapes.finger


PLANS = {
    "INV": Plan(16, "gnd A Y", "vdd A Y",
                m1={"A": ["4,28 4,44"], "Y": ["12,10 12,70"]},
                cont={"A": "4,36", "Y": "12,10 12,62 12,70"}),
    "INV4": Plan(40, "gnd A Y A gnd A Y A gnd", "vdd A Y A vdd A Y A vdd",
                 m1={"A": ["12,28 12,44"], "Y": ["12,10 12,20 28,20 28,10", "28,20 28,70", "12,62 28,62"]},
                 cont={"A": "12,36", "Y": "12,10 12,62 28,10 28,62 28,70"},
                 bars={"A": ["8,36 16,36", "16,36 24,36", "24,36 32,36"]}),
    "BUF4": Plan(48, "n A gnd n Y n gnd n Y n gnd", "n A vdd n Y n vdd n Y n vdd",
                 m1={"A": ["4,36 4,52"], "Y": ["20,10 20,20 36,20 36,10", "36,20 36,70", "20,62 36,62"],
                     "n": ["4,10 4,28 16,28", "12,28 12,62 4,62"]},
                 cont={"A": "4,36", "Y": "20,10 20,62 36,10 36,62 36,70", "n": "4,10 4,62 16,28"},
                 bars={"n": ["16,36 24,36", "24,36 32,36", "32,36 40,36"]}),
    "NAND2": Plan(24, "Y A Y.n1 B gnd", "vdd A Y B vdd",
                  m1={"A": ["4,28 4,44"], "B": ["20,28 20,44"], "Y": ["4,10 12,10 12,70"]},
                  cont={"A": "4,36", "B": "20,36", "Y": "4,10 12,62 12,70"}),
    "NAND3": Plan(32, "Y A Y.n1 B Y.n2 C gnd", "Y A vdd B Y C vdd",
                  m1={"A": ["4,36 4,52"], "B": ["16,20 20,20 20,36"], "C": ["28,28 28,44"],
                      "Y": ["4,10 4,28 12,28 12,62 4,62", "12,62 20,62"]},
                  cont={"A": "4,36", "B": "16,20", "C": "28,36", "Y": "4,10 4,62 20,62"}),
    "NAND4": Plan(40, "Y A Y.n1 B Y.n2 C Y.n3 D gnd", "vdd A Y B vdd C Y D vdd",
                  m1={"A": ["4,36 4,52"], "B": ["16,20 20,20 20,36"], "C": ["28,28 28,44 24,44"], "D": ["36,28 36,44"],
                      "Y": ["4,10 4,28 12,28 12,70", "12,62 28,62"]},
                  cont={"A": "4,36", "B": "16,20", "C": "24,44", "D": "36,36", "Y": "4,10 12,62 12,70 28,62"}),
    "NOR2": Plan(24, "gnd A Y B gnd", "Y A Y.p1 B vdd",
                 m1={"A": ["4,28 4,44"], "B": ["20,28 20,44"], "Y": ["12,10 12,62 4,62"]},
                 cont={"A": "4,36", "B": "20,36", "Y": "4,62 12,10"}),
    "NOR3": Plan(32, "Y A gnd B Y C gnd", "vdd A Y.p2 B Y.p1 C Y",
                 m1={"A": ["4,28 4,44"], "B": ["12,36 12,52 16,52"], "C": ["28,20 28,36"],
                     "Y": ["4,10 4,20 20,20 20,10", "20,20 20,44 28,44 28,70"]},
                 cont={"A": "4,36", "B": "16,52", "C": "28,36", "Y": "4,10 20,10 28,62 28,70"}),
    "AND2": Plan(40, "gnd A n.n1 B n - gnd n Y", "vdd A n B vdd - vdd n Y",
                 m1={"A": ["4,28 4,44"], "B": ["20,28 20,44"], "Y": ["36,10 36,70"],
                     "n": ["20,10 20,20 24,20", "24,52 12,52 12,70"]},
                 cont={"A": "4,36", "B": "20,36", "Y": "36,10 36,62 36,70", "n": "12,62 12,70 20,10 24,20 24,52"}),
    "OR2": Plan(40, "gnd A n B gnd - gnd n Y", "vdd A n.p1 B n - vdd n Y",
                m1={"A": ["4,28 4,44"], "B": ["20,28 20,44"], "Y": ["36,10 36,70"],
                    "n": ["12,10 12,20 24,20", "24,52 20,52 20,70"]},
                cont={"A": "4,36", "B": "20,36", "Y": "36,10 36,62 36,70", "n": "12,10 20,62 20,70 24,20 24,52"}),
    "AOI21": Plan(32, "gnd A Y.n1 B Y C gnd", "Y.p1 A vdd B Y.p1 C Y",
                  m1={"A": ["4,28 4,44"], "B": ["12,36 12,52 16,52"], "C": ["28,20 28,36"],
                      "Y": ["20,10 20,44 28,44 28,70"], "Y.p1": ["4,62 20,62"]},
                  cont={"A": "4,36", "B": "16,52", "C": "28,36", "Y": "20,10 28,62 28,70", "Y.p1": "4,62 20,62"}),
    "AOI22": Plan(40, "gnd A Y.n1 B Y C Y.n2 D gnd", "Y.p1 A Y B Y.p1 C vdd D Y.p1",
                  m1={"A": ["4,20 4,36"], "B": ["20,36 20,52 16,52"], "C": ["24,28 28,28 28,44"], "D": ["36,28 36,44"],
                      "Y": ["20,10 12,10 12,44 4,44 4,62 12,62"], "Y.p1": ["36,62 20,62 20,70 4,70"]},
                  cont={"A": "4,36", "B": "16,52", "C": "24,28", "D": "36,36", "Y": "12,62 20,10",
                        "Y.p1": "4,70 20,62 20,70 36,62"}),
    "OAI21": Plan(40, "Y C Y.n1 - Y.n1 A gnd B Y.n1", "vdd C Y - Y A Y.p1 B vdd",
                  m1={"A": ["20,28 20,44"], "B": ["36,28 36,44"], "C": ["4,28 4,44"], "Y": ["4,10 12,10 12,70"],
                      "Y.n1": ["20,10 20,20 36,20 36,10"]},
                  cont={"A": "20,36", "B": "36,36", "C": "4,36", "Y": "4,10 12,62 12,70", "Y.n1": "20,10 36,10"}),
    "XOR2": Plan(72, "an A gnd - gnd an Y.n2 bn Y A Y.n1 B gnd - bn B gnd",
                 "an A vdd - Y.p1 an Y bn Y.p1 A vdd B Y.p1 - bn B vdd",
                 m1={"A": ["28,20 28,36 16,36", "28,36 40,36"], "B": ["68,28 68,44"],
                     "Y": ["36,10 36,20 52,20 52,44 20,44 20,62 28,62"], "Y.p1": ["52,62 36,62 36,70 20,70"],
                     "an": ["4,10 4,70", "4,28 16,28"], "bn": ["60,10 60,70", "32,52 60,52"]},
                 cont={"A": "16,36 40,36", "B": "68,36", "Y": "28,62 36,10", "Y.p1": "20,70 36,62 36,70 52,62",
                       "an": "4,10 4,62 4,70 16,28", "bn": "60,10 60,62 60,70 32,52"},
                 bars={"B": ["48,36 64,36"]}),
    "XNOR2": Plan(72, "an A gnd - gnd A Y.n1 bn Y an Y.n2 B gnd - bn B gnd",
                  "an A vdd - Y.p1 A vdd bn Y.p1 an Y B Y.p1 - bn B vdd",
                  m1={"A": ["12,28 12,44"], "B": ["68,28 68,44"], "Y": ["36,10 36,20 20,20 20,44 52,44 52,62 44,62"],
                      "Y.p1": ["20,62 36,62 36,70 52,70"], "an": ["4,10 4,70", "4,52 40,52"],
                      "bn": ["60,10 60,70", "32,36 60,36"]},
                  cont={"A": "12,36", "B": "68,36", "Y": "36,10 44,62", "Y.p1": "20,62 36,62 36,70 52,70",
                        "an": "4,10 4,62 4,70 40,52", "bn": "60,10 60,62 60,70 32,36"},
                  bars={"A": ["8,36 24,36"], "B": ["48,36 64,36"]}),
    "MUX2": Plan(72, "sn S gnd S yn.n2 B yn - gnd sn yn.n1 A yn - gnd yn Y",
                 "sn S vdd S yn.p1 B vdd - yn sn yn.p1 A yn - Y yn vdd",
                 m1={"A": ["52,28 52,44"], "B": ["28,28 28,44"], "S": ["12,28 12,44"], "Y": ["68,10 68,62 60,62"],
                     "sn": ["4,10 4,70", "4,52 32,52"],
                     "yn": ["28,10 28,20 56,20", "52,10 52,20", "56,52 52,52 52,70 36,70"], "yn.p1": ["20,62 44,62"]},
                 cont={"A": "52,36", "B": "28,36", "S": "12,36", "Y": "60,62 68,10", "sn": "4,10 4,62 4,70 32,52",
                       "yn": "28,10 36,70 52,10 52,62 52,70 56,20 56,52", "yn.p1": "20,62 44,62"},
                 bars={"S": ["8,36 16,36"]}),
    # The program puts one contact of n4 at 40,44. On its gate, at 32,44, it costs the same and looks neater.
    "DFF": Plan(128,
                "n4 D n4.n1 n3 gnd n2 n1.n1 n4 n1 - n2 n1 n2.n1 CK gnd CK n3.n2 n4 n3.n1 n2 n3 - Q n2 Q.n1 QN gnd Q QN.n1 n3 QN",
                "vdd D n4 n3 vdd n2 n1 n4 vdd - vdd n1 n2 CK vdd CK n3 n4 vdd n2 n3 - vdd n2 Q QN vdd Q QN n3 vdd",
                m1={"D": ["4,52 12,52"], "n3": ["84,10 84,20 92,20 92,62 68,62", "16,36 120,36"],
                    "n4": ["4,10 4,44 72,44", "20,44 20,62 12,62"], "CK": ["60,20 68,20"],
                    "Q": ["92,10 100,10 100,20 112,20", "112,52 100,52 100,70"],
                    "QN": ["124,10 124,28 104,28", "104,44 124,44 124,62 116,62"],
                    "n1": ["36,10 36,20 40,20", "40,52 28,52 28,70"],
                    "n2": ["44,10 52,10 52,28 24,28", "52,28 80,28", "80,52 52,52 52,70"]},
                cont={"D": "4,52", "n3": "68,62 84,10 84,62 16,36 120,36", "n4": "4,10 12,62 32,44 72,44", "CK": "64,20",
                      "Q": "92,10 100,62 100,70 112,20 112,52", "QN": "116,62 124,10 104,28 104,44",
                      "n1": "28,62 28,70 36,10 40,20 40,52", "n2": "44,10 52,62 52,70 24,28 80,28 80,52"},
                bars={"CK": ["56,36 64,36"], "n2": ["80,36 96,36"]}),
    "LAT": Plan(80, "sb D sb.n1 G gnd G rb.n1 sb rb - QN rb QN.n1 Q gnd sb Q.n1 QN Q",
                "vdd D sb G vdd G rb sb vdd - vdd rb QN Q vdd sb Q QN vdd",
                m1={"D": ["4,28 4,44"], "G": ["20,28 20,44"], "Q": ["76,10 76,36", "56,28 76,28", "56,52 68,52 68,70"],
                    "QN": ["44,10 48,10 48,28 28,28 28,44 72,44", "48,44 48,62 52,62"],
                    "rb": ["36,10 36,20 40,20", "40,52 40,62 28,62"],
                    "sb": ["4,10 12,10 12,70", "40,36 64,36", "12,52 32,52"]},
                cont={"D": "4,36", "G": "20,36", "Q": "68,62 68,70 76,10 56,28 56,52", "QN": "44,10 52,62 72,44",
                      "rb": "28,62 36,10 40,20 40,52", "sb": "4,10 12,62 12,70 32,52 40,36 64,36"},
                bars={"G": ["16,36 24,36"]}),
    # Drawn by hand, because the sizes are unusual: the write transistors are 4 wide, the
    # pull-ups are 4 wide and 4 long. The left half holds q, the right half its opposite qb.
    # Each half turns its wire outward on the lowest track, so that the two wires from half
    # to half, on tracks 36 and 44, reach the gates without crossing anything.
    # The bars at 62 lead the poly of the gates at 24 and 64 up to the pull-ups.
    "REGBIT": Plan(88, "BA RA ra1 q gnd qb q - W - . - WN - qb q gnd q rb1 RB BB",
                   m1={"BA": ["4,10 4,44"], "RA": ["8,52 12,52 12,36"], "W": ["36,10 36,28"], "WL": ["44,12 44,28"],
                       "WN": ["52,10 52,28"], "RB": ["80,52 76,52 76,36"], "BB": ["84,10 84,44"],
                       "q": ["28,10 28,20 16,20", "20,20 20,62", "20,44 60,44"],
                       "qb": ["60,10 60,36 28,36", "60,20 68,20 68,62"], "vdd": ["30,62 30,78", "58,62 58,78"]},
                   cont={"BA": "4,10", "RA": "8,52", "W": "36,10", "WL": "44,20", "WN": "52,10", "RB": "80,52", "BB": "84,10",
                         "q": "28,10 20,62 16,20 60,44", "qb": "60,10 68,62 28,36", "vdd": "30,62 58,62"},
                   bars={"WL": ["32,20 56,20"], "q": ["64,44 72,44", "64,62 64,62"], "qb": ["24,62 24,62"]},
                   fets=(("n", 32, 8, 12, "WL", "q", "W", 2), ("n", 56, 8, 12, "WL", "WN", "qb", 2),
                         ("p", 25, 60, 64, "qb", "q", "vdd", 4), ("p", 63, 60, 64, "q", "vdd", "qb", 4))),
    # One long and narrow PMOS that is always on: its gate is tied to ground.
    "LOAD": Plan(24, m1={"Y": ["20,28 20,62"], "gnd": ["12,0 12,56"], "vdd": ["4,62 4,78"]},
                 cont={"Y": "20,62", "gnd": "12,56", "vdd": "4,62"},
                 fets=(("p", 12, 60, 64, "gnd", "vdd", "Y", 8),)),
}
