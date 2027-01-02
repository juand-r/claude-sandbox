# The interface

Plain DOM and CSS over the canvas, in `web/src/ui/`. This page says how it is built, how to look at it, and what is done.
What other parts may call or read stands in docs/ENGINE.md (row `g.ui`, "Loading and publishing").

## Character

A draughtsman's sketchbook. Four things from Budapest give the shapes, and each has one job:

| Shape | Where it comes from | Job |
|---|---|---|
| Enamel plate, white with a thin black line | street signs | names of districts and streets, a finished task |
| Ticket with numbers to punch | tram and bus tickets of the 1970s | the two choices at the start, the thirteen districts |
| Stop sign on a pole | tram stops | the mark in the world that shows where to go |
| Ruled lines that cross at the corners, a pencil ring, a wash | drawing on paper | pages, chosen things, the thing under the pointer |

Colours: the paper and the lead of the pencil world (`#f2efe9`, `#262a32`), Danube blue, roof red. Two fonts: "Pamacs Sign"
(from Voltaire) for names, numbers and headings, "Pamacs Hand" (from Klee One) for sentences. See docs/sources/ui.md.
Colours, fonts and safe areas are variables at the top of `web/index.html`; everything else is in `ui.css`.

The title is painted by eight cords, like the coat of the dog. It is a pencil drawing at first and fills with paint as
the game loads.

Rules for the screen while skating: every text stands on paper, so it is readable in front of any sky; nothing stands in the
middle; what does not change fades after some seconds; whoever stands still for 2.5 s gets everything back. Two exceptions: the sentence of the very first task
stays, and the count, the clock and the way of the rival stay when the sentence fades. No letter is smaller than 12 pixels. On a touch screen (`#ui.fingers`)
everything that can be pressed takes a finger on 44 x 44 pixels (`--hit` in `ui.css`).

With fingers nothing may depend on a word alone, and no text names a key:
- In front of "left thumb" and "right thumb" stands a small picture of a tablet: a dot where the thumb lies, arrows for the ways it moves (`thumb` in `ui/hints.js`).
- Until the stick has been used twice, a faint one lies in the lower left corner and pushes itself forward every 3.4 s (`.rest` in `ui/touch.js`). The real stick still appears wherever the left thumb lands.
- In the free walk the bar with hour and weather lies between the stick and the round buttons, and the hints lie above it. Where there is no room for that (upright tablet, phone) the bar is folded into the tag with the hour.
- **Walk** in the air flies down to the nearest street, walks on from there and never ends on a roof or in the Danube (`game/explore.js`).

## Files

| File | What it does |
|---|---|
| `index.html` | title, tickets, their styles; readable before any script has arrived |
| `ui/ui.js` | which screen is open, keys, gamepad, focus; `say`, `travel`, `open` |
| `ui/start.js`, `title_view.js` | true share of the loading, remembered click, flight over the Danube behind the title |
| `ui/hud.js`, `minimap.js`, `hints.js`, `aim.js` | everything on the screen while skating |
| `ui/map_page.js`, `map_data.js` | the large map: its page, what it knows, its search |
| `ui/map_plate.js`, `map_shapes.js` | its drawing with the graphics chip; areas cut into triangles and lines into pieces |
| `ui/map_labels.js`, `map_glyphs.js` | its names and signs: which, where, how large; letters as fields of distances |
| `ui/map_look.js` | its colours, widths and steps, for the large and the small map |
| `ui/map_draw.js`, `unpainted.js` | the drawing of the small map |
| `ui/explore_bar.js`, `day.js`, `places.js`, `photo.js` | hour, day, weather, places to see, photo mode |
| `ui/menu.js`, `credits.js`, `keys.js`, `focus.js` | menu, settings, help, credits |
| `ui/about.js` | "About this device", a closed line at the end of the settings: what the game found out about the machine it runs on |
| `ui/touch.js` | stick, buttons, swipes |
| `ui/travel.js` | brings somebody to another place and hides the change until the houses are there |
| `ui/trouble.js` | slips of paper and pages when something fails |
| `core/visit.js` | where the player is, written down every 3 seconds; how the last visit ended; the way back after an accident |
| `core/net.js` | loads files, asks again after 0.5, 1.5 and 4 s |
| `core/settings.js` | choices, their limits, kept with `g.save` |
| `ui/demo.html`, `demo.js` | the interface alone, with a stand-in for the game (not part of the release) |

Data: `web/data/ui` (`pipeline/pack_ui.py`), `web/data/map` (`pipeline/pack_map.py`, sources in docs/sources/map.md).

## Look at it

    node tools/serve.mjs 8080                            then http://localhost:8080/src/ui/demo.html?scene=combo
    node tests/ui_pages.mjs --scenes map,pause --sizes 1280x720,390x844 --out /tmp/ui
    node tests/ui_pages.mjs --sizes 390x844,844x390 --quick --out /tmp/ui          the same on a phone, also what a finger must hit
    node tests/ui_pages.mjs --sizes 1366x1024,1024x1366 --out /tmp/ui              a tablet with fingers: only the scenes `touch...`
    node tests/play_page.mjs plan.mjs /tmp/play --survey  the same complaints from the real game while somebody plays (docs/GAME.md)
    node tests/ui_start.mjs --out /tmp/way               a player's way through the real game, a picture at every step
    node tests/ui_cost.mjs                               milliseconds of the interface in a frame
    node tests/visit_page.mjs --out /tmp/back            takes the picture away in ten moments and looks where the player is afterwards
    node --test tests/ui_logic.test.mjs tests/ui_map.test.mjs tests/map_shapes.test.mjs tests/visit.test.mjs
    node tools/shot.mjs picture.png --query ui=1         the interface over the real city

`ui_pages.mjs` takes a picture of every scene and complains about text that is cut off, blocks that lie on each other, letters under 12 pixels,
things to press that take a finger on less than 44 pixels, and contrast below 4.5 to 1. All but the contrast is `tests/ui_survey.mjs`. It ends with an error when there is a complaint. The contrast is measured against a second picture
without texts, so it counts what is really behind a letter. `--media forced`, `contrast` or `calm` asks for the pages as a
system with forced colours, more contrast or less motion wants them, `--text 1.6` for the largest letters of the settings.
The names of the scenes are the keys of `SCENES` in `demo.js`.

## Decisions that are not obvious

- **Loading.** The share is true: 4 % for the program, up to 55 % for the parts that report in `Game.init`, the rest for the regions
  around the title view and around the start of the skating. A ticket that is clicked early is punched and remembered. Until `start.js` has arrived a few
  lines inside `index.html` do that: a module and its imports are run only when all of them are there, and a click before that was lost.
- **The large map uses the canvas and the graphics context of the game.** Up to version 5 it was drawn on canvases of its own, one of 4.2 megapixels and up to 64 tiles of one megabyte: 61 MB more when it
  opened, 145 MB after some dragging, kept until the page was closed, all on top of the city. Now `renderer.lend(W, H)` first gives back everything of the city that follows the size of the window (49 MB at tier low),
  and stops drawing the city; `takeBack()` makes it again. The canvas may take what the city has given back, less the shapes of the map and 10 MB to spare, and counted three times, because browsers keep up to three copies of a canvas:
  3.8 megapixels at tier low on a large tablet, more at the higher tiers. It grows only when the first map is complete, because the chip lets go of textures a few pictures later than it is told to. So the memory falls when the map opens.
  The shapes of the whole city are 9 MB of triangles and pieces of lines. They are made from `map.bin` when the map opens, in slices of 9 ms for each picture and the visible ones first, and freed when it closes.
  Every step of zoom costs the same. A picture is drawn only when something has changed: a move, a new shape, the pointer over a name.
- **Names on the map** come from one texture of 1024 x 640 bytes that holds the distance to the outline of each letter. A letter is drawn once on a scratch canvas of 128 x 128 when it is needed for the first time. The rules which name
  stands where are the old ones.
- **The small map** still has 2D canvases: 14 tiles of 256 x 256, 3.7 MB at most, because it is a round window in the page and not a part of the picture. The large map draws nothing on it.
- **The way back.** `core/visit.js` writes the place (mode, position, direction, hour, day, weather, task and step) into the storage of the browser every 3 seconds, when the page is hidden and when it is left. A page that starts and finds a note
  without a good-bye goes back to that place by itself, with one step less memory (`thrift` in `core/settings.js`). A page that sees the loss itself says so, writes the note and starts again after 1.5 seconds.
  The second accident within 5 minutes stops at a page that asks. No accident is: a page that was hidden when the browser put it away or took its picture, or that somebody has looked at again for less than 5 seconds (it comes back within 3 hours, and the memory stays as it was), and a page beside another one that lives.
  Both kinds of accidents end with a new page and not with a new game inside the old one: a page that was killed starts anew anyway, so this way has to exist; and only a new page gives back all heaps, workers and the context at the moment when memory is short.
  Where storage is refused `window.name` carries the note, which survives a reload. A note that cannot be read back never leads to a restart by itself, because nobody would count how often that happens.
  The paint is stored when Pamacs rests, when a menu or the map opens and when the page sees the loss. A page that is killed in the middle of a ride loses what was painted since then.
- **Narrow windows.** The layout does not ask for pixels but counts how many letters fit (`room()` in `dom.js` sets the classes `narrow`,
  `upright`, `tall`, `slim`, `flat`, `tight`), because the player and the browser choose the size of the letters. A name sign measures itself and takes the
  place of the task when it does not fit beside it. Only the title uses media queries: it is there before the script.
- **Changing the place.** `travel.js` covers the picture with a sheet of paper (or leaves the map open), puts the player there, waits for the
  regions within 330 m and for `g.skate.waiting`, at most 3 s longer for parts that say `done === false`, then for 14 frames, and opens the paper.
  A page asked for meanwhile opens afterwards, because a page stops the world and with it the loading.
- **The world stands still** behind every page except the bar of the free walk, where one wants to see the light move. The engine then
  draws 24 more frames until the picture is sharp and stops; only parts with `awake` are updated.
- **Esc** frees the mouse and never reaches the page, so a lost pointer lock opens the menu. So do another tab and another window in front (`blur`).
- **Places to see.** The 29 viewpoints in `places.js` were chosen by hand on the map. A script then took the height of the ground or
  of the water from the terrain, computed the direction to the sight, and checked against the outlines and heights of all buildings that no
  camera stands inside a house and that nothing higher stands in the line of view (apart from the last 60 m, which is the sight itself).
  Trees were not checked, and the views have not been seen on the real city yet.
- **Photo.** Some hosts forbid downloads and do not say so. The picture is therefore shown as a print first, with the button and a note
  how to save it with the browser's own menu. On claude.ai the button works only when the page is published with the capability `downloads`
  (`window.claude.use('downloads')`); without it the button is hidden there and the note stays.
- **Megabytes.** `core/net.js` counts what arrives. Where the server does not say the size (claude.ai does not for JSON), the content is counted.
  The number "about 8 MB" is `FIRST_LOAD` in `start.js` and stands in `index.html` too, so that it can be read before the script runs. It is what
  arrives until the title can be left, measured with `node tools/loading.mjs --rate 1` (7.6 MB on 26 December, of which 0.9 MB are the program, which the page does not count).
- **Keys** are named as they are printed on the keyboard in use, where the browser tells (`navigator.keyboard`), with the signs of a
  PlayStation pad when one is connected, and with the words on the buttons for touch.

## State on 23 December 2026

- [x] Title with two tickets, true share of the loading, a click before the end is kept, slow flight over the drawn city behind it
- [x] While skating: small map, task, mark in the world, combo, points, pot of paint, signs of districts and streets, spoken lines, keys of the first minutes
- [x] Town map with search, journeys, tasks and the painted part of the city, drawn by the graphics chip
- [x] Free walk: hour, day, weather, now in Budapest, 29 places to see, photo mode, everything hidden with one key
- [x] Menu, settings, help, credits, starting again
- [x] Mouse, keyboard, gamepad, touch; less motion, more contrast, forced colours; letters from 85 to 160 %
- [x] Pages and slips for no WebGL2, a lost graphics chip, missing files, refused storage, mouse, sound and full screen
- [x] Back to the same place by itself after the browser has taken the picture or the page away
- [ ] The flight behind the title and the 29 views have not been seen on the real city
- [x] `FIRST_LOAD` is measured with all parts and the whole city (`tools/loading.mjs`); measure it again after each packing that changes `far.bin` or the regions

| Measured | Value | How |
|---|---|---|
| First paint of the title | 0.49 to 0.94 s | `ui_start.mjs`, four runs on a test machine with about 75 programs for 4 cores |
| Own code | 295 KB, about 94 KB compressed | 29 scripts, `net.js`, `visit.js`, `ui.css`, `index.html` |
| Fonts and drawings | 93 KB | `web/data/ui` |
| Map of the whole city | 0.34 MB with the title (names, small map), 0.56 MB when the large map opens | `web/data/map` |
| Memory and the large map | 229 to 232 MB before it opens, 184 to 187 MB while it is open, 190 to 193 MB after it was moved, 230 to 232 MB when it is closed again; three times one after the other | textures and buffers, WebKit, tier low as a tablet, 1366 x 1024 with two pixels for each point; more states in docs/ENGINE.md, "What the memory holds" |
| Work for the large map | 0.6 s of the page's thread from the tap to the whole map, in slices; 13 to 15 ms for each move of a finger, of which 2 to 9 ms are the drawing | the same run, software renderer on a busy machine |
