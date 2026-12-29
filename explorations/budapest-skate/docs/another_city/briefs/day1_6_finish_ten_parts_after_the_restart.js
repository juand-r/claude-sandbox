export const meta = {
  name: 'budapest-finish-parts',
  description: 'Finish the ten parts that were stopped by the second restart: air, trees, hero, pencil look, sound, skating, rules, enemy, interface, house walls',
  phases: [{ title: 'Finish', detail: 'one agent per part, in its own worktree, from the state and notes of its predecessor' }],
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
const COMMON = `
You are one of a team that builds "Pamacs", a skating game in the browser set in a faithful, realistic Budapest: the whole inner city, Buda and Pest. The wish of the
person who ordered it: "exactly that [Dan Luu's 'Off the Page: skate through Vancouver'], but for Budapest. Realistic, the entire city, and fast." In that game one skates
through a photoreal city that starts as a pencil drawing; tricks make it real, enemies turn it back to pencil, and there is a mode to explore the city at any day, hour and weather.
We take the idea and credit it; we never copy its code, texts, art or names. Our hero is Pamacs, a puli dog on inline skates whose cords paint the city; the enemy is the Meszelo, a whitewasher's brush as tall as a house.

Read first, in your checkout under explorations/budapest-skate/: docs/ENGINE.md (how the engine works, the rules for features, the player interface, the messages, the budgets),
docs/CONTRACT.md (data formats), docs/PLAN.md, and the existing code in web/src (it is short). docs/reference.md is a careful study of the reference game.

How to work
- You are in your own git worktree. Work and commit there, often. Do not push, do not touch the main checkout except to write data files of your feature into
  /home/user/claude-sandbox/explorations/budapest-skate/web/data/<feature>/ (not in git, shared). End every commit message with these two lines:
  (the two lines at the end of a commit message that the session itself prescribes)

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

const FCOMMON = `
You are one of a team that builds "Pamacs", a skating game in the browser set in a faithful, realistic Budapest: the whole inner city, Buda and Pest. The wish of the person who ordered it: "exactly that [Dan Luu's 'Off the Page: skate
through Vancouver'], but for Budapest. Realistic, the entire city, and fast." One skates at eye level along the house fronts of 100,000 real buildings (outline, height, style, storeys and year from map data). These fronts fill most of nearly every picture, so
they decide whether the city looks real.

Read first: docs/FACADE_PIECES.md (the brief), your part of docs/facades.json and docs/facades.md (research with measured sizes), and the code you will use.

How to work
- The machine has 4 cores for about thirty agents. At most 2 threads. A picture from the real renderer takes some minutes (the calls queue by themselves), so run it in the background and go on; prefer the quick tools. Scripts of your own should finish in about a minute. Leave no process running at the end. Temporary files go into
  your own new directory under /tmp/claude-0/s/116568036333/scratchpad/ .
- Python: /home/user/budapest-raw/venv/bin/python .
- Photographs are in /home/user/budapest-raw/ref/facades (chosen, with licences noted) and /home/user/budapest-raw/ref/landmarks. They serve as reference only; nothing of them goes into the game. You may fetch more from Wikimedia Commons through the proxy (User-Agent "budapest-game-data/1.0", no personal data, few requests a second).
- Look at your pictures with the Read tool all the time and put them side by side with photographs. The first version that works is never good enough: go through rounds of "what gives this away as a cheap model?" and fix it.
- Light, sky and exposure of the renderer are being reworked by somebody else (shade is too blue and too dark at the moment). Judge shape, proportion, relief and material, not the overall colour cast.
- Errors must be loud: no silent fallbacks, no try/except that hides a fault. Plain English in comments, no emojis, no italics. Define things once; no magic numbers without a comment.
- Your final answer is data for the lead, not a message to a person. State only what you verified; say what you did not check.
`

const FROM = {
  air: 'wf_4ceb33c2-01c',
  trees: 'wf_4ceb33c2-01c',
  pamacs: 'wf_4ceb33c2-01c',
  pencil: 'wf_4ceb33c2-01c',
  sound: 'wf_4ceb33c2-01c',
  skate: 'wf_55091975-20a',
  rules: 'wf_55091975-20a',
  enemy: 'wf_55091975-20a',
  interface: 'wf_55091975-20a',
}
const NOTE = {
  air: "Their last change (brighter noon, bluer day sky, greyer shade) is committed but has not been judged on pictures.",
  trees: "pipeline/pack.py was rewritten on the main line (parts all, base, near; default output BUILD/web/city); in the branch the lead kept \"trp\" in DELTA. Check that the packer for trees fits it. objects.pkl will be replaced once more at about 05:00 UTC (trees at walls corrected, final terrain): make the packing of all trees one command that the lead can run on the main line, and tell its name, its time and the bytes it adds for the whole city.",
  pamacs: "They were waiting for pictures after the correction of the sheet tool and of the darkest light.",
  pencil: "pencil_lines.js must read the wall records with their stride of 28 bytes (docs/ENGINE.md). Check that marks on the ground and street furniture (features Marks and Props) also turn into pencil.",
  sound: "The reworked sounds (crow, crickets, creak, brake, engines, thunder) are committed as they left them. Close the open parts in this order: engine core (start after a click, buses, limiter, mute, pause), skating sounds tied to g.player and to the kinds of ground (docs/ENGINE.md lists them), city sounds, game sounds, music; then cost, tests and docs/SOUND.md.",
  skate: "They were looking at test robots that ended \"below the ground\" at new places on the real regions; that is the most important open point: never through the ground, never stuck. Props hand their edges to g.edges.add('props', ...) when the skating part exists: check that this works.",
  rules: "Two features now have the name 'marks': the paint on the ground (web/src/world/marks.js, from the main line) and mission_marks.js of this part. Rename the one of this part to 'missionMarks' (class MissionMarks; correct the import in features.js) and correct everything that reads g.marks in the files of this part.",
  enemy: "The building stage of this part was finished and a critic had begun to examine it; the notes of the critic (not a finished list) are in /tmp/claude-0/s/116568036333/scratchpad/handover2/critique_enemy.md . Verify what they found, repair what is right, then judge the enemy yourself as a demanding game designer would (is it frightening and funny at once, is it fair, is it readable from afar, does it look like one thing made by one hand?) and improve it.",
  interface: "They were about to finish the measurement of the cost per frame.",
}
const HANDOVER = (key, branch, notes) => `
Important: you are the successor of a colleague who worked on this part for hours. The machine was restarted at 03:25 UTC; nothing on disk was lost, only their memory. Do not start over.
1. In your worktree run: git checkout -B part-${key} ${branch}
   (their branch with everything they had; the lead has already merged the current main line into it, web/src/features.js included).
2. Read their notes: /tmp/claude-0/s/116568036333/scratchpad/handover2/${notes}.md . At the top stands their own summary (goal, decisions, files, what works, errors and fixes, what remains), below it what they said and did afterwards. Their temporary files are still in their directory under /tmp/claude-0/s/116568036333/scratchpad/.
3. Read /tmp/claude-0/s/116568036333/scratchpad/COMMON_RESUME.md : state of the team, of the data and of the machine, and how to finish. Where it differs from the task below, it wins. Your branch is part-${key}; commit there, often.
4. Look at the state yourself (tests, a few pictures), then finish. About 60 to 75 minutes should be enough for the rest. In your report name the branch and the full hash of the last commit.
`

const PARTS = [
  {
    key: 'air',
    branch: 'worktree-wf_b0196731-8e0-1', spent: 70, note: '',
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
    branch: 'worktree-wf_b0196731-8e0-2', spent: 70, note: 'The real tree records are now in /home/user/budapest-build/objects.pkl (written by the objects agent, final version expected about 01:50 UTC): make sure that the packer reads that format.',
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
    branch: 'worktree-wf_b0196731-8e0-3', spent: 70, note: '',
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
    branch: 'worktree-wf_b0196731-8e0-4', spent: 70, note: "News since the task was written: (1) The enemy is the Meszelo, a whitewasher's brush as tall as a house that whitens house fronts. So a wall that he has wiped should look like fresh white lime wash over the pencil drawing (vertical streaks, drips), see docs/PLAN.md.\n(2) In the coming version of the city the corners of walls take 28 bytes instead of 20: the first 20 bytes keep their meaning, r.solid.walls.stride holds the number, and a wall longer than 26 m is cut into several quads with a running u. Let pencil_lines.js read the stride (default 20) and join the quads of one wall.\n(3) Windows will come from a relief: the wall shader writes real normals, frames and glass into the G-buffer, so the drawing can take the lines of the windows from there.",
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
    branch: 'worktree-wf_b0196731-8e0-5', spent: 70, note: "News since the task was written: the enemy is the Meszelo, a whitewasher's lime brush as tall as a house on a wooden pole with a swinging lime bucket. He walks on wet raffia bristles, slaps wet lime on walls, drips and grumbles; when tricks near him have splashed him full of colour he paints for the player for a while and is in a good mood (docs/PLAN.md; messages in docs/ENGINE.md). Make his sounds from wet bristles, lime slaps, a creaking wooden pole, a clinking bucket and dripping, not from rubber.",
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

  {
    key: 'skate',
    branch: 'worktree-wf_c07c5eb9-d11-1', spent: 45, note: 'One coming change: corners of walls take 28 bytes instead of 20 (r.solid.walls.stride holds the number, the first 20 bytes keep their meaning, walls longer than 26 m are cut into several quads). world/solid.js in the main line will read the stride; take your edges from the collision triangles or read the stride.',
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
    branch: 'worktree-wf_c07c5eb9-d11-2', spent: 45, note: '',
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
    branch: 'worktree-wf_c07c5eb9-d11-3', spent: 45, note: '',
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
    branch: 'worktree-wf_c07c5eb9-d11-4', spent: 45, note: 'Facts for the start page, tested meanwhile (docs/ENGINE.md, section Loading and publishing): the game will be a page on claude.ai that loads its own files by relative path; binary files must be fetched only through load() of core/container.js; no alert, confirm or prompt; pointer lock, full screen and sound only from a click with refusals caught; browser storage inside try and catch; loading progress in real bytes; viewport-fit=cover only with safe-area padding.',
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
const WALLS = `
Your job: the wall engine of the game, so that houses look like rendered, bricked, soiled, lived-in buildings and not like coloured boxes. You own web/src/world/facade/{glsl,layout,near,near_mesh,profiles,pieces}.js and the roof shader in web/src/world/shaders.js. You work in your own git worktree (the current directory, folder explorations/budapest-skate).
First: git merge claude/gallant-galileo-egxsnh (the main line), then git checkout -b part-walls . Link the data that git does not hold: mkdir -p web/data && ln -s /home/user/claude-sandbox/explorations/budapest-skate/web/data/tex web/data/tex . Commit often, end each commit message with the two lines
(the two lines at the end of a commit message that the session itself prescribes)

Do not push. The lead merges your branch part-walls.
Tools: node tools/facade.mjs (houses of any style: --houses json, --look fields, --only views; view 5 is night, 6 the shaded side) and real streets of five regions of the inner city: DATA_DIR=/tmp/claude-0/s/116568036333/scratchpad/rdata_walls node tools/shot.mjs out.png --at "-54.3,+1.7,-328.9" --look 163,3 --hour 13 --size 640x360 --query "parts=City,Solid,Probe" (Fo utca;
others: "873.3,+1.7,-122.0" look 262,3 Jozsef Attila utca; "816.7,+1.7,-289.5" look 351,3 Oktober 6. utca; "-448.3,+1.7,-299.4" look 150,3 Tarnok utca). The authors of the pieces work at the same time in the main checkout; run git merge of the main line now and then to get what the lead has committed.
Read docs/ENGINE.md, web/src/core/materials.js (57 real surface textures: material(), materialFree(), bump(); docs/sources/materials.md describes them), web/src/world/ground.js (how the ground uses them), pipeline/facade_table.py (fields of a house), docs/facades.md sections 1, 2, 3 and the parts on courtyards, fire walls, dirt, cornices, roofs, colours.
What is wanted, in this order:
1. Real surfaces on walls: the fields plaster and baseMat hold the layer of the texture arrays. Colour = colour of the house x (texture / mean). For plaster_weathered only the plaster takes the colour of the house, the bare brick keeps its own (tint_above, mean_tinted in web/data/tex/materials.json). Bricks and slabs in true size, turned correctly on every wall, continuous round corners where cheap. Trim, stone, iron, wood, sign and cloth of the
   pieces get fitting surfaces as well, also in the near mesh.
2. The life of a facade: large soft differences of tone, repaired patches, soot under cornices, sills and balconies, washed-out streaks below them, splash zone at the foot, rust below iron, cracked and fallen plaster on neglected houses, graffiti up to 2 m on some ground floors, all steered by the field dirt and the seed, strong on some houses and absent on others. Two of three fronts are pale and dull: beige, cream, grey, white.
3. Bands: rusticated ground floors (field rustic 0 to 3: none, joints lying flat, blocks with bevels, banded), corner stones (quoins 0 to 2), string courses, main cornice with brackets and dentils (corniceKind; real geometry near, relief far; 0.76 m high, 0.73 m out on eclectic houses), frieze between the last storey and the cornice, parapets, base with basement windows where docs/facades.md says so, downpipes, joints of
   prefabricated panels, floor lines. All with correct shadow at every distance.
4. Windows: glass that reflects sky and the opposite side a little unevenly (old panes are not flat), curtains, blinds, half lowered shutters, flower pots, dark rooms by day; at night lit rooms in different warm and cool tones, lit staircases, shop windows with goods and light on the pavement. Different from window to window, never a visible pattern.
5. Other sides: fire walls (bare brick or rough grey plaster with the trace of a lost neighbour), courtyard walls with open galleries (slab, railing, doors: flag FLAG_COURTYARD_GALLERY).
6. Roofs with real surfaces: plain tiles laid as beaver tails (most old roofs), interlocking tiles, slate, copper gone green, zinc with standing seams, bitumen and gravel on flat roofs, asbestos sheets on sheds; ridge line, direction of the courses from the slope, moss and replaced tiles.
7. Distance: no shimmering and no moire on window bars, joints and tiles; the mean colour and brightness of a wall must stay the same from 5 m to 1 km (check it with numbers: mean of the same wall from several distances).
Speed matters as much as beauty: this shader covers most of the screen. Compute only what a pixel can show at its size; count texture reads; keep the time per frame in the software renderer within 1.35 times of what it is now in the same view (measure with --stats: field ms, several frames, machine load noted) and say what you measured.
Take about 100 minutes, in small steps that always run, with pictures side by side with photographs. Keep node --test tests/*.test.mjs green and add tests for changed layout rules. At the end write the section "Facades" of docs/ENGINE.md (engine side: fields, bands, near and far, costs), merge the main line once more, run the tests, take a last set of pictures, commit.`

const results = await parallel([
  ...PARTS.map((p) => () => agent(`${COMMON}\n${HANDOVER(p.key, 'build-' + p.key, p.key)}\n${NOTE[p.key]}\n\nFiles you own: ${p.own}\nThe task as it was given at the beginning (most of it is done):\n${p.task}`, { label: `finish:${p.key}`, phase: 'Finish', schema: REPORT, isolation: 'worktree' }).then((r) => ({ key: p.key, ...r }))),
  () => agent(`${FCOMMON}\n${HANDOVER('walls2', 'part-walls', 'pieces_walls')}\nThe task as it was given at the beginning (a good part of it is done; wherever it names the branch part-walls, use part-walls2):\n${WALLS}`, { label: 'finish:walls', phase: 'Finish', schema: REPORT, isolation: 'worktree' }).then((r) => ({ key: 'walls', ...r })),
])
return results.map((r, i) => r ?? { index: i, failed: true })
