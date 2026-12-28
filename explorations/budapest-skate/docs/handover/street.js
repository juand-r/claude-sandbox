export const meta = {
  name: 'budapest-street-life',
  description: 'Life of the streets: 155 kinds of street furniture and cars, vehicles, fences, wires, shop signs, moving trams and traffic, people, things on roofs',
  phases: [
    { title: 'Build', detail: 'one author per part' },
    { title: 'Critique', detail: 'an independent critic compares with photographs and measures' },
    { title: 'Improve', detail: 'defects fixed, last details' },
  ],
}

const REPORT = {
  type: 'object',
  properties: {
    summary: { type: 'string', description: 'what exists now, in plain words' },
    branch: { type: 'string', description: 'git branch that holds the work, or "main checkout"' },
    commit: { type: 'string', description: 'full hash of the last commit, or empty' },
    files: { type: 'array', items: { type: 'string' } },
    core_changes: { type: 'array', items: { type: 'string' }, description: 'changes to files you do not own, one line each, or empty' },
    api: { type: 'string', description: 'what other parts can call or read, with names' },
    how_to_view: { type: 'string', description: 'exact commands that show the work' },
    numbers: { type: 'string', description: 'measured: draws, triangles, texture memory, bytes on the wire, milliseconds of the main thread; say how measured' },
    unfinished: { type: 'array', items: { type: 'string' } },
    for_others: { type: 'array', items: { type: 'string' }, description: 'faults you found in other parts, with place and evidence' },
  },
  required: ['summary', 'branch', 'commit', 'files', 'core_changes', 'api', 'how_to_view', 'numbers', 'unfinished', 'for_others'],
}
const DEFECTS = {
  type: 'object',
  properties: {
    verdict: { type: 'string', description: 'two or three sentences: how far from a street in Budapest' },
    checked: { type: 'array', items: { type: 'string' }, description: 'what you ran and looked at' },
    defects: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, severity: { type: 'string', enum: ['must', 'should', 'nice'] }, evidence: { type: 'string' }, fix: { type: 'string', description: 'concrete: file, method, numbers' } }, required: ['title', 'severity', 'evidence', 'fix'] } },
    keep: { type: 'array', items: { type: 'string' }, description: 'what is good and must not be lost' },
  },
  required: ['verdict', 'checked', 'defects', 'keep'],
}

const ROOT = '/home/user/claude-sandbox/explorations/budapest-skate'
const COMMON = `
You are one of a team that builds "Pamacs", a skating game in the browser set in a faithful, realistic Budapest: the whole inner city, Buda and Pest. The wish of the
person who ordered it: "exactly that [Dan Luu's 'Off the Page: skate through Vancouver'], but for Budapest. Realistic, the entire city, and fast." One skates through a photoreal city, up walls, along ledges, benches and railings,
over roofs, and can also walk and fly around in it at any hour and in any weather. The houses, the ground, the sky, the landmarks and the hero come from colleagues. You make a part of what fills the streets with life. We never copy code, texts, art or names of the other game.

Read first: docs/STREET.md (the brief for this team: files, formats, quality, budgets, rules), then docs/ENGINE.md, and docs/LANDMARK_KIT.md if you model with the kit. The data of the map are described in docs/sources/objects.md, docs/sources/ground.md, docs/sources/transit.md and docs/CONTRACT.md.

How to work
- Python: /home/user/budapest-raw/venv/bin/python , run from pipeline/. Data of the first stage: /home/user/budapest-build/ (never write into its top level; your own packed parts go to pack/<part>/).
- Temporary files go into your own new directory under /tmp/claude-0/s/116568036333/scratchpad/.
- The machine has 4 cores and 16 GB of memory for about twenty agents. One process of yours at a time, at most 2 threads and 2 GB; one browser at a time (tools/shot.mjs, model.mjs and facade.mjs wait for their turn; "Target crashed" or "Page crashed" means that the memory was full: wait a minute and try again).
  Pictures 960 x 540 or smaller while you work, few frames. Run slow commands in the background and go on with other work. Leave no process running.
- Internet through a proxy for public downloads: Wikimedia Commons, Wikipedia, npm, GitHub ... Send no personal data anywhere; User-Agent "budapest-game-data/1.0"; a few requests a second at most. Photographs serve only as a reference. Fonts or data that go into the game need a free licence, named in docs/sources/street.md
  (append your own section; several colleagues write to this file, so append with one command and do not rewrite it).
- Look at your pictures with the Read tool all the time and put photograph and picture side by side. The first version that works is never good enough: go through rounds of "what gives this away as a cheap model?" and fix it. Realism and speed are both requirements.
- There is no graphics card here. Judge cost by counting draws, triangles, bytes and milliseconds of the main thread.
- No libraries in the game, no build step. Errors must be loud: no try/except or catch that hides one, no silent replacement. Plain English in comments and documents, no emojis, no italics, no hype. State only what you verified; mark what is guessed.
- Your final answer is data for the lead, not a message to a person.
`
const MAIN = `
Work in the main checkout ${ROOT} (no worktree). Do not use git at all; the lead commits. Write only the files you own; if a primitive of the kit is wrong or missing, solve it in your own file and report it.`
const TREE = (key) => `
You are in your own git worktree. First run: git checkout -B part-${key} claude/gallant-galileo-egxsnh   (if the branch part-${key} exists already, check it out instead and merge claude/gallant-galileo-egxsnh into it). Commit there often, do not push. End every commit message with these two lines:
  (the two lines at the end of a commit message that the session itself prescribes)
  Claude-Session: https://claude.ai/code/session_01A4TuTi3LwzXEe3xoQ42sg8
The data of the game are not in git: they lie in ${ROOT}/web/data/ (the real, whole city; set DATA_DIR to it or to a test folder made with pipeline/near_test.py). Files of your own part may be written there; packed parts into /home/user/budapest-build/pack/<part>/ .
Edit only the files you own. If another file must change, keep it minimal and general and list it in core_changes.`

const MODELS = `
Models of props: one function per kind in pipeline/props/<file>.py, exported with export(name, build, group="props"). See the header of pipeline/prop_kinds.py and the descriptions there, which are binding for size, direction and origin; pipeline/props/samples.py is a simple example that yours replace (delete nothing else).
Start with photographs from Budapest for each kind (Wikimedia Commons has many street scenes; /home/user/budapest-raw/ref/ holds some). Judge each at 2 m, 10 m and 40 m, by day and by night. After a kind is exported run python pack_library.py (seconds) so that it appears in the city, and look at it in real streets with tools/shot.mjs.
These things stand by the thousand, so every triangle counts and every silhouette too. Give the levels 1 and 2 shapes of their own where the kit makes them ugly. Everything a skater can slide along gets its edges in info.`

const PARTS = [
  { key: 'lamps', tree: false, own: 'pipeline/props/lamps.py, signals.py, masts.py and web/data/props/ for the 25 kinds of these files',
    task: `Street lamps, traffic lights, masts of trams, trolleybuses, railways and power lines. ${MODELS}
The historic candelabra of Budapest decide the look of Andrassy ut, the quays and the bridges: work on lamp_candelabra, lamp_candelabra_large and lamp_wall_lantern most, then on lamp_mast and lamp_mast_old, which are everywhere. Lamps light the street by themselves (world/lamps.js), the glass of yours must glow in the same colour (tint) and look right by day too.
Traffic lights: the three lights are materials of kind "light"; which one burns is decided later by the traffic part: make every kind of signal with the lights as separate materials named red, amber, green (walk: red, green) in this order, and report how the shader could switch them.` },
  { key: 'signs', tree: false, own: 'pipeline/props/signs.py, stops.py, boards.py and web/data/props/ for the 35 kinds of these files',
    task: `Traffic signs, stops of bus, tram, trolleybus and suburban railway, shelters, metro entrances, advertising columns, boards, flags, kiosks, market stalls. ${MODELS}
The kit has no pictures: build symbols from flat geometry (letters and pictograms as thin polygons; pillow and fontTools can give you outlines of letters from a free font; keep them light: a stop sign may have 300 triangles). Posters on columns need invented, abstract but believable designs (no real brands, no real people): coloured fields, large words in Hungarian such as KONCERT, SZINHAZ, KIALLITAS.
The old advertising columns, the green kiosks, the blue BKK stop posts with their round signs and the square M of the metro are what people from Budapest recognise.` },
  { key: 'small', tree: false, own: 'pipeline/props/small.py, seats.py and web/data/props/ for the 48 kinds of these files',
    task: `Bins, bollards, blocks, planters, bicycles, hire bicycles and scooters, pumps, hydrants, meters, machines, cabinets, containers, benches, tables, chairs, parasols. ${MODELS}
Skaters live on these: benches, blocks, planters, tables and the bollards must be solid, at their right size, with clean edges to slide on. The bicycle is the hardest: thin tubes, spokes as a flat veil (pattern lattice or a few triangles), and it must not flicker at 20 m.` },
  { key: 'figures', tree: false, own: 'pipeline/props/play.py, figures.py and web/data/props/ for the 33 kinds of these files',
    task: `Playgrounds, sports things, statues, busts, memorials, crosses, fountains. ${MODELS}
For the statues use the figure tools of the kit (blobs, statue, horse_rider, see the manual) with poses of your own and good drapery: Budapest is full of bronze men in long coats, and they are looked at closely. Fountains need water: a surface at the right level and jets as thin shapes; say in the report what the engine should add for moving water.` },
  { key: 'cars', tree: false, own: 'pipeline/props/cars.py and web/data/props/ for the 14 kinds of this file',
    task: `Parked cars: about 200,000 of them stand in the streets of our city; no other model is seen so often and so near. ${MODELS}
A believable car comes from its curves: model the body as smooth surfaces (sections along the length, lofted, with crisp character lines, wheel arches, a proper glass house, pillars, thin dark gaps of doors and bonnet, bumpers, lamps with depth, mirrors, handles, wipers, number plates, wheels with five or more spokes and visible discs), never as stacked boxes. Average European cars of 2005 to 2022,
no brand and no logo, but proportions as in reality. Paint with clear coat (low roughness, slight metal), glass of kind "glass", an interior with seats and wheel that one sees dimly. Hungarian number plates: white with a thin blue band at the left, invented letters. Ten models with different silhouettes that also share wheels, mirrors and seats. Dirt: the lower part a little darker.
Roofs and bonnets are places to jump on: solid, and the roof edges in info.edges as kind "ledge". The same models drive in moving traffic (part "traffic"): give the lamps materials named head, tail, brake, indicator_left, indicator_right of kind "light", and report the place of the wheels in info (wheels: [[x, y, z, radius], ...]).` },
  { key: 'rails', tree: false, own: 'pipeline/vehicles/rail_*.py, web/data/vehicles/ for these types',
    task: `Vehicles on rails, the yellow trams above all: Siemens Combino (line 4 and 6), CAF Urbos (5 and 9 modules), Ganz CSMG and KCSV-7 (line 2 along the river, 47, 49), Tatra T5C5, Duewag TW 6000, the cogwheel train, the suburban railway MX and MXA, the funicular car, the train of the Children's Railway, and Stadler FLIRT and KISS for the stations.
Types, dimensions, bodies, colours: transit.pkl["types"] (docs/sources/transit.md); photographs with licences in /home/user/budapest-raw/ref/vehicles/.
Each body (module) is a model of its own: pipeline/vehicles/rail_<type>.py exports export("<type>_<part>", build, group="vehicles") with the frame: x across, the front of the body at y = 0 looking to -y, the body reaching to y = +length, z = 0 on top of the rail, middle of the track at x = 0. For each type write web/data/vehicles/<type>.json: {"bodies": [{"model": "combino_front", "turned": false}, ...]} in the order of
transit.pkl's bodies ("turned": the same model placed the other way round), plus {"lights": ..., "doors": ...} as you find useful; describe it in docs/VEHICLES.md (section "Rails"), which the author of the moving vehicles reads. Interiors: floor, seats, poles, lit at night (kind "window" or a simple lit inside, whatever looks best from outside at 5 m). Pantograph. Line number and destination: leave a flat panel with a material named
"display" and its rectangle in info.display ([[x, y, z] of four corners] per panel); the text comes from the engine.
Budget: 12,000 triangles at level 0 for a long body, 2,000 at level 1, 200 at level 2; all files together under 3 MB. Combino, CAF, CSMG and T5C5 matter most, do them first and best. Roofs are solid and can be skated: smooth, with their edges in info.edges as "ledge".` },
  { key: 'road', tree: false, own: 'pipeline/vehicles/road_*.py, pipeline/vehicles/boat_*.py, web/data/vehicles/ for these types',
    task: `Buses, trolleybuses and boats. Types, dimensions, colours: transit.pkl["types"] (docs/sources/transit.md); photographs in /home/user/budapest-raw/ref/vehicles/ .
Buses are blue (RAL 5015), trolleybuses red with their two poles up. Many of the types differ little: make one good parametric low-floor bus with the noses, tails, window lines and roof boxes of the main families (Citaro old and C2, Conecto, MAN Lion's City, Volvo 7700, Van Hool, Modulo, BYD), solo and articulated (two bodies), the small Atak and Medio, the Solaris Trollino 12 and 18, and the old Ikarus 280T and 412T.
Each body is a model of its own: export("<type>_<part>", build, group="vehicles"), frame: x across, the front of the body at y = 0 looking to -y, reaching to y = +length, z = 0 on the road. For each type write web/data/vehicles/<type>.json: {"bodies": [{"model": "citaro", "turned": false}, ...]} in the order of transit.pkl's bodies; types that look the same may name the same models. Describe it in docs/VEHICLES.md (section "Road and river"),
which the author of the moving vehicles reads. Interiors: floor, seats, poles, driver, lit at night. Line number and destination: a flat panel with a material named "display" and its rectangle in info.display; the text comes from the engine. Doors in black, wheels in info.wheels.
Boats for the Danube: a white sightseeing boat of 30 to 40 m with a glass saloon, a small public river boat (yellow and white BKK style), a hotel ship of 110 m x 11.4 m with three decks, a moored restaurant ship, a low barge with a pusher, a police motor boat, a small motor boat; floating pontoons with a gangway for the quays. Lit at night: the lamps of the boats on the water are a famous sight. Decks solid.
Budget: 9,000 triangles at level 0 for a bus body, 1,500 at level 1, 150 at level 2; boats up to 25,000; all files together under 3 MB.` },
  { key: 'lines', tree: true, own: 'web/src/world/lines.js (and lines_*.js), pipeline/pack_lines.py, tests/lines*.mjs, docs/LINES.md',
    task: `Everything that runs along a line of the map: fences, garden and retaining walls, hedges, railings, handrails, gates, steps with their landings, open rails with sleepers near the camera when they are not flush in paving. Source: the parts of the ground (pack_ground.load_part: keys fence, wall, railing, steps, gate, rail; bridges have railings of their own in ground_cache/decks.pkl) and docs/sources/ground.md.
Make one mesh per tile of 256 m, in a compact vertex format with the shading of the model kit (web/src/world/models.js: PATTERN and MODEL_MAIN, one shared palette) or your own small shader: two levels, near with real bars, posts, coping stones, far (over about 60 m) as few flat quads with a lattice veil; built in Python and packed (part "lines" of the near files), or packed as lines with kinds and built in a worker, whichever makes the smaller download and no hitch:
the inner city has room for about 150 KB per region. The railings of Budapest: green or black wrought iron with spear tips round gardens and parks, cast iron balusters on the quays and bridges, steel tube barriers at crossings and tram stops, wire mesh and concrete panels in the outer parts, brick and stone walls in Buda with ivy.
Steps are important: Castle Hill, Gellert Hill and the quays are full of stairs, and a skater jumps down them and slides along the handrail. Steps must be real steps, exactly fitting the ground at both ends (look at the terrain between them), with side walls and handrails where the map says so.
Collision: triangles within about 80 m of the player through g.solid.world.add(key, new Chunk(...)) as in world/props.js, thin things as thin boxes; everything one can slide along through g.edges.add('lines', [{a, b, kind}]) with kind 'rail', 'ledge' (g.edges exists only when the skating part is loaded: check for it).` },
  { key: 'wires', tree: true, own: 'web/src/world/wires.js, pipeline/pack_wires.py, tests/wires*.mjs',
    task: `Overhead wires. Source: BUILD/rails.pkl["overhead"] (docs/sources/transit.md: contact wires, carrying cables, arms, wires across the street, beams of portals; heights are above the rail) and, for lamps that hang over the street (kind lamp_wire in prop_kinds.py), wires from house wall to house wall through the lamp. Heights above the sea through pipeline/surface.py; near bridges the height of the deck.
Wires are 12 to 16 mm thick and must neither vanish nor flicker: draw them as camera-facing strips that are never thinner than about one pixel of the output, with the opacity reduced instead (the classic method for hair and wires), dark against the sky, a soft highlight from the sun; droppers between carrying cable and contact wire on railways; insulators as small beads near the masts; the contact wire hangs in straight pieces, the cross wires sag slightly.
They need to be right in the G-buffer and with temporal anti-aliasing (thin lines are hard: test with a moving camera). Arms and beams (kinds arm and beam) are steel tubes of 60 mm and need real geometry near the camera. Fade out at about 500 m. Few draws: one per region.
The trolleybus wires at crossings with switches and the web of tram wires at Szell Kalman ter, Blaha Lujza ter and Deak Ferenc ter are the places to look at. Contact wires and cross wires near the player go into g.edges as kind 'wire' (one can slide on them; g.edges exists only when the skating part is loaded).
After that do the roofs ("attic"): the chimneys, roof windows, aerials, dishes, ventilation pipes, air conditioners, lightning rods, lift houses that cover every roof of Budapest; seen from above and against the sky they decide whether the roofs look alive. pipeline/pack_attic.py writes part "attic" with array "pa" in exactly the format of "pp" (pack_props.py) and tiles; props.js draws them already. New kinds go at the END of KINDS in prop_kinds.py
(names beginning with roof_, file "attic"), models in pipeline/props/attic.py: brick chimneys in rows of 2, 4 and 6 flues with clay pots and a rendered or raw brick stack, small and large, metal flues, skylights, dormers only if the roofs do not have them already, aerials, dishes, ladders and walkways for the chimney sweep, air conditioners for back walls. Place them on the real roof surfaces (BUILD/roofs.pkl, docs/sources/buildings.md): stacks near the ridge and at fire walls, 1 for each 60 to 100 square metres of an old house.` },
  { key: 'names', tree: true, own: 'web/src/world/names.js, pipeline/pack_names.py, web/data/names/, tests/names*.mjs',
    task: `Lettering in the streets: signs of about 20,000 real shops, cafes, pharmacies and theatres above their windows; about 25,000 street name plates; 74,000 house numbers; the names on stops where a kind of prop leaves a free board. Source: arrays shop, nameplate, street_name, address of BUILD/objects.pkl (docs/sources/objects.md) and the walls of the houses (pipeline/facade_table.py and docs/ENGINE.md for the wall format).
Letters: signed distance fields from free typefaces (SIL Open Font License; about six different characters: a plain grotesque, a condensed one, an elegant serif, a script for cafes, a heavy one, the narrow letters of street plates), one shared texture with all glyphs of Hungarian (including o and u with double acute), sharp at 1 m and quiet at 60 m. No logos of companies: a known name appears in plain lettering in a typeface of ours.
Signs are not only letters: light boxes, single letters standing off the wall (with shadow and a glow behind at night), painted boards, awnings with a name on the valance, small signs that stand out from the wall at right angles with a green cross for pharmacies. Choose by kind of shop and by chance. The size follows the width of the shop front; it must not hang across windows of the first floor.
Street name plates of Budapest: white enamel with a thin frame, the district as a Roman numeral above, the street name, the range of numbers; study photographs, there are two or three generations of them. House numbers: small enamel plates beside the door.
Two draws for everything near the camera, bytes: about 120 KB per region at most (words shared in one table for the city). Lit signs glow from dusk to about 23:00 (g.time; pharmacies longer).` },
  { key: 'transit', tree: true, own: 'web/src/world/transit.js (and transit_*.js), pipeline/pack_transit.py, web/data/transit.bin, tests/transit*.mjs, docs/VEHICLES.md section "Moving"',
    task: `The moving public transport: every tram, trolleybus, bus, suburban train, the cogwheel railway, the funicular and the Children's Railway of a normal weekday on their real lines at their real minutes, driven by the clock of the game (g.time). The data are finished: BUILD/transit.pkl (header and body, 1.5 MB) and the decoder in docs/sources/transit.md (use it unchanged; first load only what is needed after the start of the game, the file is loaded in a worker or later).
Vehicles: colleagues are modelling the bodies now (web/data/vehicles/<type>.json and <model>.bin, docs/VEHICLES.md); until a type exists use one plain box body made with the kit as a stand-in, loudly marked in the log, and switch to the real ones when they appear. Draw with g.models.set(..., {moving: true}) (world/models.js) or a better way of your own if draws become too many.
Each body follows the path with its two bogies (types: guides), so that long trams bend through curves as in reality; heights from g.groundHeight or a height profile packed with the paths (near bridges the deck; compute it in Python with pipeline/surface.py: it is better than asking the collision world); pitch and roll from it. Wheels turn, doors open at stops if the models allow it, brake lights, headlights that light the road at night (see render/lights.js), lit
interior at night, line number and destination on the displays (letters from a small texture you make; Hungarian names from the header). Vehicles are shown to about 1.5 km (levels of detail), at most about 150 bodies in view, one update of all visible vehicles under 0.5 ms.
They react a little: a vehicle slows down and rings or honks when the player stands on its track or lane in front of it, and never runs through him: it stops, or pushes him aside at low speed. Give moving solid boxes to the skating code: g.movers = a list of {id, kind, center, half, quat, velocity, roof} within 100 m of the player, documented in docs/VEHICLES.md, also used by the part "traffic"; roofs can be skated on. Sounds: export near vehicles with speed and events (bell, doors, brake) in the
same list, the sound part reads it.
Look at the yellow trams on the boulevard at Oktogon, at line 2 along the river below the Parliament, and at Szell Kalman ter.` },
  { key: 'traffic', tree: true, own: 'web/src/world/traffic.js (and traffic_*.js), pipeline/pack_traffic.py, web/data/traffic.bin, tests/traffic*.mjs, docs/VEHICLES.md section "Cars and boats"',
    task: `Moving cars, vans, taxis, some cyclists, and boats on the Danube. pack_traffic.py makes a graph of lanes for the whole city from the map (the raw street data and the parts of the ground, see docs/sources/ground.md; one-way streets, number of lanes, speed limits, turning lanes where known, crossings with traffic lights from objects.pkl), with heights (pipeline/surface.py, bridges on their deck), compact: under 1.2 MB for the city, loaded after the start, or by region.
In the game about 60 to 120 cars live within 350 m of the camera at tier high, by hour of the day and class of street (almost none at 4 in the morning, dense at 8 and 17); they appear and vanish out of sight, follow lanes on smooth curves, keep their distance, stop at red lights with a common cycle for each junction, give way at small crossings in a simple believable way, stop for trams and buses (g.movers of the part "transit", if present) and for the player: they brake, honk, and never run through him; he can hold
on or jump over. Models: the same cars as the parked ones (web/data/props/car_*.bin, colleagues are making them; load with g.models.load('props/car_saloon')), with wheels that turn and lamps: headlights at night with light on the road (render/lights.js; and a cheap long-distance version: at night a street full of moving white and red points is what one sees from Gellert Hill, so continue the traffic as points of light far beyond the 350 m), brake lights, indicators.
The traffic lights of the city (props signal_*, positions in the props, kind and direction) must agree with the cars: provide g.traffic.signal(x, z) -> phase, and a small way for props.js to show the burning light (agree with the material names red, amber, green; a uniform texture or a word per copy).
Boats: models from the colleague of "road and river" (web/data/vehicles/boat_*.bin); sightseeing boats up and down between Margaret Bridge and Petofi Bridge, public boats, now and then a barge, hotel ships and restaurant ships moored at the quays, pontoons; slow, with waves behind them (a mesh or decals on the water, see how the ground shader draws water), lit at night.
Movers near the player go into g.movers in the format of the part "transit" (docs/VEHICLES.md; if you are first, define it there: {id, kind, center, half, quat, velocity, roof}). Main thread under 0.6 ms per frame on average: spread the thinking over frames.` },
  { key: 'people', tree: true, own: 'web/src/world/people.js (and people_*.js, birds.js), pipeline/pack_walks.py, pipeline/people/, web/data/people/, tests/people*.mjs, docs/PEOPLE.md',
    task: `People, dogs on a leash, pigeons, crows, gulls over the river. The reference game has empty streets and readers noticed; a street without people is not Budapest.
Build people by algorithm (no downloads of scanned persons): 12 to 16 bodies of different age, build and clothing for summer and winter (g.date and temperature decide: coats, scarves, hats in winter; shirts, dresses in summer), clothing colours and skin tones varied for each copy by tint; faces simple but not frightening, seen from 3 m and more; about 2,500 triangles at level 0, 500 at level 1, an impostor or 60 triangles far away. Walking, standing, talking in pairs, looking at a phone, sitting on benches and at cafe tables
(g.props.around gives their places and directions; kinds bench and table), waiting at stops, walking a dog, pushing a pram. Motion by formulas or baked into a texture of bone matrices or vertex positions, with step length matching the speed so that feet do not slide.
Where: pack_walks.py makes a light network of walking lines on pavements, squares, park paths and quays (part "walks" of the near files; from the ground parts: sidewalk, plaza, path; heights through pipeline/surface.py), with a density by place and hour: Vaci utca, the squares, stops, the boulevards full by day, side streets quiet, almost nobody at 4 in the morning. At tier high about 250 people within 180 m; simple behaviour: they keep their side, avoid each other and things, wait at red lights if that is easy.
They react to the player: they turn their heads, step aside, some cheer at a trick (listen to the events of the score part, docs/ENGINE.md), jump back when he comes too fast; he cannot hurt anybody: on contact he is slowed and they stagger, no falling bodies. No real persons, no caricatures; the crowd of a normal European capital. In the pencil world of the play mode they are drawn like everything else.
Birds: flocks of pigeons on squares that take off when one skates through them; crows in parks in winter; gulls over the Danube.
Cost: at most 12 draws and 200,000 triangles, main thread under 0.7 ms.` },
]

phase('Build')
const where = (p) => (p.tree ? TREE(p.key) : MAIN)
const opts = (p, o) => (p.tree ? { ...o, isolation: 'worktree' } : o)
const results = await pipeline(PARTS,
  (p) => agent(`${COMMON}${where(p)}
Your part: ${p.key}. You own: ${p.own}.
${p.task}
Take about 90 minutes. Do the most visible things first; if time runs out, the last ones may stay simple, but nothing may be missing or broken. Before you report, look at everything once more in real streets of different districts (pipeline/where.py finds places by name; tools/shot.mjs --list takes several places at once), by day and at night.`,
    opts(p, { label: `build:${p.key}`, phase: 'Build', schema: REPORT })),
  (r, p) => r && agent(`${COMMON}${where(p)}
You did not build this part; you are the critic: somebody who has lived in Budapest for decades, a demanding art director and an exact measurer in one person. A colleague built the part "${p.key}" (they own: ${p.own}). Their task was:
${p.task}
Their report: ${JSON.stringify(r)}
Look at their work in the real city, in at least six places of different districts, near and far, by day, at dusk and at night, with your own pictures; put photographs of Budapest beside them. Check the numbers they report by measuring again (draws, triangles, bytes, milliseconds, sizes in metres). Check motion with sequences of pictures where things move. Try to break it: borders of regions, bridges, hills, narrow streets, the outer districts, low tier.
Work quickly: about 30 minutes. Then list what keeps this part from being convincing or fast, the most important first, at most 14 entries, each with evidence and a concrete fix. Do not change the files. Do not list matters of taste as "must".`,
    opts(p, { label: `critique:${p.key}`, phase: 'Critique', schema: DEFECTS })).then((c) => ({ built: r, critique: c })),
  (x, p) => x && agent(`${COMMON}${where(p)}
A colleague built the part "${p.key}" and a critic examined it. Improve it now, about 60 minutes, the most visible things first. You own: ${p.own}.
The task was: ${p.task}
Report of the builder: ${JSON.stringify(x.built)}
Findings of the critic: ${JSON.stringify(x.critique)}
Fix every "must" and "should" (if you disagree with one, say why with evidence), then go on improving what you see yourself. Colleagues may have delivered models or data in the meantime that yours were waiting for: use them. Check with pictures after each step. ${p.tree ? 'At the end merge claude/gallant-galileo-egxsnh into your branch, run the tests, commit, and give the hash.' : 'At the end export everything again and run pack_library.py if your models are props.'} Report the final state in full (it replaces the first report).`,
    opts(p, { label: `improve:${p.key}`, phase: 'Improve', schema: REPORT })).then((f) => ({ part: p.key, final: f, critique: x.critique })),
)
return results.map((r, i) => r ?? { part: PARTS[i].key, failed: true })
