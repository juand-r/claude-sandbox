export const meta = {
  name: 'budapest-landmarks-new-ground',
  description: 'Sets the landmark models on the repaired ground: Castle hill, bridges, Gellert hill and the rest',
  phases: [{ title: 'Set on the ground', detail: 'three pairs of hands: Castle, bridges, Gellert hill and others' }],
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
- State on 26 December: all 106 landmarks exist as files; groups 2, 4, 5, 6 and 8 are finished. Yours were modelled and then stopped by a restart or a pause before an independent look; some were being exported at that moment. The machine is much freer than before: a picture takes about a minute, an export some minutes.
- The heights of the ground were repaired today, 26 December, and are final (docs/sources/terrain.md). docs/landmarks.json has the new "ground" of every landmark. Models that were exported before stand on the old ground.
  python landmark_fit.py [names] (in pipeline/) lists for every model how far its zero level lies from the bare ground, and for every pad how high the step round it is.
- After your exports run python pack_landmarks.py (it packs only what changed) and look at the models in the real city: node tools/shot.mjs with --query "parts=City,Nearby,Marks,Trees,Models,Props,Landmarks,Far,Lamps,Solid,Probe,Lights,Clouds".
- Stop only programs that you started yourself, by process id, never by name.
`


const TEAMS = [
  { key: 'castle', list: 'siklo_tunnel and castle_tunnel (together with the square Clark Adam ter, which is now 5 to 6 m lower), carmelite_monastery, sandor_palace, castle_garden_bazaar, buda_castle, riding_hall, matthias_church, fishermans_bastion, finance_ministry, szilagyi_church, magdalene_tower, national_archives', more: 'The end of the Chain Bridge at Clark Adam ter is at 107.7 m (a colleague does the bridge at the same time). The streets now lie where they should: the models have to meet them. The inside of the Castle tunnel falls 6.1 m towards the Danube over its 350 m. Matthias Church, Fishermans Bastion and the square between them must share one level.' },
  { key: 'bridges', list: 'chain_bridge, liberty_bridge, elisabeth_bridge, margaret_bridge, rakoczi_bridge, petofi_bridge, southern_railway_bridge, k_bridge, arpad_bridge, northern_railway_bridge', more: 'z = 0 of a bridge is the water at 96.5 m, that stays. What changes are the ramps, the pads and the last pieces of deck, stairs and parapets at both ends, so that roads, pavements and tracks of the city go over into the bridge without a step (below 5 cm) and without a hump. pipeline/surface.py gives the ground and the decks. Look at each end from the eyes of a skater.' },
  { key: 'gellert-and-rest', list: 'cave_church, gellert_monument, gellert_bath, citadella, liberty_statue, rudas_bath, szent_imre_church, metro4_gellert, elisabeth_lookout, athletics_centre, parliament, balna, national_theatre, corvinus, mol_campus, kobanya_church, kobanya_brewery, puskas_arena, mupa, vajdahunyad, szell_kalman_ter, deli_station, gul_baba, metro4_fovam, shoes_danube, great_market_hall, chairlift, and all other models in the list of landmark_fit.py whose zero level or pads are off by more than 0.3 m and that are not in this list of colleagues: Castle hill (siklo_tunnel, castle_tunnel, carmelite_monastery, sandor_palace, castle_garden_bazaar, buda_castle, riding_hall, matthias_church, fishermans_bastion, finance_ministry, szilagyi_church, magdalene_tower, national_archives) and bridges', more: 'Many of these need nothing but a new export with the new ground; where place.y differs from the terrain on purpose (a building set into a slope), leave it.' },
]
phase('Set on the ground')
const out = await parallel(TEAMS.map((t) => () => agent(`${COMMON}

Your task now is not to improve these models but to set them on the repaired ground, quickly and correctly, because the whole city is packed again right after you: ${t.list}.
${t.more}
1. Run landmark_fit.py for them and look at the sources: zero level (GROUND, ground=), pads, cut, terraces and stairs with fixed altitudes. A step round a pad is right only where the model really has a wall, a quay or stairs there.
2. Change the altitudes in pipeline/landmarks/<key>.py (and the shared files of the group) so that doors, pavements, squares and streets meet; keep the shape of the buildings. Take altitudes from docs/landmarks.json, packlib.Terrain(pads=False) and pipeline/surface.py instead of writing numbers by hand where that is possible.
3. Export (kit.export; the bake of the light may take minutes, run two at once at most), then run landmark_fit.py again and compare. For a quick look: python pack_landmarks.py <key>, then repack the ground of the regions concerned into a test folder (docs/STREET.md, near_test.py shows how) or trust the numbers when they are clear.
4. If decks or pillars depend on your models (deck=), say so in the report: the lead runs decks.py, pillars.py and buildings_walls.py afterwards.
Take about 45 minutes. Severe ones first. Do not touch models that are right. Report for each model: old and new level, the largest step that is left and why. Leave no process running.`, { label: `ground:${t.key}`, phase: 'Set on the ground', schema: REPORT })))
return out.map((r, i) => ({ team: TEAMS[i].key, report: r }))
