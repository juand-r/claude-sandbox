# Second round for the page: change the program, break a gate

Written 23 December, 05:10 UTC, while the first round (time strip, marks, answers, screen by cause, two worlds, front) is
being built. To be built after the critics of the first round have been answered. Both were in `docs/PLAN.md` from the
start, as "editing the program in the page" and "lesion experiment". If time runs short, A comes before B.

Note, 05:15: B is already the last, optional item in the task of the worker who builds the two worlds. It is written down here
as well, in case that worker does not get to it.

## Why these two

The page claims that everything on it is computed and nothing is prepared. A visitor cannot see that from an answer
about our own game. After changing the program, or breaking the chip, they can: the answers, the wires and the picture
follow something that nobody could have prepared.

## A. Change the program

**What one sees.** A button "Change the program". It opens the text of the game in an editor beside the chip (a sheet
from below on a phone). Above the text stand a few suggestions. Each is one small change that a person who does not
program understands, and pressing it makes the change in the text, scrolls there and marks the line:

- "Pieces start at the left edge"
- "Pieces fall five times as fast"
- "A cross instead of the T"
- "Rows may have one gap"
- "Teal and amber change places"

(The final list depends on the final game. Every suggestion must be tried out: it compiles, the game stays playable, and the
change is visible within ten seconds of play.)

"Build the chip" compiles the text in the page. If there is a mistake, the message of the compiler stands under
the text, and the line is marked. If not, the camera flies to the program memory. The bits that changed are shown there for
two seconds: transistors that are new in amber, places where one is gone in teal. A line says how many. Then the power goes on
with the new program, and the camera returns to where it was. "Back to our program" undoes everything.

**Rules.**

- All parts of the page use the new program from then on: the printed text and instructions on the chip, names of variables,
  answers, screen by cause, two worlds, slow motion. If a part cannot, it says so. It never shows something of the old program.
- The past begins again. The recorded player is only good for our program, so the visitor plays.
- Engine T gets the new transistors with `web/src/refit.js` (exists, tested: it gives the same transistors and capacitances as a netlist
  made from scratch). The text of the page may say "taken from the drawing" only for our program.
- The visitor's text stays in the browser (localStorage, in try/catch), so that a reload does not lose it.
- A program that stops, or that never sleeps, is no error of the page. It says what happened.

**Checks.** Every suggestion, compiled in the page and in node, gives the same image. Engine E follows engine G on each of them
without a difference. An answer in a changed game is right (tested steps). Slow motion works after a change: engines T and G
agree in every cycle that is shown. 20 changes back and forth do not make the page slower or larger.

## B. Break a gate

**What one sees.** In the card of any gate or wire: "What if it were broken?" with two buttons, "stuck at 0" and "stuck at 1".
From that moment two chips run side by side with the same keys, the sound one and the broken one. The page shows the sound chip, as always,
and everything in which the broken one differs is in teal: wires, memory bits, pixels. It is the lens of the two worlds
with another kind of difference, and it is live: the visitor goes on playing, and sees the damage spread, or
sees that nothing happens. A line says what is known so far: "No difference on the screen for 12 seconds", "The picture has been wrong since 0.3 seconds",
"The broken chip stopped after 0.02 seconds: it met an instruction that does not exist".
"Swap" shows the broken chip instead, with the sound one in teal. "Repair" ends it.

**Rules.**

- The broken chip is computed by `hw/forced.mjs` with `gates_forced.wasm`. `take()` gives it the state of the sound one, `hold()` breaks the
  gate. Not every output can be held (3312 of 3372 can). For the others there are no buttons, and the card says why.
- If the broken chip does something that depends on currents (a clash), the page stops it and says that this simulator does not know
  what a real chip would do.
- Answers are about the sound chip only. While the broken one is shown, the button "Why" is not there.

**Checks.** With nothing held the two chips never differ. For ten gates the page and `experiments/break_every_gate.mjs` agree about when
the picture first differs, if the gate is broken from the start of a recorded run. Both chips together keep the frame rate.
