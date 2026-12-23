# Notes

Newest at the bottom. Times are UTC, 23 December 2026 unless noted.

## 02:30 The zoom is not new, so the weight moves to causes

The prior-work search (`docs/prior_work.md`) found that two projects from the last
three months already zoom without a cut from a running game down to a transistor,
and one of them also slows time as you go in. We were wrong to guess that nobody had
joined the levels. Decision:

- keep the zoom, because the rest needs it, but never present it as new;
- put the main effort into what 191 searches did not find: an answer that runs from
  a lit pixel back over many instructions to a key press, through source line,
  instruction, gates and transistors, with every step tested by running the machine
  again without it;
- add two things that follow from the same engines: the whole screen coloured by the
  responsible key press, and two worlds (with and without one key press) drawn on
  the same chip at every level;
- keep the second thing that was not found: a whole computer whose transistors are
  taken from its drawn layout and then run its own compiled game.

Wording rule for the page and the report: "we did not find it in 191 searches",
never "new" or "first".

## 02:45 An experiment: lesions against explanations

Jonas and Kording (2017, "Could a Neuroscientist Understand a Microprocessor?")
broke each transistor of a simulated 6502 in turn and looked whether three games
still started. Nearly half of the transistors stopped every game, and the authors
warn against calling a transistor a "Donkey Kong transistor" on that evidence.

This is a warning for our tests as well. "Without it the pixel is dark" is true of
very many things, most of them useless as an explanation. Two measurements would show
where our answers stand, and both can be done with the engines we have:

1. Parts. Break every gate output for good (stuck at 0, stuck at 1), let a recorded
   game run on, and sort the gates: no visible effect, picture differs, program dead.
   Compare with the gates that our answer names for one pixel.
2. Events. For one pixel at one moment, take away single executed statements chosen at
   random from the last seconds, and count how many change the pixel. Compare with the
   steps of the story, and with how far back they lie.

The distinction behind it: breaking a part for good asks what the part is needed for;
taking away one event asks why this happened. Only the second is an answer to "why is
this pixel lit".

## 03:10 One kind of question: change one thing, see what follows

"Two worlds" (docs/WHY.md, section 9) should not know about key presses only. World B
is the recorded run with one change, and the change can be

- a key press taken out or replaced,
- one gate output held at 0 or 1 from a moment on (a broken part),
- later perhaps an edited line of the program.

For the second kind engine G needs a variant in which every bus can be forced: a pair
of masks per bus, `value = (value & keep) | set`. The normal engine stays as it is,
because the masks cost speed. The lesion experiment uses the same variant.

## 03:20 The container restarted

At 03:17 the machine was restarted and all workers were cut off. New workers took over
the unfinished parts from the files on disk. Commit often: only what is in git is safe.

## 04:10 What the place of publication allows

A test page in the emulator of the artifact viewer gave: WebAssembly works, compiled at
once or in the background, on the page and in a worker made from a blob (classic or
module); `DecompressionStream`, WebGL2, `OffscreenCanvas` and `localStorage` work; sound
needs a click first; `SharedArrayBuffer` does not exist; requests to other hosts are
refused. The page can be up to 16 MB, so large tables should be stored compressed and
unpacked with `DecompressionStream`.

## 04:15 An engine for a broken chip

`hw/gates_forced.py` makes a variant of engine G in which any gate output can be held at 0 or 1. The first
comparison with a slow evaluator failed: `storealign.line[1]` held at 1 made the C code demand that the two write
lines of every bit are opposite, but a byte that is not written has both lines at rest. The rule is now per byte.
After that: 460 broken gates, up to 40 cycles each, every wire, no difference. Both experiments of
`docs/EXPERIMENTS.md` were tried out on a stand-in game with it.

## 04:21 The game becomes a work of its own

It was planned as a by-product of the compiler. But the game is what a visitor sees first, and its text is printed on
the chip, so it gets its own author, a demo player, two critics and a finisher. Working name on the screen: PANES.

## 04:37 The page can look back

Engine E now follows the page's engine G in a web worker (`web/src/past-worker.js`), compares the whole state after
every picture, and answers all questions about the past, so the game never waits. In Chromium: 601 comparisons over
15,239,304 cycles without a difference; a wrong bit planted in the memory was found and named; going back 1, 100, 16,384,
500 and 3,000,000 cycles and forward again always gave the identical state. On a machine with load 15 on 4 cores a story takes
0.6 s, a check 1 to 14 ms, the screen by cause 0.2 to 0.4 s, the way of a key through the gates 4 s the first time.

## 04:47 A first version is up, private

The one-file page (3 MB, the drawing is still a stand-in) starts in the viewer check without errors and was accepted by
the publishing service, compressed data included.

## 04:49 The drawing computes

First trial of the assembled chip: transistors and capacitances taken from the drawing by KLayout, run by engine T next
to engine G for 3,000 cycles of the game, every wire compared, no difference.

## 04:51 Results in one place

`results/` holds the numbers of all checks and experiments. The page and the report read them from there, so that no
number is typed twice.

## 05:01 to 05:32 Three parts finished

The instruction simulator, the core of the page and the transistor simulator are done. The transistor simulator ran
the whole of a short recorded game, 1,499,999 clock cycles, next to the gates without a difference in any wire. It also finds
the slowest thing that the processor does: a branch that compares two numbers. The answer needs a chain of 97
switchings, one after the other, about 34 ns of the 477 ns that half a clock cycle has.

## 05:20 What becomes of one missing key press

`experiments/growth_of_a_difference.mjs` runs the machine twice, once with one key press left out. For about a tenth of a
second up to 900 wires differ. Then the wires of the processor agree again, and the difference lives only in the memory and on the
screen, where it grows: a few hundred bits at first, 2,480 after half a minute. Made with an earlier version of the game;
the final numbers are in `results/`.

## 05:51 The game, and what was wrong with it

The rules are tested against an independent model after every tick. That found five faults. The most interesting one: the seven
pieces of a bag could come in only half of the 5,040 possible orders. Now all of them occur, about equally often.

## 06:05 A drawing that passes everything

A clean trial from the sources: 6,019,643 rectangles without a violation of the design rules, 391,597 transistors
equal to the circuit in two independent comparisons, 20,000 cycles of the game without a difference to the gates, and the page shows
exactly the checked shapes. It will be repeated with the final cells and the final game.

## 06:09 Two critics of the game

One played it, one read its source and about 80 complete answers aloud. The player: a flat piece on the floor cannot be turned, and a bar at
the left wall cannot either, without any sign. The reader: the answers quote comments of the game's source, up to the first comma, and some of them are
false when cut there. Also, squares that came down twice were explained with "time passed". What concerns the
answers is in `why/REQUESTS.md`.

## 06:27 The compiler

3,096 random programs, compiled and interpreted, without a difference. A compiler and an interpreter by the same author could share a
misreading of the language. The tests of the examples do not have this weakness: their results were worked out without either.

## 06:38 The game is final

1,279 instructions. After the critics: a turn that has no room now tries the squares beside it, so in an empty frame every turn works; the
order of the pieces depends on the tick of the start press and on no other key; comments are true up to their first
comma, because the answers quote only that much; four rows at once have their own sound. The gates and the instruction simulator
play all four recorded games, 143,500,000 cycles, without a difference.

## 06:39 The proof

`formal/`: for every instruction and every state the circuit does what the specification says. 2,400 claims, one for each output
bit, proved by cadical and by ABC. The specification was frozen before its author had opened the circuit. Of 400 random single changes
of a gate the proof rejects 394, and the other six were shown to be harmless. No fault was found in the circuit.

Two notes for others came out. The tightest race in the chip is between the latches of the registers shutting (three gates) and new data
arriving (four gates); a slower clock does not help there, so it has to be looked at in the drawing with its real
delays. And for `lui` the wires `rs1` show 0 instead of the register, so the page must not show them as a register then.

## 06:52 Paused

All work stopped to save tokens. `docs/HANDOVER.md` says what works, what was interrupted and how to go on.

## Things learned while building

- A cross-coupled pair (flip-flop, latch) that starts with both sides equal makes a
  solver that updates all nodes at once oscillate for ever. Simulators must start
  from a legal state and update one event at a time.
