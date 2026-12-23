# Engine T: the chip as a network of switches

Engine T simulates the chip transistor by transistor. It knows nothing about gates,
instructions or programs. It is given a list of transistors and the capacitance of
every wire, and works out which wire changes when, in picoseconds.

It has two uses. In the page it produces the slow motion: every event has a time and a
cause. In the checks it runs next to engine G, the simulator made of gates, and both
must agree on every wire in every clock cycle. When the transistors come from the drawn
layout, this shows that the drawn chip does what the circuit says.

| file | what it does |
|---|---|
| `tsim.c` | the engine, plain C without any library |
| `build.sh` | builds it as `build/tsim.so` and `build/tsim.wasm` |
| `process.py` | resistances and capacitances, with their sources |
| `flatten.py` | writes the transistor netlist of the schematic, `build/schematic.tnet` |
| `engine.py` | the engine from Python |
| `lockstep.py`, `lockstep.c` | engine T next to engine G |

## How to run

All commands run from the project folder. `sh hw/build.sh` comes first. It writes the circuit
(`build/netlist.json`) and engine G (`build/gates.c`, `build/gates.json`).

    sh tsim/build.sh                                        engine T
    .venv/bin/python tsim/flatten.py PROGRAM.json           build/schematic.tnet and .tnet.json
    .venv/bin/python tsim/lockstep.py PROGRAM.json          20000 cycles next to engine G
    .venv/bin/python -m pytest -q tests/tsim                all tests, two to four minutes

PROGRAM.json is a program image as in section 7.1 of `docs/ARCHITECTURE.md`. More about
the comparison is below, under "Next to engine G".

## The model

A net is a piece of wire with everything that is joined to it. It is 0, 1, or unknown.
A transistor is a switch between two nets, worked by a third net, its gate. An n
transistor conducts when its gate is 1, a p transistor when its gate is 0. If the gate is
unknown, the transistor conducts perhaps.

### Which value

When a net changes, the transistors it works open or close. Then the nets at their ends
are worked out again, together with everything that is connected to them through
conducting transistors at this moment. Transistors that do not conduct cost nothing, so a
memory column with 192 cells is as quick to work out as a short wire.

Every transistor has one of three strengths, which follow from its type and size:

| strength | which | example |
|---|---|---|
| 1, weak | p transistors longer than 2 lambda | the pull-up that holds a line at 1 |
| 2, access | n transistors 4 lambda wide | the door of a memory cell |
| 3, ordinary | all others | every logic gate |

The rules:

1. A path from a supply to a net is as strong as the weakest transistor on it.
2. The strongest path decides the value. A net that is held by a strong path does not let
   a weaker signal pass through it.
3. If 0 and 1 arrive with the same strength, the net becomes unknown, and this is
   reported as a fight.
4. A net without any path keeps its value. If something relies on it, because it works a
   gate or because it joins n and p transistors, this is reported as floating.
5. Where unknown gates take part, a net gets a known value only if it would get the same
   value however these transistors conduct.

### When it changes

A conducting transistor is a resistor, and a net is a capacitor that has to be filled or
emptied through it. The new value arrives after resistance times capacitance:

- The path is the strongest one. Among equally strong ones it is the one of least
  resistance. Transistors side by side between the same two nets count as one with less
  resistance.
- Every net that changes together with this one adds its capacitance times the resistance
  that both paths have in common. This is the Elmore delay.
- If the net is worked out again before the time is up and is to stay as it was, the
  change is dropped. So a pulse that is shorter than the delay of a gate does not come out.
- If it is worked out again with the same result, the earlier of the two times counts.
- Times are whole picoseconds, at least 1.

An example: an inverter that drives five others. Its n transistor is 8 lambda wide and 2
long, so it has 8840 x 2 / 8 = 2210 ohm. The wire and the five inputs have 59.5 fF
together. The output falls after 2210 ohm x 59.5 fF = 131 ps.

The clock rises at time 0 of a cycle. The key and reset pads change 2 ns later, so that
the flip-flops behind them still see the old value.

### Three ways to the same answer

Working out a group of nets from its transistors is slow. So there are two shortcuts, and
the general method remains as the reference:

- Logic gates have one output and at most 4 inputs and 3 nets inside. For every
  combination of inputs the answer is worked out once with the general method and kept in
  a table. The chip has 6035 such stages of only 9 types.
- Shared lines (memory columns, row lines, the register file) keep a count of the
  transistors that pull them each way, and a mask of the neighbours they are connected to.
- With `t_reference(1)` everything is worked out from the transistors again. The tests run
  both ways and compare every event.

Changes that are on their way wait in a ring with one slot for every picosecond. Changes in
the same picosecond are made in the order of the net numbers, so the result never depends
on the order in which the engine happened to find them. All arithmetic is in whole
numbers. The native and the WebAssembly build give the same events, which a test checks.

## Where the numbers come from

`process.py` names the exact place of each number. Running it prints how the resistances
are derived.

| what | source |
|---|---|
| resistance of transistors | the hand-calculation model in the process parameters of MIT course 6.374 (0.25 um CMOS) |
| gate and diffusion capacitance | measured by MOSIS on a production run of the TSMC 0.25 um process, run T7CZ |
| wire capacitance | table of Rabaey, Chandrakasan and Nikolic, Digital Integrated Circuits, 2nd ed., shown in Cornell ECE 4740, lecture 9 |
| overlap of gate and diffusion | the BSIM3 model that comes with the same book |

The resistance is the time in which the transistor moves a capacitor through half of the
2.5 V supply, divided by the capacitance. For a transistor as long as it is wide:

| | passes a 0 | passes a 1 |
|---|---|---|
| n | 8840 ohm | 19960 ohm |
| p | 58920 ohm | 21950 ohm |

The ideas are old. Strengths, blocked paths and the treatment of unknown gates are those
of R. E. Bryant, A Switch-Level Model and Simulator for MOS Digital Systems, IEEE
Transactions on Computers C-33(2), 160-177, 1984. We read them in section 3.1 of his paper
Symbolic Verification of MOS Circuits, Chapel Hill Conference on VLSI, 1985. Times from
resistance and capacitance are what the simulator IRSIM does. In the words of its manual,
"Each transistor is modeled as a resistor in series with a voltage-controlled switch; each
node has a capacitance" (https://opencircuitdesign.com/irsim/irsim_manual.html). The model
behind it is C.-Y. Chu, Improved Models for Switch-Level Simulation, Stanford University,
Technical Report CSL-TR-88-368, 1988, of which we only read the abstract. The formula for
the Elmore delay is on slides 351 and 352 of the Cornell lecture.

Our engine does less than IRSIM. IRSIM also computes the values from the resistances, and
it models charge that spreads between nets. We decide the value by strength only, and use
the resistances only for the times.

## How accurate are the times

`tests/tsim/spice.py` compares engine T with ngspice, which solves the currents and
voltages of the real transistor equations. The transistor model is the one for the 0.25 um
process of the book by Rabaey and others.

| what | engine T divided by SPICE |
|---|---|
| resistance of single transistors, all sizes on the chip | 0.98 to 1.16 |
| delay of the logic cells, 114 changes of 16 cells | 0.84 on average, from 0.40 to 1.37 |
| a RAM cell pulls its column line low | 1.41 |
| the line rises again after a read | 1.39 |
| a RAM cell is overwritten | 1.08 for the side that falls, 1.98 for the side that rises |
| ring of 31 inverters | 0.62 |

MOSIS measured 62 ps for each stage of such a ring on silicon. Engine T says 47 ps, SPICE
76 ps, both with our estimate for the wires.

So engine T is too fast for chains of quick gates and too slow for the long lines of the
memory. The reasons:

- Quick gates. In engine T a gate switches at the moment its input arrives. In reality
  the input is still on its way then, and the gate opens only by and by. The strongest
  inverter, which has the least work to do itself, is off by the most (0.40).
- Two transistors in series. Engine T adds their resistances. In SPICE the pair that pulls
  a memory line low has less than the sum, which makes a factor of 1.27.
- Sources and drains. Their capacitance shrinks when the voltage rises. Engine T takes a
  constant value. If SPICE is made to do the same, the ratio for reading falls from 1.41 to
  1.16, and that for the rising line from 1.39 to 1.25.

The last two come from experiments that `spice.py` repeats every time. The first is our
reading of the numbers.

For the page this means: a time is right within a factor of about two and a half. Where two
signals race each other on different paths, silicon may see another winner, and then also
another cause. For the chip it means that the clock leaves far more time than is needed: the
slowest half cycle we have seen takes 34 ns, and it has 477 ns.

## What the model leaves out

- Voltages. A net is 0 or 1, never in between. A line that a transistor pulls down
  against a weak pull-up is simply 0. On silicon it would stay a little above. SPICE says
  0.10 V for a memory column, of 2.5 V.
- Reading disturbs a memory cell a little: its low side rises to at most 0.28 V in SPICE.
  Engine T shows nothing of that.
- An n transistor cannot pull a net up to the full supply. Here it only costs time. It
  happens when a memory cell is written. There the other side of the cell is pulled to 0 at
  the same time and does the rest, also in SPICE.
- When two nets that both float are connected, their charges mix in reality. Here nothing
  happens. This would matter, so every floating net that something relies on is reported.
  On our chip there is none: all runs had 0 reports.
- Slopes. A gate acts when its input has arrived, all at once.
- Wires have capacitance but no resistance, and neighbours do not disturb each other. So
  all flip-flops on one clock wire see the clock at the same moment. On silicon the far end
  sees it later. "Wrong delays" below shows how much room there is.
- Pulses shorter than the delay of a gate vanish completely. In reality a small bump
  remains.
- The supplies are perfect, nothing leaks, nothing gets warm. The current that flows all
  the time through a weak pull-up against a stronger transistor is not shown.
- A net in the middle of a transistor stack works no gate, so its new value counts at
  once. Only the event log gives it its delay.
- If two stacks with separate nets inside pull the same way, only the better one counts
  for the time. Our cells have no gate with folded stacks, so only `AOI22`, `XOR2` and
  their like are concerned, when both halves conduct. They come out too slow then.
- An unknown value that is left inside a stack at the end of a cycle is listed under
  fights, although the fight itself may have been elsewhere.
- There is one supply voltage, one temperature and one kind of average transistor. The
  model says nothing about chips that came out slow or fast.

## Interface

The caller owns all memory. The netlist is in the format of section 7.4 of
`docs/ARCHITECTURE.md`. Nets are known by their numbers in that file. There is one engine
per library or WebAssembly instance.

| function | what it does |
|---|---|
| `t_size(file)` | bytes of working memory for this netlist, about 100 per transistor; 0 if it is not one |
| `t_load(file, memory, size)` | builds everything; 0, or an error number (`enum { OK, BAD_FORMAT, ...`). The file must stay where it is |
| `t_pins(ids)` | the net numbers of clk, reset, key 0 to 5, in this order |
| `t_inject(values)` | sets the whole state: one byte per net, 0, 1, or 2 for "work it out". Returns how many nets had to be guessed or did not stay. 0 means complete and settled |
| `t_set_reset(on)`, `t_set_keys(bits)` | the pads from the next cycle on |
| `t_cycle(high, low)` | one clock cycle with these lengths in ps. Returns the number of problems since `t_inject`, so 0 is good |
| `t_run(n, high, low)` | up to n cycles, stops at a problem. Returns the number of good ones |
| `t_value(net)`, `t_values()` | one value, or the address of all of them, one byte per net |
| `t_info()` | what is known about the last cycle and all problems so far, in the order of the `enum` in `tsim.c` |
| `t_log(buffer, entries)` | writes every event into the buffer from now on, three words each; `entries` = 0 switches it off |
| `t_log_count()` | number of events of the last cycle |
| `t_list_changes(list, entries)`, `t_changes()` | only the numbers of the nets that change, which is quicker than the log |
| `t_drive(net, value)`, `t_settle(limit)`, `t_wait(ps)` | for circuits without a clock |
| `t_reference(on)` | everything from the transistors, without the shortcuts |
| `t_heap()` | only in WebAssembly: the first free byte of memory |

`t_info()` gives, for both halves of the last cycle, the time of the last event and its net
(`LAST_HIGH`, `LAST_HIGH_NET`, ...), and how many changes came too late for the next clock
edge (`LATE_HIGH`, `LATE_LOW`). It counts fights, floating nets, circuits that never come
to rest (`UNSTABLE`), and says what the first problem was, where and when.

An event in the log is three words: the time in ps since the rising edge of the clock;
the net number, with the new value in the two top bits; and the number of the event that
caused this one, 0xFFFFFFFF for the clock and the pads. Following the causes back from any
event leads to the clock edge or a pad.

The shortest complete example in JavaScript is `tests/tsim/wasm.mjs`. In Python:

```python
import sys
sys.path[:0] = ["tsim", "hw"]
from engine import Engine
from flatten import Flat
from cells import CELLS, fets

flat = Flat(["gnd", "vdd", "a", "b", "y"])                 # a NAND gate between a, b and y
flat.add("u", fets(CELLS["NAND2"]), {"A": 2, "B": 3, "Y": 4})
t = Engine(flat.names, flat.arrays())
t.inject({"a": 1, "b": 0})
t.log()
t.drive("b", 1)
print(t.settle(), "ps, y =", t["y"])
for time, net, value, cause in t.events():
    print(time, t.names[net], value, cause)
```

It prints

    39 ps, y = 0
    0 b 1 4294967295
    22 u.Y.n1 0 0
    39 y 0 0

The last number is the cause: the first event has none, the other two were caused by
event 0. The net between the two n transistors, `u.Y.n1`, falls a little earlier than the
output.

## Transistor netlists

`flatten.py` makes the netlist of the schematic. Without a layout the capacitances of
wires are estimates: from the size of the memory blocks, and for all other nets 100 lambda
plus 100 for every connection.

The netlist of the drawn chip comes from `layout/extract.py`, which finds the transistors
and the capacitances in the finished drawing:

    .venv/bin/python tsim/lockstep.py PROGRAM.json --run RUN.json --netlist build/extracted.tnet

A netlist from anywhere else will also do if it follows these points:

- Every net that works a gate has the name it has in the schematic: `<net>`,
  `<cell>.<node>` or `<block>.<node>`. `lockstep.py` checks this before it starts. Nets
  inside stacks may have any name.
- The strength is that of the whole transistor. If a wide transistor is drawn as several
  fingers, each finger gets the strength of the whole.
- The order of nets and transistors does not matter, and neither does which end is called
  source.
- Capacitances can be put together from `gate_ff`, `diffusion_ff` and `wire_ff` in
  `process.py`.

`test_netlist_from_a_layout` changes the schematic in all these ways and checks that it
still runs.

## Next to engine G

    .venv/bin/python tsim/lockstep.py PROGRAM.json [--run RUN.json] [--from CYCLE] [--cycles N]
                                      [--part I/N] [--every N] [--netlist FILE.tnet] [--path]

Both engines run the same program with the same keys. At the end of every cycle, when
everything has settled, all nets are compared: the 3372 nets between the cells, the
3215 nets inside cells, which include every register bit, and the 104832 nets of the memory
blocks, which include every RAM cell. The expected values all come from
engine G. Row and column lines, which G does not have, follow from its address and its
memory. Only the 6742 nets inside transistor stacks are left out. They work no gate
and may rightly keep an old charge.

At the first difference it stops with the cycle, the instruction, and the nets, first
those whose transistors all have correct gates: there the fault began.

G runs alone up to the cycle before the one given with `--from`. Then T takes over the
state of G, which it must find complete and settled. So a long run can be cut into pieces
that are checked separately: `--part 3/8` checks the third of eight pieces. `--every 40` checks
one tick of the clock counter (16384 cycles, 1/64 second) out of 40, picked at random, and the
end. `--path` prints how the signal travelled in the slowest cycle.

A recording is only good for the program image with which it was made. If it has a checksum
(`image_crc32`), `lockstep.py` refuses every other image. A run up to the last cycle must also
end in the state that was recorded. That state comes from the emulator, which knows nothing of
gates and transistors.

Most of the time only nets are compared that have changed since the last cycle, in G or in
T, because only those can have become different. All nets are compared every 4096 cycles.
A test makes sure that this finds the same as comparing everything always.

## Results

### Do the two engines agree?

Yes, in everything we ran:

| what ran | transistors from | cycles |
|---|---|---|
| 41 RISC-V tests and 8 other programs, the game among them (`images.py`) | schematic | 282,951 |
| every RAM cell, random programs, single instructions in random states (`many.py 3 20 5`) | schematic | 46,272 |
| the shortest recorded game, 1.4 seconds of play, from the first cycle to the last | schematic | 1,499,999 |
| pieces of the three longer recorded games, 135 seconds of play (`--every 20`) | schematic | 7,176,192 |
| pieces of another game, two minutes of play (`--every 40`) | drawing | 3,162,112 |

In each of these cycles all compared nets had the value that engine G gave them. There was
no fight, no floating net, and no change that came too late. All four recorded games ended in
the recorded state.

An agreement says little about a net that never moves. In the run of `many.py` all nets were seen
as 0 and as 1 that can be both at the end of a cycle, among them every RAM cell. The others have a
fixed value while the clock is low: the clock and its copies, the lines that open a register for
writing, and two nodes inside each flip-flop.

The drawing in the last line was a first complete one: placed, routed, drawn, and extracted
with `layout/extract.py`. When the game or the layout changes, this has to be done again.

### How long does a cycle take?

The clock is slow, 1,048,576 cycles per second. Each half of a cycle has 477 ns. The chip
needs far less. There are three long ways through it. These are the longest times we have
seen on each of them:

| clock | way | schematic | drawing |
|---|---|---|---|
| high | a branch that compares two numbers | 22.2 ns | 33.5 ns |
| high | the lines of the RAM rise again after a read | 27.7 ns | 34.0 ns |
| low | a load from the RAM into a register | 8.7 ns | 9.9 ns |

The branch goes through nearly the whole chip. The clock rises and the program counter changes.
A row of the program memory closes, and its lines rise. That alone takes 15 ns, because only a
weak transistor pulls them up. The instruction selects a register, a line of the register file
rises, and a carry runs through the adder from bit to bit. The comparison is ready, the branch
is taken, and the next address goes to the input of the program counter. On the drawn chip this
chain has 97 events, one after the other.

The second way is no computation. After the RAM was read, its column lines have to rise again.
A long line and a weak transistor need 18 to 19 ns for that, and everything behind the RAM
follows.

In the second half of a cycle the RAM works. A row line rises, a cell pulls its column line low,
and the value goes through the load unit to the lines of the register file. If a single byte is
loaded, its sign is copied to the upper bits, which takes longest.

The drawing takes longer than the schematic because the estimates in `flatten.py` are low. In the
drawing the column lines of the RAM have 7 percent more capacitance than estimated, the nets
between the gates 28 percent more in all, and the lines out of the program memory 80 percent
more.

`tsim/lockstep.py` with `--path` prints such a way event by event.

### Wrong delays

The capacitances are estimates. So we made each of them wrong by a random factor and ran random
programs again. With factors between 1/2 and 2 the chip worked in 8 of 8 trials, and needed up
to 50.7 ns. The test suite has two more such trials (`test_other_delays`).

With factors between 1/2.5 and 2.5 it failed in 2 of 8, but not because it was too slow. A
flip-flop takes its input when the clock rises, and one of its gates shuts the door 192 ps
later. In both failures this gate had become slow, and the input went on to its next value
before the door was shut.

The quickest input in the normal chip changes 354 ps after the clock. It is the one between the
first and the second flip-flop of a key. So the clock could reach the second one up to 162 ps
later than the first.

### Speed

One core at 2.3 GHz, processor time, whole chip with the game in it (391,479 transistors,
118,163 nets). Loading takes 21 ms and 39 MB, setting a state 3 ms.

| cycles per second | at work | asleep |
|---|---|---|
| engine T | 7,000 to 7,500 | 78,700 |
| with the event log | 4,400 to 5,000 | 51,200 |
| next to engine G, everything compared | 4,800 to 6,700 | 71,900 |
| WebAssembly in node | 6,500 | 62,700 |
| events per cycle | 2,400 to 2,700 | 405 |

The game works in about 5 of 100 cycles and sleeps in the others.

## Tests

| file in `tests/tsim/` | what it would catch |
|---|---|
| `test_t_networks.py` | any mistake in the rules above. Random networks of all kinds of transistors with unknown values, feedback and fights are compared, event by event, with a slow model that was written from the rules and shares no code with `tsim.c` |
| `test_t_cells.py` | a wrong cell: every cell with every change of its inputs, flip-flop, latch and register bit against small models |
| `test_t_memory.py` | wrong memory blocks: RAM, program memory and register file at full size, against arrays |
| `test_t_timing.py` | wrong sums and wrong times: a 32 bit adder, the carry from bit to bit, short pulses, a ring oscillator, and an inverter worked out by hand |
| `test_t_errors.py` | problems that stay unnoticed: netlists broken on purpose must be reported, with the right net |
| `test_t_interface.py` | a wrong log, file format or clock cycle, and any difference between native and WebAssembly |
| `test_t_lockstep.py` | any difference from engine G on the whole chip: random programs, all memory cells, 1000 single instructions in random states, delays off by up to a factor of 2, a netlist as from a layout. Planted faults must be found, and in the right place |

By hand, because they take longer:

    .venv/bin/python tests/tsim/images.py                          every program in build/
    .venv/bin/python tests/tsim/many.py SEED PROGRAMS FUZZES       more random programs
    .venv/bin/python tests/tsim/speed.py PROGRAM.json [RUN.json]   cycles per second
    .venv/bin/python tests/tsim/mutation.py                        do the tests notice bugs?
    .venv/bin/python tests/tsim/spice.py cmos25_level49.txt        comparison with ngspice

`mutation.py` plants 38 bugs in a copy of the code, one at a time, and runs the tests: 26 in
`tsim.c`, 5 in `lockstep.c` and 7 in the Python files. The tests notice all 38. The random
networks run first and notice 21 of them. In an earlier round two bugs were missed. Both were
in the comparison with engine G, which then looked at the changes in one of the two engines
only. The test in which a pad changes in one engine alone was written for them.
