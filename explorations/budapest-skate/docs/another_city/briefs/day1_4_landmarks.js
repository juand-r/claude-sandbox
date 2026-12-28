export const meta = {
  name: 'budapest-landmarks',
  description: 'Model the 106 landmarks of Budapest: 14 modellers, 14 independent critics, 14 improvement rounds',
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
- Weight on the wire: about 14 bytes per triangle of level 0. The whole group should stay below its limit (given below). Use mirrored and repeated parts for your own economy, but every triangle is stored, so spend them where they are seen. Flat back sides and courtyards nobody can enter stay simple, but from the air they must look right.
- The machine has 4 cores for about twenty agents. While you work use preview() from kit.kit with two or three views of 480 x 320 (seconds), and node tools/model.mjs <...> --only 0,1 for the real renderer (it queues, so be patient; run it in the background and go on). Full export and full contact sheets only when a landmark is nearly done.
  At most 2 threads. Leave no process running. Temporary files go into your own new directory under /tmp/claude-0/s/116568036333/scratchpad/.
- Python: /home/user/budapest-raw/venv/bin/python , run from pipeline/.
- Look at your pictures with the Read tool all the time. The first version that works is never good enough: go through rounds of "what gives this away as a cheap model?" and fix it.
- Errors must be loud; no silent fallbacks. Write plain English in docstrings: dimensions with their source, and what is guessed. No emojis, no italics.
- Your final answer is data for the lead, not a message to a person. State only what you verified.
`

const GROUPS = [
  { n: 1, keys: 'parliament, szabadsag_ter, palace_of_justice, academy_of_sciences, postal_savings_bank, national_unity_memorial, shoes_danube', kb: 6500, note: 'The Parliament is the most important model of the whole game: seen from everywhere along the river, by day and floodlit at night. Give it half of your time: 250 to 300 thousand triangles at level 0, about 30 thousand at level 1, 4000 at level 2. Build bays as functions (one window axis of the river front with buttress, pinnacle, tracery), then repeat. The dome with its ribs, the small gables round its foot, the spires and hundreds of pinnacles make the silhouette.' },
  { n: 2, keys: 'chain_bridge, liberty_bridge, margaret_bridge, elisabeth_bridge, rakoczi_bridge, petofi_bridge, southern_railway_bridge, k_bridge', kb: 4000, note: 'Read the part "Bridges" of the kit manual with care: the riding surface comes from the ground step, you say its altitude with deck=, and you model everything else. The altitudes you give decide how the whole crossing feels on skates, so derive them from the sources (underside of the deck in the Danube Commission album plus the thickness of the deck, laser points, the terrain at both ends) and write the derivation down. Chains and top girders are classic lines for the skater: make them smooth, continuous, at their true width, and solid.' },
  { n: 3, keys: 'buda_castle, castle_garden_bazaar, siklo_tunnel, riding_hall, sandor_palace, carmelite_monastery', kb: 4500, note: 'The palace stands on terraces and retaining walls that the terrain model does not know: model the walls, terraces, stairs and ramps between the palace and the river, use cut= and pads= so that one can skate there, and fit the edges to the terrain (site.ground). The tunnel: model the two gates and leave the opening free; the tube itself comes from the ground step.' },
  { n: 4, keys: 'matthias_church, fishermans_bastion, finance_ministry, szilagyi_church, magdalene_tower, national_archives', kb: 4000, note: "The Fisherman's Bastion is one of the best places to skate in the whole city: stairs, arcades, parapets, terraces must be real, walkable and solid (solid_level=0 for it). The roof pattern of the Matthias Church must be right: look at it closely." },
  { n: 5, keys: 'gellert_bath, citadella, liberty_statue, gellert_monument, rudas_bath, cave_church, szent_imre_church, metro4_gellert', kb: 3300, note: 'The Liberty Statue is seen from half of the city against the sky: its silhouette matters most; blobs() makes organic shapes. The last run of the game starts at the Citadella and leads down the hill past the Gellert monument, so terraces, walls and stairs there are important. metro4_gellert: only what stands at street level (pavilion, entrances); no underground hall.' },
  { n: 6, keys: 'st_stephens_basilica, gresham_palace, klotild_palaces, vigado, budapest_eye, promenade_hotels, inner_city_church', kb: 3500, note: 'The square before the Basilica is one of the first places the player sees. The Eye turns slowly: export the wheel (rim, spokes, cabins) as a second model named budapest_eye_wheel with its origin on the axle, and give the position and axis of the axle in info={...}; the lead will rotate it.' },
  { n: 8, keys: 'opera, nyugati_station, kodaly_korond, vigszinhaz, house_of_terror, lehel_market, szent_istvan_park', kb: 3500, note: 'Nyugati station can be entered: the great iron hall with its columns, trusses, glass gable, platforms and lamps is a place to skate through, so model it inside as well (tracks lie in the ground data; the hall is open to the north). Leave the gates open.' },
  { n: 9, keys: 'heroes_square, museum_fine_arts, mucsarnok, ethnography_museum, house_of_music, ice_rink, music_fountain, memorial_1956', kb: 3500, note: 'Heroes Square is where the skaters of Budapest really meet. The figures of the seven chieftains on horseback, the archangel on the column, the statues between the columns and the chariots decide whether it is recognised: work on the figures (blobs, horse_rider, statue with your own poses). The roof of the Ethnography Museum is a slope one can ride: smooth and solid (solid_level=0).' },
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
