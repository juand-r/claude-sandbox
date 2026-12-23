# What a visitor sees and does

This is the specification of the finished page. `docs/ARCHITECTURE.md` section 9 has
the technical frame, `docs/WHY.md` the answers, `docs/DIVE.md` the guided dive.

The zoom from a game to a transistor exists elsewhere already (`docs/prior_work.md`).
So the zoom here is a way to get around, and the page is built around one question:
why did this happen? Everything on the first screen should lead to that question
within a few seconds.

## 1. The first ten seconds

The whole chip fills the view, looking like a photograph of a real die. On it, the
picture memory shows the falling-blocks game, bright and playing by itself. The pads
at the edge of the chip light up when the autopilot presses a key.

Two sentences are on the page:

> This is one computer chip, and this is the game it is running.
> Click any lit pixel to ask why it is lit.

A small ring sits on one pixel of the falling piece, with a short line to the words
"Why is this lit?". Clicking the ring or any pixel starts an answer. The ring goes away
after the first answer.

Keys or touch buttons take over the game at once. After thirty seconds without a key
the autopilot goes on, and the page says that it does.

## 2. The time strip

Along the bottom runs a strip with the last minute of machine time. It has one thin
lane per key, and every key press is a bar from press to release, like notes in a
piano roll. Now is at the right end.

- Drag along the strip to go back. The screen and the whole chip show the state of
  that moment, exactly, because the run is repeated from a snapshot. Letting go leaves
  the machine paused there. "Back to now" returns.
- Pause, one instruction forward, one instruction back, one tick forward, one back.
- Clicking a key press opens "without this press" (section 5).

The strip is the place where causes live. Colours of presses in the strip and on the
screen always agree.

## 3. An answer

Clicking a pixel stops the machine. The answer opens beside the chip, on a phone as a
sheet from below. It must be on the page within a second; the checks may arrive later.

At the top, the question and a one-line answer:

> Why is this pixel amber?
> Because you pressed the left key 4.1 seconds ago.

Below it the steps, most recent first, numbered. Each step has

- one sentence in plain words;
- the source line, with the values that were in play;
- how long ago it happened;
- the result of its check, in words: "Tested: without this step the pixel is dark." or
  "Tested: the pixel would look the same without this step." While a test runs, the step
  says "from the record, being tested".

The other reasons (why this column, why this row, why this colour) are offered as short
links that open their own steps.

At the end a line that says what the machine did in between, for example: "Between the
key and the pixel lie 9 instructions, 1,204 gates and 4.1 seconds." The numbers come
from `chain()` in `why/worlds.mjs`, with its exact definition one click away.

On the chip, a thin line joins the places of the steps, with the same numbers: pixel,
rows of the program, registers, variables, key pad. Clicking a step flies to its place,
puts the machine at its moment, and lights the gates that decided it, in the order in
which the signal went through, with everything else dimmed.

"Follow it from the key to the pixel" runs the whole chain forwards as one camera
flight in about twenty seconds.

## 4. The screen by cause

A switch beside the screen: "Colour by key press". Everything on the chip goes grey. Every
pixel takes the colour of the key press that is responsible for it (`docs/WHY.md`,
section 8), and the bars in the strip take the same colours. Pointing at a press lifts
its pixels out, pointing at a pixel lifts its press. Pixels that no single press is
responsible for stay grey, and the legend says so in words.

## 5. Two worlds

Clicking a press in the strip, or "Without this press" in an answer, splits the world.
The machine goes back to the moment of the press and runs twice, with it and without it.

- The chip goes grey. Where the two worlds differ, a wire, a memory cell, a row of the
  program or a pixel takes the colour of the world in which it is high. Two colours,
  named in the legend: "with the press", "without it".
- Beside the chip two small screens show the two pictures.
- A second strip, with logarithmic time from 100 nanoseconds to now, shows how many wires,
  bits of memory and pixels differ. It is a slider: dragging it moves both worlds.
- Four marks on it, each a place to fly to: the first wire that differs, the instruction
  at which the ways part, the first variable, the first pixel.
- Instead of taking the press away, the visitor can choose another key for it.
- "Go on from here in the other world" makes the other world the real one, and the game
  can be played on from there.

If the two worlds become equal again, the page says when.

## 6. Moving around

- Wheel or pinch zooms towards the pointer, drag moves, a double click flies to the thing
  under the pointer, Escape goes back up.
- Clicking something that is not a pixel tells what it is: a sentence, its value now, what
  drives it, what it drives.
- Time slows with the zoom (`docs/ARCHITECTURE.md` section 9). A readout always says how much
  slower than real time the machine runs and how large the view is. The visitor can set the
  speed by hand.
- The guided dive (`docs/DIVE.md`) is offered, not started.

## 7. The program

At the program memory the source text is printed over the rows. Later, if time allows: click a
line, change it, and see transistors appear and disappear in the rows when it is compiled again.

## 8. What is real here

A panel that says plainly:

- what computes what: at full speed the page evaluates the gates of the chip, in slow motion every
  transistor by itself, and an independent instruction simulator runs beside it and compares after
  every frame, with the running count of cycles compared and of differences found;
- how the chip was checked: the design rules, the comparison of drawing and circuit, the formal
  proof, the runs of the extracted transistors, with numbers;
- what is not real: the chip was never made; the small plates that show the picture are wired to the memory
  cells but nothing says how they would give light; the pads have no protection; the parts that decode
  addresses draw current all the time;
- that zooming from a game to a transistor has been done before, with links to those works.

## 9. Look

- The model is a photograph of a real chip under a microscope: a few natural metal and glass tones, fine
  lines, and calm areas. No neon, no glowing circuit-board clichés, no dashboard frames.
- The picture memory is the brightest thing in the view.
- One principle for colour: in the normal view colour belongs to the picture and to signals that change. In
  every other mode the chip goes grey and colour means only what that mode is about.
- Text is set in National Park, code and numbers in JetBrains Mono. At least 13 px.
- Words are short and plain. No exclamation marks. The page never praises itself.
- Movement has a reason. With "reduce motion" set, flights become cuts.

## 10. Limits to keep

- Works from 360 px width to large screens, with mouse, touch or keyboard alone.
- 60 frames per second on an ordinary laptop, 30 on a recent phone.
- Playing on is never blocked by the search for an answer: history, answers and the screen by cause run in
  a worker.
- No request to any other server. No storage needed.
