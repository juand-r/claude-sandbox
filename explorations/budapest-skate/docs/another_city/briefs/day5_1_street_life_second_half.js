export const meta = {
  name: 'budapest-street-life-second-half',
  description: 'What still stands still: wires, roofs, shop names, moving trams and buses, cars and boats, people and birds; check of all street models',
  phases: [
    { title: 'Build', detail: 'seven builders, one for each part' },
    { title: 'Check and improve', detail: 'an independent critic looks, measures and repairs' },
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

const ROOT = '/home/user/claude-sandbox/explorations/budapest-skate'
const COMMON = `
You are one of a team that builds "Pamacs", a skating game in the browser set in a faithful, realistic Budapest: the whole inner city, Buda and Pest. The wish of the
person who ordered it: "exactly that [Dan Luu's 'Off the Page: skate through Vancouver'], but for Budapest. Realistic, the entire city, and fast." One skates through a photoreal city, up walls, along ledges, benches and railings,
over roofs, and can also walk and fly around in it at any hour and in any weather. The houses, the ground, the sky, the landmarks and the hero come from colleagues. You make a part of what fills the streets with life. We never copy code, texts, art or names of the other game.

Read first: docs/STREET.md (the brief for this team: files, formats, quality, budgets, rules), then docs/ENGINE.md, and docs/LANDMARK_KIT.md if you model with the kit. The data of the map are described in docs/sources/objects.md, docs/sources/ground.md, docs/sources/transit.md and docs/CONTRACT.md.

How to work
- Python: /home/user/budapest-raw/venv/bin/python , run from pipeline/. Data of the first stage: /home/user/budapest-build/ (never write into its top level; your own packed parts go to pack/<part>/).
- Temporary files go into your own new directory under /tmp/claude-0/s/116568036333/scratchpad/.
- State on 26 December, 04:50 UTC: the main line holds the whole game (city, houses, trees, fences, landmarks, skating, enemy, tasks, interface, sound). The models of 157 props and 77 vehicle bodies exist in web/data/props and web/data/vehicles (docs/VEHICLES.md, docs/STREET.md).
  The heights of the ground are being repaired and the lead packs the whole city again in the next two hours: read heights through pipeline/surface.py, keep nothing by hand. Name in your report the exact commands that the lead has to run for your data (all regions). If another part is not there yet, look at the main line again before you finish: git merge claude/gallant-galileo-egxsnh.
- Stop only programs that you started yourself, by process id, never by name.
- The machine has 4 cores and 16 GB of memory for about ten agents. A picture takes about a minute. One process of yours at a time, at most 2 threads and 2 GB; one browser at a time (tools/shot.mjs, model.mjs and facade.mjs wait for their turn; "Target crashed" or "Page crashed" means that the memory was full: wait a minute and try again).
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

The data of the game are not in git: they lie in ${ROOT}/web/data/ (the real, whole city; set DATA_DIR to it or to a test folder made with pipeline/near_test.py). Files of your own part may be written there; packed parts into /home/user/budapest-build/pack/<part>/ .
Edit only the files you own. If another file must change, keep it minimal and general and list it in core_changes.`


const PARTS = [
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
  { key: 'names', tree: true, own: 'web/src/world/names.js, pipeline/pack_names.py, web/data/names/, tests/names*.mjs',
    task: `Lettering in the streets: signs of about 20,000 real shops, cafes, pharmacies and theatres above their windows; about 25,000 street name plates; 74,000 house numbers; the names on stops where a kind of prop leaves a free board. Source: arrays shop, nameplate, street_name, address of BUILD/objects.pkl (docs/sources/objects.md) and the walls of the houses (pipeline/facade_table.py and docs/ENGINE.md for the wall format).
Letters: signed distance fields from free typefaces (SIL Open Font License; about six different characters: a plain grotesque, a condensed one, an elegant serif, a script for cafes, a heavy one, the narrow letters of street plates), one shared texture with all glyphs of Hungarian (including o and u with double acute), sharp at 1 m and quiet at 60 m. No logos of companies: a known name appears in plain lettering in a typeface of ours.
Signs are not only letters: light boxes, single letters standing off the wall (with shadow and a glow behind at night), painted boards, awnings with a name on the valance, small signs that stand out from the wall at right angles with a green cross for pharmacies. Choose by kind of shop and by chance. The size follows the width of the shop front; it must not hang across windows of the first floor.
Street name plates of Budapest: white enamel with a thin frame, the district as a Roman numeral above, the street name, the range of numbers; study photographs, there are two or three generations of them. House numbers: small enamel plates beside the door.
Two draws for everything near the camera, bytes: about 120 KB per region at most (words shared in one table for the city). Lit signs glow from dusk to about 23:00 (g.time; pharmacies longer).` },
  { key: 'wires', tree: true, own: 'web/src/world/wires.js, pipeline/pack_wires.py, tests/wires*.mjs',
    task: `Overhead wires. Source: BUILD/rails.pkl["overhead"] (docs/sources/transit.md: contact wires, carrying cables, arms, wires across the street, beams of portals; heights are above the rail) and, for lamps that hang over the street (kind lamp_wire in prop_kinds.py), wires from house wall to house wall through the lamp. Heights above the sea through pipeline/surface.py; near bridges the height of the deck.
Wires are 12 to 16 mm thick and must neither vanish nor flicker: draw them as camera-facing strips that are never thinner than about one pixel of the output, with the opacity reduced instead (the classic method for hair and wires), dark against the sky, a soft highlight from the sun; droppers between carrying cable and contact wire on railways; insulators as small beads near the masts; the contact wire hangs in straight pieces, the cross wires sag slightly.
They need to be right in the G-buffer and with temporal anti-aliasing (thin lines are hard: test with a moving camera). Arms and beams (kinds arm and beam) are steel tubes of 60 mm and need real geometry near the camera. Fade out at about 500 m. Few draws: one per region.
The trolleybus wires at crossings with switches and the web of tram wires at Szell Kalman ter, Blaha Lujza ter and Deak Ferenc ter are the places to look at. Contact wires and cross wires near the player go into g.edges as kind 'wire' (one can slide on them; g.edges exists only when the skating part is loaded).` },
  { key: 'attic', tree: true, own: 'pipeline/pack_attic.py, pipeline/props/attic.py, new kinds at the end of pipeline/prop_kinds.py, tests/attic*',
    task: `The life of the roofs: the chimneys, roof windows, aerials, dishes, ventilation pipes, air conditioners, lightning rods, lift houses that cover every roof of Budapest; seen from above and against the sky they decide whether the roofs look alive. pipeline/pack_attic.py writes part "attic" with array "pa" in exactly the format of "pp" (pack_props.py) and tiles; props.js draws them already. New kinds go at the END of KINDS in prop_kinds.py
(names beginning with roof_, file "attic"), models in pipeline/props/attic.py: brick chimneys in rows of 2, 4 and 6 flues with clay pots and a rendered or raw brick stack, small and large, metal flues, skylights, dormers only if the roofs do not have them already, aerials, dishes, ladders and walkways for the chimney sweep, air conditioners for back walls. Place them on the real roof surfaces (BUILD/roofs.pkl, docs/sources/buildings.md): stacks near the ridge and at fire walls, 1 for each 60 to 100 square metres of an old house.
One skates and flies over these roofs, so the stacks are solid and walkways give edges to slide on. Budget: at most 60 draws and 150,000 triangles in any view, far away only what is larger than two pixels. The file pipeline/props/attic.py is run in the main checkout's data folder: its models go to web/data/props; run pack_library.py there.` },
  { key: 'models', tree: false, own: 'pipeline/props/*.py except attic.py, pipeline/vehicles/*.py, web/data/props/, web/data/vehicles/',
    task: `The models of the 157 kinds of street furniture, parked cars and figures and of the 77 vehicle bodies. Seven colleagues made them; all were stopped in the middle of their work, so nobody has looked at the whole. Make contact sheets with tools/model.mjs (or a quicker way that you find) of every model at level 0 and 1, by day and night, and judge them against photographs from Budapest (/home/user/budapest-raw/ref/vehicles, ref/ and Wikimedia Commons).
First: is every kind of pipeline/prop_kinds.py there, exported from its present source, the right size, the right way round, standing on the ground, with a sensible level 2 and edges to slide on where one would expect them? Do the vehicles have what docs/VEHICLES.md promises (origin, guides of the bogies, couplings, wheels, lamps, doors, displays)? The colleagues who move the vehicles rely on it: repair this first and say in docs/VEHICLES.md what holds.
Then the ones that are seen most: yellow trams (Combino, CAF, T5C5, TW6000), blue buses, red trolleybuses, the parked cars, street lamps, traffic lights, tram stops, advertising columns, benches, bins, bicycles, cafe tables. What gives them away as cheap models? Repair the worst twenty. Missing kinds: make them simply. At the end run pack_library.py and look at six real streets.` },
]

phase('Build')
const where = (p) => (p.tree ? TREE(p.key) : MAIN)
const opts = (p, o) => (p.tree ? { ...o, isolation: 'worktree' } : o)
const results = await pipeline(PARTS,
  (p) => agent(`${COMMON}${where(p)}
Your part: ${p.key}. You own: ${p.own}.
${p.task}
Take about 90 minutes. Do the most visible things first; if time runs out, the last ones may stay simple, but nothing may be missing or broken. Commit whenever something works. Before you report, look at everything once more in real streets of different districts (pipeline/where.py finds places by name; tools/shot.mjs --list takes several places at once), by day, at night and once in the pencil look of the play mode.`,
    opts(p, { label: `build:${p.key}`, phase: 'Build', schema: REPORT })),
  (r, p) => r && agent(`${COMMON}${where(p)}
You did not build this part. First you are its critic: somebody who has lived in Budapest for decades, a demanding art director and an exact measurer in one person. Then you repair what you found. A colleague built the part "${p.key}" (they own: ${p.own}, now you do). Their task was:
${p.task}
Their report: ${JSON.stringify(r)}
Look at the work in the real city, in at least six places of different districts, near and far, by day, at dusk and at night, with your own pictures; put photographs of Budapest beside them. Check the numbers they report by measuring again (draws, triangles, bytes, milliseconds, sizes in metres). Check motion with sequences of pictures where things move. Try to break it: borders of regions, bridges, hills, narrow streets, the outer districts, low tier.
Write the list of faults for yourself, the most important first, then repair them in that order, about 60 minutes in all. ${p.tree ? 'At the end merge claude/gallant-galileo-egxsnh into your branch, run the tests that touch your files, commit, and give the hash.' : 'At the end export again what you changed and run pack_library.py.'} Report the final state in full (it replaces the first report), with the faults that remain.`,
    opts(p, { label: `improve:${p.key}`, phase: 'Check and improve', schema: REPORT })).then((f) => ({ part: p.key, built: r, final: f })),
)
return results.map((r, i) => r ?? { part: PARTS[i].key, failed: true })
