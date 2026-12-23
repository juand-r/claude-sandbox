# Layout facts: design rules, the memory cell, and pixels on top of memory

This file collects checked reference facts for drawing our own chip layout and for the
physical story we tell about it. It has three parts:

1. the MOSIS scalable CMOS (SCMOS) design rules, in lambda,
2. the six-transistor static memory cell,
3. real displays in which each picture element sits on top of memory on a chip.

Each item has a reference line, "Read" (exactly what I read, and how), "It does" (facts from the
source, with their place in it) and "Mine" (my own inference, kept apart). All lengths are in
lambda unless another unit is given. Downloads are under
/tmp/claude-0/s/546766729242/scratchpad/prior/layout/ and will not survive the session.

## Words used here

- Lambda: the unit of the scalable rules. It is half the shortest drawn gate length.
- Active: the area where the silicon is left open for transistors (source, channel, drain) and for
  contacts to the substrate or the well.
- Poly: polysilicon wire. Where poly crosses active there is a transistor gate.
- Field poly: poly that does not cross active.
- Well: the n-well, the region in which p-type transistors sit.
- Select: the mask that says whether active is doped n+ or p+.
- Contact: the hole that joins metal1 to active or to poly. Via1 joins metal1 to metal2, and so on.
- Overlap: how far one layer must stick out past a hole on every side.

## Short answer for whoever draws the layout

The numbers below are MOSIS values from the SUBM column, for a process with six metals
(technology code SCN6M_SUBM). The choice of that column is mine; the reasons are in item 1.1.

| Item | Value |
|---|---|
| n-well width; spacing at the same potential; at different potential | 12; 6; 18 |
| active width; spacing | 3; 3 |
| source or drain active to well edge (either side of it) | 6 |
| substrate or well contact active to well edge | 3 |
| active of opposite implant, not touching | 4 |
| poly width; spacing | 2; 3 |
| gate sticks out past active; active sticks out past gate | 2; 3 |
| field poly to active | 1 |
| select to channel; select overlap of active; of contact; select width and spacing | 3; 2; 1; 2 |
| contact | exactly 2 x 2 |
| contact to contact | 3 |
| poly or active overlap of contact | 1.5, or 1 with the alternative rules |
| contact to gate | 2 |
| metal1 to metal5: width; spacing; overlap of the hole below and above | 3; 3; 1 |
| via1 to via4: size; spacing | exactly 2 x 2; 3 |
| via5: size; spacing | exactly 3 x 3; 4 |
| metal6: width; spacing; overlap of via5 | 5; 5; 1 |
| spacing next to a wire wider than 10: metal1 to metal5; metal6 | 6; 10 |
| grid | everything on multiples of 0.5 |

If the chip has only four metals (SCN4M_SUBM), metal4 is the coarse top layer: width 6, spacing 6,
overlap of via3 2. If it has five, metal5 is: width 4, spacing 4, overlap of via4 1.

# Part 1. Design rules

## 1.1 The MOSIS rule tables, Revision 8.0 (main source)

Reference: MOSIS, "MOSIS Scalable CMOS (SCMOS) Design Rules (Revision 8.0)", updated April 25, 2003.
Copy kept by a course at UC Santa Barbara:
https://bears.ece.ucsb.edu/class/ece224a/scmos/default.html and the rule pages next to it
(scmos-well, -active, -poly, -select, -contact, -metal1, -metal2, -metal3, -metal4, -metal5,
-metal6, -glass, all .html). The MOSIS site itself (www.mosis.com) did not answer.

Read: the main document and all the rule pages named above, in full, from the raw HTML.

It does: three variants stand side by side in every table. SCMOS is the original set, made for 1.0
to 3.0 micron processes. SUBM makes some rules larger in lambda so that a smaller lambda can be used.
DEEP was revised again "at the 0.25 micron regime" (section 2.4). The document says it "supersedes all
previous revisions" (section 1).

Table A. Wells, active, poly, select, contacts, metal1.

| Rule | What it limits | SCMOS | SUBM | DEEP |
|---|---|---|---|---|
| 1.1 | well width | 10 | 12 | 12 |
| 1.2 | spacing between wells at different potential | 9 | 18 | 18 |
| 1.3 | spacing between wells at the same potential | 6 | 6 | 6 |
| 1.4 | spacing between wells of different type, if both are drawn | 0 | 0 | 0 |
| 2.1 | active width | 3 (note a) | 3 (note a) | 3 |
| 2.2 | active spacing | 3 | 3 | 3 |
| 2.3 | source/drain active to well edge | 5 | 6 | 6 |
| 2.4 | substrate/well contact active to well edge | 3 | 3 | 3 |
| 2.5 | spacing between non-abutting active of different implant | 4 | 4 | 4 |
| 3.1 | poly width | 2 | 2 | 2 |
| 3.2 | poly spacing over field | 2 | 3 | 3 |
| 3.2.a | poly spacing over active | 2 | 3 | 4 |
| 3.3 | gate extension past active | 2 | 2 | 2.5 |
| 3.4 | active extension past poly | 3 | 3 | 4 |
| 3.5 | field poly to active | 1 | 1 | 1 |
| 4.1 | select spacing to channel of transistor | 3 | 3 | 3 |
| 4.2 | select overlap of active | 2 | 2 | 2 |
| 4.3 | select overlap of contact | 1 | 1 | 1.5 |
| 4.4 | select width and spacing (note b) | 2 | 2 | 4 |
| 5.1, 6.1 | contact size, exact | 2 x 2 | 2 x 2 | 2 x 2 |
| 5.2 | poly overlap of contact | 1.5 | 1.5 | 1.5 |
| 6.2 | active overlap of contact | 1.5 | 1.5 | 1.5 |
| 5.3, 6.3 | contact spacing | 2 | 3 | 4 |
| 5.4 | poly contact to gate of transistor | 2 | 2 | 2 |
| 6.4 | active contact to gate of transistor | 2 | 2 | 2 |
| 7.1 | metal1 width | 3 | 3 | 3 |
| 7.2 | metal1 spacing | 2 | 3 | 3 |
| 7.3 | metal1 overlap of any contact | 1 | 1 | 1 |
| 7.4 | metal1 spacing when either line is wider than 10 | 4 | 6 | 6 |

Note a: for analog and critical digital designs MOSIS recommends wider channels on the AMI processes
(5, 9 or 10 lambda, depending on the process). Narrower devices "will be functional, but their
electrical characteristics will not scale".
Note b: p-select and n-select may share an edge but must not overlap.

Table B. Alternative contact rules. If a design cannot afford 1.5 of overlap, it may use 1, and must
then keep larger distances to other shapes. Rules 5.1, 5.3, 5.4, 6.1, 6.3 and 6.4 still apply.

| Rule | What it limits | SCMOS | SUBM | DEEP |
|---|---|---|---|---|
| 5.2.b | poly overlap of contact | 1 | 1 | 1 |
| 5.5.b | poly contact to other poly | 4 | 5 | 5 |
| 5.6.b | poly contact to active, one contact | 2 | 2 | 2 |
| 5.7.b | poly contact to active, many contacts | 3 | 3 | 3 |
| 6.2.b | active overlap of contact | 1 | 1 | 1 |
| 6.5.b | active contact to other (diffusion) active | 5 | 5 | 5 |
| 6.6.b | active contact to field poly, one contact | 2 | 2 | 2 |
| 6.7.b | active contact to field poly, many contacts | 3 | 3 | 3 |
| 6.8.b | active contact to poly contact | 4 | 4 | 4 |

Table C. Vias and upper metals. The rules depend on how many metals the process has, because the top
metal is the thick, coarse one.

| Rule | What it limits | Metals in the process | SCMOS | SUBM | DEEP |
|---|---|---|---|---|---|
| 8.1 | via1 size, exact | 2 | 2 x 2 | n/a | n/a |
| 8.1 | via1 size, exact | 3 or more | 2 x 2 | 2 x 2 | 3 x 3 |
| 8.2 | via1 spacing | 3 or more | 3 | 3 | 3 |
| 8.3 | metal1 overlap of via1 | 3 or more | 1 | 1 | 1 |
| 8.4 | via1 to contact, only where stacked vias are not allowed | 3 or more | 2 | 2 | n/a |
| 8.5 | via1 to poly or active edge (see 1.3) | 3 or more | 2 | 2 | n/a |
| 9.1 | metal2 width | 3 or more | 3 | 3 | 3 |
| 9.2 | metal2 spacing | 3 or more | 3 | 3 | 4 |
| 9.3 | metal2 overlap of via1 | 3 or more | 1 | 1 | 1 |
| 9.4 | metal2 spacing, line wider than 10 | 3 or more | 6 | 6 | 8 |
| 14.1 | via2 size, exact | 3 | 2 x 2 | 2 x 2 | n/a |
| 14.1 | via2 size, exact | 4 or more | 2 x 2 | 2 x 2 | 3 x 3 |
| 14.2 | via2 spacing | 4 or more | 3 | 3 | 3 |
| 14.3 | metal2 overlap of via2 | 4 or more | 1 | 1 | 1 |
| 14.4 | via2 to via1, only where stacked vias are not allowed | 4 or more | 2 | 2 | n/a |
| 15.1 | metal3 width | 3 | 6 | 5 | n/a |
| 15.2 | metal3 spacing | 3 | 4 | 3 | n/a |
| 15.3 | metal3 overlap of via2 | 3 | 2 | 2 | n/a |
| 15.4 | metal3 spacing, line wider than 10 | 3 | 8 | 6 | n/a |
| 15.1 | metal3 width | 4 or more | 3 | 3 | 3 |
| 15.2 | metal3 spacing | 4 or more | 3 | 3 | 4 |
| 15.3 | metal3 overlap of via2 | 4 or more | 1 | 1 | 1 |
| 15.4 | metal3 spacing, line wider than 10 | 4 or more | 6 | 6 | 8 |
| 21.1 | via3 size, exact | 4 | 2 x 2 | 2 x 2 | n/a |
| 21.1 | via3 size, exact | 5 or more | n/a | 2 x 2 | 3 x 3 |
| 21.2 | via3 spacing (4 on one HP process) | 4 | 3 | 3 | n/a |
| 21.2 | via3 spacing | 5 or more | n/a | 3 | 3 |
| 21.3 | metal3 overlap of via3 | 4 or more | 1 | 1 | 1 |
| 22.1 | metal4 width | 4 | 6 | 6 | n/a |
| 22.2 | metal4 spacing | 4 | 6 | 6 | n/a |
| 22.3 | metal4 overlap of via3 | 4 | 2 | 2 | n/a |
| 22.4 | metal4 spacing, line wider than 10 | 4 | 12 | 12 | n/a |
| 22.1 | metal4 width | 5 or more | n/a | 3 | 3 |
| 22.2 | metal4 spacing | 5 or more | n/a | 3 | 4 |
| 22.3 | metal4 overlap of via3 | 5 or more | n/a | 1 | 1 |
| 22.4 | metal4 spacing, line wider than 10 | 5 or more | n/a | 6 | 8 |
| 25.1 | via4 size, exact | 5 or more | n/a | 2 x 2 | 3 x 3 |
| 25.2 | via4 spacing | 5 or more | n/a | 3 | 3 |
| 25.3 | metal4 overlap of via4 | 5 or more | n/a | 1 | 1 |
| 26.1 | metal5 width | 5 | n/a | 4 | 4 |
| 26.2 | metal5 spacing | 5 | n/a | 4 | 4 |
| 26.3 | metal5 overlap of via4 | 5 | n/a | 1 | 2 |
| 26.4 | metal5 spacing, line wider than 10 | 5 | n/a | 8 | 8 |
| 26.1 | metal5 width | 6 | n/a | 3 | 3 |
| 26.2 | metal5 spacing | 6 | n/a | 3 | 4 |
| 26.3 | metal5 overlap of via4 | 6 | n/a | 1 | 1 |
| 26.4 | metal5 spacing, line wider than 10 | 6 | n/a | 6 | 8 |
| 29.1 | via5 size, exact | 6 | n/a | 3 x 3 | 4 x 4 |
| 29.2 | via5 spacing | 6 | n/a | 4 | 4 |
| 29.3 | metal5 overlap of via5 | 6 | n/a | 1 | 1 |
| 30.1 | metal6 width | 6 | n/a | 5 | 5 |
| 30.2 | metal6 spacing | 6 | n/a | 5 | 5 |
| 30.3 | metal6 overlap of via5 | 6 | n/a | 1 | 2 |
| 30.4 | metal6 spacing, line wider than 10 | 6 | n/a | 10 | 10 |

How to read the n/a entries: there is no DEEP version with fewer than five metals, and no plain SCMOS version with
more than four. A row marked "4 or more" therefore takes its SCMOS value from the four-metal column and its DEEP
value from the column for five or more. With three metals the via2 rules 14.2 to 14.4 have the same SCMOS and SUBM
values as shown. In a two-metal process (SCMOS only) metal2 is width 3, spacing 3, overlap of via1 1, spacing 6 next
to a line wider than 10.

Table D. What lambda was in real processes (Tables 2a, 2b, 2c of the document), in micrometers.

| Process | SCMOS | SUBM | DEEP | Metals |
|---|---|---|---|---|
| AMI 1.5 micron (ABN) | 0.80 | | | 2 |
| AMI 0.5 micron (C5N) | 0.35 | 0.30 | | 3 |
| TSMC 0.35 micron | 0.25 | 0.20 | | 4 |
| TSMC 0.25 micron | | 0.15 | 0.12 | 5 |
| TSMC 0.18 micron | | 0.10 | 0.09 | 6 |

Other facts from the same document:

- Section 7: "MOSIS Scalable design rules require that layout is on a 1/2 lambda grid."
- Table 6: vias may be stacked on contacts and on each other in SCN4M, SCN5M, SCN6M and in the AMI 0.5
  micron process; not in SCNA, SCNE, SCNPC, SCN3MLC or the HP version of SCN3M. Rule 14.5 adds that
  via2 may be placed over contact. The document contradicts itself on SCN3ME: Table 6 says yes, rule 14.4 lists it
  among the codes without stacked vias.
- Contact page: from 0.5 micron down, every contact and via must have the one standard size. A large
  opening must be drawn as an array of small ones, also in pads.
- Sections 4 and 5: there are also minimum density rules and antenna rules. I did not follow them up.
- Glass page: pad rules are given in microns, not lambda: bond opening 60, probe opening 20, pad metal
  overlap 6, pad to unrelated metal 30, pad to active or poly 15.

Mine:

- SUBM is the convenient column for a layout program. With the alternative contact rules every SUBM
  number is whole. DEEP needs halves (2.5 and 1.5) and larger vias.
- With six metals, metal1 to metal5 all follow the same three numbers (width 3, spacing 3, overlap 1),
  so one wire router can treat them alike. Only metal6 is coarse, which suits power and clock.
- Sums that follow from the table (SUBM): two wires side by side, each with a contact or via, are 7
  apart centre to centre (4 wide plus 3); one of them plain, 6.5; both plain, 6. Two gates with a contact
  between them are 8 apart centre to centre (2 + 2 + 2 + 2); two gates in series without a contact, 5.
  N-type and p-type source/drain on the two sides of a well edge are at least 12 apart (6 + 6).
- For a label on the page: "lambda = 0.2 micrometers" matches a real process of this rule set
  (TSMC 0.35 micron, SCN4M_SUBM), and "lambda = 0.1" matches TSMC 0.18 micron with six metals.

## 1.2 A second copy of the same tables

Reference: SCMOS rule pages in the design kit notes of Vishal Saxena, University of Delaware,
https://www.eecis.udel.edu/~vsaxena/Cadence/SCMOS_rules/ (scmos-well.html and so on, and
MOSIS_Layer_Map_for_SCN6M.html).

Read: all rule pages, by a script that compared every value with the Santa Barbara copy.

It does: 79 rules compared, no difference. The layer map page adds that with TSMC 0.18 micron the DEEP
column is used with lambda = 0.09 micrometers.

Mine: both copies come from the same MOSIS original, so this check rules out copying mistakes. It is not
an independent source.

## 1.3 A later version of the tables, as pictures

Reference: Payman Zarkesh-Ha, "ECE520 - AMI Design Rules", University of New Mexico, 14 slides, PDF made
March 11, 2009, https://www.unm.edu/~pzarkesh/ECE520/SCMOS_DRC.pdf.

Read: all 14 slides, looked at as images because the tables are pictures. I enlarged well, active,
n-select, poly contact and via1; the others I compared at normal size. All the values I could read
agree with 1.1. These slides stop at metal4.

It does: the pictures show the MOSIS pages of a later version than April 2003, with footnotes that the
copy in 1.1 does not have.

- Slide 1: exceptions for the AMIS C30 0.35 micron process: rule 1.2 is 21 and rule 1.3 is 11 with
  SCN4M_SUBM (16 and 8 with SCN4M).
- Slides 4 and 5: on that same process rule 4.4 is 3 with SCN4M_SUBM.
- Slide 9: rule 8.5 (via1 to poly or active edge) now reads "for technology codes mapped to processes that
  do not allow stacked vias".

Mine: the wording of rule 8.5 settles a contradiction in Revision 8.0, where the via page gives 2 for SUBM
and Table 3a says "Unrestricted". For SCN4M, SCN5M and SCN6M the rule does not apply. The footnotes
concern one particular factory, so we can keep the plain values.

## 1.4 The older Revision 7.2

Reference: MOSIS, "MOSIS Scalable CMOS (SCMOS) Design Rules (Revision 7.2)", copy at Illinois Institute of
Technology, https://www.ece.iit.edu/~eoruklu/courses/ece429/tutorial/rules72.html.

Read: in full, from the raw HTML.

It does: it has one lambda column with SUBM values in brackets, and no DEEP. It differs from Revision 8.0
in these places:

- metal1 spacing 3, with 2 allowed only as "tight metal" between minimum width wires,
- metal2 spacing 4, with 3 for tight metal or SUBM,
- via3 spacing 4,
- no separate rule for poly spacing over active,
- rule 1.3 reads "0 or 6" and rule 2.5 "0 or 4", which says openly that the shapes may also touch.

It also explains the split by number of metals: "In processes with four metal layers, the third metal is
made thinner and therefore has the same layout rules as the second metal."

Mine: when two web pages disagree about metal spacing in SCMOS, the revision is the likely reason. We should
name Revision 8.0 when we name the rules.

## 1.5 MOSIS rules in a checking program: the Magic technology files

Reference: MOSIS technology files for the Magic layout editor, version 2001a, as shipped with the qflow
project of R. Timothy Edwards,
https://raw.githubusercontent.com/RTimothyEdwards/qflow/master/tech/ followed by
osu035/SCN4M_SUBM.20.tech, osu050/SCN3ME_SUBM.30.tech and osu018/SCN6M_SUBM.10.tech.

Read: the design rule sections, by searching for the rule comments; not the rest of these long files.

It does: each check carries the MOSIS rule number in its comment.

- All three agree with the SUBM column for wells, active, poly, contacts, metal1, metal2 and via1.
- SCN6M_SUBM.10: metal3, metal4 and metal5 are 3 wide and 3 apart; metal6 is 5 wide and 5 apart; via5
  spacing is 4. This agrees with Table C.
- SCN3ME_SUBM.30: metal3 is 5 wide, 3 apart, overlap of via2 2, as in the three-metal column.
- The files spell out sums that the tables leave to the reader. Across a well edge: n-type to p-type
  source/drain 12; n-type source/drain to the n-type well contact 9; well contact to substrate contact 6.
  On the same side: transistor gate to the nearest active of opposite implant 3.
- Differences from the tables: select width and spacing is 3 in the four-metal and six-metal files (the
  table says 2, or 3 for one factory, see 1.3); via5 is 4 wide in the six-metal file (table: 3 x 3 for
  SUBM, 4 x 4 for DEEP); metal4 is 3 wide and 3 apart in the four-metal file (table: 6 and 6).

Mine: the two MOSIS sources contradict each other on via5 (3 x 3 against 4 x 4, and the table calls the size
exact), so we have to pick one and say which. I would follow the tables. Drawing select at least 3 wide costs
nothing and satisfies both.

## 1.6 The simplified rules of the textbook, and layout densities

Reference: Neil H. E. Weste and David Money Harris, "CMOS VLSI Design: A Circuits and Systems
Perspective", 4th edition, chapter 1, official sample PDF,
https://pages.hmc.edu/harris/cmosvlsi/4e/cmosvlsidesign_4e_ch1.pdf.

Read: section 1.5.3 (pages 24 to 26) and section 1.10.6 with Table 1.10 (pages 51 and 52). Not the rest of
the chapter, and not the rest of the book.

It does: a teaching version of the rules, more conservative than MOSIS.

- Metal and diffusion: 4 wide, 4 apart. Contacts 2 x 2 with 1 around them. Poly 2 wide.
- Poly sticks out 2 past diffusion where there is a transistor and stays 1 away elsewhere.
- Poly and contacts are 3 from other poly or contacts.
- The n-well surrounds p-type transistors by 6 and avoids n-type ones by 6.
- A wire track (width plus spacing) is 8. N-type and p-type transistors are 12 apart.
- "Below 180 nm, design rules have become so complex and process-specific that scalable design rules are
  difficult to apply" (section 1.5.3).
- Table 1.10, typical densities: static memory 1000 square lambda per bit; read-only memory 100 per bit;
  random logic 1000 to 1500 per transistor; datapath 250 to 750 per transistor. Decoders and other circuits
  around a memory "often take as much area as the memory bits themselves" (section 1.10.6).

Mine: Table 1.10 is a good sanity check for our finished layout. Our chip should land in these ranges, and
if it does not we should be able to say why. The sentence about 180 nm is what we should tell visitors:
our rules are the public ones of the 1.5 to 0.18 micron generation, in a document of 2003, not those of a
present-day chip.

## 1.7 The same rules in an open memory generator

Reference: OpenRAM project, file technology/scn4m_subm/tech/tech.py,
https://raw.githubusercontent.com/VLSIDA/OpenRAM/stable/technology/scn4m_subm/tech/tech.py. Licence: BSD
3-Clause, Regents of the University of California and Oklahoma State University.

Read: the parameter and design rule sections in full.

It does: lambda is 0.2 micrometers, grid 0.5 lambda. Comments cite the MOSIS rule numbers. It uses the
alternative contact rules (overlap 1). Metal4 is 6 wide, 6 apart, overlap 2, as in the four-metal column.
The narrowest transistor it draws is 4 wide, "minwidth_tx with contact (no dog bone transistors)". Wires run
horizontally in metal1 and metal3 and vertically in metal2 and metal4. Two values are different from the
MOSIS table: active spacing 4 (table 3) and poly contact to other poly 4 (table 5 for SUBM).

Mine: a working generator chose the alternative contact rules, which supports doing the same. The width of 4
comes from the contact: 2 plus 1 on each side, so a transistor of width 4 needs no widened ends.

# Part 2. The six-transistor memory cell

The cell is two inverters in a ring (two pull-down n-type transistors, two pull-up p-type transistors) and two
n-type access transistors that join the ring to a pair of bit lines when the word line is high. Two ratios
of strength decide whether it works. Strength here means width divided by length, W/L.

- Cell ratio = (W/L of pull-down) / (W/L of access). Large enough, and reading does not flip the bit.
- Pull-up ratio = (W/L of pull-up) / (W/L of access). Small enough, and writing can flip the bit.

Table E. Sizes and limits found, with where they come from.

| Source | Pull-down W/L | Access W/L | Pull-up W/L | Cell ratio | Pull-up ratio | Cell size |
|---|---|---|---|---|---|---|
| Weste and Harris slide, measured from the figure (2.1) | 8/2 | 4/2 | 3/3 | 2.0 | 0.5 | 26 x 45 |
| OpenRAM cell_1rw, four metals (2.5) | 8/2 | 4/2 | 3/4 | 2.0 | 0.375 | 34 x 52 |
| Cornell slides (2.2) | | | | "1.25 to 2" common | | |
| New Mexico slides, 0.25 micron (2.3) | | | | more than 1.2 | less than 1.8 | |
| Purdue solution, 0.25 micron models (2.4) | | | | at least 1.191 | at most 1.325 | |

The ratios in the first two rows are my arithmetic from the sizes.

## 2.1 The textbook cell

Reference: David Harris, Lecture 19 "SRAM", slides for Weste and Harris, "CMOS VLSI Design", 4th edition,
https://pages.hmc.edu/harris/cmosvlsi/4e/lect/lect19.pdf (PDF made April 13, 2010).

Read: all slides as text; page 3 (slides 9 to 12) as an image. I also extracted the cell picture on slide 11
and measured it.

It does:

- Slide 5: a simple 12-transistor cell is 46 x 75 lambda.
- Slide 7: reading. Both bit lines are charged high, then the word line rises. Under "Read stability"
  it says "A must not flip" and "N1 >> N2", that is, pull-down much stronger than access.
- Slide 8: writing. Under "Writability" it says "Must overpower feedback inverter" and "N2 >> P1", access
  much stronger than pull-up.
- Slide 9: pull-down marked strong, access medium, pull-up weak.
- Slide 11: "Cell size is critical: 26 x 45 λ (even smaller in industry)" and "Tile cells sharing VDD,
  GND, bitline contacts".
- Slide 11, figure: the bit lines and the two ground wires run vertically in metal2; the supply (at the top)
  and the word line (near the bottom) run horizontally in metal1, with the word line's poly beside its
  metal. The two pull-down gates are vertical, the two access gates are horizontal. Cells are mirrored
  so that neighbours share bit line contacts, ground and supply. The cell is narrower across the bit lines
  (26) than along them (45).
- By my reading of the colours, the figure also holds a well contact under the supply wire and a substrate
  contact under each ground wire, all inside the 26 x 45 outline.
- Slides 12 and 13: from about 65 nanometers down the industry uses a "thin cell" in which all gates point the
  same way, with no bends in poly or diffusion.

Measured from the figure on slide 11 (picture of 147 x 214 pixels; scale fixed by the stated 26 lambda
between the centre lines of the two ground wires, which gives 3.4 pixels per lambda):

- pull-down: active 8.1 across, poly 1.8, so 8/2,
- access: active 4.1, poly 2.0, so 4/2,
- pull-up: active 3.2, poly 2.9, so 3/3,
- distance from the centre of the supply wire to the centre of the bit line contact: 44.8. The slide says 45,
  so the scale is right.

Mine: the sizes 8/2, 4/2 and 3/3 are my measurement of the authors' own drawing. I did not see them written in
the book, because chapter 12 is not public. The page should say "after the cell in Weste and Harris" and not
quote the numbers as a citation from the text.

## 2.2 Usual cell ratios

Reference: Cornell University, ECE 4740 "Digital VLSI Design", Lecture 28 "Memories", slides on Cornell
OpenCourseWare, https://ocw.ece.cornell.edu/files/2019/06/4740_lecture28-memories.pdf. The slides credit
figures to Rabaey, Chandrakasan and Nikolic, "Digital Integrated Circuits", and to Weste and Harris.

Read: the slides on the static memory cell (around numbers 1056 to 1061) in the extracted text. Not the whole
lecture.

It does: slide 1056 defines the cell ratio as (W1/L1)/(W5/L5), pull-down over access. Slide 1057: "Common cell
ratios are 1.25 to 2", for a supply of 2.5 V and a threshold of 0.5 V. Slide 1059 defines the pull-up ratio as
(W4/L4)/(W6/L6), pull-up over access. Slide 1060: to write, "Node Q must be pulled below VTn". Slide 1061 notes
that wider access transistors load the bit lines.

Mine: a cell ratio of 2 is at the safe end of the usual range.

## 2.3 Limits in a 0.25 micron process

Reference: Payman Zarkesh-Ha, ECE520 "VLSI Design", Lecture 23 "SRAM & DRAM Memories", University of New Mexico, 21
pages,
https://www.unm.edu/~pzarkesh/ECE520/lectures/lecture23.pdf.

Read: in full, as text.

It does: slide 7, "For 0.25um technology cell ratio, CR, must be larger than 1.2". Slide 9, for the pull-up
ratio in the same technology, "must be smaller than 1.8". Slide 10: the layout must be symmetric to reduce
the effect of process variation.

## 2.4 The same limits worked out by hand and simulated

Reference: ECE 559 "MOS VLSI Design", Fall 2009, Purdue University, Homework 6 Solution, 16 pages,
https://engineering.purdue.edu/~vlsi/ECE559_Fall09/HW/HW6_Solution.pdf.

Read: problem 1 (pages 1 to 8) in the extracted text. The formulas come out damaged in the text, but the
results are readable.

It does: with 0.25 micron transistor models, 2.5 V supply and gates 300 nanometers long, the hand calculation
gives a cell ratio of at least 1.191 for safe reading (page 3) and a pull-up ratio of at most 1.325 for safe
writing (page 5). For the most stable sizing allowed by the exercise (pull-down 1800, pull-up 5400, access 450
nanometers wide) the simulated noise margin is 0.81 V when the cell only holds and 0.65 V while it is being
read (page 8).

Mine: 2.3 and 2.4 agree on reading (1.2) and differ on writing (1.8 against 1.3), because the limit depends on
the transistor model. A pull-up ratio of 0.5 is far inside both. Our own transistor simulation should show
the same effect: the noise margin shrinks during a read.

## 2.5 An open cell drawn in exactly these rules

Reference: OpenRAM project, technology/scn4m_subm, files sp_lib/cell_1rw.sp and mag_lib/cell_1rw.mag, same
address and licence as in 1.7.

Read: the netlist and the whole layout file, every rectangle.

It does:

- Netlist at lambda 0.2 micrometers: pull-down 1.6/0.4 micrometers, access 0.8/0.4, pull-up 0.6/0.8. In lambda:
  8/2, 4/2, 3/4.
- Cell outline 34 x 52 lambda. Neighbouring cells overlap at the edges: the ground wires in metal2, the supply
  in metal1 and the contacts on them straddle the outline and are shared.
- Word line horizontal in metal1 with poly under it, bit lines vertical in metal2, supply horizontal in
  metal1 at the top. The two pull-down gates are vertical, the two access gates horizontal. The pull-up
  transistors have horizontal current flow and sit in an n-well at the top of the cell.

Mine: this is the same arrangement as the textbook cell, drawn more loosely. 34 x 52 is 1768 square
lambda; 26 x 45 is 1170. A cell that we draw ourselves can aim between the two. We should draw our own and not
copy this file; if we ever copy it, its licence text must travel with it.

## 2.6 Fabricated student memories

Reference: Erik Brunvand, "memCellsF09", University of Utah, Fall 2009,
https://my.ece.utah.edu/~kstevens/5710/memCellsF09.pdf.

Read: nearly all the text.

It does: describes memory cells tested in fabricated chips in the AMI 0.5 micron SCMOS process. They have eight
transistors (separate read wire) or ten (two ports), not six. No lambda sizes in the text.

Mine: extra transistors for reading are a legitimate choice, also for a register file with several read ports.
They remove the read stability problem.

## 2.7 Cell area in industry

Reference: US 7,283,105 B2 (full reference in 3.4).

Read: the paragraph on cell area, in full.

It does: a survey by the applicant found that six-transistor cells offered by chip factories were "generally
larger than 130 f2", f being the finest half pitch of poly lines; in 0.35 micron processes about 16 square
micrometers.

Mine: f is the width of the narrowest poly line, which is 2 lambda in our rules, so 130 f2 is 520 square lambda.
A factory cell is therefore a little under half the area of the 26 x 45 textbook cell (1170). This is what "even
smaller in industry" on the slide means in numbers.

# Part 3. Pixels on top of memory

Table F. Devices found. "Under" means that the memory circuit lies beneath the picture element.

| Device | What makes the light | Memory under the pixel | Pixel | Grey levels | Item |
|---|---|---|---|---|---|
| Micromirror chip (DMD), Texas Instruments | a mirror turns lamp light towards the lens or away | one static cell of six transistors per mirror, later five; some designs share a cell | 17, then 13.8 micrometers | time: the mirror switches quickly | 3.1, 3.2 |
| Liquid crystal on silicon, Edinburgh 1995 | a metal mirror under liquid crystal | static latch and XOR gate per pixel, mirror over the circuit after a polishing step | 40 micrometers | not checked | 3.3 |
| Liquid crystal on silicon, Syndiant (patent) | the same | one-bit static cell, shared by several electrodes | | time | 3.3 |
| Liquid crystal on silicon, Displaytech | the same | six-transistor cells under the pixels, but not one group per pixel | | time | 3.4 |
| OLED on silicon, IBM | light-emitting layer on the chip | one static cell per pixel | 34.3 micrometers | on or off, brightness by duty factor | 3.5 |
| OLED on silicon, Fraunhofer | the same | static memory in each pixel | 12 micrometers | 4 bits per pixel, method not stated | 3.6 |
| Micro-LED on CMOS, Strathclyde and Edinburgh | an LED bonded onto each driver cell | 2 bits per pixel | 50 micrometers | current set by 5 more bits per pixel | 3.7 |
| Memory in pixel LCD, Japan Display (on glass) | mirror electrodes under liquid crystal | one latch per area-weighted part of the pixel | | area, 2:1 | 3.8, 3.9 |

## 3.1 Micromirror chip: a memory cell under every mirror

Reference: James D. Huffman and Rodney D. Miller, Texas Instruments, US 6,191,883 B1, "Five transistor SRAM
cell for small micromirror elements", filed December 23, 1999, granted February 20, 2001,
https://patents.google.com/patent/US6191883B1/en.

Read: the full text on Google Patents. Drawings not inspected.

It does:

- "the semiconductor substrate underneath the micromirrors is filled by a memory array that holds data for
  each micromirror".
- "Typical micromirror devices use a six-transistor static random access memory (SRAM) cell for each
  micromirror element"; the mirrors are 17 micrometers across.
- The new cell has five transistors, one word line and one bit line, and "is able to fit underneath a
  13.8 [micrometer] micromirror cell".
- Both sides of the cell connect to the two electrodes that pull the mirror one way or the other.
- Some designs let several mirrors share one memory cell ("split reset"), because the mirror keeps its position
  while the memory below it changes.

Also read in part: James L. Conner, Mike Overlaur and Rohit L. Bhuva, Texas Instruments, US 5,671,083, "Spatial
light modulator with buried passive charge storage cell array", filed February 2, 1995, granted September 23,
1997, https://patents.google.com/patent/US5671083A/en (abstract and the paragraphs that mention SRAM). It says
of the earlier art: "one SRAM cell 10 can be provided for each pixel mirror, or, one memory cell can be
associated with a plurality of pixel mirrors". The patent itself proposes a capacitor cell instead.

Mine: this is the best source for "an SRAM cell under each mirror". It must be said with "typically" or "in
the classic design", because sharing and other cells exist.

## 3.2 How memory state becomes mirror state, and grey

Reference A: Larry J. Hornbeck, "Digital Light Processing and MEMS: An Overview", Texas Instruments, 3 pages,
https://www.ti.com/pdfs/dlpdmd/107_DLP_MEMS_Overview.pdf.
Reference B: Benjamin Lee, "DMD 101: Introduction to Digital Micromirror Device (DMD) Technology", Texas
Instruments application report DLPA008B, July 2008, revised February 2018 (title from the PDF's own record; the
heading of the text is "Introduction to ±12 Degree Orthogonal Digital Micromirror Devices (DMDs)"),
https://www.ti.com/lit/an/dlpa008b/dlpa008b.pdf.

Read: both in full, as text.

It does:

- A: the device is "fabricated by CMOS-like processes over a CMOS memory". Each mirror "can reflect light in one
  of two directions depending on the state of the underlying memory cell". "Gray scale is achieved by binary
  pulsewidth modulation of the incident light."
- B, section 2.3.1: "Below each micromirror is a memory cell formed from dual CMOS memory elements", always in
  opposite states.
- B, sections 2.3.2 and 2.3.3: loading the memory does not move the mirror. The mirror takes the state of the
  memory only after a "mirror clocking pulse".

Mine: B never uses the word SRAM, so cite 3.1 for that word. In our machine a change in the memory cell
changes the light at once; in a DMD there is one more step. If we compare, we should say so.

## 3.3 Liquid crystal on silicon (LCoS): static memory in the pixel

Reference A: Zichen Zhang, Zheng You and Daping Chu, "Fundamentals of phase-only liquid crystal on silicon
(LCOS) devices", Light: Science and Applications 3, e213, 2014, doi 10.1038/lsa.2014.94,
https://www.nature.com/articles/lsa201494.pdf.
Reference B: Krishna Seunarine, "Techniques to Improve the Optical Quality of Liquid Crystal over Silicon
Spatial Light Modulators", PhD thesis, University of Edinburgh, 1999,
https://era.ed.ac.uk/server/api/core/bitstreams/118f23df-4500-43c0-88fd-7c14b7bc00c2/content.
Reference C: Andrew Ian Russell, Craig Michael Waller and Eric Paul Eisenbrandt, Syndiant, US 9,613,573 B2, "Light
modulating backplane with configurable multi-electrode pixels", filed May 9, 2014, granted April 4, 2017,
https://patents.google.com/patent/US9613573B2/en.

Read: A, the whole text. B, only section 1.3.3 (pages 15 to 19), section 1.5 (pages 24 to 26) and section 3.2 (pages
59 and 60). C, the text on Google Patents, with the long lists of electrode numbers only skimmed; drawings not
inspected.

It does:

- A, page 1: "The silicon CMOS backplane consists of the electronic circuitry that is buried underneath pixel
  arrays"; the pixels are aluminium mirrors on the surface of the silicon.
- A, page 7: two kinds of pixel circuit exist, one with a capacitor (DRAM) and one with a latch (SRAM). The
  static one gives a stable, full voltage but needs more area. "Digital driving schemes, however, are based on
  SRAM pixel circuitry", with grey by pulse width.
- A, page 7: about phase-only chips, "SRAM-based pixel circuitry has been used in almost all of the designs".
  Pixels have shrunk from 15 to between 3 and 4 micrometers.
- B, Figure 1.12 and text: a pixel with a static latch and an XOR gate; the latch keeps the crystal powered for
  the whole frame, the XOR gate reverses the voltage to balance charge.
- B, Table 1.6: Edinburgh made static-memory backplanes of 16 x 16 pixels (1986, 200 micrometer pitch),
  50 x 50 (1988) and 256 x 256 (1995, 40 micrometer pitch, 4 kHz). Others in the table use capacitor pixels.
- B, section 3.2 and Table 1.6: early mirrors covered little of the pixel. The remedy was to polish an insulating
  layer flat and make the mirror "over the circuitry". In the 256 x 256 chip the mirrors covered 23 percent of the
  area before this step and 81 percent after it.
- C: in a conventional LCoS display the substrate carries one control circuit per pixel, and "Above the pixel
  control circuits are pixel electrodes". In most versions of the invention "each pixel control circuits is a
  one-bit memory cell"; the one shown has two access transistors and two inverters in a ring. Grey comes from
  switching the bit quickly. One memory cell drives several electrodes, grouped differently in alternate fields.

Mine: static memory in every pixel goes back to 1986 in the Edinburgh group. That the mirror lies on top of that
memory is sure only for the polished chips in B and for C; the low coverage of the early ones suggests that mirror
and circuit lay side by side. Static memory is one of two common choices, so we should write "many" or "digital"
LCoS chips and not "LCoS chips". The cell in C is the six-transistor cell of Part 2 if its inverters are plain CMOS.

## 3.4 A display chip with memory under the pixels but not tied to them

Reference: James M. Dallas, David B. Hollenbeck, Per Harold Larsen, Rainer M. Malzbender, Earle R. Vickery III and
Michael Wayne Yee, Displaytech, US 7,283,105 B2, "Microdisplay and interface on single chip", filed April 23,
2004, granted October 16, 2007, https://patents.google.com/patent/US7283105B2/en.

Read: the abstract, the background on memory in pixels, and the paragraphs on the display panel (240 x 432
pixels). Not the rest.

It does:

- "Image data is double-buffered in SRAM memory cells located beneath the pixel electrodes, but not within each
  pixel." The cells are ordinary six-transistor cells; each pixel also has a "boost" circuit that can store its
  bit and drive the electrode.
- "there exists no specific relationship between a pixel electrode of the active pixel array and the SRAM
  locations where data for that pixel is stored".
- It gives the reason against memory in the pixel: a bad cell under a pixel cannot be replaced by a spare one
  elsewhere, and storing 24 bits twice in every pixel, plus a counter for the grey, would make the pixel about 45
  micrometers wide in 0.35 micron CMOS.

Mine: this is the honest counter-example. Engineers have good reasons not to tie the frame memory to the
pixels. We tie them because the page should show cause and light in one place.

## 3.5 Light-emitting pixels on a silicon chip, one static cell each, written by a processor

Reference: James Lawrence Sanford and Eugene S. Schlig, IBM, US 6,580,657 B2, "Low-power organic light emitting
diode pixel circuit", filed January 4, 2001, granted June 17, 2003,
https://patents.google.com/patent/US6580657B2/en.

Read: the description of the array, the pixel circuit and the word structure (about two thirds of the text). Not
the claims in full, and not the drawings. The matching IBM reports RC21988 and RC22121 and the papers in the SID
digest (2001, doi 10.1889/1.1831874) and SPIE Proceedings 4464 (doi 10.1117/12.457469) exist, but I could not
open them.

It does:

- "Each pixel incorporates an SRAM memory cell to control the state, ON or OFF, of the pixel and so does not
  require periodic refreshing."
- The preferred version is made on crystalline silicon. The silicon is opaque, so the light leaves upwards,
  through the transparent top electrode.
- The anodes of the pixels lie over the pixel circuits. Each is joined by a via to "a metal conductor of a
  corresponding pixel circuit" (reference numbers left out), and the anode pitch is 34.3 micrometers.
- The memory cell has two n-type switches and three inverters (by my count, eight transistors), with separate
  word lines for reading and writing and one bit line.
- "The display is addressed by the memory expansion bus of a microprocessor in the form of words of several
  pixels length, and the display data may be read out in the same form." The use named is a wristwatch.

Mine: of everything I found, this is closest to our screen: a direct-view picture, light made on top of the
chip, one static cell under each light, and a processor that writes pixels as ordinary memory words. The
processor is a separate chip. Having it on the same piece of silicon is our simplification.

## 3.6 A small OLED display with static memory in each pixel

Reference: Uwe Vogel, Bernd Richter, Philipp Wartenberg, Peter Konig, Olaf R. Hild, Karsten Fehse, Matthias
Schober, Elisabeth Bodenstein and Beatrice Beyer, "OLED microdisplays in near-to-eye applications: challenges
and solutions", SPIE Proceedings 10335, 1033503, 2017, doi 10.1117/12.2270224. Open copy:
https://publica-rest.fraunhofer.de/server/api/core/bitstreams/1ac77f1b-a90a-46f1-bcae-451be257aa2d/content.

Read: in full, as text.

It does: section 2 describes OLEDs made "on top of silicon wafers", where "the last metal layer of the silicon
CMOS process defines the shape of the subpixels" and "the pixel circuit underneath the OLED electrode" sets
the smallest pixel size. For low power, "the display pixels are equipped with static memory and arranged in a
freely addressable matrix", so only changed parts are rewritten. Table 1: 304 x 256 and 304 x 128 pixels, 12
micrometer pitch, 4 bits of grey, 180 nanometer CMOS. The paper also says that storing all bits in the pixel
makes pixels large, and that storing 1 bit and switching quickly (pulse width) is the alternative.

Mine: it shows that several stored bits per pixel on a silicon chip is real. It does not say how the 4 bits
become grey, so it is no evidence for area-weighted grey.

## 3.7 LEDs bonded onto a chip with memory in each driver cell

Reference: Navid Bani Hassan, Fahimeh Dehkhoda, Enyuan Xie, Johannes Herrnsdorf, Michael J. Strain, Robert
Henderson and Martin D. Dawson, "Ultrahigh frame rate digital light projector using chip-scale LED-on-CMOS
technology", Photonics Research 10(10), 2434, 2022, doi 10.1364/prj.455574. Read as arXiv 2111.13586 (title there:
"Ultra-high frame rate ..."), https://arxiv.org/pdf/2111.13586.

Read: abstract, introduction, section 2.2 and supplementary section 6 in full. The rest only searched for
"memory" and "gray".

It does: 128 x 128 LEDs are "bump-bonded to their dedicated driver cell" on a 0.35 micron CMOS chip, 50
micrometer pitch. Each driver cell has two one-bit memory cells, so that one picture can be shown while the next
is written, and a 5-bit current converter that sets the brightness (32 levels).

Mine: a second example of light sources sitting directly on memory. The kind of memory cell is not named, so do
not call it SRAM.

## 3.8 Area-ratio grey: parts of different area, each with its own memory bit

Reference: Masaya Tamaki, Koichi Nagasawa, Shuji Hayashi, Masaaki Kabe and Yoko Fukunaga, Japan Display West, US
8,830,436 B2, "Pixel structure, display device, and electronic apparatus", filed November 28, 2011, granted
September 9, 2014, https://patents.google.com/patent/US8830436B2/en.

Read: background, the introduction of the display, the pixel circuit (Figures 3 to 5), and the section "Area Ratio
Gray Scale Method" with the first example. Not the rest, and not the drawings.

It does:

- Each pixel holds its data in a latch made of two inverters ("a pixel configuration provided with a SRAM
  function"). With one bit, such a pixel can show only two levels.
- The "area ratio gray scale method" divides the pixel electrode into parts whose areas are in the ratio
  1, 2, 4 and so on. N parts give 2 to the power N levels. The example has two bits and areas 2:1, so four
  levels.
- Each bit has its own driving circuit with its own latch.
- For the 2:1 split the inventors prefer three equal parts: the middle one is the small bit, the outer two are
  wired together as the large bit. Then every grey level has its centre in the middle of the pixel.
- Warning in the text: the area ratio "is not necessarily a reflectance ratio", because the edges of the parts
  also matter.
- The mirror electrodes lie on two insulating layers above the circuit. The circuit is made of thin-film
  transistors on a glass plate, not on a silicon chip.

Mine: this supports our idea almost exactly (one memory bit under or beside each part, brightness by area), but on
glass. The three-part arrangement (large, small, large) is worth copying as an idea, because the grey levels do
not seem to move sideways. For a light-emitting pixel the brightness really is proportional to area, apart from
the edges.

## 3.9 How many bits fit, and the number of colours

Reference A: Yasuyuki Teranishi, Japan Display, US 9,583,053 B2, "Liquid crystal display device, driving method of
liquid crystal display device and electronic apparatus, having pixels with memory functions", filed January 17,
2013, granted February 28, 2017, https://patents.google.com/patent/US9583053B2/en.
Reference B: Masaya Tamaki and Yoko Fukunaga, Japan Display, US 10,025,145 B2, "Display device and electronic
apparatus", filed October 28, 2016, granted July 17, 2018, https://patents.google.com/patent/US10025145B2/en.
Reference C: "JDI begins selling its own ultra-low-power reflective color LCD modules for smartwatches", Laser Focus
World, February 2015 (date from the address),
https://www.laserfocusworld.com/detectors-imaging/article/16558277/jdi-begins-selling-its-own-ultra-low-power-reflective-color-lcd-modules-for-smartwatches.

Read: A and B, the paragraphs on the memory pixel and on "area coverage modulation" (another name for area-ratio
grey). C, the article.

It does:

- A: at 180 pixels per inch the limit is 2 memory bits for each of red, green and blue, which gives four levels
  per colour, "namely, total 64 colors". More levels are made by also switching in time.
- B: the small part (least significant bit) is placed nearest to the centre of the pixel and the large part
  around it, with areas 1:2.
- C: the company sold watch displays with static memory in each sub-pixel; the model described has one bit each
  for red, green and blue.

Mine: C shows that memory-in-pixel displays are products, not only patents. It is a one-bit model, so it does
not show that area-ratio grey was sold. A search result mentioned a 64-colour module from 2014, but I could not
open the page, so I do not use it.

## 3.10 Area-ratio grey in other displays

Reference A: M. Kimura, H. Maeda, Y. Matsueda, H. Kobayashi, S. Miyashita and T. Shimoda, "An area-ratio gray-scale
method to achieve image uniformity in TFT-LEPDs", Journal of the Society for Information Display 8(2), 93-97, June
2000, doi 10.1889/1.1828744.
Reference B: John Clifford Jones and Jonathan Rennie Hughes, UK Secretary of State for Defence and Sharp, US 6,094,187,
"Light modulating devices having grey scale levels using multiple state selection in combination with temporal
and/or spatial dithering", filed December 15, 1997, granted July 25, 2000,
https://patents.google.com/patent/US6094187A/en.

Read: A, only the title, authors and abstract, from the Crossref record. B, the background section.

It does:

- A (abstract): light-emitting polymer display. "A pixel consists of plural sub-pixels, which are controlled to be in
  either an on-state or off-state", and the grey level is "the ratio of the light-emitting area". The sub-pixels
  are all the same size. The stated benefit: transistor variations do not change the brightness.
- B: "spatial dither". Dividing each element into three parts with areas 4:2:1 gives 8 grey levels without
  duplicates. The cost is more wires to each pixel.

Mine: A shows the method for pixels that emit light, which is our case. B gives the plainest statement of the
4:2:1 arithmetic.

# What we can truthfully say (all mine)

Supported by the sources above:

1. "Putting the picture elements directly on top of their memory cells is something real devices do." Best
   support: the micromirror chip (3.1), liquid crystal chips with digital drive (3.3) and light-emitting displays on
   silicon (3.5, 3.6).
2. "In a light-emitting display described by IBM, with a wristwatch as the example, each light sits over its own
   static memory cell, and the processor writes the picture as ordinary memory" (3.5). This is a patent, so it
   describes a design; I could not open the reports on the finished display.
3. "Making grey from parts of different area, one memory bit per part, is a known method" (3.8, 3.9, 3.10).

Not supported, so we should not say it:

1. That the two are combined on a silicon chip in a known product. The area-ratio displays with memory that I
   found are on glass with thin-film transistors. The silicon chips make grey by time (3.2, 3.3, 3.4), by current
   (3.7) or do not say how (3.6). I searched three times for area-weighted pixels on silicon with a memory cell
   each and found none; that is weak evidence that none exist.
2. That displays generally work this way. Many LCoS and OLED chips store an analog value on a capacitor, some
   DMDs share a memory cell between mirrors, and some chips keep the frame memory under the pixels without
   tying it to them.
3. That real chips put the processor under the same screen. I found none that does; I did not search for it.

A sentence that would be safe on the page: "Real display chips are built like this. In the mirror chip of a
projector, each mirror typically sits over its own memory cell, and in some light-emitting displays for data glasses
each pixel sits over its own static memory. In ours, the size of the lit area over each cell also sets the
brightness, a method known from liquid crystal displays."

# Not read, not verified, not covered

- Revision 8.00 of the rules as updated on May 11, 2009: the copies at Washington University (cse.wustl.edu) and Notre
  Dame refuse automated reading (403). The slides in 1.3 show some tables of a later version as pictures. The
  Southampton copy needs a login. Values for metal5 and metal6 come from the April 2003 version only, plus the
  Magic file.
- Weste and Harris, chapter 12: not public. Sizes in 2.1 are measured from the authors' slide. The same numbers (8/2,
  4/2, 3/3) appear in a search excerpt of a student report on Scribd that I could not open.
- E. Seevinck, F. J. List and J. Lohstroh, "Static-noise margin analysis of MOS SRAM cells", IEEE Journal of
  Solid-State Circuits 22(5), 748-754, 1987, doi 10.1109/jssc.1987.1052809: record checked, not read. It is the standard
  reference for the noise margin of a cell.
- Matthew R. Guthaus and others, "OpenRAM: an open-source memory compiler", ICCAD 2016, doi 10.1145/2966986.2980098:
  record checked, not read. I read the project's files instead.
- D. C. Burns, I. Underwood, J. Gourlay, A. O'Hara and D. G. Vass, "A 256 x 256 SRAM-XOR pixel ferroelectric liquid
  crystal over silicon spatial light modulator", Optics Communications 119, 623-632, 1995, doi
  10.1016/0030-4018(95)00414-4: record checked, not read. Known here through the thesis in 3.3.
- Density rules, antenna rules, pad design and electrical data (resistance, capacitance, transistor models) are not
  covered here.

# Search log

All searches with the WebSearch tool, mode "standard", in this order.

1. MOSIS Scalable CMOS (SCMOS) design rules revision 8.00 lambda table SCMOS SUBM DEEP well active poly
   (found copies)
2. SCMOS layout rules poly gate extension of active "SUBM" "DEEP" lambda table 3.3 university page (found copies)
3. "SCMOS Layout Rules" "Revision 8.00" "Via5" "Metal6" "Via4" "Metal5" DEEP SUBM lambda pdf (only the New Mexico
   slides)
4. MOSIS SCMOS rules "Via5" "Metal6" SCN6M_DEEP lambda "Minimum overlap" "6 Metal Process" table "Not available"
   (found the Santa Barbara and Delaware copies)
5. "scmos" design rules html "Metal5" "Via4" "3 Metal Process" "4 Metal Process" "5 Metal Process" "6 Metal Process"
   lambda (same copies)
6. "MOSIS Scalable CMOS (SCMOS)" "(Revision 8.00)" "Updated: May 11, 2009" pdf (no readable copy)
7. MOSIS SCMOS "rev 8" design rules pdf ece course "Table 3b" "SCMOS_SUBM and SCMOS_DEEP" differences "Well" "Active"
   "Poly" course handout .edu (nothing new)
8. Magic VLSI scmos technology file SCN6M_DEEP tech27 drc "#3.3" "#6.3" lambda github (nothing relevant)
9. Weste Harris CMOS VLSI Design SRAM lecture slides 6T SRAM cell "26 x 45" lambda layout read stability writability N1
   N2 P1 sizing (found the lecture)
10. Rabaey Digital Integrated Circuits 6T SRAM "cell ratio" "pull-up ratio" CR 1.2 PR 1.8 read stability write lecture
    memory pdf (found New Mexico, Cornell, Purdue)
11. "pulldowns could be 8/2" "access transistors 4/2" "pullups 3/3" SRAM Weste Harris (only a student report)
12. Weste Harris CMOS VLSI Design 4th edition chapter 12 array subsystems SRAM "stick diagram" "26 x 45" cell "nMOS
    pulldown transistor" strongest "access transistors are of intermediate strength" pMOS pullup weak (typed with a
    multiplication sign; found chapter 1, not chapter 12)
13. 6T SRAM cell layout course project lambda "8/2" "4/2" "3/3" pulldown access pullup sizes MOSIS SCMOS Weste Harris
    report Binggeli (same student report)
14. SRAM bitcell lambda rules layout 6T cell area "1080" OR "1170" OR "26 x 45" square lambda SCMOS submicron register
    file CACTI (typed with the Greek letter; nothing relevant)
15. Harris "SRAM" "8/2" pulldown "4/2" access "3/3" pullup cell layout lambda E158 lab OR lecture OR solutions hmc.edu
    (found the Utah document)
16. "the pulldowns could be" "access transistors" "pullups" SRAM "To achieve good layout density, all of the transistors
    must be relatively small" (typed with the Greek letter for lambda; nothing relevant)
17. OpenRAM: An Open-Source Memory Compiler Guthaus ICCAD 2016 scn3me_subm 6T cell SCMOS design rules pdf (paper exists,
    PDF not obtainable)
18. Seevinck List Lohstroh "Static-noise margin analysis of MOS SRAM cells" 1987 IEEE Journal of Solid-State Circuits
    cell ratio pdf (record only)
19. LCoS microdisplay SRAM pixel "under each pixel" CMOS backplane 6T SRAM cell per pixel digital drive liquid crystal
    on silicon paper (found US 7,283,105)
20. Hornbeck Digital Light Processing DMD "SRAM" cell "beneath" OR "underneath" OR "underlying" each mirror 6T Texas
    Instruments paper pdf (found 3.1 and 3.2)
21. Texas Instruments DLPA008 "DMD 101" Introduction to Digital Micromirror Device technology "SRAM" memory cell under
    each micromirror application report (found DLPA008B)
22. Burns Underwood "SRAM-XOR pixel" ferroelectric liquid crystal over silicon spatial light modulator 256x256 Optics
    Communications 1995 (paper itself not found)
23. Zhang You Chu "Fundamentals of phase-only liquid crystal on silicon (LCOS) devices" Light Science Applications 2014
    SRAM pixel digital driving (found)
24. Burns thesis University of Edinburgh 1994 ferroelectric liquid crystal over silicon spatial light modulator SBS256
    static-RAM latch exclusive-OR gate at each pixel era.ed.ac.uk (that thesis is only on a blocked site; found the
    Seunarine thesis)
25. area ratio grayscale "area ratio" sub-pixels memory in pixel MIP reflective LCD 64 colors SRAM per sub-pixel "area"
    2:1 gray scale paper (found the Japan Display patents)
26. Tamaki "memory-in-pixel" reflective-type LCD newly designed system and pixel structure SID area ratio grayscale 64
    colors Japan Display (the SID paper was not found; found the Laser Focus World article)
27. Kimura "area-ratio gray-scale method" light-emitting polymer display TFT Seiko Epson IEEE Transactions on Electron
    Devices (found the Journal of the SID paper, not one in the IEEE journal)
28. silicon backplane microdisplay pixel electrodes "different areas" OR "binary weighted areas" OR "area weighted" gray
    scale spatial light modulator memory cell under each sub-pixel electrode LCOS OR DMD patent (no silicon example
    with weighted areas; found US 9,613,573, which has several electrodes per memory cell but no weighting)
29. OLED microdisplay silicon CMOS backplane SRAM memory in each pixel ultra-low power bidirectional Fraunhofer Vogel
    Wartenberg digital pixel static memory paper (found 3.6, and IBM's report)
30. micro-LED microdisplay CMOS backplane "SRAM" in-pixel memory 1-bit OR multi-bit PWM driving each pixel arXiv OR open
    access paper (found 3.7)
31. Kimura Maeda Matsueda Shimoda "An area-ratio gray-scale method to achieve image uniformity in TFT-LEPDs" Journal of
    the SID 2000 volume pages DOI (found the DOI)
32. IBM eMagin direct-view VGA OLED-on-crystalline-silicon display CMOS SRAM cell in each pixel Sanford Schlig IBM Research
    Report RC21988 SID 2001 (reports exist, server does not answer)
33. spatial light modulator micromirror pixel divided into mirrors of different area binary weighted "area" gray scale each
    with own memory cell Texas Instruments DMD patent (nothing relevant)
34. Sanford Schlig "Technology and design of an active-matrix OLED on crystalline silicon direct-view display for a
    wristwatch computer" IBM Journal of Research and Development SRAM cell each pixel pdf (same reports)
35. ferroelectric liquid crystal on silicon spatial light modulator "spatial dither" OR "spatially weighted" OR "area
    weighted" binary weighted sub-pixel areas gray scale VLSI backplane pixel memory (found US 6,094,187; no silicon
    example with a memory cell per part)

Records checked by title or DOI at api.crossref.org: Kimura 2000; Vogel 2017; Zhang 2014; Bani Hassan 2022; Burns 1995;
Seevinck 1987; Guthaus 2016; Sanford and Schlig 2001 (SID digest) and 2002 (SPIE).
