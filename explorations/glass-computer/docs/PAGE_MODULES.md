# The page, module by module

`docs/PAGE.md` says what a visitor sees and does. This document says which file does it, what the
files can ask of each other, and who may change which file while several people work on the page at
the same time. The core described here exists and works (23 December, 04:45): click a pixel and the
words of an answer appear beside the chip.

## 1. Overview

    main.js          puts the parts together, runs the loop, passes on clicks and keys
      sim.js         the machine: engine G at speed, engine T in slow motion, state to brightness
      engine.js      engines G and T behind small interfaces
      past.js        the record of the run, and questions about it (a worker answers them)
      past-worker.js engine E follows engine G, compares, and does everything that looks back
      travel.js      the present, an earlier moment, and the way between them
      lens.js        what lies on top: answer, causes, worlds, or nothing. One at a time
      marks.js       colour on the chip that means something, and the line with numbers
      renderer.js, shaders.js, look.js, labels.js, symbols.js, camera.js, places.js     the picture
      ui.js, input.js, inspector.js, words.js, dive.js, sound.js                        controls and words
    the features, each with one function install...(page):
      strip.js       the time strip                           styles/strip.css
      answer.js      why is this pixel lit                    styles/answer.css
      causes.js      the screen by cause                      styles/causes.css
      worlds.js      two worlds                               styles/worlds.css
      real.js        what is real here, first ten seconds     styles/real.css

`npm` is not used. `node web/serve.mjs 8123 standin` serves the page during the work,
`node web/build.mjs standin <file>` makes the one file that is published. `?still` in the address
stops the loop; then `glass.frame(dt)` draws one picture, which makes tests repeatable.
`globalThis.glass` holds everything in `page` (section 3).

## 2. Time

Cycles are counted from power-up; the first cycle after the reset is cycle 2. "The state in cycle n"
is the state before cycle n. One second of machine time is 2^20 cycles, one tick 16,384.

`machine.engine.cycle` is the cycle that runs next. `past.now` is the present: the cycle up to which
the run has been played. They are equal unless the page shows an earlier moment.

    travel.isNow, travel.cycle
    await travel.to(cycle)        show an earlier moment. The machine stands. Can be called for every
                                  movement of a finger; only the latest wish counts
    travel.byTicks(n)
    travel.resume()               play the record again from here, until the present is reached
    travel.back()                 to the present, as it was left
    travel.playOn()               forget what came later. main.js does this when a key is pressed in the past

What stands on the wires after `travel.to(n)` is cycle n itself: the instruction of that cycle, at
its end, before its result has been stored. So to show how step s of a story happened, go to
`s.cycle`; to see its result in memory, go to `s.cycle + 1`.

    past.presses                  [{ index, key, down, up }], oldest first, always up to date
    past.playerOf(press)          "you", or "the recorded player"
    past.keyEvents, past.keysAt(cycle)
    past.compared                 { cycles, times, differences, first }: engine G against engine E
    past.story(cycle, { x, y })   or { name, index }: a story, plain data. Fields: why/README.md
    past.check(story, step)       what would be without this step
    past.chain(story)             the way of the key press through instructions, gates and transistors,
                                  cycle by cycle, with names (see past-worker.js). Takes about a second
    past.causes(cycle, onProgress)
    past.split(press, instead)    two worlds: firsts(), curve(origin), reunion(), tick(cycle), both(cycle),
                                  adopt(cycle), forget()

Every question returns a promise with `cancel()`. A question that was taken back is rejected with
`Cancelled`; end such a chain with `.catch(unlessCancelled)`.

## 3. What a feature gets

`install(page)` is called once, before the first picture. `page` holds

    chip, program, machine, past, travel, demo, camera, renderer, places, words, labels,
    inspector, marks, lenses, ui, speaker, dive, calm (reduce motion),
    taps          functions (thing, x, y) => true if this click has been taken care of. thing is what
                  the inspector found, thing.pixel = [x, y] for a pixel, thing.key names it
    go(place)     flies to a place; viewOf(place, margin) only works out the view; home() is the whole chip
    pin(thing)    shows a thing of the inspector with its card
    strip, answers, causes, worlds, real      what the other features have returned

If the returned object has `frame(dt)`, it is called for every picture. A lens
(`lenses.add(name, { open(what), close(), frame(dt), escape() })`) is what a feature shows on top of
the machine. Opening one closes the other, so colour on the chip always means one thing. `close()`
must put back everything the lens has changed: marks, strip colours, panels, waiting questions.

    lenses.open("answer", { x, y })           or { name, index }
    lenses.open("causes")
    lenses.open("worlds", { press, instead })

Panels: `ui.addPanel(id, title, fill, icon)` and `ui.openPanel(id)`. A panel stands at the right, on
an upright phone it is a sheet from below, and the camera keeps the chip in the part that is free.

### The strip

    strip.colours = Map(press.index -> colour), or null         the bars take these colours
    strip.point(press or null)                                  lifts one press out
    strip.ticks = [{ cycle, label }]                            small numbered marks, for the steps of a story
    strip.on = { point(press or null), choose(press) }          set by a lens while it is open. Without
                                                                a lens a click on a press opens "worlds"

### Marks

    marks.grey = 0 .. 1                       takes the colour out of the chip and the picture, softly
    marks.set(name, { colour, nets, cells, transistors, bits, rows, pads, strength })      a group
    marks.clear(name), marks.clear()
    marks.wave(name, { colour, steps: [{ nets, cells, transistors }, ...], seconds })      one after the other;
                                              returns { progress 0..1, stop() }
    marks.pixels({ owner, colours, lift })    every pixel in the colour of its owner; lift: one owner is
                                              brighter than the others; null ends it
    marks.differ({ nets, lines, bits })       two worlds: 0 the same, 1 high only in a, 2 high only in b,
                                              for every net, line and RAM bit of the page; null ends it
    marks.thread([{ place, label }], current) a thin line through places, with numbered stops
    marks.numbersOf(names)                    net names of engine T, why/ or build/ -> { nets, lines, bits }

A marked thing keeps showing its value: a wire that is marked and high is bright, marked and low is
dim in the same colour.

## 4. Looks that all parts share

- Two inks. Amber `#f8b56a` stands for what happened and for what can be pressed. Teal `#63d3d2` stands
  for what would have happened. In the picture on the chip they are the two stripes of a pixel; as soon as
  a lens is open the picture is grey and the inks have only this meaning.
- The screen by cause needs more colours. They are chosen with the `dataviz` skill, checked on the dark
  ground, and used nowhere else.
- Text: National Park for words, JetBrains Mono for code and numbers, 13 px or more. No boxes around
  things that stand on the chip; hairlines. Panels are calm: one column, one idea per paragraph.
- Bottom edge: the strip runs along the foot of the window over the full width, above it at the left the scale
  and the pace of time, in the middle the controls of time. On an upright phone, from below: strip, controls, game keys.
- Movement has a reason and ends by itself. With `calm.matches` flights are cuts and waves are shown finished.

## 5. Who changes what

| part | files |
|---|---|
| time | main.js, sim.js, engine.js, past.js, past-worker.js, travel.js, lens.js, demo.js, time.js, data.js, strip.js, styles/strip.css, files.mjs, serve.mjs, build.mjs, export.py |
| marks | marks.js, renderer.js, shaders.js, look.js, labels.js, symbols.js, camera.js, places.js |
| answers | answer.js, styles/answer.css, and new files that only the answers use |
| worlds | worlds.js, styles/worlds.css, and new files that only the worlds use |
| front | causes.js, real.js, their styles, index.html, style.css, ui.js, input.js, inspector.js, words.js, dive.js, sound.js |

Tests are in web/tests/, one file for each part. `web/tests/past.test.mjs` is an example.

Rules while several work at once:

1. The page in the folder works at every moment. Try a change first, then save it in one go. If the page is broken
   by somebody else, wait two minutes and look again; they are at work.
2. Read a file again before you change it, and change only the lines you need.
3. In a file that is not yours: only small additions that nobody can object to, and say so in your report. Anything
   larger goes on a list in web/REQUESTS.md: one line, with your part, the file, what you need and why. Look into this
   file from time to time, do what is asked of your files, and mark it done.
4. An interface of this document may grow. It may not change its meaning without a line in web/REQUESTS.md for
   everyone who uses it.
5. This computer has four cores for everybody and no graphics card. Use small windows (800 x 500) and `?still`
   for checks of behaviour, take large screenshots only to judge the look, and close browsers when done.
