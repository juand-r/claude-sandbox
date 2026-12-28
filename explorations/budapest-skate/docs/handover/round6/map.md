# Area `map`: the town map, and the way back after a lost picture

The person: "when I click on the map I immediately get "the picture is gone" pop up and the game closes back to main menu page". This is the worst fault of version 5.

## What is known

- "The picture is gone" is `trouble('lost')` in web/src/ui/trouble.js: the browser took the graphics context away (`webglcontextlost`). Its button reloads the page, which leads to the title; the place is lost.
- Nobody could reproduce it: there is no iPad here. In WebKitGTK (see below) the map opens without a loss. Two causes are possible, and the repair must remove both:
  1. Memory. The game holds about 238 MB of textures and 124 MB of buffers at tier low. Opening the map asks for a canvas of up to 4.2 megapixels (17 MB, and browsers keep two or three copies) and
     48 to 63 tile canvases of 1 MB within a second or two: 65 to 100 MB more, all in the process that also holds the WebGL context.
  2. The drawing itself. web/src/ui/map_draw.js fills paths of thousands of points with hatching clipped to them on 2D canvases, which WebKit draws with the graphics chip.
     A bug of that kind is known (bugs.webkit.org 231157: one path of 5,456 points crashed Safari 15; repaired since).
- The world stands still while the map is open.

## To do

1. **A map without 2D canvases.** Draw it with WebGL in the canvas and the context of the game, straight to the screen:
   - areas (water, green, blocks, houses ...) as triangles, streets as strips or instanced segments with round joins whose width is made in the vertex shader, so that every zoom step is sharp and costs the same;
     hatching and paper in the fragment shader. The data are web/data/map/map.bin (534 KB) and streets.bin (326 KB) from pipeline/pack_map.py; triangles can be made in a worker when the map opens for the first
     time, or in the pipeline (then the files may grow by about 300 KB, not more).
   - in play mode unpainted places look like pencil on paper (web/src/ui/unpainted.js): the state of the paint already lies in a texture of the game; read that.
   - text from one glyph texture made once from a small scratch canvas (a distance field, so that letters stay sharp at every size and angle), with the rules of map_labels.js for places, sizes, borders, symbols,
     tasks and the player. No 2D canvas larger than 256x256 at any time.
   - **while the map is open the game gives back its render targets** (about 45 MB at tier low, several times that at high) and makes them again when it closes, so opening the map lowers the memory.
     Look at how the renderer handles a new window size.
   - drawn only when something changes, not in a loop.
   - the look stays as it is: compare the old and the new map at five zoom steps, in free mode and in play mode, at 1366x1024 with a pixel ratio of 2 and on an upright phone. It may be better, not poorer.
   - everything that works today goes on working: dragging, pinching, wheel, keys, search list, tapping a place, travelling, legend, tasks, `tests/ui_map.test.mjs`, `tests/ui_pages.mjs`.
   - the small map (minimap.js) uses the same tiles. Draw it the same way if that is simple; otherwise limit its memory and write down how much it takes.
2. **The way back.** Whatever kills the picture, the player must be back at the same place by itself, within the time that loading takes: same mode, position, direction, hour, day, weather, running task (at least its
   beginning), with less memory than before.
   - Two kinds of accidents: the context is lost while the page lives, and the whole page is killed and loaded again by the browser (iPadOS does that; it may even be what the person saw). So the place has to be kept
     now and then, and a page that starts and finds that the last visit did not end by itself (no `pagehide`) goes back to it. An ordinary new visit starts with the title as today.
   - `settings.thrift` (0 normal, 1 less, 2 least; web/src/core/settings.js) is the agreed name for "less memory". You raise and store it after an accident; the owner `memory` gives it its meaning. Until the
     branches meet, use a stand-in. It is remembered for the device, and the settings page shows it in plain words with a way to set it back.
   - A guard against endless repetition: after the second accident within a few minutes stop at a page that says plainly what happened and offers to go on with the least memory.
   - The page runs in a frame on claude.ai. Find out in web/src/core/save.js and docs/INTERFACE.md what may be stored there; if storage is refused, a restart inside the same page (new canvas, new Game) is a way.
     Decide which is more robust and say why. Sound on iPads needs a touch first: it comes back with the first touch.
   - Test it with `WEBGL_lose_context` in Chromium and in WebKit: walking, flying, skating in a task, with the map open, during loading, with the page hidden.
3. A tap on a ticket of the title before the program has arrived: it seemed to be lost in WebKit (`#explore` clicked early, nothing happened). start.js says it is kept. Find out and repair.

## Tools

WebKit runs here: `$S/wk/wk.mjs` drives WebKitGTK MiniBrowser under Xvfb, `$S/wk/t1.mjs <outdir> --size 1024x700 --scale 0.4 --query tier=low` goes from the title through the walk to the map and prints the memory of the
processes at every step (about a minute). It draws in software and names itself "Apple GPU". The owner `memory` brings the driver into tools/; do not do that twice.
In Chromium `--touch` and a pixel ratio of 2 come close to the iPad: see tests/play_page.mjs and tests/ui_pages.mjs for how pages are driven.
Measure for the report: bytes of all canvases, textures and buffers before the map is opened, while it is open, and after; time from the tap to the finished map; main thread time of dragging.

Reports before you: round2_start.txt; docs/INTERFACE.md.
