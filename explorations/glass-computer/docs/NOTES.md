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

## Things learned while building

- A cross-coupled pair (flip-flop, latch) that starts with both sides equal makes a
  solver that updates all nodes at once oscillate for ever. Simulators must start
  from a legal state and update one event at a time.
