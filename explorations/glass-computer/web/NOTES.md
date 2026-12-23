# Work log of the page

The structure and how to build are in README.md. Here is the plan, why things are as they are, and what went wrong.

## Plan

- [x] Stand-in data: cells, memory templates, placement, routing, activity
- [x] Data module (formats 7.1, 7.2, 7.3, 7.7) with tile index for drawing and picking
- [x] Camera: wheel, pinch, drag, inertia, flights (van Wijk and Nuij 2003)
- [x] Renderer: linear light, layers with focus, memory arrays from templates and textures
- [x] Labels: regions, function names, source, assembly, gates with symbols, wires
- [x] Time: rate from zoom, override, pause, step, slow motion as timed events
- [x] Inspector: picking, plain sentences, net highlight
- [x] Controls, touch buttons, sound, panels for later features, dive
- [x] Bundle into one file
- [x] Tests: camera, picking, machine, page; pictures at thirteen places, two sizes
- [x] Real engines, game and gate drawings instead of the stand-ins as they appeared
- [ ] Pictures and cost of a frame once more on the finished layout, when `build/chip.json` exists
- [ ] Time per picture on a real graphics card. Here only a software renderer was available

Since 04:40 on 23 December the features on top of this (time strip, answers, two worlds) are built by
others, along docs/PAGE_MODULES.md.

## Decisions

Look

- Two typefaces: National Park (lettering cut with a router, like engraved
  instrument plates) for names and sentences, JetBrains Mono for code and numbers.
  Routed Gothic was tried first; its digit 1 is a plain stroke and "17" reads as "I7".
- The hue of a wire is its layer, its brightness is its value. Only the screen gives off light of its own.
- Going in is focusing deeper. The upper metals become soft and transparent, not merely thinner.
- The program memory gets this treatment at half the zoom (`ROM_FOCUS`), because its cells are only 8 lambda wide.
- Seen from far, the ones of a memory are drawn brighter than their shapes alone would make them (`etch`). In
  photographs of dies the contents of a mask ROM can be seen like this. The effect fades out as one comes close.
- Memory cells change from pictures to rectangles between z = 1.6 and 2.4, all kinds at once. Shadows and light
  edges come only after that. When both came together, the RAM at z = 1.1 cost 17.8 layers of paint per pixel.

Movement

- Flight formulas are equation (9) of van Wijk and Nuij, "Smooth and efficient
  zooming and panning", IEEE InfoVis 2003 (read from the PDF on the author's site).
- Averages alone look dead: a net that switches every cycle shows a steady half. So each picture looks at one real
  cycle closely and lets a fifth of the nets that switched in it flash up. It is a stroboscope, not an invention.
- The program sleeps most of the time. At 40 cycles per second one tick of sleep would take minutes. Below 65,536
  cycles per second sleeping cycles pass faster, so that a tick lasts a quarter of a second at most.
- In slow motion only the wave is played, not the wait for the next clock edge, which is most of the period.

Two engines

- Engine G runs always. Engine T takes over its state when slow motion begins. The state is put in at the end of a cycle, once
  roughly and then once more settled, because bit lines and precharged nodes remember the cycle before.
- After every cycle in slow motion all nets are compared. A difference stops the page with a message.

Labels and names

- A label appears when its thing is large enough for it. No text is smaller than 13 pixels.
- A function's name gives way to its line "fun name():" at one zoom for all functions, and hides the lines it stands on.
- Names of the registers stand in two rows, staggered, so that all fifteen have room.
- The path at the top names an area only if all of it is in view, and otherwise the thing in the middle.
- When a sum is shown while the carry is still climbing, its card says "still settling". Before, the card and the label of the
  adder seemed to contradict each other.

Demo

- `record.mjs` tries different seeds until four rows go at once 15 to 35 seconds after power-up. The page opens
  5.3 seconds before that moment, so the first thing one sees is a full board and then the bar.
- Enter is the start key and also pauses the game. As the first key of a visitor it only takes over.

Dive

- The captions keep the lowest fifth of the window for themselves, or 120 pixels if that is more. Before, they covered the thing they spoke about.
- It takes 111 seconds, not the ninety of docs/DIVE.md. Reading the captions alone takes about 88.

## What went wrong, and what now catches it

| what | found by | now caught by |
|---|---|---|
| engine T refused states after a read from the RAM | slow motion entered at random | `machine`: slow motion can begin in any cycle |
| endless loop when the program halts | a test program | `machine`: a program that halts stops the machine, not the page |
| one step while asleep did nothing | trying it | `machine`: one step is one instruction |
| waits of up to a minute at medium zoom | looking | `machine`: sleeps for a quarter of a second at most |
| the path named a unit that was not in the middle | looking | `picking`: three tests of the path |
| captions covered what they spoke about, in low windows until 05:20 | looking at every stop; later the test | `page`: the dive |
| instruction texts missing in small windows | looking at 700 x 450 | `page`: every instruction in view has its text |
| too much paint in the RAM, too many draw calls at 2560 x 1440 | `cost.mjs` | `page`: the frame budget |
| the published page may only start workers from blob addresses | the test with a strict policy | `page`: the bundled page |
| a card said sum = -4096 while the adder said 0 | looking at the pictures | `machine`: a sum that is not final is never called settled |

## Two worlds

Files: worlds.js (the lens), twin.js (both engines G in step, what differs), twin-waves.js (both engines T), growth.js (the
strip), world-film.js (the opening), world-words.js (the sentences), styles/worlds.css. Tests: worlds, world-words,
worlds-page.

- [x] The lens: grey chip, two inks, two small screens, the logarithmic strip as a slider, four marks to go to.
- [x] The opening, sixteen seconds, can be left with any key or touch.
- [x] Another key in place of the press. Both worlds run on. The other world becomes the run.
- [x] Slow motion in both worlds.
- [ ] A broken chip: "Hold its output at 0", "at 1" in the card of a gate.
- [ ] Look again when the glow of the marks is final.

Decisions

- The clock of the strip begins when the program looks at the key, not with the press. The program sleeps up to 16 ms before
  that, and on a logarithmic axis from the press this sleep would push everything that follows into the last tenth.
- Colours of pixels are never named in this lens. Amber and teal mean the two worlds here.
- "A number" is not the first variable that differs. That is always a copy of the keys. It is the one by which the press gets
  into the picture: we ask why/ about a pixel that only world a has, and take the latest variable of the answer that differs.
- World b hangs on `machine.recorded`, whoever stands there. So it goes along with the autopilot, with the visitor's keys and
  with a replay, and there is no second clock that could get out of step.
- At speed the picture shows the memory of both worlds at the last moment at which both programs slept. Without that, one of
  them is often in the middle of its painting, and half pictures flicker as differences.
- Inside the memories only rows are marked. If one world uses the RAM and the other does not, all 512 column lines differ, and
  nothing else could be seen.
- When time stands, left and right move the slider and every other game key closes the lens. When both worlds run, the keys go
  to both.
