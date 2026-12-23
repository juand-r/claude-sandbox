# The page

One chip fills the window and runs a game. The visitor zooms from the picture down to single
transistors, sees what every part does and what its value is, and plays the game on it.

This file explains how the page is built and how to change it. What a visitor should see is in
`docs/PAGE.md`. What the modules can ask of each other, and the features on top (time strip,
answers, two worlds), is in `docs/PAGE_MODULES.md`.

## Run it

From the project folder:

    node web/standin/make.mjs              stand-in data, into web/standin/build/
    node web/serve.mjs 8123 standin        page with separate files, http://127.0.0.1:8123/
    node web/build.mjs standin             the same as one file, dist/index.html

    node web/record.mjs build/blocks.json build/demo.json      with the finished layout in build/
    .venv/bin/python web/export.py                             (list of files below)
    node web/build.mjs                                         dist/index.html

There are two sets of data. In `standin` only the drawing of the chip is invented. The game, the circuit
and the simulators are the real ones. In `build` the drawing is the real one too. `serve.mjs`, `build.mjs`
and the tests (`DATA=...`) also take the path of any other folder with these files:

| file | from | what |
|---|---|---|
| `chip.json`, `chip.bin` | `web/export.py`, or `web/standin/generate.py` | the drawing of the chip |
| `chip.tnet`, `chip.tnet.json` | extraction from the layout | the transistors, for engine T |
| `netlist.json`, `gates.json`, `gates.wasm`, `fets.json` | `hw/` | the circuit and engine G |
| `tsim.wasm` | `tsim/` | engine T |
| `blocks.json` | `lang/`, from `game/` | the program |
| `demo.json` | `web/record.mjs` | the game that plays until somebody takes over |

`web/export.py` needs `abstract.json`, `placement.json` and `routes.json` as well, and the
drawings of the gates in `layout/stdcells.py`.

## Files

| file | what it does |
|---|---|
| `index.html`, `style.css`, `fonts/` | the controls around the chip and how they look |
| `src/main.js` | puts the parts together, runs the loop, passes on clicks and keys |
| `src/data.js` | loads the files. The only module that knows their formats. Finds things by place |
| `src/sim.js`, `engine.js`, `time.js` | runs the machine at the pace of the zoom, turns its state into brightness |
| `src/demo.js`, `sound.js` | plays the recorded game; the tone of the speaker pin |
| `src/camera.js`, `input.js` | zoom, drag, throw, flights; mouse, fingers, keys |
| `src/renderer.js`, `shaders.js`, `look.js` | draws the chip. All colours and all "visible from this zoom on" are in `look.js` |
| `src/labels.js`, `symbols.js` | text and gate symbols on top, on a canvas of their own |
| `src/places.js` | from a name to a rectangle on the chip: pixel, variable, instruction, register, unit, gate |
| `src/inspector.js`, `words.js` | from a point to the thing there, with a name, a sentence and a value |
| `src/ui.js` | buttons, readouts, the card, the panel, errors |
| `src/dive.js` | the guided dive of `docs/DIVE.md` |
| `src/real.js` | the ring with the question "Why is this lit?", and the panel "What is real here" |
| `src/causes.js` | the screen coloured by key press |
| `build.mjs`, `serve.mjs`, `files.mjs` | one file for publishing; server for development; the list of data files |
| `chipfile.py`, `export.py`, `cells.py`, `record.mjs` | make the data |
| `standin/` | the invented drawing |

## From the simulator to the screen

    program, keys
        |
    engine G  (a million cycles per second)      engine T  (one cycle as a list of timed events)
        |                                            |
        +------------------ sim.js ------------------+
                              |  brightness and glint of every net, RAM bit, memory line
                       three small textures, 160 kilobytes per picture
                              |
        rectangles, uploaded once, look up the brightness of their net while they are drawn

So the geometry never changes and the colours change in every picture.

**At speed** a net shows its average over 32 moments inside the picture. Averages stand still, so one
cycle in every picture, chosen at random, is looked at closely, and a fifth of the nets that switched
in it flash up. The glitter is a sample of real changes, not decoration.

**In slow motion**, below 30 cycles per second, engine T works out every cycle transistor by transistor.
Its events are played one after the other. Only the wave is stretched (14 to 37 nanoseconds in 200 cycles that
were measured). The wait for the next clock edge is left out, and the readout counts only what is shown. After every cycle the two engines
are compared, and the page stops with an error if they differ on any net.

**Asleep**, the chip only counts. Below 65,536 cycles per second the page passes this time faster than
the readout says, so that nobody waits longer than a quarter of a second for the next tick.

## How the chip is drawn

A layer is a list of rectangles, sorted into tiles of 512 lambda. Each picture draws, from the silicon up to
metal 5, only the tiles in view. A rectangle becomes one instance: position in lambda, number of its net. The
fragment shader works out how much of the pixel it covers, so edges are smooth without multisampling. Light is
added up in linear half floats. A last pass sets the exposure and turns it into the colours of the display.

The memory blocks have five million rectangles of their own, which are not in these lists. From z = 2.4 on (pixels
per lambda) the visible cells are drawn from their templates, one instance for each rectangle of each cell. Further
away than z = 1.6 a block is one quad, painted from pictures of a single cell: one with all lines low, one for each
line that can be high. The shader adds up what is lit, and the mip levels of the pictures give the right average. In
between both are shown.

Going in is like focusing deeper: from about z = 2 on the upper metals become soft and transparent, and what lies
below appears.

What one picture may cost. There was no graphics card to measure time with, so these numbers are bounded instead,
at every place and zoom that `tests/cost.mjs` looks at:

| window | draw calls | rectangles | layers of paint per pixel, on the average |
|---|---|---|---|
| 1400 x 900 | 200 (found: 120) | 300,000 (233,050) | 15 (14.2) |
| 2560 x 1440 | 300 (260) | 600,000 (464,672) | 15 (14.5) |

If pictures still take longer than 22 ms, the page lowers its resolution step by step.

## Memory blocks

`chip.json` follows section 7.7 of the contract. For the memory blocks it says more:

- `macros`: every block on the die, `{ name, kind, x, y, w, h, flipy, bank }`. `kind` is `ram`, `rom` or `rom_top`.
  `bank` is 0 to 15 for the program, 16 and 17 for the tables.
- `macroKinds[kind]`: how a block of this kind is built, in its own coordinates.
  - `arrays`: `{ template, x, y, dx, dy, nx, ny, flipx, flipy, when }`. Cell (i, j) stands at `(x + i dx, y + j dy)`.
    `dy` is negative where row 0 is at the top. `flipx` and `flipy` say which columns and rows are turned:
    `none`, `odd`, `even`, `all`. With `when: "bit"` a cell is drawn only where the program has a one, with `row0`
    and `row1` only where that bit of the row number is 0 or 1.
  - `rects`: everything that does not repeat, `[layer, x0, y0, x1, y1, node]`. `node` is a pin of the block.
- `templates[name]`: `{ w, h, rects: [[layer, x0, y0, x1, y1, role], ...] }`. The role says where the value comes from:
  the stored bit, a row line, a column line, a pin. All roles are listed in `ROLES` in `src/renderer.js`.
- `cells.widths`: the width of each type of gate. `standin`: true if the drawing is invented.

The values of the lines inside the blocks are kept in one table with a row for every block (`LINES` in `src/data.js`).
`files.mjs` makes `chip.map` from the names in `chip.tnet.json`: what each net of engine T is on the page.

## Add something

**A place to go to.** Give `places.resolve()` a new kind of place, `{ thing: name }`, and return its rectangle.
Then `glass.go({ thing: "x" })`, the dive, the buttons on the card and the answers can all use it.

**A sentence about a thing.** `inspector.at(x, y)` returns `{ key, title, text, value(), shapes(), outline, actions, place }`.
Add the case there; the words themselves belong into `words.js`. `picking.test.mjs` asks every thing for its words.

**A label on the chip.** Add a method in `labels.js` and call it in `draw()`. Use `this.add(id, x, y, rows, options)`. It
keeps labels apart (`rank`: the higher one stays), away from the controls, and fades them in and out. Take the opacity from
`fade(z, from, to)`, so that nothing pops. No text under 13 pixels.

**A button or a panel.** `ui.addTool(id, title, run, icon)` puts a button into the upper right corner. In narrow windows
only its icon is seen. `ui.addPanel(id, title, fill, icon)` adds a panel with its button; `fill(body)` may return a function
that is then called for every picture while the panel is open. With `false` in place of the icon there is no button. Give
the body the class `prose` for running text.

**Room for the chip.** The controls stand in a grid (`style.css`), and its cell `#free` is what is left for the chip.
`ui.insets` says how much is covered at each edge, `ui.occupied()` gives the rectangles of all controls, and
`ui.captionRoom` is the room for a caption. If the free part changes, `ui.settle()` tells the camera, and a view that was
asked for with `page.show()` comes back into the middle.

**A key for a tool.** `ui.shortcuts["?"] = run`, with the `key` of the keyboard event. The arrows, space and Enter belong
to the game, and any letter without a meaning takes over from the autopilot.

**A highlight.** `inspector` things light up by themselves when `glass.pin(thing)` is called. For anything else see
`marks` in `docs/PAGE_MODULES.md`.

**A stop of the dive.** An entry in `STOPS` in `dive.js`; the fields are explained above the list. A dive along
other stops is `dive.play(stops)`. It returns a promise.

**Another program in the chip.** `loadProgram(image)` in `main.js` takes what `compile` of `lang/pane.mjs` returns, writes
it into the program memory, also on the picture, and switches the power on again. An editor of the source needs nothing else.

**Timed events.** `machine.waves.cycle()` in `engine.js` plays one cycle in engine T and returns `{ count, time, what, value, fall, end }`:
times in picoseconds, and for each event which net, line or RAM bit of the page changes to which value. `sim.js`, `play()`, shows how
they are played.

`globalThis.glass` holds all parts, for the console and the tests.

## Tests

    node --test web/tests/camera.test.mjs web/tests/picking.test.mjs web/tests/machine.test.mjs       one minute
    node --test web/tests/page.test.mjs                                                               four to six minutes
    node --test web/tests/front.test.mjs                                                              four to six minutes
    node --test web/tests/dive.test.mjs                                                               two seconds
    node --test web/tests/answer-way.test.mjs web/tests/answer.test.mjs                               two to four minutes
    node web/tests/cost.mjs standin 1400 900                         what each view costs, one by one
    node web/tests/shots.mjs web/tests/shots all build               the pictures in web/tests/shots/

`DATA=build` in front of a test uses the real layout.

The pictures in `web/tests/shots/` are from 23 December, 05:10. They show the real gates and memories, placed and
routed in a trial run, because the final layout was not there yet.

| test | what it would catch |
|---|---|
| `camera` | a flight that does not end where it should or differs from the formulas of the paper, a zoom that moves the point under the pointer |
| `picking` | a wire, transistor, bit, row or gate that is named wrongly; a thing without words; a path to nowhere |
| `machine` | a game that ends differently on the page than on engine E, slow motion that disagrees with full speed, a wrong time readout, waits that are too long |
| `page` | errors while loading, a picture that is too expensive, keys that scroll the page, missing labels, a dive that says something else than `docs/DIVE.md`, a bundle that asks for files from outside |
| `front` | a ring beside the piece or on a dark pixel, a pixel with the wrong key press (compared with the definition, by running the game again without each press), controls that cover each other in one of eight windows from 360 to 2560 pixels, a control that the keyboard does not reach, a number in "What is real here" that is not in `results/checks.json` |
| `dive` | a caption that counts wrongly: transistors of a memory cell and of a gate, registers, gates of one bit of the adder |

The page needs WebGL 2. Text and controls work from 360 pixels width on. With "reduce motion" set, flights are cuts and
nothing glitters.
