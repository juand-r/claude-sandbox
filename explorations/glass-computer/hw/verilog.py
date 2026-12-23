"""Writes the netlist as flat structural Verilog: build/glass_netlist.v

    python hw/verilog.py

One module for each type of cell, made from the expressions in hw/cells.py, two
modules for the memory blocks, and the module `glass` with one instance for every
cell of build/netlist.json. For simulation with iverilog and proofs with yosys.

- Nets have the names of the netlist, so most are escaped: `\\adder.carry[5] `,
  with a space at the end. An instance is called like its cell with .cell at the
  end, because a gate and the net it drives have the same name.
- A shared line is a `wand` net: it is high unless something pulls it low.
- Flip-flops, latches and register bits are written by what they do, not as the
  cross-coupled gates they are made of. A register bit is written only if its two
  bit lines differ, so that a mistake in either of them shows.
- With GLASS_BLACKBOX defined, the memory blocks are black boxes.
"""
import os

from cells import CELLS
from netlist import BUILD, load

STORAGE = {
    "DFF": """  output reg Q;
  output QN;
  assign QN = ~Q;
  always @(posedge CK) Q <= D;""",
    "LAT": """  output reg Q;
  output QN;
  assign QN = ~Q;
  always @* if (G) Q = D;""",
    "REGBIT": """  output BA, BB;
  reg q;
  assign BA = ~(RA & q);
  assign BB = ~(RB & q);
  always @* if (WL & (W ^ WN)) q = W;""",
    "LOAD": """  output Y;
  assign Y = 1'b1;""",
}

# Behaviour of the transistors in hw/macros.py. A row is open unless one of the
# address lines or dis pulls it low: at[k] rules out the rows with bit k zero,
# ac[k] those with bit k one.
MEMORIES = """
`ifdef GLASS_BLACKBOX
(* blackbox *)
module ROM(at, ac, dis, en, gbl);
  input [7:0] at, ac;
  input dis, en;
  output [31:0] gbl;
endmodule
(* blackbox *)
module RAM(at, ac, dis, ws, we, d, dn, rdl);
  input [7:0] at, ac, ws;
  input dis;
  input [31:0] we, d, dn;
  output [31:0] rdl;
endmodule
`else
// One bank of the program or table memory. A one is a transistor that pulls its
// column low.
module ROM(at, ac, dis, en, gbl);
  input [7:0] at, ac;
  input dis, en;
  output reg [31:0] gbl;
  reg [31:0] mem [0:255];
  integer r;
  always @(at, ac, dis, en) begin
    gbl = 32'hffffffff;
    for (r = 0; r < 256; r = r + 1)
      if (en && !dis && (r[7:0] & ac) == 0 && (~r[7:0] & at) == 0) gbl = gbl & ~mem[r];
  end
endmodule
// 192 rows of 8 words. ws selects the word to read, we[4 * word + byte] a byte to write.
module RAM(at, ac, dis, ws, we, d, dn, rdl);
  input [7:0] at, ac, ws;
  input dis;
  input [31:0] we, d, dn;
  output reg [31:0] rdl;
  reg [31:0] mem [0:1535];
  integer r, i;
  always @(at, ac, dis, ws, we, d, dn) begin
    rdl = 32'hffffffff;
    for (r = 0; r < 192; r = r + 1)
      if (!dis && (r[7:0] & ac) == 0 && (~r[7:0] & at) == 0) begin
        for (i = 0; i < 32; i = i + 1)
          if (we[i]) mem[8 * r + i / 4][8 * (i % 4) +: 8] = (mem[8 * r + i / 4][8 * (i % 4) +: 8] | d[8 * (i % 4) +: 8]) & ~dn[8 * (i % 4) +: 8];
        for (i = 0; i < 8; i = i + 1)
          if (ws[i]) rdl = rdl & ~mem[8 * r + i];
      end
  end
endmodule
`endif
"""
WIDTHS = {"rom": {"at": 8, "ac": 8, "dis": 0, "en": 0, "gbl": 32},
          "ram": {"at": 8, "ac": 8, "dis": 0, "ws": 8, "we": 32, "d": 32, "dn": 32, "rdl": 32}}      # 0: a single wire


def escaped(name):
    """A net name as a Verilog identifier. The space at the end belongs to it."""
    return "\\" + name + " "


def expression(e):
    if isinstance(e, str):
        return e
    op, *args = e
    return "(" + (" & " if op == "and" else " | ").join(expression(a) for a in args) + ")"


def cell_module(cell):
    lines = [f"// {cell.desc}", f"module {cell.name}({', '.join(cell.pins)});"]
    if cell.inputs:
        lines.append(f"  input {', '.join(cell.inputs)};")
    if cell.name in STORAGE:
        lines.append(STORAGE[cell.name])
    elif cell.seq or cell.extra:
        raise ValueError(f"{cell.name} is not described here")
    else:
        lines.append(f"  output {', '.join(cell.outputs)};")
        inner = [o for o, _ in cell.stages if o not in cell.outputs]
        if inner:
            lines.append(f"  wire {', '.join(inner)};")
        lines += [f"  assign {o} = ~{expression(e)};" for o, e in cell.stages]
    return "\n".join(lines + ["endmodule"])


def verilog(d):
    names = [escaped(n) for n in d["nets"]]
    ports, outputs = d["ports"], ("spk", "halted", "fault")
    for name, n in ports.items():
        if d["nets"][n] != name:
            raise ValueError(f"port {name} is connected to the net {d['nets'][n]}")
    shared = {c[2][0] for c in d["cells"] if c[1] == "LOAD"}
    out = ["// The Glass chip. Written by hw/verilog.py from build/netlist.json. Do not edit.", ""]
    out += [cell_module(CELLS[t]) for t in sorted({c[1] for c in d["cells"]})]
    out += [MEMORIES, f"module glass({', '.join(escaped(p) for p in ports)});"]
    out += [f"  {'output' if p in outputs else 'input'} {escaped(p)};" for p in ports]
    out += [f"  {'wand' if n in shared else 'wire'} {names[n]};" for n in range(2, len(names)) if d["nets"][n] not in ports]
    for name, type_, nets, _, _ in d["cells"]:
        pins = ", ".join(f".{p}({names[n]})" for p, n in zip(CELLS[type_].pins, nets))
        out.append(f"  {type_} {escaped(name + '.cell')}({pins});")
    for m in d["macros"]:
        pins = []
        for pin, width in WIDTHS[m["kind"]].items():
            nets = [m["pins"][f"{pin}[{i}]"] for i in reversed(range(width))] if width else [m["pins"][pin]]
            pins.append(f".{pin}({{{', '.join(names[n] for n in nets)}}})")
        out.append(f"  {m['kind'].upper()} {escaped(m['name'])}({', '.join(pins)});")
    return "\n".join(out + ["endmodule", ""])


if __name__ == "__main__":
    with open(os.path.join(BUILD, "glass_netlist.v"), "w") as f:
        f.write(verilog(load()))
