# The interface

Plain DOM and CSS over the canvas, in `web/src/ui/`. This page says how it is built, what it needs from the other parts, and
what is done.

## Character

A draughtsman's sketchbook. Four things from Budapest give the shapes, and each has one job:

| Shape | Where it comes from | Job |
|---|---|---|
| Enamel plate, white with a thin black line | street signs | names of districts and streets |
| Ticket with nine numbers to punch | tram and bus tickets of the 1970s | the two choices at the start, the thirteen districts |
| Stop sign on a pole | tram stops | the mark in the world that shows where to go |
| Ruled lines that cross at the corners, a pencil ring, a wash | drawing on paper | pages, chosen things, the thing under the pointer |

Colours: the paper and the lead of the pencil world (`#f2efe9`, `#262a32`), Danube blue, roof red. Two fonts: *Pamacs Sign*
(from Voltaire) for names, numbers and headings, *Pamacs Hand* (from Klee One) for sentences. See docs/sources/ui.md.

The title is painted by eight cords, like the coat of the dog. It is a pencil drawing at first and fills with paint as
the game loads.

## Plan

- [ ] Materials: fonts, lines, washes, paper, title (`pipeline/pack_ui.py`)
- [ ] Town map (`pipeline/pack_map.py`)
- [ ] Start page, loading with true share, remembered click
- [ ] Loop: modes, pause, travel, settings; files with retries
- [ ] Skating: task, step, mark, combo, points, pot, small map, count, keys, signs, spoken lines
- [ ] Map with search and travel
- [ ] Explore: hour, day, weather, now in Budapest, walk or fly, places, photo mode
- [ ] Menu, settings, keys, help, credits, start again
- [ ] Touch
- [ ] Failures
- [ ] Pictures of every screen at four sizes, checks for overlap, clipping and contrast
- [ ] On the real city: views of the places, title view, cost per frame
