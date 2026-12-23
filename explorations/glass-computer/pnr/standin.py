"""A realistic stand-in for build/netlist.json and build/abstract.json.

The placer and the router were written before the real gate netlist and the
real cell layouts existed. This file makes inputs of the same format and nearly
the same structure: an RV32E datapath with the units of section 3 of the
architecture document, buffered control nets, ROM banks and a RAM. The logic is
not meant to be correct, only the shape of the wiring. The tests use a small
version (few bits, few registers) because it runs in seconds.

    python pnr/standin.py OUTDIR [--small]
"""
import argparse
import json
import os
import random
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hw"))
from cells import CELLS  # noqa: E402

FANOUT = 12          # section 3: more loads than this get buffers
ROW_H = 80
PITCH = 8

# Guessed widths: one gate column is 8 wide, plus room for the outer contacts. The
# large cells follow the estimates in layout/README.md.
WIDTH = dict(INV=16, INV4=40, BUF4=48, NAND2=24, NAND3=32, NAND4=40, NOR2=24, NOR3=32,
             AND2=32, OR2=32, AOI21=32, AOI22=40, OAI21=32, XOR2=72, XNOR2=72, MUX2=72,
             DFF=136, LAT=88, REGBIT=72, LOAD=24)


class Builder:
    def __init__(self):
        self.nets = {"gnd": 0, "vdd": 1}
        self.cells = []
        self.macros = []
        self.buses = []
        self.names = set()

    def net(self, name):
        return self.nets.setdefault(name, len(self.nets))

    def cell(self, name, typ, unit, bit, *pins):
        assert name not in self.names, name
        assert len(pins) == len(CELLS[typ].pins), (name, typ, pins)
        self.names.add(name)
        self.cells.append([name, typ, [self.net(p) for p in pins], unit, bit])

    def buffered(self, net, count, unit, bits=None):
        """Buffered copies of a net for `count` loads; returns a function load -> net."""
        if count <= FANOUT:
            return lambda i: net
        groups = -(-count // FANOUT)
        for g in range(groups):
            self.cell(f"{net}.buf{g}", "BUF4", unit, -1, net, f"{net}_{g}")
        return lambda i: f"{net}_{i * groups // count}"

    def bus(self, name, width, unit):
        self.buses.append({"name": name, "width": width, "nets": [self.net(f"{name}[{i}]") for i in range(width)],
                           "unit": unit, "desc": name})


def netlist(bits=32, regs=15, banks=16, ram_words=8, seed=1):
    """bits: datapath width (a multiple of 8), regs: registers beside x0, banks: ROM banks."""
    b, rng = Builder(), random.Random(seed)
    B = range(bits)
    clk = b.buffered("clk", 9 * FANOUT, "pc")
    ctl = lambda n, unit: b.buffered(f"decode.{n}", bits, unit)

    # program counter and next pc
    seq, tgt, jalr, hold = (ctl(n, "pc") for n in ("seq", "tgt", "jalr", "hold"))
    for i in B[2:]:
        b.cell(f"pc.a[{i}]", "AOI22", "pc", i, f"pcplus4[{i}]", seq(i), f"target[{i}]", tgt(i), f"pc.a[{i}]")
        b.cell(f"pc.b[{i}]", "AOI22", "pc", i, f"sum[{i}]", jalr(i), f"pc[{i}]", hold(i), f"pc.b[{i}]")
        b.cell(f"pc.n[{i}]", "NAND2", "pc", i, f"pc.a[{i}]", f"pc.b[{i}]", f"nextpc[{i}]")
        b.cell(f"pc.ff[{i}]", "DFF", "pc", i, f"nextpc[{i}]", clk(i), f"pc[{i}]", f"pc.qn[{i}]")
        # pc + 4
        if i == 2:
            b.cell("pcinc.s[2]", "INV", "pcinc", 2, "pc[2]", "pcplus4[2]")
        else:
            carry = "pc[2]" if i == 3 else f"pcinc.c[{i}]"
            b.cell(f"pcinc.s[{i}]", "XOR2", "pcinc", i, f"pc[{i}]", carry, f"pcplus4[{i}]")
            if i < bits - 1:
                b.cell(f"pcinc.c[{i}]", "AND2", "pcinc", i, f"pc[{i}]", carry, f"pcinc.c[{i + 1}]")

    # ripple adders: branch target and main adder
    def adder(unit, i, x, y, s, first):
        b.cell(f"{unit}.p[{i}]", "XOR2", unit, i, x, y, f"{unit}.p[{i}]")
        b.cell(f"{unit}.s[{i}]", "XOR2", unit, i, f"{unit}.p[{i}]", first if i == 0 else f"{unit}.carry[{i}]", s)
        b.cell(f"{unit}.g[{i}]", "NAND2", unit, i, x, y, f"{unit}.g[{i}]")
        b.cell(f"{unit}.t[{i}]", "NAND2", unit, i, f"{unit}.p[{i}]", first if i == 0 else f"{unit}.carry[{i}]", f"{unit}.t[{i}]")
        b.cell(f"{unit}.c[{i}]", "NAND2", unit, i, f"{unit}.g[{i}]", f"{unit}.t[{i}]", f"{unit}.carry[{i + 1}]")

    sub = ctl("sub", "adder")
    for i in B:
        if i >= 2:
            adder("target", i, f"pc[{i}]", f"imm[{i}]", f"target[{i}]", "imm[1]")
        b.cell(f"adder.bx[{i}]", "XOR2", "adder", i, f"opb[{i}]", sub(i), f"adder.bx[{i}]")
        adder("adder", i, f"rs1[{i}]", f"adder.bx[{i}]", f"sum[{i}]", "decode.sub")

    # immediate generator: fields of the instruction chosen by format
    fmt = [ctl(f"fmt{k}", "imm") for k in range(4)]
    sign = b.buffered(f"ir[{bits - 1}]", bits, "imm")
    for i in B:
        field = [f"ir[{(i * m + o) % bits}]" for m, o in ((1, 0), (1, 20), (1, 7), (3, 11))]
        b.cell(f"imm.a[{i}]", "AOI22", "imm", i, field[0], fmt[0](i), field[1], fmt[1](i), f"imm.a[{i}]")
        if i > bits // 3:
            b.cell(f"imm.b[{i}]", "NAND2", "imm", i, sign(i), fmt[2](i), f"imm.b[{i}]")
        else:
            b.cell(f"imm.b[{i}]", "AOI22", "imm", i, field[2], fmt[2](i), field[3], fmt[3](i), f"imm.b[{i}]")
        b.cell(f"imm.y[{i}]", "NAND2", "imm", i, f"imm.a[{i}]", f"imm.b[{i}]", f"imm[{i}]")

    # register file: decoders, storage, read loads and inverters, write latches and drivers
    lat = b.buffered("regs.open", bits + 5, "regs")
    b.cell("regs.openinv", "INV4", "regs", -1, "clk", "regs.open")
    for port, lo in (("ra", 15), ("rb", 20), ("wl", 7)):
        for k in range(4):
            src = f"ir[{(lo + k) % bits}]"
            if port == "wl":
                b.cell(f"regs.rdlat[{k}]", "LAT", "regs", -1, src, lat(bits + k), f"regs.rd[{k}]", f"regs.rdn_[{k}]")
                src = f"regs.rd[{k}]"
            b.cell(f"regs.{port}n[{k}]", "INV", "regs", -1, src, f"regs.{port}n[{k}]")
            b.cell(f"regs.{port}t[{k}]", "INV", "regs", -1, f"regs.{port}n[{k}]", f"regs.{port}t[{k}]")
        for x in range(1, regs + 1):
            pick = [f"regs.{port}{'t' if (x >> k) & 1 else 'n'}[{k}]" for k in range(4)]
            b.cell(f"regs.{port}dec[{x}]", "NAND4", "regs", -1, *pick, f"regs.{port}x[{x}]")
            for g in range(-(-bits // FANOUT)):
                b.cell(f"regs.{port}drv{g}[{x}]", "INV4", "regs", -1, f"regs.{port}x[{x}]", f"regs.{port}{g}[{x}]")
    seg = lambda i: i * -(-bits // FANOUT) // bits
    for i in B:
        for x in range(1, regs + 1):
            b.cell(f"regs.x{x}[{i}]", "REGBIT", "regs", i, f"regs.wl{seg(i)}[{x}]", f"regs.ra{seg(i)}[{x}]",
                   f"regs.rb{seg(i)}[{x}]", f"regs.w[{i}]", f"regs.wn[{i}]", f"regs.ba[{i}]", f"regs.bb[{i}]")
        for p, y in (("a", "rs1"), ("b", "rs2")):
            b.cell(f"regs.load{p}[{i}]", "LOAD", "regs", i, f"regs.b{p}[{i}]")
            b.cell(f"regs.read{p}[{i}]", "INV4", "regs", i, f"regs.b{p}[{i}]", f"{y}[{i}]")
        b.cell(f"regs.lat[{i}]", "LAT", "regs", i, f"result[{i}]", lat(i), f"regs.d[{i}]", f"regs.dn[{i}]")
        b.cell(f"regs.wdrv[{i}]", "INV4", "regs", i, f"regs.dn[{i}]", f"regs.w[{i}]")
        b.cell(f"regs.wndrv[{i}]", "INV4", "regs", i, f"regs.d[{i}]", f"regs.wn[{i}]")

    # operand choice, logic, compare
    useimm = ctl("useimm", "opsel")
    land, lor, lxor = (ctl(n, "logic") for n in ("land", "lor", "lxor"))
    for i in B:
        b.cell(f"opsel.m[{i}]", "MUX2", "opsel", i, f"rs2[{i}]", f"imm[{i}]", useimm(i), f"opb[{i}]")
        b.cell(f"logic.or[{i}]", "OR2", "logic", i, f"rs1[{i}]", f"opb[{i}]", f"logic.or[{i}]")
        b.cell(f"logic.x[{i}]", "XOR2", "logic", i, f"rs1[{i}]", f"opb[{i}]", f"logic.x[{i}]")
        b.cell(f"logic.a[{i}]", "NAND3", "logic", i, f"rs1[{i}]", f"opb[{i}]", land(i), f"logic.a[{i}]")
        b.cell(f"logic.o[{i}]", "AOI22", "logic", i, f"logic.or[{i}]", lor(i), f"logic.x[{i}]", lxor(i), f"logic.o[{i}]")
        b.cell(f"logic.y[{i}]", "NAND2", "logic", i, f"logic.a[{i}]", f"logic.o[{i}]", f"logic[{i}]")
    layer, lvl = [f"adder.p[{i}]" for i in B], 0
    while len(layer) > 1:
        nxt = []
        for j in range(0, len(layer), 4):
            four = (layer[j:j + 4] * 4)[:4]
            b.cell(f"compare.z{lvl}[{j}]", "NAND4", "compare", min(bits - 1, j << (2 * lvl)), *four, f"compare.z{lvl}[{j}]")
            nxt.append(f"compare.z{lvl}[{j}]")
        layer, lvl = nxt, lvl + 1
    b.cell("compare.lt", "XOR2", "compare", bits - 1, f"adder.carry[{bits}]", f"rs1[{bits - 1}]", "compare.lt")

    # shifter: a right rotator, then a mask
    prev, stages = "rs1", max(3, (bits - 1).bit_length())
    for s in reversed(range(stages)):
        sel = b.buffered(f"shifter.amt[{s}]", bits, "shifter")
        b.cell(f"shifter.amt[{s}]", "XOR2", "shifter", -1, f"opb[{s}]", "decode.left", f"shifter.amt[{s}]")
        for i in B:
            b.cell(f"shifter.s{s}[{i}]", "MUX2", "shifter", i, f"{prev}[{i}]", f"{prev}[{(i + (1 << s)) % bits}]", sel(i), f"shifter.r{s}[{i}]")
        prev = f"shifter.r{s}"
    fill = b.buffered("shifter.fill", bits, "shifter")
    for i in B:
        b.cell(f"shifter.k[{i}]", "OAI21", "shifter", i, f"shifter.mask[{min(i + 1, bits - 1)}]", f"shifter.amt[{i % stages}]", f"shifter.amt[{(i // 4) % stages}]", f"shifter.mask[{i}]")
        b.cell(f"shifter.y[{i}]", "MUX2", "shifter", i, f"shifter.r0[{i}]", fill(i), f"shifter.mask[{i}]", f"shift[{i}]")

    # data from memory, load and store alignment
    src = ("ram", "table", "time", "tone")
    sel = [b.buffered(f"memctl.from_{s}", bits, "memctl") for s in src]
    size = [ctl(f"size{k}", "loadalign") for k in range(3)]
    sbyte, shalf = ctl("sb", "storealign"), ctl("sh", "storealign")
    for i in B:
        b.cell(f"memctl.rload[{i}]", "LOAD", "memctl", i, f"ram.rdl[{i}]")
        b.cell(f"memctl.rinv[{i}]", "INV", "memctl", i, f"ram.rdl[{i}]", f"memctl.ram[{i}]")
        b.cell(f"memctl.ma[{i}]", "AOI22", "memctl", i, f"memctl.ram[{i}]", sel[0](i), f"tabsel.gbl[{i}]", sel[1](i), f"memctl.ma[{i}]")
        tone = f"tone.p[{i}]" if i < bits // 2 else "tone.p[0]"
        b.cell(f"memctl.mb[{i}]", "AOI22", "memctl", i, f"time[{i}]", sel[2](i), tone, sel[3](i), f"memctl.mb[{i}]")
        b.cell(f"memctl.my[{i}]", "NAND2", "memctl", i, f"memctl.ma[{i}]", f"memctl.mb[{i}]", f"memrdata[{i}]")
        lo = i % 8
        other = lambda k: f"memrdata[{lo + 8 * (k % (bits // 8))}]"
        if i < 8:
            b.cell(f"loadalign.h[{i}]", "MUX2", "loadalign", i, other(0), other(1), "sum[0]", f"loadalign.h[{i}]")
            b.cell(f"loadalign.g[{i}]", "MUX2", "loadalign", i, other(2), other(3), "sum[0]", f"loadalign.g[{i}]")
            b.cell(f"loadalign.y[{i}]", "MUX2", "loadalign", i, f"loadalign.h[{i}]", f"loadalign.g[{i}]", "sum[1]", f"loaded[{i}]")
        else:
            b.cell(f"loadalign.a[{i}]", "AOI22", "loadalign", i, f"memrdata[{i}]", size[0](i), other(i // 8 + 2), size[1](i), f"loadalign.a[{i}]")
            b.cell(f"loadalign.b[{i}]", "NAND2", "loadalign", i, "loadalign.sign", size[2](i), f"loadalign.b[{i}]")
            b.cell(f"loadalign.y[{i}]", "NAND2", "loadalign", i, f"loadalign.a[{i}]", f"loadalign.b[{i}]", f"loaded[{i}]")
        # stores
        if i >= 8:
            b.cell(f"storealign.b[{i}]", "MUX2", "storealign", i, f"rs2[{i}]", f"rs2[{lo}]", sbyte(i), f"storealign.b[{i}]")
        last = f"storealign.b[{i}]" if i >= 8 else f"rs2[{i}]"
        if i >= bits // 2:
            b.cell(f"storealign.h[{i}]", "MUX2", "storealign", i, last, f"storealign.b[{i - bits // 2}]" if i - bits // 2 >= 8 else f"rs2[{i - bits // 2}]", shalf(i), f"storealign.h[{i}]")
            last = f"storealign.h[{i}]"
        b.cell(f"storealign.n[{i}]", "INV", "storealign", i, last, f"storealign.n[{i}]")
        b.cell(f"storealign.d[{i}]", "INV4", "storealign", i, f"storealign.n[{i}]", f"storedata[{i}]")
        b.cell(f"storealign.dn[{i}]", "INV4", "storealign", i, last, f"storealign.dn[{i}]")
    b.cell("loadalign.sign", "AND2", "loadalign", -1, "loaded[7]", "decode.signed", "loadalign.sign")

    # result selection
    sources = ["sum", "logic", "shift", "loaded", "pcplus4", "target", "imm", "opb"]
    pick = [ctl(f"res_{s}", "result") for s in sources]
    for i in B:
        for g in range(4):
            x, y = sources[2 * g], sources[2 * g + 1]
            fix = lambda s: f"{s}[{max(i, 2) if s in ('pcplus4', 'target') else i}]"
            b.cell(f"result.a{g}[{i}]", "AOI22", "result", i, fix(x), pick[2 * g](i), fix(y), pick[2 * g + 1](i), f"result.a{g}[{i}]")
        b.cell(f"result.y[{i}]", "NAND4", "result", i, *[f"result.a{g}[{i}]" for g in range(4)], f"result[{i}]")

    # timer, tone, keys
    for i in B:
        c = "vdd" if i == 0 else f"timer.c[{i}]"
        if i == 0:
            b.cell("timer.s[0]", "INV", "timer", 0, "time[0]", "timer.s[0]")
        else:
            c = "time[0]" if i == 1 else f"timer.c[{i}]"
            b.cell(f"timer.s[{i}]", "XOR2", "timer", i, f"time[{i}]", c, f"timer.s[{i}]")
            if i < bits - 1:
                b.cell(f"timer.c[{i}]", "AND2", "timer", i, f"time[{i}]", c, f"timer.c[{i + 1}]")
        b.cell(f"timer.r[{i}]", "AND2", "timer", i, f"timer.s[{i}]", "timer.run", f"timer.d[{i}]")
        b.cell(f"timer.ff[{i}]", "DFF", "timer", i, f"timer.d[{i}]", clk(bits + i), f"time[{i}]", f"timer.qn[{i}]")
    b.cell("timer.run", "INV4", "timer", -1, "reset", "timer.run")
    for i in range(bits // 2):
        b.cell(f"tone.pm[{i}]", "MUX2", "tone", i, f"tone.p[{i}]", f"rs2[{i}]", "tone.write", f"tone.pm[{i}]")
        b.cell(f"tone.pff[{i}]", "DFF", "tone", i, f"tone.pm[{i}]", clk(2 * bits + i), f"tone.p[{i}]", f"tone.pn[{i}]")
        b.cell(f"tone.x[{i}]", "XNOR2", "tone", i, f"tone.c[{i}]", f"tone.b[{i}]", f"tone.x[{i}]")
        b.cell(f"tone.o[{i}]", "OR2", "tone", i, f"tone.c[{i}]", f"tone.b[{i}]", f"tone.b[{i + 1}]")
        b.cell(f"tone.cm[{i}]", "MUX2", "tone", i, f"tone.x[{i}]", f"tone.p[{i}]", "tone.zero", f"tone.cm[{i}]")
        b.cell(f"tone.cff[{i}]", "DFF", "tone", i, f"tone.cm[{i}]", clk(3 * bits + i), f"tone.c[{i}]", f"tone.cn[{i}]")
    b.cell("tone.zero", "INV4", "tone", -1, f"tone.b[{bits // 2}]", "tone.zero")
    b.cell("tone.write", "BUF4", "tone", -1, "decode.w[3]", "tone.write")
    b.cell("tone.t", "XOR2", "tone", -1, "spk", "tone.zero", "tone.t")
    b.cell("tone.spk", "DFF", "tone", -1, "tone.t", "clk_0" if bits > 12 else "clk", "spk", "tone.spkn")
    b.cell("tone.end", "INV", "tone", -1, "tone.pn[0]", "tone.b[0]")
    keys = 6
    for k in range(keys):
        b.cell(f"keys.k1[{k}]", "DFF", "keys", k, f"key[{k}]", "clk_1", f"keys.k1[{k}]", f"keys.k1n[{k}]")
        b.cell(f"keys.k2[{k}]", "DFF", "keys", k, f"keys.k1[{k}]", "clk_2", f"keys.k2[{k}]", f"keys.k2n[{k}]")

    # decoder: random two and three input logic over the instruction word
    pool = [f"ir[{i}]" for i in B] + ["compare.lt", layer[0], "timer.run"]
    outs = ["seq", "tgt", "jalr", "hold", "sub", "useimm", "land", "lor", "lxor", "left", "sb", "sh", "signed",
            "fill"] + [f"fmt{k}" for k in range(4)] + [f"size{k}" for k in range(3)] + [f"res_{s}" for s in sources]
    for j in range(130 if bits == 32 else 4 * bits):
        typ = rng.choice(["NAND2", "NAND3", "NOR2", "AOI21", "NAND4", "INV"])
        n = len(CELLS[typ].inputs)
        near = pool[-24:] + rng.sample(pool, 6)
        b.cell(f"decode.w[{j}]", typ, "decode", -1, *rng.sample(near, n), f"decode.w[{j}]")
        pool.append(f"decode.w[{j}]")
    for o in outs:
        b.cell(f"decode.{o}", "NAND3", "decode", -1, *rng.sample(pool[-60:], 3), f"decode.{o}" if o != "fill" else "shifter.fill")
    for s in src:
        b.cell(f"memctl.from_{s}", "NOR3", "memctl", -1, *rng.sample(pool[-60:], 3), f"memctl.from_{s}")
    for n in ("halted", "fault"):
        b.cell(f"decode.{n}", "DFF", "decode", -1, rng.choice(pool[-20:]), "clk_0", n, f"decode.{n}n")

    # memory address lines and blocks
    def address(unit, prefix, addr, count, enable):
        for k in range(count):
            b.cell(f"{prefix}.atg[{k}]", "NAND2", unit, -1, addr(k), enable, f"{prefix}.atn[{k}]")
            b.cell(f"{prefix}.atd[{k}]", "INV4", unit, -1, f"{prefix}.atn[{k}]", f"{prefix}.at[{k}]")
            b.cell(f"{prefix}.acg[{k}]", "NOR2", unit, -1, addr(k), f"{prefix}.dis", f"{prefix}.acn[{k}]")
            b.cell(f"{prefix}.acd[{k}]", "BUF4", unit, -1, f"{prefix}.acn[{k}]", f"{prefix}.ac[{k}]")
        b.cell(f"{prefix}.disd", "INV4", unit, -1, enable, f"{prefix}.dis")

    addr_bits = 8
    for k in range(addr_bits):
        b.cell(f"romsel.a[{k}]", "BUF4", "romsel", -1, f"pc[{2 + k % (bits - 2)}]", f"romsel.a[{k}]")
    for r in range(banks):
        top = [f"pc[{2 + (k + 3) % (bits - 2)}]" for k in range(4)]
        b.cell(f"rom{r}.sel", "NAND4", "romsel", -1, *top, f"rom{r}.seln")
        b.cell(f"rom{r}.en", "INV4", "romsel", -1, f"rom{r}.seln", f"rom{r}.en")
        address("romsel", f"rom{r}", lambda k: f"romsel.a[{k}]", addr_bits, f"rom{r}.en")
        b.macros.append({"name": f"rom{r}", "kind": "rom", "pins": {
            **{f"{a}[{k}]": b.net(f"rom{r}.{a}[{k}]") for a in ("at", "ac") for k in range(addr_bits)},
            "dis": b.net(f"rom{r}.dis"), "en": b.net(f"rom{r}.en"),
            **{f"gbl[{k}]": b.net(f"romsel.gbl[{k % bits}]") for k in range(bits)}}})
    for i in B:
        b.cell(f"romsel.load[{i}]", "LOAD", "romsel", i, f"romsel.gbl[{i}]")
        b.cell(f"romsel.inv[{i}]", "INV4", "romsel", i, f"romsel.gbl[{i}]", f"ir[{i}]")
        b.cell(f"tabsel.load[{i}]", "LOAD", "tabsel", i, f"tabsel.gbl[{i}]")
    for r in range(2):
        b.cell(f"tab{r}.sel", "NAND2", "tabsel", -1, f"sum[{min(10, bits - 1)}]", pool[-1 - r], f"tab{r}.seln")
        b.cell(f"tab{r}.en", "INV4", "tabsel", -1, f"tab{r}.seln", f"tab{r}.en")
        address("tabsel", f"tab{r}", lambda k: f"sum[{(2 + k) % bits}]", addr_bits, f"tab{r}.en")
        b.macros.append({"name": f"tab{r}", "kind": "rom", "pins": {
            **{f"{a}[{k}]": b.net(f"tab{r}.{a}[{k}]") for a in ("at", "ac") for k in range(addr_bits)},
            "dis": b.net(f"tab{r}.dis"), "en": b.net(f"tab{r}.en"),
            **{f"gbl[{k}]": b.net(f"tabsel.gbl[{k % bits}]") for k in range(bits)}}})
    b.cell("memctl.ramen", "NAND3", "memctl", -1, *rng.sample(pool[-60:], 3), "memctl.ramen")
    address("memctl", "ram", lambda k: f"sum[{(5 + k) % bits}]", addr_bits, "memctl.ramen")
    for w in range(ram_words):
        b.cell(f"memctl.wsn[{w}]", "NAND4", "memctl", -1, "sum[2]", "sum[3]", "sum[4]", "memctl.ramen", f"memctl.wsn[{w}]")
        b.cell(f"memctl.ws[{w}]", "INV4", "memctl", -1, f"memctl.wsn[{w}]", f"ram.ws[{w}]")
        for y in range(bits // 8):
            j = w * (bits // 8) + y
            b.cell(f"memctl.wen[{j}]", "NAND3", "memctl", -1, f"ram.ws[{w}]", pool[-1 - y], "regs.open", f"memctl.wen[{j}]")
            b.cell(f"memctl.we[{j}]", "INV4", "memctl", -1, f"memctl.wen[{j}]", f"ram.we[{j}]")
    b.macros.append({"name": "ram", "kind": "ram", "pins": {
        **{f"{a}[{k}]": b.net(f"ram.{a}[{k}]") for a in ("at", "ac") for k in range(addr_bits)}, "dis": b.net("ram.dis"),
        **{f"ws[{w}]": b.net(f"ram.ws[{w}]") for w in range(ram_words)},
        **{f"we[{j}]": b.net(f"ram.we[{j}]") for j in range(ram_words * bits // 8)},
        **{f"d[{k}]": b.net(f"storedata[{k}]") for k in B}, **{f"dn[{k}]": b.net(f"storealign.dn[{k}]") for k in B},
        **{f"rdl[{k}]": b.net(f"ram.rdl[{k}]") for k in B}}})

    for name, unit in (("pc", "pc"), ("ir", "romsel"), ("imm", "imm"), ("rs1", "regs"), ("rs2", "regs"), ("opb", "opsel"),
                       ("sum", "adder"), ("result", "result"), ("target", "target"), ("time", "timer")):
        b.bus(name, bits, unit)
    ports = {n: b.net(n) for n in ["clk", "reset"] + [f"key[{k}]" for k in range(keys)] + ["spk", "halted", "fault"]}
    units = ["pc", "pcinc", "target", "imm", "regs", "opsel", "adder", "compare", "logic", "shifter", "result", "loadalign",
             "storealign", "decode", "memctl", "timer", "tone", "keys", "romsel", "tabsel"]
    return {"nets": list(b.nets), "cells": b.cells, "macros": b.macros, "ports": ports, "buses": b.buses,
            "units": [{"id": u, "title": u, "desc": u} for u in units]}


def abstract(bits=32, rom_rows=256, ram_rows=192, ram_words=8):
    """Cell and macro outlines with pin positions of a plausible layout."""
    cells = {}
    for name, c in CELLS.items():
        w = WIDTH[name]
        cols, pins = w // PITCH, {}
        n = len(c.pins)
        for j, p in enumerate(c.pins):
            x = 4 + PITCH * (j * cols // n)
            if c.seq == "regbit" and p in ("W", "WN", "BA", "BB"):      # horizontal lines of the register file
                pins[p] = [[x, 4 + PITCH * (2 + j % 5)]]
            else:
                clash = sum(1 for q in range(j) if q * cols // n == j * cols // n)
                pins[p] = [[x, y] for y in ((28, 36, 44) if not clash else (12, 20) if clash == 1 else (60, 68))]
        cells[name] = {"w": w, "pins": pins, "m2": []}

    def rom():
        """The frame of layout/rom.py: every signal pin on m2 at the bottom, supply on m3 at the sides."""
        first_bit, foot = 200, 48
        w, h = first_bit + 8 * bits + 8, 8 * rom_rows + 2 * foot
        pins = {"dis": [["m2", 52, 4]], "en": [["m2", 196, 4]]}
        for k in range(8):
            pins[f"at[{k}]"], pins[f"ac[{k}]"] = [["m2", 60 + 16 * k, 4]], [["m2", 68 + 16 * k, 4]]
        for k in range(bits):
            pins[f"gbl[{k}]"] = [["m2", first_bit + 4 + 8 * k, 4]]
        lowest = 180
        step = min(256, (h - foot - lowest) // 3 // PITCH * PITCH)          # at least three pins, also in the small version
        heights = range(lowest, h - foot, step)
        pins.update(vdd=[["m3", 4, y] for y in heights], gnd=[["m3", w - 4, y] for y in heights])
        full = [[0, 0, w, h]]
        return {"w": w, "h": h, "pins": pins, "blocked": {"m1": full, "m2": full, "m3": full}}

    def ram():
        cols = ram_words * bits
        cells_w, cells_h, foot, decoder = 26 * cols, 52 * ram_rows, 8 * (5 * bits + 24), 240      # foot: column circuits
        w, h = -(-(cells_w + decoder) // 8) * 8, -(-(cells_h + foot) // 8) * 8
        pins = {}
        names = [f"{p}[{k}]" for p in ("d", "dn", "rdl") for k in range(bits)]
        names += [f"we[{j}]" for j in range(ram_words * bits // 8)] + [f"ws[{j}]" for j in range(ram_words)]
        for j, p in enumerate(names):
            pins[p] = [["m3", w - 4, 12 + 8 * j]]
        for k in range(8):
            for t, a in enumerate(("at", "ac")):
                pins[f"{a}[{k}]"] = [["m2", w - 156 + 8 * (2 * k + t), 4]]
        pins["dis"] = [["m2", w - 20, 4]]
        for y in range(foot + 100, h - 350, 512):
            pins.setdefault("vdd", []).append(["m3", w - 4, y])
            pins.setdefault("gnd", []).append(["m3", w - 4, y + 256])
        full = [[0, 0, w, h]]
        return {"w": w, "h": h, "pins": pins, "blocked": {f"m{k}": full for k in range(1, 6)}}

    return {"row_h": ROW_H, "cells": cells, "macros": {"rom": rom(), "ram": ram()}}


def write(outdir, **size):
    os.makedirs(outdir, exist_ok=True)
    n = netlist(**{k: v for k, v in size.items() if k in ("bits", "regs", "banks", "ram_words")})
    a = abstract(**{k: v for k, v in size.items() if k in ("bits", "rom_rows", "ram_rows", "ram_words")})
    for name, data in (("netlist", n), ("abstract", a)):
        with open(os.path.join(outdir, name + ".json"), "w") as f:
            json.dump(data, f)
    return n, a


SMALL = dict(bits=8, regs=3, banks=4, ram_words=2, rom_rows=32, ram_rows=16)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--small", action="store_true", help="the size the tests use")
    args = ap.parse_args()
    n, a = write(args.outdir, **(SMALL if args.small else {}))
    print(len(n["cells"]), "cells,", len(n["nets"]), "nets,", len(n["macros"]), "macros")
