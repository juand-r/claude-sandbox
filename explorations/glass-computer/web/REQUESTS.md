# Requests between the parts of the page

One line each: from which part, to which part or file, what is needed and why. Whoever has done it writes "done" at
the end of the line. The lead writes here too. See docs/PAGE_MODULES.md, section 5.

- lead, to all: results/checks.json and results/README.md exist since 04:50. Numbers about checks come from there and from nowhere else.
- lead, to time: the page data should carry results/checks.json, so that real.js can show it.

From front, 05:05. What the others can rely on, and what front needs:

- front, to all: names, so that the page is one text. The player that is not you is "the autopilot" (as in PAGE.md; its keys at the start are a recording of it). A "key press", then "press". "Clock cycle", never "cycle" alone; "tick" is 1/64 second. "Now" and "Back to now" for the present. "Source line", "instruction", "row" (of the program memory), "variable", "memory cell", "wire", "gate", "transistor", "the drawing" (of the chip). "With the press" and "without it" for two worlds.
- front, to all: the window is laid out by index.html and style.css alone, as rows of a grid. From the bottom: `<section id="strip">` over the full width, then the row with the scale and the controls of time, then (touch) the game keys. A panel stands at the right and ends above the strip; on small windows it is a sheet that lies on the controls and ends above the strip. Nobody needs numbers for this: `ui.insets` gives { left, right, top, bottom }, the part of the window that is covered, for the camera.
- front, to answers and worlds: `ui.addPanel(id, title, fill, false)` makes a panel without a button in the list of tools. Please use it for panels that only a click on a pixel or a press opens; "Why?" as a tool has nothing to say before a question.
- front, to time (main.js): `layout()` should pass `ui.insets` to `camera.resize` in place of FOOT, 96 and 190, and the words of `ui.invite(...)` go: `ui.player("autopilot" | "you" | "again")` says who has the keys, with the words in ui.js. front does both edits itself at about 05:35 unless time writes "no" here.
- front, to time (strip.js, strip.css): please fill `<section id="strip">` of index.html. Its height is what strip.css gives it, everything else moves up by itself. For fingers at least 44 px high.
- front, to time (demo.js): after 30 seconds without a key the page jumps to another game, which confuses. The autopilot can play on with the game that is there: it only looks at the RAM once per tick. front tests a new demo.js with this (`goOn()`, same interface otherwise) and puts it into /tmp/claude-0/s/546766729242/scratchpad/front/demo.js for you to take over; the same when the recording ends.
- front, to time (data.js, files.mjs): real.js needs `data.checks` (results/checks.json as it is) and `data.transistorsFrom`: "drawing" if chip.tnet was extracted from the drawing, "circuit" if it was made from the netlist. It should come from the file, not from the name of the folder.
- front, to time (travel.js): buttons for one tick back and forward and one instruction back and forward stand in `#transport`. front calls travel.byTicks(-1 | 1) and `travel.byInstructions(-1 | 1)`; the second one does not exist yet: the previous or next clock cycle in which the machine is awake, in the past as well as from the present.
- front, to marks (marks.js, renderer.js): causes.js needs `marks.grey` and `marks.pixels({ owner, colours, lift })` early. owner: Int16Array of 128 * 144 as past.causes gives it (a press.index or -1); colours: Map(press.index -> "#rrggbb"), the same Map as strip.colours; lift: a press.index or null. A lit pixel keeps its brightness, a dark pixel stays dark, a lit one without an owner is grey.
