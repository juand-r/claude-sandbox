# Two experiments with broken gates

Written before the game existed, so that the questions and the counting are fixed before
there is a result. The programs are in `experiments/`. They were tried out on a stand-in game
(numbers at the end). The final numbers go into the report.

## Why

In 2017 Jonas and Kording took a simulated 6502 processor and removed its transistors one by
one, to see which of three games still started ("Could a Neuroscientist Understand a
Microprocessor?", PLoS Computational Biology 13(1): e1005268). They asked whether the methods
of neuroscience would explain a machine whose workings are known. Their answer was no.
They counted 1565 transistors whose loss changed nothing and 1560 whose loss stopped all
three games (page 7), and warned against calling a transistor that only one game needs its
"Donkey Kong transistor" (page 8).

We have a machine that is known in the same way, down to the transistor, and in addition a
program that answers single questions about it. So we can do both: break things, as they did,
and ask, and compare what the two methods say about the same machine.

## Experiment 1: break every gate

`experiments/break_every_gate.mjs`. Every gate output that can be held (3312 of 3372 nets) is
held at 0, and in a second run at 1, from power-up on. The clock and its copies cannot be
held. The memories are not touched. Each broken chip gets the same recorded key presses at
the same clock cycles, for 20 seconds of play. After every tick the picture is compared
with the one of the sound chip.

| word | meaning |
|---|---|
| none | the picture is the same after every one of the 1280 ticks |
| other | the picture differs at some time, but the program is alive at the end |
| dead | the program stopped, or the picture stood still for 5 seconds |
| unknown | the broken chip does something that depends on currents, which this simulator does not know |

For "none" we also count how often the sound was different, and how often nothing at all was.

Questions: how many of the faults give each result? In which units of the chip do they lie?
How many are in "other", the only class that could tell a researcher something specific?

## Experiment 2: flip the gates that an answer names

`experiments/flip_named_gates.mjs`. An answer to "why is this pixel lit" names gates, each with
the clock cycle in which it mattered. Random lit pixels at random moments of a recorded game
are asked about, and those questions are kept whose answer ends at a key press. For each we
take 40 of the named gates and 40 other gates at random, in the same clock cycles. Each is
made to give the opposite value for one single clock cycle. Then the recorded game goes on.

Counted are two things:

1. Did the cycle hand on other bits than it did (the bits of a register, a memory cell or
   the program counter which, the answer says, went on towards the pixel)?
2. Does the pixel have another colour at the moment of the question? Three outcomes: changed,
   same, stopped (the program did not get there).

What we expect: if the answers are right down to the gate, nearly all named gates change
the bits handed on, and few of the others do. The second count must be lower than the first
for named gates too. A piece that is one column further to the right can still cover the
same pixel. And a wrong bit in the program counter or in an address often ends the program.

Not tested by this: whether the named gates are all that matter. That is tested in another
way, in `tests/why/gates.test.mjs`: the named gates and bits are kept, everything else is
set at random, and the result must be the same.

## How the broken chip is simulated

`hw/gates_forced.py` makes it from the same netlist as the simulator of the page. It was
compared with an independent evaluator on a netlist in which the broken gate is cut off
(`tests/hw/check_forced.py`): 460 broken gates with up to 40 cycles each, every wire in every
cycle, no difference. In 60 sleeping programs the short cut through the time asleep gave the
same as running every cycle.

## Trial on the stand-in game

Only to see that the programs work. 71 faults of the first kind: 38 dead, 29 none, 3 unknown,
1 other. 6 questions of the second kind with 20 flips each: of 120 named gates 116 changed the
bits handed on, of 120 others 19 did. The pixel changed for 19 named gates and 3 others, was the
same for 24 and 95, and the program stopped for 77 and 22.
