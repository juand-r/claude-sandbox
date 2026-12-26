# Pamacs: plan

Started 22 December 2026, 23:13 UTC, with 24 hours. Paused after 8 hours to save tokens; continued on 26 December without a new limit. Where it stands: docs/HANDOVER.md.

## What was asked

"Do exactly that, but for Budapest": the model is Dan Luu's "Off the Page: skate through Vancouver"
(https://danluu.com/game/vancouver/). The request adds three requirements:

1. It should be realistic.
2. It should cover the entire city, Buda and Pest, but not the suburbs.
3. It should be fast.

## What "that" is

A browser game with two modes that share one city.

- **Play**: an inline-skating trick game. The real city is a pencil drawing. Tricks paint it into a
  photorealistic city. Enemies turn painted places back into pencil.
- **Explore**: walk and fly anywhere, at any hour, in any weather.

We copy the idea, not the code, art, character or name. Everything here is written from scratch, and the
README credits the original.

## Our version

- **Hero**: Pamacs, a puli on inline skates. A puli is a Hungarian herding dog whose coat grows in cords, so
  it looks like a mop. "Pamacs" means tuft or brush and is a common dog's name. The cords are the brush that
  paints the city, and they swing with every trick. Comic shading with ink outlines on a realistic city.
- **Enemy**: the Meszelő, a whitewasher's brush as tall as a house. It walks along the house fronts and leaves
  them white with only the lines showing. Tricks near it splash it with colour, and when it is full of colour it
  changes sides and paints for the player for a while. (The first idea was an eraser. The reference game's first
  enemy is an eraser too, so that idea was dropped; see docs/reference.md, section 8.5.)
- **Aim**: thirteen districts with three tasks each. A finished district turns real as a whole, in one wave that runs
  from the last task to the border of the district. After the thirteenth, evening falls, the lights along the river
  go on, and one last run leads down from Gellért Hill. The small map shows the state of the whole all the time.
- **Weight**: hills, ground and falls matter. The target values are in docs/reference.md, section 8.3. Pamacs can
  spread his cords in a long fall and glide down at about 13 m/s.
- **City**: today's districts I-III and V-XIV. This is close to Budapest before 1950, when the ring of towns
  around it was merged in. It is 228 km2 with about 98,000 buildings in OpenStreetMap. (The reference has a
  little over 6,000 buildings.) The outer districts are drawn as a simple backdrop so that the horizon is right.

## Main technical decisions

| Decision | Reason |
|---|---|
| Own WebGL2 rasteriser, no ray tracer and no library | "Fast" is a requirement. The reference's author says his ray tracer runs poorly without a good GPU. WebGL2 runs in every current browser. |
| Deferred shading with temporal upscaling and dynamic resolution | The cost per pixel is bounded, and the game can hold its frame rate on weak machines. |
| Expensive light baked offline (sky visibility, ambient occlusion) | Gives the soft light in narrow streets that ray tracing gives, for one texture read. |
| Facades drawn by a shader that traces the view ray into window recesses and rooms | Depth and rooms behind every window of 98,000 buildings without storing geometry. |
| Real geometry near the camera only (cornices, balconies, chimneys), made in a worker | Silhouettes are right where they can be seen. |
| All data built offline by Python scripts from open data | Reproducible, and nothing depends on a server or an API key. |
| Plain ES modules, no build step | The page can be opened from any static host. |

There is no GPU in the machine this is built on. Pictures are checked with a software renderer. Speed on real
hardware can only be estimated from counted work (triangles, draw calls, shader cost) and from comparison with
the reference on the same software renderer. This limit must be stated wherever speed is reported.

## Phases

- [x] 0. Scouting, decisions, contract (docs/CONTRACT.md)
- [x] 1. City data: terrain, buildings with heights and roofs, ground, trees and furniture, transit,
      landmarks research, facade research, materials. In parallel: engine core.
- [x] 2. Packing: regions, tiles, far city. First picture of the whole city.
- [x] 3. Content and systems in parallel (trams, buses and people are in review): facades, roofs, ground, vegetation, water, sky and weather, night,
      landmarks, traffic, character, physics and tricks, enemies and painting, pencil renderer, interface, sound.
- [ ] 4. Speed (first load down from 30 to 12 MB, whole game from 304 to 214 MiB): budgets, dynamic resolution, memory, loading.
- [ ] 5. Critique rounds: look at pictures beside photographs, fix the worst thing, repeat.
- [ ] 6. Tests, documentation, publication, commit.

## What must be true at the end

- The game starts from a link and from `node tools/serve.mjs`, with no console errors.
- Every one of the 13 districts can be reached and skated.
- The known landmarks are recognisable without a label.
- The frame budget in docs/ENGINE.md is met at every test viewpoint.
- Everything drawn from outside data is credited, with its licence.
