export const meta = {
  name: 'budapest-landmarks-second-half',
  description: 'The other 49 landmarks of Budapest: six modellers, six independent critics, six improvement rounds',
  phases: [
    { title: 'Model', detail: 'one modeller per group of neighbouring landmarks' },
    { title: 'Critique', detail: 'an independent critic compares with photographs and measures' },
    { title: 'Improve', detail: 'defects fixed, last details' },
  ],
}

const REPORT = {
  type: 'object',
  properties: {
    landmarks: { type: 'array', items: { type: 'object', properties: {
      key: { type: 'string' }, status: { type: 'string', enum: ['finished', 'usable', 'missing'] },
      triangles: { type: 'array', items: { type: 'integer' }, description: 'levels 0, 1, 2' }, kilobytes: { type: 'number' },
      checked_against: { type: 'string', description: 'which photographs and dimensions, and the result' },
      weak: { type: 'string', description: 'what is still wrong, or empty' } }, required: ['key', 'status', 'triangles', 'kilobytes', 'checked_against', 'weak'] } },
    kit_problems: { type: 'array', items: { type: 'string' }, description: 'primitives of the kit that are wrong or missing, with a proposal' },
    for_the_city: { type: 'array', items: { type: 'string' }, description: 'what other parts of the city must do so that these landmarks look right (ground, trees, lamps, crossings)' },
    advice: { type: 'string' },
  },
  required: ['landmarks', 'kit_problems', 'for_the_city', 'advice'],
}
const DEFECTS = {
  type: 'object',
  properties: {
    landmarks: { type: 'array', items: { type: 'object', properties: {
      key: { type: 'string' }, verdict: { type: 'string', description: 'would somebody from Budapest recognise it at once, and what gives it away as a model' },
      grade: { type: 'integer', description: '1 (unusable) to 10 (cannot be told from the building at 50 m)' },
      defects: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, severity: { type: 'string', enum: ['must', 'should', 'nice'] }, evidence: { type: 'string', description: 'photograph and picture, or numbers' }, fix: { type: 'string', description: 'concrete: function, numbers' } }, required: ['title', 'severity', 'evidence', 'fix'] } },
      keep: { type: 'string' } }, required: ['key', 'verdict', 'grade', 'defects', 'keep'] } },
  },
  required: ['landmarks'],
}

const COMMON = `
You are one of a team that builds "Pamacs", a skating game in the browser set in a faithful, realistic Budapest: the whole inner city, Buda and Pest. The wish of the
person who ordered it: "exactly that [Dan Luu's 'Off the Page: skate through Vancouver'], but for Budapest. Realistic, the entire city, and fast." One skates through a photoreal city, up to every wall, along ledges and railings,
over roofs, and one can also fly around it at any hour and in any weather. The 106 landmarks are what everybody will look at first and judge the whole by.

Work in the main checkout: /home/user/claude-sandbox/explorations/budapest-skate (no worktree). Read first: docs/LANDMARK_KIT.md (the modelling kit, all of it), then your section of docs/landmarks.md with its introduction, and for
one example how pipeline/kit/kit.py makes things when the manual is not enough.

How to work
- One file per landmark: pipeline/landmarks/<key>.py , where <key> is the name in docs/landmarks.md. It writes web/data/landmarks/<key>.bin and .json. If several landmarks of your group share parts, put them into pipeline/landmarks/shared_<group>.py. Change nothing else.
  Do not use git at all; the lead commits. If a primitive of the kit is wrong or missing, solve it in your own file and report it.
- Photographs: /home/user/budapest-raw/ref/landmarks/<key>/ ; open sheet.jpg first, then plan.png, then single pictures at full size. You may look for more on Wikimedia Commons through the proxy (User-Agent "budapest-game-data/1.0", no personal data, only a few requests a second) when a side is missing.
  They serve only as a reference; nothing of them goes into the game.
- Start every landmark with its proportions: outline from the map, heights from the reference (looked-up values first), number of axes, storeys, towers. Compare a preview from the same viewpoint and focal length as a photograph, side by side in one picture, before you go into detail. Wrong proportions cannot be
  repaired by ornament.
- Then detail in the order in which the eye reads: silhouette against the sky, big shadows (cornices, recesses, porticoes, arcades), openings with frames, bars and sills, balustrades and balconies, columns with capitals, statues, roof tiles and patterns, doors, steps, lamps. Everything that a skater can reach within
  20 m must be real geometry: steps, ledges, plinths, railings, parapets.
- The surfaces are drawn by the shader from the material parameters: choose pattern, size, joints, second colour and "vary" with care. A building of one flat colour looks like plastic. Real stone is stained below ledges and lighter where rain washes it; use two or three related materials (plinth, wall, trim).
- Windows: kind="window" materials show rooms, curtains and light at night by themselves. Give frames and bars.
- Night: floodlights where they are in reality (k.flood), lamps at the doors (k.lamp).
- Where the terrain does not fit (terraces, stairs, basins), use cut= or pads= of export. Buildings that your model replaces go into replaces=.
- The ground: every entry of docs/landmarks.json has "ground", the altitude for export(ground=...); use it, the terrain was improved after the text of docs/landmarks.md was written.
- The kit has grown while colleagues worked on the first half: look at their files in pipeline/landmarks/ for good solutions (figures, domes, balustrades, tiles) and import from shared_*.py what fits.
- What the first half learned about the kit: (1) the end caps of k.sweep on open paths face inwards; a corrected _sweep is in pipeline/landmarks/shared_group8.py. (2) k.fence makes coincident faces at levels 1 and 2, k.statue degenerate triangles at level 1; k.flat and k.prism refuse MultiPolygons, hip_roof works only for convex shapes; k.wall silently uses
  the wall material for an unknown fill. (3) The refinement before the light is baked splits long mouldings and can double or triple the triangles: see light_weight() in shared_4.py. (4) bake and preview take lattice sheets for solid, so glass halls turn black inside: see how nyugati_station.py solves it. (5) The renderer strengthens saturated colours: choose them duller than in the photograph. (6) Small ornament that nobody can
  touch should not be solid (see shared_4.py), but everything has to be skated on where a skater can come: steps, ledges, parapets as clean straight edges. (7) shared_4.py, shared_group8.py and the other shared files hold good pinnacles, buttresses, tracery, friezes, parapets, tiled roofs with patterns, domes, statues. (8) Two quick helpers: /tmp/claude-0/s/116568036333/scratchpad/tools/overlap.py
  lists buildings of the city that cut into a landmark and are not in replaces=; /tmp/claude-0/s/116568036333/scratchpad/tools/fast/fast.py finds faces seen from behind, with place and material, in under a minute.
- How your model stands in the city: python pack_landmarks.py <key> (seconds) puts it into the game, then node tools/shot.mjs <picture.png> --at "x,+1.7,z" --look "compass,pitch" (docs/ENGINE.md).  x is east, z is minus north.
- Weight on the wire: about 14 bytes per triangle of level 0. The whole group should stay below its limit (given below). Use mirrored and repeated parts for your own economy, but every triangle is stored, so spend them where they are seen. Flat back sides and courtyards nobody can enter stay simple, but from the air they must look right.
- The machine has 4 cores for about twenty agents. While you work use preview() from kit.kit with two or three views of 480 x 320 (seconds), and node tools/model.mjs <...> --only 0,1 for the real renderer (it queues, so be patient; run it in the background and go on). Full export and full contact sheets only when a landmark is nearly done.
  At most 2 threads. Leave no process running. Temporary files go into your own new directory under /tmp/claude-0/s/116568036333/scratchpad/.
- Python: /home/user/budapest-raw/venv/bin/python , run from pipeline/.
- Look at your pictures with the Read tool all the time. The first version that works is never good enough: go through rounds of "what gives this away as a cheap model?" and fix it.
- Errors must be loud; no silent fallbacks. Write plain English in docstrings: dimensions with their source, and what is guessed. No emojis, no italics.
- Your final answer is data for the lead, not a message to a person. State only what you verified.
`

const GROUPS = [
  { n: 7, keys: 'dohany_synagogue, national_museum, new_york_palace, parisi_udvar, madach_houses, zeneakademia, metro4_fovam', kb: 3400, note: 'The Dohany Street synagogue with its two onion domes and its striped brick is the most important of the group. The square of the national museum with its steps is a classic place for skaters. metro4_fovam: only what stands at street level (pavilions, stairs, glass roofs in the pavement); no underground hall.' },
  { n: 10, keys: 'vajdahunyad, szechenyi_bath, zoo, geological_institute', kb: 3300, note: 'Vajdahunyad castle is a collage of four styles beside the lake: silhouette first. The Szechenyi bath: yellow, long, with its domes; its open-air pool with steam is seen from the air (the pool basin and the water surface belong to your model). The blue roof of the geological institute carries the globe on its top.' },
  { n: 11, keys: 'great_market_hall, balna, corvinus, national_theatre, mupa, athletics_centre, mol_campus, sote_tower', kb: 3600, note: 'The Great Market Hall can be entered: model the inside (iron columns and trusses, gallery with its stairs, rows of stalls with goods as simple shapes and awnings, light from the high windows), leave the gates open, make it solid (solid_level=0 for the inside) so that one can skate through it and along the gallery. Its roof of coloured Zsolnay tiles must be right. The Balna: glass and steel scales.' },
  { n: 12, keys: 'keleti_station, puskas_arena, papp_laszlo_arena, groupama_arena, st_elizabeth_church, kobanya_church, kobanya_brewery', kb: 3600, note: 'Keleti station can be entered: the great hall with its iron trusses, the fan window of the front, platforms, lamps, clock; the tracks lie in the ground data; leave the gates open and make the inside solid. The Puskas Arena shows its bowl and pitch from the air.' },
  { n: 13, keys: 'applied_arts, bme_main, kelenfold_power_station, szell_kalman_ter, deli_station, ludovika, varosmajor_church, korszallo, gul_baba, tv_tower', kb: 3600, note: 'The Museum of Applied Arts with its green and yellow Zsolnay roof is the most important of the group. The TV tower on Szechenyi hill is seen from the whole city: it needs a clean silhouette at every distance and its red lamps at night.' },
  { n: 14, keys: 'st_anne_church, arpad_bridge, northern_railway_bridge, elisabeth_lookout, island_water_tower, batthyany_market, obuda_gasworks, kiraly_bath, bem_statue, aquincum, chairlift, military_amphitheatre, faluhaz', kb: 3600, note: 'The two bridges: read the part "Bridges" of the kit manual with care; the riding surface comes from the ground step, you say its altitude with deck= and model everything else; derive the altitudes from the sources and the terrain at both ends. chairlift: masts, cable, chairs and the two stations; export one chair as a model of its own (chairlift_chair) and give the line of the cable in info, the lead will move the chairs.' },
]

phase('Model')
const results = await pipeline(GROUPS,
  (g) => agent(`${COMMON}
Your group: ${g.n}. Landmarks in order of importance: ${g.keys}. Limit for the group: ${g.kb} KB of .bin files.
${g.note}
Take about 80 minutes for the group. Finish the landmarks in this order; if time runs out, the last ones may stay simple, but none may be missing: better a plain correct one than none.
Before you report, make a full contact sheet of each landmark with tools/model.mjs and look at it, and check that every level has the same materials, that nothing is magenta in the preview, and that the model fits its outline.`,
    { label: `model:${g.n}`, phase: 'Model', schema: REPORT }),
  (r, g) => r && agent(`${COMMON}
You did not build these models; you are the critic: somebody who has lived in Budapest for decades, a demanding art director and an exact measurer in one person. A colleague modelled group ${g.n}: ${g.keys}.
Their report: ${JSON.stringify(r)}
For each landmark: open the photographs, then take your own pictures of the model with tools/model.mjs and --views (same viewpoint and focal length as two or three of the photographs, one from street level at 5 to 10 m, one from the air, one at night) and put photograph and model side by side into one picture.
Check numbers against docs/landmarks.md: heights, widths, number of axes, columns, towers. Check the levels of detail 1 and 2 from their own distance (220 m, 900 m) for missing parts, holes and changed colours. Check solidity where one skates.
Work quickly: about 30 minutes for the group. Then list what keeps each from being convincing, the most important first, at most 8 per landmark, each with evidence and a concrete fix. Do not change the files. Do not list matters of taste as "must".`,
    { label: `critique:${g.n}`, phase: 'Critique', schema: DEFECTS }).then((c) => ({ built: r, critique: c })),
  (x, g) => x && x.critique && agent(`${COMMON}
Group ${g.n}: ${g.keys}. Limit for the group: ${g.kb} KB of .bin files. ${g.note}
A colleague modelled these landmarks and a critic examined them. Improve them now, about 60 minutes, the most visible things first.
Report of the modeller: ${JSON.stringify(x.built)}
Findings of the critic: ${JSON.stringify(x.critique)}
Fix every "must" and "should" (if you disagree with one, say why with evidence), then go on improving what you see yourself. Check with pictures after each step, side by side with photographs. At the end export all of them again, look at a full contact sheet of each, and report the final state in full (it replaces the first report).`,
    { label: `improve:${g.n}`, phase: 'Improve', schema: REPORT }).then((f) => ({ group: g.n, final: f, critique: x.critique })),
)
return results.map((r, i) => r ?? { group: GROUPS[i].n, failed: true })
