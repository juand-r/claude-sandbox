# Work log of the page

Newest entries at the bottom. The structure and how to build are in README.md.

## Plan

- [ ] Stand-in data: cells, memory templates, placement, routing, program, activity
- [ ] Data module (formats 7.1, 7.2, 7.3, 7.7) with tile index for drawing and picking
- [ ] Camera: wheel, pinch, drag, inertia, flights (van Wijk and Nuij 2003)
- [ ] Renderer: linear light, layers with focus, memory arrays from templates and textures
- [ ] Labels: regions, function names, source, assembly, gates with symbols, wires
- [ ] Time: rate from zoom, override, pause, step, slow motion as timed events
- [ ] Inspector: picking, plain sentences, net highlight
- [ ] Controls, touch buttons, sound, panels for later features, dive
- [ ] Bundle into one file
- [ ] Tests: camera, picking, page load; screenshots at ten places, two sizes
- [ ] Real engines instead of the stand-ins as they appear

## Decisions

- Two typefaces: National Park (lettering cut with a router, like engraved
  instrument plates) for names and sentences, JetBrains Mono for code and numbers.
  Routed Gothic was tried first; its digit 1 is a plain stroke and "17" reads as "I7".
- Flight formulas are equation (9) of van Wijk and Nuij, "Smooth and efficient
  zooming and panning", IEEE InfoVis 2003 (read from the PDF on the author's site).
