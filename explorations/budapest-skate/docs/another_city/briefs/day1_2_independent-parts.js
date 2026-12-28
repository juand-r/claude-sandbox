export const meta = {
  name: 'budapest-independent-parts',
  description: 'Build the parts of the skating game that do not depend on real map data: air, trees, hero, pencil look, sound',
  phases: [
    { title: 'Build', detail: 'one agent per part, in its own worktree' },
    { title: 'Critique', detail: 'an independent critic runs the part and lists defects' },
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
    how_to_view: { type: 'string', description: 'exact shot.mjs commands that show the work' },
    numbers: { type: 'string', description: 'measured: draws, triangles, texture memory, bytes on the wire, CPU milliseconds; say how measured' },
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
We take the idea and credit it; we never copy its code, texts, art or names. Our hero is Pamacs, a puli dog on inline skates whose cords paint the city; the enemies are Radír, living erasers.

Read first, in your checkout under explorations/budapest-skate/: docs/ENGINE.md (how the engine works, the rules for features, the player interface, the messages, the budgets),
docs/CONTRACT.md (data formats), docs/PLAN.md, and the existing code in web/src (it is short). docs/reference.md (a description of the reference game) appears during the evening in the
main checkout /home/user/claude-sandbox/explorations/budapest-skate/docs/; look whether it exists and use it if so.

How to work
- You are in your own git worktree. Work and commit there, often. Do not push, do not touch the main checkout except to write data files of your feature into
  /home/user/claude-sandbox/explorations/budapest-skate/web/data/<feature>/ (not in git, shared). End every commit message with these two lines:
  (the two lines at the end of a commit message that the session itself prescribes)
  Claude-Session: https://claude.ai/code/session_01A4TuTi3LwzXEe3xoQ42sg8
- Edit only the files you own (listed below) plus one line in web/src/features.js. If another file must change, keep it minimal, general and documented, and list it in core_changes.
- The machine has 4 cores and 16 GB for about a dozen agents. Take pictures only with tools/shot.mjs (it queues); small sizes and few frames while you work, larger ones for judging. At most 2 threads and 2 GB
  for scripts. Leave no process running. Commands that take long: run them in the background and go on with other work. Temporary files go into your own new directory under /tmp/claude-0/s/116568036333/scratchpad/.
- Python: /home/user/budapest-raw/venv/bin/python (numpy, scipy, shapely, pillow, opencv, scikit-image, trimesh...). Internet is available through a proxy for public downloads (Wikimedia Commons, ambientCG, Poly Haven, npm...);
  send no personal data anywhere, User-Agent "budapest-game-data/1.0". Only licences that allow reuse (public domain, CC0, CC-BY, CC-BY-SA with credit); every source goes into docs/sources/<topic>.md with address, licence, author and date.
- No libraries in the game, no build step. Errors must be loud: no silent fallbacks, no swallowed exceptions.
- Look at your pictures with the Read tool, all the time, and compare them with how the thing looks in reality (find photographs when it helps). The first version that works is never good enough: go through several rounds of
  "what gives this away as fake or cheap?" and fix it. Realism and speed are both requirements; when they conflict, find the method that gives both.
- There is no graphics card here. Judge cost by counting: draws, triangles, pixels shaded times texture reads, bytes of textures, CPU milliseconds on the main thread. Target hardware: 60 frames per second at 1080p on a middle-class card and on
  an M1 laptop, with all other parts running too.
- Write plain English in comments and documents, say why and not what, no emojis, no italics, no hype. State only what you verified. Say what is unfinished.
- Your final answer is data for the lead, not a message to a person.
`

const PARTS = [
  {
    key: 'air',
    own: 'web/src/render/sky.js, web/src/render/atmosphere.js, web/src/render/atmosphere_worker.js, new web/src/render/clouds.js, web/src/render/weather.js; in web/src/render/passes.js the HAZE_FS pass and the snow and wetness part of lightFs; tests for them; docs/AIR.md (short)',
    task: `
Your part: THE AIR. Sky, clouds, sun, moon, stars, haze, rain, snow, fog, wet and snowy ground, exposure. It decides more than anything else whether the city looks real.
What exists: atmosphere.js (a tested scattering model evaluated in a worker into a 64 x 64 map and spherical harmonics), sky.js (first version of light and exposure, WEATHER table), HAZE_FS, a simple snow layer in lightFs, an empty
cloud shadow hook (renderer.cloudShadow, renderer.cloudMap) and a place for clouds in SKY_FS (#ifdef CLOUDS applyClouds).
Do:
1. Clouds that look like photographs: fair-weather cumulus with bright edges and grey flat bases, broken stratocumulus, a structured overcast (never a flat grey sheet), rain clouds, thin cirrus. Lit by the current sun, moving with the wind, changing shape slowly.
   Cheap: march them into a sky map (for example an octahedral or fisheye hemisphere of about 1024 texels, premultiplied colour and transmittance) with only a small part renewed each frame and no visible seams, steps or flicker when the camera or the clock moves;
   noise textures generated in a worker or shipped small. At most about 0.6 ms per frame on a middle-class card at tier high. The sky pass and later the reflection probe read the map (export one GLSL function for it).
2. Cloud shadows on the city from the same clouds, through the existing hook; the sun on the player dims softly when a cloud passes.
3. Light through the day: dawn, noon, golden hour, sunset colours, blue hour, night. Real skies: at noon in June the sky is a deep, slightly desaturated blue that pales to the horizon; before sunset the light is low and warm and the shadows blue. Night over a big city: dark
   blue-black sky with a faint warm glow above the horizon, a few bright stars, moonlight that gives shape. Tune the exposure so that each time of day has its own mood, stays readable for a game, and never pumps. Lamps come from another part later: leave
   light.lamps as an input for the exposure.
4. Haze: on a clear day hills at 5 km are bluish and lighter, towers at 2 km slightly softened. Fog: thick, lit by the sun from inside when it stands low, thinner upwards so that towers and hills rise out of it. Morning mist over the Danube (the river surface lies at about 97 m, the city at 100 to 110 m).
5. Rain and snow falling: streaks and flakes in a wrapped volume around the camera, one or two draws, right in motion (they need to be correct while the camera moves fast), lit by the light of the hour, splashes near the camera on the ground. Wet ground: darker, smoother, puddles in patches on horizontal surfaces with rings from drops,
   drying after the rain (g.air.wet goes from 1 to 0 slowly). Lying snow: on roofs, ledges, ground, trees, with bare tracks where it makes sense, bluish in the shade, glittering a little in the sun.
6. Changes between weathers take seconds and look natural. g.air stays the single place that other parts read.
7. The CPU side stays small: under 0.3 ms per frame on average on the main thread.
Prove it with contact sheets: every weather at 6:00, 9:00, 13:00, 17:30, 19:45, 21:00 and midnight in June, and a selection for January, October. Look at them critically and against photographs of Budapest skies.`,
  },
  {
    key: 'trees',
    own: 'new web/src/world/trees.js, web/src/world/tree_*.js, web/src/world/grass.js, pipeline/trees/, pipeline/pack_trees.py, web/data/trees/, tests for them, docs/TREES.md (short), docs/sources/trees.md',
    task: `
Your part: VEGETATION. Budapest is green: plane trees on Andrassy ut and Margaret Island, hackberries and limes along Pest streets, chestnuts, black locusts, pagoda trees, poplars and willows on the river, oak and beech forest on the Buda hills, pines, hedges, lawns.
Do:
1. Tree models grown by an algorithm (trunk, branches, leaf clusters) with believable structure for each species; about 8 to 10 species or groups, a few variants each, different sizes from young street trees to old planes. Bark and leaf textures from free sources or painted by code. Species codes: see the script of the
   objects agent (pipeline/objects_*.py in the main checkout) and BUILD/objects.pkl when it appears (/home/user/budapest-build/objects.pkl; format in docs/CONTRACT.md).
2. Levels of detail that nobody notices: real geometry with leaf clusters near the camera, a light mesh in the middle, impostors with normals and depth (several views, blended or dithered) up to about 2 km; dithered change between levels (temporal anti-aliasing smooths it). Instanced drawing, few draws.
   Leaves are lit through (MODEL_FOLIAGE), dark inside the crown, sky visibility and shadows right; shadows on the street look like tree shadows with light spots, also from the far levels, with cheap geometry in the shadow maps. Alpha-tested edges must not shimmer: keep the coverage of leaves constant over the mip levels.
3. Wind (uWeather.w) moves branches and leaves; seasons (uSeason, see the comment in core/glsl.js): bare branches in winter, fresh green in spring, coloured by species in October. The game will often start in winter: bare trees must look good. Snow on branches when uWeather.y is high.
4. Placing: pipeline/pack_trees.py turns the tree records of objects.pkl into an array for each region (see docs/ENGINE.md, "To add data to the regions"); forests are not stored tree by tree but grown in a worker from a coarse map of canopy height and kind (from ground.pkl classes forest and scrub and from the canopy data of the objects agent),
   so that the Buda hills are covered with hundreds of thousands of trees at almost no download. Until the data exists, test with generated trees along the streets of the stand-in city and a test forest.
5. Grass and low plants: lawns near the camera get blades or tufts that fade out at about 40 m without a visible border, dry grass in late summer, some flowers in parks, hedges along gardens. Cheap.
6. Trunks near the player go into the solid world (g.solid.world) so that one can hit them and grind nothing.
Budget at tier high: 500 thousand triangles and 40 draws for all views together, 40 MB of textures, 3 MB on the wire for models and textures; scale with g.renderer.q.trees.
Prove it with pictures: an avenue at eye height at noon and at low sun, a park, a hillside forest from 1 km, a view from above, each in summer, October and January; and the same place while the camera walks back 200 m, to check the changes of level.`,
  },
  {
    key: 'pamacs',
    own: 'new web/src/game/pamacs.js, web/src/game/pamacs_*.js, tests for them, docs/PAMACS.md (short)',
    task: `
Your part: THE HERO. Pamacs is a puli, the Hungarian herding dog with a coat of long cords, standing upright on inline skates, about 1.15 m tall. The coat is his brush: when he does tricks the cords swing out and paint the city. He must be charming, readable at 5 m from behind, and full of life.
He is drawn like a comic figure in a real world: flat ink and wash shading with two or three tones, dark ink outlines of varying width, on top of the photoreal city (that contrast is wanted; the reference game does the same with its hero). Choose colours that read well both against white paper and against a real street:
for example a charcoal black coat with cool highlights, a red scarf, bright skates.
Do:
1. Body: hidden under the coat but right: torso, head with a snout and a moustache of cords, eyes that show now and then between the cords, tongue, ears under cords, forelegs as arms with paws, hind legs, tail, skates with four turning wheels each. Built in code (no downloads).
2. Cords: 150 to 300 chains with several joints, simulated on the CPU in typed arrays (position based, substeps, gravity, wind, inertia, collision with the body and with each other in a cheap way, never exploding at any frame rate or after a teleport), drawn as tapered, slightly twisted ropes with few instanced draws. They must fly out in spins, trail at speed, bounce on landing.
   CPU cost under 0.6 ms per frame on a laptop: measure in Node and report.
3. Animation by formulas, no recorded motion: pose functions blended by springs. Rolling, skating strides that match speed and stride phase of g.player, sprint, leaning into curves, braking with a T-stop, crouching before a jump, jump, tuck, landing that absorbs the fall, turning in the air, flips, at least six different grabs (both skates, one skate, across the body, behind...), at least five grind stances of
   inline skating (frontside, soul, acid, royale, backslide or similar), wall ride, manual on the heel wheels of one skate, falling head over heels and getting up again, standing with small idle movements, shaking himself like a wet dog, looking around. Feet stay where the skates touch the ground (inverse kinematics for legs, skates aligned with the surface).
4. Input is only g.player as documented in docs/ENGINE.md. The physics does not exist yet: write a demo driver (for example g.pamacs.demo(name, t), callable from shot.mjs with --js) that fills a fake g.player for every state, and use it to check all poses. Hidden when g.mode is 'explore' unless asked.
5. Drawing: in drawMoving with right motion vectors, casts a shadow into the near cascades, receives the sun and shadow of the street (use the shadow functions of core/glsl.js in your shader and write MODEL_UNLIT with the final colour, or MODEL_TOON with a small, general hook in lightFs), outline by an inverted hull or in the shader. He must look right at night, in rain and on white paper.
Prove it with contact sheets of all poses from behind, the side and the front, close and from the usual distance of the game camera (4 to 6 m behind, 1.8 m high), and with sequences of 8 pictures for a stride, a jump with a grab, a spin and a fall.`,
  },
  {
    key: 'pencil',
    own: 'new web/src/render/pencil.js, web/src/game/paint.js, tests for them, web/data/pencil/, docs/PENCIL.md (short)',
    task: `
Your part: THE PENCIL WORLD and THE PAINT. In the play mode the city is a pencil drawing on paper until the hero paints it. This is the signature of the game and must be beautiful: it should look like the sketchbook of a very good architectural draughtsman, not like an edge filter.
Do:
1. The drawing (hook renderer.hooks.pencil in render/renderer.js: a function (r, lit) that draws into r.t.hdr2 from the G-buffer and the lit picture before temporal anti-aliasing, and returns true when it did; it runs at the internal resolution). Ingredients: paper with grain; outlines from depth, normals, material and albedo edges, with line weight that depends on
   the size of the depth step and on distance, slightly overshooting and trembling like drawn by hand, broken in the light; hatching in several densities that follows the surfaces (project strokes onto walls, roofs, ground in world space with levels of detail like "tonal art maps", so that they stick to surfaces and keep their size on screen), direction by surface; tone from the light of the scene
   (shadow side hatched, sun side left white); windows as dark hatched shapes; sky almost empty paper with a few cloud contours; trees as scribbles; water with horizontal strokes. Graphite grey, never pure black. A slow "boil" of a few frames per second at most, so that the drawing feels alive but does not flicker; stable under camera motion and under the upscaling.
   At night: the paper turns to dark blue-grey with light pencil, or another convincing idea.
2. The border between drawing and reality: ragged, with brush strokes, a wet edge like watercolour, colour first pale and then full, spreading for about a second after a splat. This moment is the reward of the game: make it lovely.
3. The paint map (game/paint.js, class with name 'paint'): the whole city at 8 m per cell (world x -8704..13824, z -12544..7936 or a square around it) plus a fine map around the player (about 1 m per cell, 1024 cells, moves with the player and is written back into the coarse one). API as in docs/ENGINE.md: splat(x, z, radius), erase(x, z, radius), at(x, z), share (of the
   area of the city that is painted, cheap to read every frame), reset(), save and load through localStorage in a compact form (guarded, storage can be refused), uniform (the vec4 uPaint) and outside. Fast: thousands of splats without a hitch, uploads only of the changed part. Everything is real in explore mode.
   Painting reaches whole facades: a splat on the street must also colour the houses next to it up to the roof (choose a rule, for example radius grows with height, and document it).
4. Cost: at most one full-screen pass of about 25 texture reads plus the paint lookups, at internal resolution; nothing when the whole view is painted (cheap early exit for each pixel) and nothing in explore mode.
Hatching textures: a materials agent of the team also makes some (web/data/tex/ in the main checkout, may appear later); make your own in web/data/pencil/ or generate them at start in a worker, so that you do not wait.
Until physics exist, test with --js: set g.mode to 'play', splat some places, take pictures at street level, from a roof, from the air, in sun, rain, at night, and sequences while the camera moves (check that strokes do not swim) and while a splat spreads.`,
  },
  {
    key: 'sound',
    own: 'new web/src/audio/*.js, tests for them, docs/SOUND.md (short)',
    task: `
Your part: SOUND, all of it synthesised in the browser with the Web Audio API (no recordings, no downloads). Good sound makes skating feel right.
Do:
1. A feature class (name 'audio') that starts only after a click or key press (browsers demand it; a refusal must not break anything), has volumes for master, effects, city and music, a mute switch, a limiter at the end, and reads g.player, g.air, g.clock and the messages of docs/ENGINE.md.
2. Skating: rolling noise of polyurethane wheels that changes with speed and surface (smooth asphalt, paving slabs with joints whose clicks come faster with speed, granite setts that rattle, wood, metal, grass and gravel that crunch), strides (push and set-down), jumps, landings by speed and surface, slides, grinds on stone and on steel with sparks of
   high resonances, wall riding, air rushing past at speed, falls. Surface codes: SURF in web/src/world/collide.js plus the ground class (the names and codes come with data/city/index.json as "ground").
3. The city: far traffic hum that depends on the hour and on how central the place is, birds in the morning, crickets on summer nights, wind by strength, rain on streets and roofs, thunder far away, bells at the full hour from the direction of the nearest big church (several bells with inharmonic partials; the noon bell has a long tradition in Hungary),
   the Danube near the water, trams (rolling, curve squeal, door signal; use your own invented motif, do not imitate the operator's recorded jingles) through an interface for moving sources: g.audio.source(kind) -> {setPosition, setSpeed, stop}. Direction and distance with panner nodes, muffled when buildings lie between (use g.solid.world.ray sparingly).
4. Game sounds: painting (a wet brush, a bright rising tone when a building becomes real), combo steps that climb a pentatonic scale, trick names confirmed by small sounds, enemies made of rubber (squeaks, rubbing out), interface clicks, mission success.
5. Music made by code: a calm, warm, slightly funky loop generator with cimbalom-like plucked and hammered strings, bass, brushes, in the spirit of Hungarian folk scales and swing, that thickens with the combo and fades away in explore mode; own melodies only. It must be pleasant for a long time: sparse, varied, never the same bar over and over. Off is one key.
6. CPU: under 1.5 ms per frame on the main thread, few nodes when nothing happens; no clicks when parameters change (use ramps); survives tab switches.
You cannot hear. So measure: render every sound with OfflineAudioContext in headless Chromium (through tools/shot.mjs --js or a small script in tools/ that uses its open()), draw spectrograms and wave forms with Python, look at them, compare them with what is known about the real sounds (find published spectra or free recordings to compare with, for example of inline skates, bells, trams), check loudness in LUFS, peaks below -1 dBFS,
no DC offset, no clicks. Write in docs/SOUND.md which sounds were checked in which way and that nobody has listened to them yet.`,
  },
]

const results = await pipeline(PARTS,
  (p) => agent(`${COMMON}\nFiles you own: ${p.own}\n${p.task}`, { label: `build:${p.key}`, phase: 'Build', schema: REPORT, isolation: 'worktree' }),
  (r, p) => r && agent(`${COMMON}
You did not build this part; you are its critic: a demanding art director and a senior graphics and game engineer in one person. The part "${p.key}" was built by a colleague. Their task was:
${p.task}
Their report:
${JSON.stringify(r)}
You are in your own worktree. Check their work out with: git checkout --detach ${r.commit}
Run it, take your own pictures (other places, hours, distances and situations than the ones they show), read the code, count the cost, try to break it (teleports, tiny and huge time steps, window sizes, tier low, missing data, switching modes). Do not trust the report: verify its claims.
Compare with photographs or with the best games you know. Then list what keeps it from being convincing, most important first, at most 14 items, each with evidence and a concrete way to fix it. Do not change their code. Do not list matters of taste as "must".`,
    { label: `critique:${p.key}`, phase: 'Critique', schema: DEFECTS, isolation: 'worktree' }).then((c) => ({ built: r, critique: c })),
  (x, p) => x && x.critique && agent(`${COMMON}\nFiles you own: ${p.own}
The part "${p.key}" was built by a colleague and examined by a critic. Improve it now. Original task:
${p.task}
Report of the builder:
${JSON.stringify(x.built)}
Findings of the critic:
${JSON.stringify(x.critique)}
Start with: git checkout -B part-${p.key} ${x.built.commit} ; then merge the current main line of the team: git merge claude/gallant-galileo-egxsnh (the main checkout has moved on; resolve conflicts so that both sides work).
Fix every "must" and "should" (if you disagree with one, say why with evidence), then go on improving what you see yourself as long as it makes a visible difference. Check with pictures after each step. Run node --test tests/*.test.mjs at the end. Commit on the branch part-${p.key}.
Report the final state in full (it replaces the first report).`,
    { label: `improve:${p.key}`, phase: 'Improve', schema: REPORT, isolation: 'worktree' }).then((f) => ({ key: p.key, final: f, critique: x.critique, first: x.built })),
)
return results.map((r, i) => r ?? { key: PARTS[i].key, failed: true })
