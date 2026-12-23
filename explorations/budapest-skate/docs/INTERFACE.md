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

Colours: the paper and the lead of the pencil world (`#f2efe9`, `#262a32`), Danube blue, roof red. Two fonts: *Pamacs Sign*
(from Voltaire) for names, numbers and headings, *Pamacs Hand* (from Klee One) for sentences. See docs/sources/ui.md.
Colours, fonts and safe areas are variables at the top of `web/index.html`; everything else is in `ui.css`.

The title is painted by eight cords, like the coat of the dog. It is a pencil drawing at first and fills with paint as
the game loads.

Rules for the screen while skating: every text stands on paper, so it is readable in front of any sky; nothing stands in the
middle; what does not change fades after 7 s; whoever stands still for 2.5 s gets everything back.

## Files

| File | What it does |
|---|---|
| `index.html` | title, tickets, their styles; readable before any script has arrived |
| `ui/ui.js` | which screen is open, keys, gamepad, focus; `say`, `travel`, `open` |
| `ui/start.js`, `title_view.js` | true share of the loading, remembered click, flight over the Danube behind the title |
| `ui/hud.js`, `minimap.js`, `hints.js`, `aim.js` | everything on the screen while skating |
| `ui/map_page.js`, `map_data.js`, `map_draw.js`, `map_labels.js`, `unpainted.js` | the large map, its search, its drawing |
| `ui/explore_bar.js`, `day.js`, `places.js`, `photo.js` | hour, day, weather, places to see, photo mode |
| `ui/menu.js`, `credits.js`, `keys.js`, `focus.js` | menu, settings, help, credits |
| `ui/touch.js` | stick, buttons, swipes |
| `ui/travel.js` | brings somebody to another place and hides the change until the houses are there |
| `ui/trouble.js` | slips of paper and pages when something fails |
| `core/net.js` | loads files, asks again after 0.5, 1.5 and 4 s |
| `core/settings.js` | choices, their limits, kept with `g.save` |
| `ui/demo.html`, `demo.js` | the interface alone, with a stand-in for the game (not part of the release) |

Data: `web/data/ui` (`pipeline/pack_ui.py`), `web/data/map` (`pipeline/pack_map.py`, sources in docs/sources/map.md).

## Look at it

    node tools/serve.mjs 8080      then http://localhost:8080/src/ui/demo.html?scene=combo
    node tests/ui_pages.mjs --scenes map,pause --sizes 1280x720,390x844 --out /tmp/ui
    node --test tests/ui_logic.test.mjs tests/ui_map.test.mjs
    node tools/shot.mjs picture.png --query ui=1        the interface over the real city

`ui_pages.mjs` takes a picture of every scene and complains about text that is cut off, blocks that lie on each other, and
contrast below 4.5 to 1. The contrast is measured against a second picture without texts, so it counts what is really behind a
letter. The names of the scenes are the keys of `SCENES` in `demo.js`.

