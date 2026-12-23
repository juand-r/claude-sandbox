"""Transistor schematics of the memory blocks: program ROM bank and RAM.

Each function returns (fets, pins): a list of Fet with node names local to
the block, and the ordered list of pin names. The layout generators must
draw exactly these transistors (checked by comparing the extracted layout
with this file), and the simulators use the behaviour described here.

Conventions
  row line r[i]     high when row i is selected
  address lines     at[k] is address bit k, ac[k] its complement; both are
                    held low while the block is disabled. (For the RAM only in cycles
                    that do not use it. In the first half of a load or store, dis alone
                    keeps its rows shut; formal/blocks.py shows that this is enough.)
  dis               high when the block is disabled
"""
from cells import Fet, VDD, GND, LG, W_DRIVE, W_ACCESS, W_LOAD, L_LOAD, WN, WP, storage_pair

ROM_ROWS, ROM_BITS = 256, 32
RAM_ROWS, RAM_COLS = 192, 256
W_CELL = 4                     # width of a ROM or decoder transistor


def _row_decoder(rows, abits):
    """NOR plane: a row line stays high only if no transistor pulls it low."""
    out = []
    for r in range(rows):
        line = f"r[{r}]"
        out.append(Fet("p", "dis", VDD, line, W_LOAD, L_LOAD))
        out.append(Fet("n", "dis", GND, line, W_CELL, LG))
        for k in range(abits):
            wrong = f"ac[{k}]" if (r >> k) & 1 else f"at[{k}]"
            out.append(Fet("n", wrong, GND, line, W_CELL, LG))
    return out


def rom_bank(words):
    """256 words of 32 bits. A one is a transistor, a zero is a gap.

    The selected row pulls down the column line bl[k] of every one bit. The
    column lines reach the shared lines gbl[k] through pass transistors that
    are on only while the bank is enabled (en). A bit reads as NOT gbl[k].
    """
    assert len(words) == ROM_ROWS
    out = _row_decoder(ROM_ROWS, 8)
    for r, w in enumerate(words):
        for k in range(ROM_BITS):
            if (w >> k) & 1:
                out.append(Fet("n", f"r[{r}]", GND, f"bl[{k}]", W_CELL, LG))
    for k in range(ROM_BITS):
        out.append(Fet("p", GND, VDD, f"bl[{k}]", W_LOAD, L_LOAD))
        out.append(Fet("n", "en", f"bl[{k}]", f"gbl[{k}]", W_DRIVE, LG))
    pins = [f"at[{k}]" for k in range(8)] + [f"ac[{k}]" for k in range(8)] + ["dis", "en"]
    pins += [f"gbl[{k}]" for k in range(ROM_BITS)]
    return out, pins


def ram_block(rows=RAM_ROWS, cols=RAM_COLS):
    """rows x cols bits of six-transistor memory cells with row and column circuits.

    Column c belongs to word w = c // 32 of the row and carries bit k = c % 32.
    Read: the selected cell pulls bl[c] or blb[c] low; x[c] = NOT blb[c]; the
    chosen word (ws[w]) pulls rdl[k] low where x is high. Data out = NOT rdl[k].
    Write: we[w*4+b] (byte b = k // 8) lets d[k] pull blb[c] low or dn[k] pull
    bl[c] low, which overpowers the cell.
    """
    words = cols // 32
    out = _row_decoder(rows, 8)
    for r in range(rows):
        out += [Fet("n", f"r[{r}]", GND, f"rn[{r}]", WN, LG), Fet("p", f"r[{r}]", VDD, f"rn[{r}]", WP, LG)]
        out += [Fet("n", f"rn[{r}]", GND, f"wl[{r}]", 2 * WN, LG), Fet("p", f"rn[{r}]", VDD, f"wl[{r}]", 2 * WP, LG)]
        for c in range(cols):
            q, qb = f"q[{r}][{c}]", f"qb[{r}][{c}]"
            out += storage_pair(q, qb)
            out.append(Fet("n", f"wl[{r}]", f"bl[{c}]", q, W_ACCESS, LG))
            out.append(Fet("n", f"wl[{r}]", f"blb[{c}]", qb, W_ACCESS, LG))
    for c in range(cols):
        w, k = divmod(c, 32)
        we = f"we[{w * 4 + k // 8}]"
        out.append(Fet("p", GND, VDD, f"bl[{c}]", W_LOAD, L_LOAD))
        out.append(Fet("p", GND, VDD, f"blb[{c}]", W_LOAD, L_LOAD))
        out += [Fet("n", we, f"wa[{c}]", f"blb[{c}]", 2 * WN, LG), Fet("n", f"d[{k}]", GND, f"wa[{c}]", 2 * WN, LG)]
        out += [Fet("n", we, f"wb[{c}]", f"bl[{c}]", 2 * WN, LG), Fet("n", f"dn[{k}]", GND, f"wb[{c}]", 2 * WN, LG)]
        out += [Fet("n", f"blb[{c}]", GND, f"x[{c}]", WN, LG), Fet("p", f"blb[{c}]", VDD, f"x[{c}]", WP, LG)]
        out += [Fet("n", f"ws[{w}]", f"xa[{c}]", f"rdl[{k}]", WN, LG), Fet("n", f"x[{c}]", GND, f"xa[{c}]", WN, LG)]
    pins = [f"at[{k}]" for k in range(8)] + [f"ac[{k}]" for k in range(8)] + ["dis"]
    pins += [f"ws[{w}]" for w in range(words)] + [f"we[{i}]" for i in range(words * 4)]
    pins += [f"d[{k}]" for k in range(32)] + [f"dn[{k}]" for k in range(32)] + [f"rdl[{k}]" for k in range(32)]
    return out, pins


if __name__ == "__main__":
    import random
    rng = random.Random(1)
    f, p = rom_bank([rng.getrandbits(32) for _ in range(ROM_ROWS)])
    print("ROM bank with random contents:", len(f), "transistors,", len(p), "pins")
    f, p = ram_block()
    print("RAM:", len(f), "transistors,", len(p), "pins")
