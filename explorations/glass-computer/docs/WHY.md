# Why questions

A viewer pauses the machine, clicks a pixel and asks why it looks the way it
does. This document says what an answer is, how it is found, and how it is
checked.

## 1. What an answer looks like

An answer is a short list of steps, most recent first. Each step is one executed
statement of the program, or an outside event (a key). An example, for a pixel of
a settled square:

1. This pixel is amber because `draw_square` painted it 3.2 seconds ago.
   `screen[place] = pattern`
2. It painted there because square (column 4, row 17) of the board was filled.
   `board[place] = look`
3. The piece landed in that column because it had moved left.
   `column = column - 1`   (4 = 5 - 1)
4. It moved left because you pressed the left key 4.1 seconds ago.

Each step carries: the source line with the values that were in play, the time,
the place on the chip where it happened, and the result of a check.

A pixel usually has three reasons: why this column, why this row, why this
colour. The main line of the answer follows the reason that leads to the viewer's
own most recent key press that made a difference. The other reasons are offered
as side branches that can be opened.

## 2. How the history is kept

The machine is deterministic. Its whole past is fixed by the program, the
power-up pattern and the list of key changes with their cycle numbers. Engine E
runs in step with the displayed engine and takes a snapshot every 2^20 cycles (one
second of machine time): registers, RAM, counters. With each snapshot it stores
which RAM bytes were written during that second (one bit per byte). Any moment
can be recreated by restoring a snapshot and running forward.

To look at causes, a window of one second is run again in traced mode. The trace
says for every instruction which earlier instruction wrote each register and each
byte it read. If a byte was last written before the window, the written-bytes
records lead directly to the right earlier window.

## 3. From instructions to statements

The compiler's debug information maps every instruction to a statement. A
statement instance is one execution of one statement. For an instance we collect:

- what it wrote: a variable, an array element or a screen halfword, with the value;
- what it used: for each value it read, the name, the value, and the statement
  instance that had written it. We walk back through the instruction trace inside
  the statement until the walk leaves it;
- the role of each use: it decided the value, or it decided the place (it went
  into the address of a store);
- its control parent: the latest instance, in the same call, of the test of the
  `if`, `while` or `for` that contains it, or else the call statement that called
  the function;
- outside inputs: a read of KEYS leads to the key event that set the bit, taking
  into account the two cycles of the synchroniser; a read of TIME is the clock;
  a read of a table is constant data, part of the program.

Passing an argument, returning a value and copying a variable are links that are
followed but not told as steps of their own unless they are all there is.

## 4. Choosing the story

The instances form a graph that reaches back to power-up. The story is a path in
this graph. We look for the cheapest path from the pixel to a key event:

- a use that decided the value or the place costs 1;
- passing, returning and copying cost 0.2;
- a control link costs 1.5;
- loop counters cost 5;
- repeated applications of the same statement to the same variable (the piece fell
  fifteen times) are folded into one step, "15 times, last at ...".

Costs are parameters. They decide what is told first, never what is true: every
edge in the graph is a real dependence of the run.

If no path to a key event exists or none passes the check below, the story ends
at the program itself ("the title is drawn at the start") or at the clock ("the
piece falls by itself every 0.8 seconds").

## 5. Checking each step by taking it away

For each step we re-run the machine from the snapshot before it, with that step
removed, up to the same moment, and look at the same pixel.

What "removed" means, exactly:

- an assignment or a store: its final write is not performed, once. The old value
  stays;
- a test: it comes out the other way, once;
- a key press: it is taken out of the key list, from press to release.

What "the same moment" means: the game does its work after each tick and then
sleeps. We compare when both machines sleep, in the tick in which the question
was asked. If the viewer paused in the middle of the work, the comparison waits
for the end of that work, in both runs.

Outcomes, never mixed up on the page:

- confirmed: the pixel is different without this step;
- not needed: the step is in the actual chain, but the pixel would look the same
  without it, because something else would have produced the same colour. The page
  says so and does not call the step the cause;
- no verdict: the changed run stopped with a fault or did not reach the moment
  within a limit of cycles.

Before the check a step is labelled "from the trace", afterwards with its outcome.
Every step is tested against the pixel itself, not only against its neighbour in
the chain.

The re-run also gives the whole screen of the world in which the key was not
pressed. The page shows it next to the real one.

These checks are run offline on many random pixels of recorded games, and the
report gives the counts of all outcomes.

### Three traps

- Writes that change nothing. If a program paints the same colour again, the last
  write is not the reason for the colour. The first step of an answer is the store
  that last changed the pixel, and the source of a variable's value is the write
  that last changed it. The later repeats are counted and mentioned.
- Either of two. When each of two steps alone would have been enough, removing one
  changes nothing. When a step comes out as "not needed", we remove it together
  with the event that took its place, if we can name it, and report the pair.
- Dark pixels. "Why is this dark" is a fair question. If the pixel was painted dark
  later than it was lit, the store that darkened it is the first step. If nothing
  has touched it since the screen was cleared, the answer says that, and offers the
  most recent key press whose removal would have lit it, if a search over the last
  few key presses finds one.

(The three outcomes, the exact meaning of removal and of the same moment, and the
traps come from the literature: Zeller 2002; Cleve and Zeller 2005; Zhang and
others 2007; Fariha and others 2020; Halpern 2015. Notes in
`docs/prior_work/why-questions.md`.)

## 6. Down to the gates and transistors

A step is performed by one instruction in one clock cycle. For that cycle engine G
gives the value of every net. Starting from the bit in question (the memory cell,
or the register bit) we walk back through the circuit:

- the output of a gate is high or low because a chain of transistors connects it
  to the supply or to ground. Take one conducting chain. Its transistors are on
  because of the values on their gates. Those nets are the reasons, continue with
  them;
- when several chains conduct, one is enough; take the one with the fewest new nets;
- stop at flip-flops, register bits, memory bits and key pads.

The result is a set of transistors and wires that is sufficient for the bit: with
these values, whatever the other gates do, the bit comes out the same. This can be
checked too: set all other nets of the cone's inputs to random values and evaluate
again. The page lights up this set and dims the rest of the chip, and can say how
many of the gates took part.

## 7. Interface

`why/why.mjs`, no dependencies, runs in node and in the page.

    class History
      constructor(image, options)          image: compiled program (7.1)
      setKeys(bits)                        applies from the next cycle on
      advance(n)                           run n more cycles
      cycle                                present cycle
      stateAt(cycle) -> Machine            a machine in the state before that cycle
      keyEvents                            [[cycle, bits], ...]
    explainPixel(history, cycle, x, y) -> Story
    explainVariable(history, cycle, name, index) -> Story
    checkStep(history, story, step) -> { outcome, pixelBefore, pixelAfter, screen }

    Story { question, subject: {x, y, colour} or {name, index, value},
            steps: [Step], branches: [{title, steps: [Step]}] }
    Step  { kind: "paint"|"assign"|"store"|"test"|"key"|"clock"|"program",
            cycle, pc, stmt, line, code, words, values: [{name, value}],
            result: {name, index, value}, repeat: {count, firstCycle},
            place: { unit or memory cell or pad } }

`why/gates.mjs`: `reasons(netlist, values, targets) -> { nets, cells, transistors, ends }`
for section 6.

## 8. The screen by cause

One picture that answers the question for all pixels at once: every pixel gets the
colour of the key press that is responsible for it, and the same colour marks that
press on the time line below the screen.

Definition. Let the key presses of the present game be e1, e2, ... from the most
recent backwards. Di is the set of pixels that are different at the same moment
when ei is taken out of the key list and everything else is left as it was. The
press responsible for a pixel is the most recent ei with the pixel in Di. Pixels in
no Di belong to nobody: no single key press of this game made a difference to them.

"Most recent" is part of the definition on purpose. Taking away an early press
usually changes everything that comes after it, so nearly every pixel is in Di for
an early ei. The most recent press that still matters is the useful answer.

How it is computed. Engine E runs once per press, starting at the snapshot before
it, most recent press first, and stops when every pixel has an owner or the presses
run out. If the changed run falls back into exactly the recorded state (compare a
hash of registers and RAM at every tick), the press made no lasting difference and
the run can stop there. All this runs in a worker, and the picture fills in while
it is being computed.

## 9. Two worlds on one chip

World A is what happened. World B starts from the same snapshot, just before a
chosen key press, and lives without it, or with another key in its place. All later
key presses are the same in both. Both worlds run on their own engine G, cycle by
cycle side by side, and the page draws both on the same chip:

- a wire, gate, memory cell or pixel that has the same value in both worlds is
  drawn in quiet neutral tones;
- where they differ, the thing is drawn in the colour of the world in which it is
  high (or lit): one colour for A, another for B.

At first a single wire differs, the key pad. Then a flip-flop, then the word that
the program reads. In the program memory one row is lit as long as both worlds
carry out the same instruction. At the `if` that tests the key the lit row splits
in two, one per world, which go separate ways through the program and meet again
where the program waits for the next tick. What stays different is a variable, and
then the pixels painted from it.

What is measured and shown:

- how many named wires, register bits, memory bits and pixels differ now;
- the first wire that differed, the first instruction at which the ways parted (the
  test, with its source line), the first variable with another value, the first
  pixel, each with its time after the press;
- a curve of the number of differing bits against time since the press, with a
  logarithmic time axis from the first gate delays to many seconds.

In slow motion engine T computes the same clock cycle for both worlds, and the
difference can be watched spreading from gate to gate inside one cycle.

A state in which the worlds agree everywhere again is reported: from here on the
press left no trace.

Additions to the interface of section 7:

    presses(history) -> [{ key, down, up }]           press and release cycles
    causeMap(history, cycle, onProgress) -> { owner: Int16Array(128*144), presses }
    class Worlds
      constructor(history, press, change)             change: null (never pressed) or another key
      snapshotsAt start for both worlds; keys(world, cycle) -> bits
      firsts() -> { wire, instruction, variable, pixel }
      curve() -> [{ time, wires, registers, memory, pixels }]
