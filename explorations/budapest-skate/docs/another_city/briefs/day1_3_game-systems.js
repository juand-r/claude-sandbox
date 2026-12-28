export const meta = {
  name: 'budapest-game-systems',
  description: 'Build the game itself: skating physics and camera, rules and missions, the enemy, the interface',
  phases: [
    { title: 'Build', detail: 'one agent per part, in its own worktree' },
    { title: 'Critique', detail: 'an independent critic plays and breaks the part and lists defects' },
    { title: 'Improve', detail: 'defects fixed, main branch merged in' },
  ],
}

const REPORT = {
  type: 'object',
  properties: {
    summary: { type: 'string', description: 'what exists now, in plain words' },
    branch: { type: 'string', description: 'git branch that holds the work' },
    commit: { type: 'string', description: 'full hash of the last commit' },
    files: { type: 'array', items: { type: 'string' } },
    core_changes: { type: 'array', items: { type: 'string' }, description: 'changes to files you do not own, one line each, or empty' },
    api: { type: 'string', description: 'what other parts can call or read, with names' },
    how_to_view: { type: 'string', description: 'exact commands that show or test the work' },
    numbers: { type: 'string', description: 'measured values that matter for this part; say how measured' },
    unfinished: { type: 'array', items: { type: 'string' } },
    problems: { type: 'array', items: { type: 'string' } },
    advice: { type: 'string' },
  },
  required: ['summary', 'branch', 'commit', 'files', 'core_changes', 'api', 'how_to_view', 'numbers', 'unfinished', 'problems', 'advice'],
}
const DEFECTS = {
  type: 'object',
  properties: {
    verdict: { type: 'string', description: 'two or three sentences: how far from the goal, honestly' },
    checked: { type: 'array', items: { type: 'string' }, description: 'what you ran and looked at' },
    defects: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, severity: { type: 'string', enum: ['must', 'should', 'nice'] }, evidence: { type: 'string' }, fix: { type: 'string', description: 'concrete advice: file, method, numbers' } }, required: ['title', 'severity', 'evidence', 'fix'] } },
    keep: { type: 'array', items: { type: 'string' }, description: 'what is good and must not be lost' },
  },
  required: ['verdict', 'checked', 'defects', 'keep'],
}

const COMMON = `
You are one of a team that builds "Pamacs", a skating game in the browser set in a faithful, realistic Budapest: the whole inner city, Buda and Pest. The wish of the
person who ordered it: "exactly that [Dan Luu's 'Off the Page: skate through Vancouver'], but for Budapest. Realistic, the entire city, and fast." In that game one skates
through a photoreal city that starts as a pencil drawing; tricks make it real, enemies turn it back to pencil, and there is a mode to explore the city at any day, hour and weather.
We take the idea and credit it; we never copy its code, texts, art or names. Our hero is Pamacs, a puli dog on inline skates whose cords paint the city; the enemy is the Meszelo, a whitewasher's brush as tall as a house.

Read first, in your checkout under explorations/budapest-skate/: docs/PLAN.md (the design), docs/ENGINE.md (how the engine works, rules for features, the messages, and the table "Parts of the game and what they offer each other": this is the agreement between
you and your colleagues), docs/CONTRACT.md (data formats), docs/reference.md (a careful study of the reference game with measured numbers, in section 8 what ours should do better, in section 10 what ours must keep away from), and the existing code in web/src (it is short).

At the same time colleagues build, in other branches: skating physics and camera (skate), rules, points, districts and missions (rules), the enemy (enemy), the interface (interface), and already for an hour: the hero's model (pamacs), the pencil world and the paint map (pencil),
sound, sky and weather, trees. You do not see their code until it is merged; write against the agreement in docs/ENGINE.md. For your own tests use small stand-ins that keep to the agreement and live in your tests, never in the game.

How to work
- You are in your own git worktree. Work and commit there, often. Do not push, do not touch the main checkout except to write data files of your feature into
  /home/user/claude-sandbox/explorations/budapest-skate/web/data/<feature>/ (not in git, shared). End every commit message with these two lines:
  (the two lines at the end of a commit message that the session itself prescribes)
  Claude-Session: https://claude.ai/code/session_01A4TuTi3LwzXEe3xoQ42sg8
- Edit only the files you own (listed below) plus one line in web/src/features.js. If another file must change, keep it minimal, general and documented, and list it in core_changes.
- The machine has 4 cores and 16 GB for about twenty agents, and only two browsers may run at once. So test everything that can be tested without a picture in Node (node --test): fast, exact and repeatable. Take pictures of the city only with tools/shot.mjs (it queues); small sizes and few
  frames while you work. At most 1 thread and 1.5 GB for scripts. Leave no process running. Commands that take long: run them in the background and go on with other work; make checks finish within about a minute. Temporary files go into your own new directory under /tmp/claude-0/s/116568036333/scratchpad/.
- City data: a stand-in of four regions is served now (x 0..2048, z -2048..0). The real city (278 regions) is being packed during the next hours into web/data/city of the main checkout; it will replace the stand-in under your feet. Look again from time to time, and test on the real one as soon as it is there.
- Python: /home/user/budapest-raw/venv/bin/python (numpy, scipy, shapely, pillow, opencv, osmium...). Raw map data: /home/user/budapest-raw/ (OpenStreetMap extract bp.osm.pbf, districts.pkl), read only. Internet is available through a proxy for public downloads; send no personal data anywhere, User-Agent "budapest-game-data/1.0".
  Only licences that allow reuse; every source goes into docs/sources/<topic>.md with address, licence, author and date.
- No libraries in the game, no build step. Errors must be loud: no silent fallbacks, no swallowed exceptions.
- The first version that works is never good enough: go through several rounds of "what is dull, unclear, wrong or cheap here?" and fix it. Speed is a requirement: everything of the game logic together may take 1.5 ms per frame on a laptop.
- Texts in the game are English, short, dry and friendly, with Hungarian names of places written correctly with accents. No emojis, no hype, no italics.
- Write plain English in comments and documents, say why and not what. State only what you verified. Say what is unfinished.
- Your final answer is data for the lead, not a message to a person.
`

const PARTS = [
  {
    key: 'skate',
    own: 'new web/src/game/skate.js, web/src/game/tricks.js, web/src/game/chase.js, web/src/world/edges.js, web/src/world/edges_*.js, tests/skate*.test.mjs, tests/edges*.test.mjs, docs/SKATING.md (short); you may extend web/src/world/collide.js, web/src/world/solid.js and web/src/core/input.js if you need more from them (keep what exists working)',
    task: `
Your part: THE SKATING. It decides whether the game is fun. Physics, tricks, grinding, wall riding, falls, and the camera that follows.
1. Physics in web/src/game/skate.js, class with name 'skate', fixed steps of 1/120 s with interpolation for drawing, no allocation while running, exact and repeatable for the same input. It reads g.input and g.solid.world and writes g.player exactly as documented. The targets are in docs/reference.md, section 8.3
   (speeds, turning radius from a limited side force of 17 m/s2, rolling costs by kind of ground, hills that matter, wall height = v^2/19, falling 40 percent stronger than rising, landing table by the speed into the ground, spread cords in long falls that limit the fall to 13 m/s, wet ground with a third less side force). Turn its seven checks into tests, and add more.
   Real city ground is not clean: kerbs of 12 to 15 cm (rolled over with a small hop at speed, never a wall), stairs up and down, sloping streets in Buda, quay walls, holes and steps between triangles, very thin walls, roof slopes, courtyards. He must never fall through the world, never get stuck for more than a moment, never jitter; at 25 m/s nothing is tunnelled.
   If he leaves the world, falls into water or is stuck for 5 s, he comes back at the last safe place on a street with a short, soft transition.
2. Forgiving controls with a simple mode that is the default: one trick key does what fits the moment (near an edge: grind; near a wall at an angle: wall ride; in the air: a flip, spin or grab by direction and height), landing is helped, jump still works 0.13 s after an edge and 0.16 s too early. The advanced mode lets the player choose spins, flips, grabs and grinds himself by key and direction and land them cleanly.
   Tricks as data in tricks.js: at least 6 grabs, 6 flips and spins with combinations, 8 grinds of inline skating (their names are common property: soul, acid, frontside, royale, backslide, makio, mizou, unity...), wall ride, wall plant, manual, power slide, transfer, roof to roof gap, big drop, near miss. Each has a name, a group and base points and is announced with the message 'trick'.
3. Edges in web/src/world/edges.js, name 'edges': lines to slide on, found from the data of the regions near the player in a cheap way (kerbs from the ground mesh, tops of low walls and quays, roof edges and ridges from walls and roofs, handrails of stairs), and added by other parts (benches, rails, tram wires, landmarks) with add(key, list). Snapping to an edge must feel generous but never steal control;
   sliding follows curves over the joints of many short segments; leaving at the end keeps speed.
4. Wall riding along facades and up walls; from a wall one can jump to the opposite one; climbing onto roofs by wall ride and ledge catch; roofs are places to skate: from roof to roof across courtyards and narrow streets.
5. The camera in web/src/game/chase.js, name 'chase': about 4.8 m behind and 1.9 m above, looks where he goes, swings wide in curves, dips on landing by the force of the impact, widens the view with speed (by at most 12 degrees), calm horizon, no motion sickness; never inside a wall, tree or post (sweep a sphere through g.solid.world), smooth when something passes in between; in narrow
   courtyards and under arches it moves closer; the mouse or right stick turns it, it returns gently behind him. shot({from, look, time}) for short scenes, kick(strength). A switch for less motion (g.settings.calm if it exists).
6. A robot player for tests: tests/skate_robot.test.mjs runs minutes of random and of sensible input through the real collision data (load region files in Node as tests/collide.test.mjs does; use the stand-in or the real city) and checks: no NaN, never below the ground, never stuck, speeds within limits, every state reached, each trick of the list performed at least once by a scripted input.
   Also measure CPU time per step.
Show the feel with numbers and with pictures: draw side views and top views of his path (with Python or as SVG) for a jump over a gap, a quarter turn, a wall ride, a grind around a curved kerb, a descent of a Buda street, a roof to roof transfer, and look at them. Until the hero's model is merged, draw a simple upright box for him in pictures (only when g.pamacs does not exist).`,
  },
  {
    key: 'rules',
    own: 'new web/src/game/score.js, web/src/game/districts.js, web/src/game/missions.js, web/src/game/mission_*.js, web/src/core/save.js, pipeline/pack_game.py, pipeline/game/, web/data/game/, tests/score*.test.mjs, tests/missions*.test.mjs, tests/districts*.test.mjs, docs/GAME.md (the design as built)',
    task: `
Your part: THE RULES. Points and combos, painting by tricks, the thirteen districts, 39 tasks at real places, the first minutes, the end, saving.
1. score.js: listens to the messages of the skating, builds combos (different moves raise the multiplier, repeated ones pay less and less, the landing decides, a fall loses the combo; own values, not those of the reference), decides how long a combo stays open, and paints: radius = 10 m + 1 m for each m/s into the ground + 3 m for each different trick, at most 60 m (a start value, tune it), through g.paint.splat.
   Rolling leaves a thin trail of colour. Give points one use: a full pot of paint makes the brush larger for a while (or a better idea of yours). Places of respect (memorials, places of worship, cemeteries, for example the Shoes on the Danube Bank, synagogues, churches, the Kerepesi cemetery): no tasks, no enemies, tricks there give no points; a quiet note says why, once. Get their outlines from OpenStreetMap.
2. districts.js: districts I, II, III, V to XIV (Margaret Island counts with XIII), outlines simplified to about 10 m from /home/user/budapest-raw/districts.pkl (see pipeline/common.py), official names with accents, a colour each, at(x, z) fast enough for every frame, state. When the three tasks of a district are done, the whole district turns real in one wave from the last task to its border
   (g.paint.wave(inside, x, z, speed); if paint.js is not merged yet, write the function there later and list it as a core change), with a camera shot from above over the most beautiful place of the district and a message; the enemy leaves for good. After the thirteenth: evening falls, the lights along the river go on, a last run leads from the Citadella on Gellert Hill down to the river, then the finished city stays open.
3. missions.js: a small engine that runs tasks written as data (JSON in web/data/game/): about six kinds that can be combined into steps, for example: reach a place by a route or in time; a line over given spots in one combo; grind a given edge for so many metres; collect things strewn along a street, over roofs or a courtyard; chase or race a moving thing (a tram, the cogwheel railway, the small underground above ground); paint a street completely;
   drive the enemy away; reach a high place; find a hidden courtyard. Clear texts of one line for each step, a target point, help after a failed try (more time, fewer spots), nothing can be lost for good, repeatable for a better result.
4. The content: 39 tasks, three for each district, each one tied to a real place and its character, varied, fair, 1.5 to 4 minutes long, playable with the simple mode, with good short texts that say something true and interesting about the place (check facts: do not write from memory alone, use OpenStreetMap, Wikipedia or Wikidata and list the sources). Section 8.4 of docs/reference.md has a table of
   ideas for the leading tasks. Positions come from OpenStreetMap by name (scripts in pipeline/game/, output with world coordinates e, n -> x = e, z = -n), are checked against the ground and buildings (not inside a house, not in water, reachable, distances and heights possible with the movement table) by a script, and with the real city data when it exists. Avoid places that are closed to the public.
   The start: choose the best possible first street in district V or VI (wide, beautiful, landmarks in view, something to grind, for example around the Basilica, Szabadsag ter or the Danube Promenade) and design the first two minutes: rolling leaves colour at once, the first jump makes the first circle within 20 seconds, the first task is done within a minute, no wall of text.
5. save.js: progress, best results, settings and the painted map in localStorage, guarded: when storage is refused the game says so once and goes on. A version number; unknown versions are not overwritten silently.
6. Tests in Node with a scripted player: every kind of step can be won and lost, the state survives saving and loading, all 39 tasks are well formed and their places pass the checks, the wave starts after three tasks, the end comes after thirteen districts.`,
  },
  {
    key: 'enemy',
    own: 'new web/src/game/enemy.js, web/src/game/enemy_*.js, tests/enemy*.test.mjs, docs/ENEMY.md (short)',
    task: `
Your part: THE ENEMY, the Meszelo. In Hungary a meszelo is the broad round brush of raffia with which houses are whitewashed. Ours is alive, two to three storeys tall, walks through the streets and leaves house fronts and pavement white with only the lines showing. He is the natural opposite of Pamacs, whose name means tuft or brush. He should be funny and a little uncanny, never cruel:
a fussy old housepainter who cannot bear colour.
1. The figure, built in code: a skirt of hundreds of raffia bristles on which he walks (a rolling, swishing gait: the bristles bend, drag behind, spread when he presses down, whip when he turns), bound by wire and string to a wooden head, a long pole that sways above him like a mast, a lime bucket that swings from it and slops over, no human face but expression through posture, tilt and pace
   (think of the best animated lamps and brooms). Drawn like the hero: ink and wash with dark outlines on top of the realistic city, readable as a shape from 200 m, with colour splashes that stay on him where he was hit and slowly fill him from the hem to the top. Few draws (instanced bristles in a vertex shader), CPU under 0.4 ms per frame. He writes motion vectors, casts a shadow, looks right at night and on white paper.
2. Behaviour: he appears at the end of a street that the player has painted (so there is something to lose), a short camera shot shows him, he walks along the house fronts by a path through the streets (from the streets of OpenStreetMap: write a small packed street graph, or build paths from g.solid by feeling the way, your choice; he never walks through houses, and he may bend under bridges and wires),
   wipes the walls with broad strokes, and takes the colour away in a band of about 25 m (g.paint.erase, in many small steps so that it looks like brushing). He notices the player: turns, hurries, sulks, shakes himself.
3. The fight is made of skating: combos that end near him (g.on('comboEnd')) splash him with colour in proportion to their size and nearness; jumping over him, grinding his pole when he bends down, and riding a circle around him while he turns count extra. He gets angry in clear steps with warnings that can be read half a second ahead: a sweep of his skirt that pushes the player away, a slap that sends a wave of whitewash along the street which one must jump over,
   a flood that makes the ground slippery for a while. Being hit never ends the game: the player tumbles and loses the combo. After three good hits he staggers, after enough colour he is full: he looks down at himself, is at first shocked, then delighted, and paints the whole street with colour for a minute, and dances off. Fair rules as in section 2.5 of docs/reference.md: the longer it takes the easier it gets, he gives up after some time,
   one clear way to beat him, nothing is lost for good.
4. Interface as in docs/ENGINE.md: g.enemy.active, pos, colour, call(path or place), dismiss(). The missions call him about three times as a task and he may also come by himself when much is painted and no task is running, not more often than every four minutes, never at places of respect (ask g.score.respect(x, z) if it exists).
5. A demo driver as for the hero: g.enemy.demo(name, t) shows each pose without physics, so that pictures can be made with tools/shot.mjs --js.
6. Tests in Node for the behaviour with scripted players: he can be beaten by simple play within 90 seconds, he never leaves the streets, he gives up when ignored, he survives teleports, pauses and big time steps.
Prove it with contact sheets: standing, walking (8 pictures), wiping a wall, angry, slapping, hit, staggering, full of colour, dancing; by day, at night, on white paper; from the usual game camera and from afar. Look at them as an animator would.`,
  },
  {
    key: 'interface',
    own: 'new web/src/ui/*.js, web/src/ui/*.css, web/index.html, web/data/ui/, web/data/map/, pipeline/pack_map.py, tests/ui*.mjs, docs/INTERFACE.md (short); you may extend web/src/core/settings.js and web/src/core/loop.js as far as start, modes and settings need it (say so in core_changes)',
    task: `
Your part: THE INTERFACE. Title, loading, everything on the screen while skating, menu, settings, map, time and weather for the free walk, touch controls, photo mode, help, credits, messages when something fails.
Character: the sketchbook of a draughtsman who walks through Budapest: paper, graphite, one or two watercolours, hand-lettered feeling without looking like a toy. No dark rounded boxes with a yellow accent (that is the reference). Think of enamel street signs, tram stop signs, tickets and the lettering of Budapest around 1900 and in the 1970s as sources for shapes.
Fonts: none from other hosts; either system fonts used with care or a free font (SIL Open Font License) placed in web/data/ui as woff2, small, with all Hungarian accents including double acute o and u.
1. ui/ui.js: class with name 'ui' (see the table in docs/ENGINE.md), plain DOM and CSS over the canvas, no framework. Never build DOM in a frame without need; reading g.* and updating texts costs under 0.2 ms per frame. Everything works with mouse, keyboard, gamepad and touch; focus is visible; texts scale with the window; less motion, higher contrast and forced colours follow the system.
2. Start: one can read the title within half a second. Two large choices, Skate and Explore, with one sentence each; loading goes on behind them, named and with a true share (features and regions report it: look at core/loop.js); a click before the end is remembered. Behind the title a slow view over the drawn city as soon as it can be shown (camera path over the Danube). The page says how much it will load.
3. While skating: the current task in one line and the present step, a mark in the world with distance (drawn as DOM or as a light in the world), the combo with its last moves and multiplier, points, the pot of paint, a small round map in the corner on which streets fill with colour (reads g.paint, draws at most a few times per second), the count of districts such as "4 of 13", the keys during the first minutes (as real keys, buttons or
   gestures depending on the device in use), a short name when one enters a district or a well-known street, spoken lines at the bottom. Quiet: things fade when nothing happens, and nothing covers the middle of the picture.
4. Map (key M): the whole city, zoom and pan, streets, water, parks, hills, districts with their state, landmarks with names, tasks, the player; a click travels there (both modes) with a soft change; search by street or place name with accents optional ("andrassy" finds Andrássy út). Make the map data with pipeline/pack_map.py from OpenStreetMap: vectors or picture tiles in the look of a hand-drawn town map, at most 2 MB for the whole city,
   loaded only when the map opens.
5. Explore mode: a slim bar for the hour (slider with sunrise and sunset marks, buttons for dawn, noon, golden hour, blue hour, night), the day of the year, the weather (clear, fair, cloudy, overcast, rain, storm, snow, fog: names in WEATHER in render/sky.js), "now in Budapest" (local date and time computed from the clock of the computer and the time zone Europe/Budapest), walk or fly, and a list of about 25 places to see, each with a good point of view (data file; check
   the views with tools/shot.mjs when the real city exists). Hide the interface with one key. Photo mode: field of view, tilt, exposure, focus and aperture only if cheap, save the picture (canvas to blob; when the host forbids downloads, show it large with a note how to save it).
6. Menu and settings: quality (automatic, low, medium, high, ultra), resolution scale shown and limited, field of view, speed and direction of looking, volumes, simple or advanced tricks, less motion, text size, keys, frame rate display, start again (with a real question on the page, never window.confirm). Kept with g.save (see docs/ENGINE.md; write against the agreement and guard for refused storage).
7. Touch: a stick that appears under the left thumb, look on the right side, four or five buttons with swipes for directions, safe areas, full screen button; pictures of it at 390 x 844 and 844 x 390 and on a tablet.
8. When something fails: no WebGL2, context lost (restart button), a file missing (three retries at 0.5, 1.5, 4 s with a visible note, then a clear text), storage refused, pointer lock refused (dragging works), sound refused.
9. The page will be published inside a frame on another site: no requests to other hosts, no alert, confirm or prompt, no service worker, no inline event handlers; fullscreen, pointer lock and sound only after a click and with their refusals caught.
Build the interface so that it runs alone with a fake game (ui/demo.html with a stand-in g and a photograph-like still as background, to be made from a shot of the city): then pictures with playwright take a second and need no city. Pictures with that demo page do not need tools/shot.mjs, but keep to one browser at a time and use its lock (look how shot.mjs does it).
Show pictures of every screen at 1920 x 1080, 1280 x 720, 390 x 844 and 844 x 390, look at them as a typographer would, and check them: no overlapping, no clipped text with the longest Hungarian names, contrast at least 4.5 to 1.`,
  },
]

const results = await pipeline(PARTS,
  (p) => agent(`${COMMON}\nFiles you own: ${p.own}\n${p.task}`, { label: `build:${p.key}`, phase: 'Build', schema: REPORT, isolation: 'worktree' }),
  (r, p) => r && agent(`${COMMON}
You did not build this part; you are its critic: a demanding game designer and a senior engineer in one person. The part "${p.key}" was built by a colleague. Their task was:
${p.task}
Their report:
${JSON.stringify(r)}
You are in your own worktree. Check their work out with: git checkout --detach ${r.commit}
Run it, write your own test inputs, take your own pictures (other places and situations than the ones they show), read the code, count the cost, try to break it (teleports, tiny and huge time steps, window sizes, all input devices, missing data, refused storage, switching modes, pausing in the middle). Do not trust the report: verify its claims.
Compare with the best games you know. Then list what keeps it from being good, most important first, at most 14 items, each with evidence and a concrete way to fix it. Do not change their code. Do not list matters of taste as "must".`,
    { label: `critique:${p.key}`, phase: 'Critique', schema: DEFECTS, isolation: 'worktree' }).then((c) => ({ built: r, critique: c })),
  (x, p) => x && x.critique && agent(`${COMMON}\nFiles you own: ${p.own}
The part "${p.key}" was built by a colleague and examined by a critic. Improve it now. Original task:
${p.task}
Report of the builder:
${JSON.stringify(x.built)}
Findings of the critic:
${JSON.stringify(x.critique)}
Start with: git checkout -B part-${p.key} ${x.built.commit} ; then merge the current main line of the team: git merge claude/gallant-galileo-egxsnh (the main checkout has moved on; resolve conflicts so that both sides work). Finished parts of colleagues lie on branches named part-<name>; when one that you depend on is not yet in the main line, you may test against it, but do not merge it into yours.
Fix every "must" and "should" (if you disagree with one, say why with evidence), then go on improving what you see yourself as long as it makes a real difference. Check after each step. Run node --test tests/*.test.mjs at the end. Commit on the branch part-${p.key}.
Report the final state in full (it replaces the first report).`,
    { label: `improve:${p.key}`, phase: 'Improve', schema: REPORT, isolation: 'worktree' }).then((f) => ({ key: p.key, final: f, critique: x.critique, first: x.built })),
)
return results.map((r, i) => r ?? { key: PARTS[i].key, failed: true })