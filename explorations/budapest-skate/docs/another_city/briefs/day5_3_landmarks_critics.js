export const meta = {
  name: 'budapest-landmarks-finish',
  description: 'The 62 landmarks that nobody has checked yet: four critics who compare with photographs, repair and finish them',
  phases: [{ title: 'Critique and repair', detail: 'four pairs of eyes, each for two or three groups' }],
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
- The machine has 4 cores for about seven agents. While you work use preview() from kit.kit with two or three views of 480 x 320 (seconds), and node tools/model.mjs <...> --only 0,1 for the real renderer (it queues, so be patient; run it in the background and go on). Full export and full contact sheets only when a landmark is nearly done.
  At most 2 threads. Leave no process running. Temporary files go into your own new directory under /tmp/claude-0/s/116568036333/scratchpad/.
- Python: /home/user/budapest-raw/venv/bin/python , run from pipeline/.
- Look at your pictures with the Read tool all the time. The first version that works is never good enough: go through rounds of "what gives this away as a cheap model?" and fix it.
- Errors must be loud; no silent fallbacks. Write plain English in docstrings: dimensions with their source, and what is guessed. No emojis, no italics.
- Your final answer is data for the lead, not a message to a person. State only what you verified.
- State on 26 December: all 106 landmarks exist as files; groups 2, 4, 5, 6 and 8 are finished. Yours were modelled and then stopped by a restart or a pause before an independent look; some were being exported at that moment. The machine is much freer than before: a picture takes about a minute, an export some minutes.
- The heights of the ground were repaired today, 26 December, and are final (docs/sources/terrain.md). docs/landmarks.json has the new "ground" of every landmark. Models that were exported before stand on the old ground.
  python landmark_fit.py [names] (in pipeline/) lists for every model how far its zero level lies from the bare ground, and for every pad how high the step round it is.
- After your exports run python pack_landmarks.py (it packs only what changed) and look at the models in the real city: node tools/shot.mjs with --query "parts=City,Nearby,Marks,Trees,Models,Props,Landmarks,Far,Lamps,Solid,Probe,Lights,Clouds".
- pack_landmarks.py writes a new, smaller file format since this morning, into /home/user/budapest-build/web2/sights (the folder /home/user/budapest-build/web is old, leave it alone). The game may weigh at most 256 MiB in all and stands at 214, so do not spend kilobytes on what nobody sees.
- Another team repairs trams, cars and people at the same time in other worktrees; do not touch pipeline/pack_*.py, web/src or docs other than your report.
- When you change the outline, cut=, pads= or replaces= of a landmark, say so in "for_the_city" with its key: the lead must then pack the ground and houses round it again.
- Split slow work into parts and never let a command run longer than ten minutes. Write down intermediate results (list of faults, grades, what is done) in your scratch directory, so that a restart loses little.
- Stop only programs that you started yourself, by process id, never by name.
`

const TEAMS = [
  { key: 'parliament-castle', groups: '1 (parliament, szabadsag_ter, palace_of_justice, academy_of_sciences, postal_savings_bank, national_unity_memorial, shoes_danube) and 3 (buda_castle, castle_garden_bazaar, siklo_tunnel with castle_tunnel, riding_hall, sandor_palace, carmelite_monastery)', more: 'The Parliament and the Castle are the two most famous silhouettes of the city; they decide. The sources of parliament, academy_of_sciences, postal_savings_bank and buda_castle are newer than their exports: check that they are sound, finish the change that was under way (levels 1 and 2: slits below ledges) and export them. Look at both from the other bank, by day and floodlit at night.' },
  { key: 'pest-east', groups: '7 (dohany_synagogue, national_museum, new_york_palace, parisi_udvar, madach_houses, zeneakademia, metro4_fovam), 9 (heroes_square, museum_fine_arts, mucsarnok, ethnography_museum, house_of_music, ice_rink, music_fountain, memorial_1956) and 10 (vajdahunyad, szechenyi_bath, zoo, geological_institute)', more: 'The sources of national_museum, vajdahunyad and szechenyi_bath are newer than their exports: check, finish, export.' },
  { key: 'pest-south', groups: '11 (great_market_hall, balna, corvinus, national_theatre, mupa, athletics_centre, mol_campus, sote_tower) and 12 (keleti_station, puskas_arena, papp_laszlo_arena, groupama_arena, st_elizabeth_church, kobanya_church, kobanya_brewery)', more: 'The source of great_market_hall is newer than its export: check, finish, export. Keleti station and the Great Market Hall are entered in reality: if their halls are hollow, one should be able to skate through them (gates open, floor flat, light inside).' },
  { key: 'buda-north', groups: '13 (applied_arts, bme_main, kelenfold_power_station, szell_kalman_ter, deli_station, ludovika, varosmajor_church, korszallo, gul_baba, tv_tower) and 14 (st_anne_church, arpad_bridge, elisabeth_lookout, island_water_tower, batthyany_market, obuda_gasworks, northern_railway_bridge, kiraly_bath, bem_statue, aquincum, chairlift with chairlift_chair, military_amphitheatre, faluhaz)', more: 'The source of gul_baba is newer than its export: check, finish, export. The two bridges must meet their roads and tracks at both ends. The chairs of the lift should move: chairlift_chair is a model of its own; web/src/world/landmarks.js shows how the Budapest Eye turns, add the chairs there in the same spirit (info of chairlift holds the cable).' },
]
phase('Critique and repair')
const out = await parallel(TEAMS.map((t) => () => agent(`${COMMON}

You did not model these buildings. First you are their critic: somebody from Budapest with the eye of an architect and the ruler of a surveyor. Then you repair them. Your landmarks: groups ${t.groups}. Files: pipeline/landmarks/<key>.py and the shared_*.py of these groups.
${t.more}
1. Look at all of them first: sheets with tools/model.mjs, and in the real city, level 0, 1 and 2, day and night, each beside its photographs. Write a list with a grade from 1 to 10 and the faults for each: proportion, silhouette, missing features named under "Must have" in docs/landmarks.md, colour, holes, back faces, blocked doors, floating or buried feet, jumps between levels, double walls with the city, collision mesh with invisible walls.
2. Repair in the order in which visitors look: famous and visible from afar first; for each landmark first what makes it wrong, then what makes it poor. Everything with a grade below 6 must rise. Do not polish what is good already.
3. At the end every source must be exported, pack_landmarks.py run, and one last picture of each in the city looked at.
Budget: a landmark at most 90,000 triangles at level 0 (the largest) and usually below 30,000; level 2 below 4,000. Take about two hours. Leave no process running.`, { label: `finish:${t.key}`, phase: 'Critique and repair', schema: REPORT })))
return out.map((r, i) => ({ team: TEAMS[i].key, report: r }))
