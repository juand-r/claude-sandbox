export const meta = {
  name: 'check-the-packed-city',
  description: 'Version 6 is packed: play it, test it and look at it in the middle and in the outer quarters, then repair',
  phases: [
    { title: 'Check and repair', detail: 'tasks, page tests and tablet; views in the middle; views in the outer quarters' },
  ],
}
const R = '/home/user/claude-sandbox/explorations/budapest-skate'
const S = '/tmp/claude-0/s/116568036333/scratchpad'
const REPORT = {
  type: 'object',
  properties: {
    branch: { type: 'string' }, commit: { type: 'string' }, worktree: { type: 'string' },
    must: { type: 'array', items: { type: 'object', properties: { what: { type: 'string' }, place: { type: 'string', description: 'as for tools/shot.mjs: --at x,+h,z --look deg,up --hour ...' }, cause: { type: 'string' }, picture: { type: 'string' }, state: { type: 'string', enum: ['repaired', 'open'] } }, required: ['what', 'place', 'cause', 'picture', 'state'] }, description: 'faults that a player who knows Budapest notices at once, or that stop him: worst first' },
    should: { type: 'array', items: { type: 'string' }, description: 'smaller faults with place and cause' },
    good: { type: 'array', items: { type: 'string' }, description: 'what was looked at or played and is right' },
    tests: { type: 'array', items: { type: 'string' }, description: 'each test that ran: name, result, numbers' },
    lead_must: { type: 'array', items: { type: 'string' }, description: 'commands the lead must run after the merge, in order, and for which regions' },
    unchecked: { type: 'array', items: { type: 'string' } },
    record: { type: 'string', description: 'what you changed in docs/another_city, or what it should say' },
  },
  required: ['branch', 'commit', 'worktree', 'must', 'should', 'good', 'tests', 'lead_must', 'unchecked', 'record'],
}
const HEAD = (area) => `You check Pamacs, a skating game in the browser set in a faithful, realistic Budapest, before it is published as version 6. Your area is "${area}". S = ${S}.
Read first, in this order: ${R}/docs/handover/round6/common.md (what everybody has to know), ${R}/docs/handover/round6/resume.md (what is different today; where the two differ this one is right), ${R}/docs/handover/round6/checks.md (the brief of this area; three of you share it), ${R}/docs/handover/issues.md (what is known already).
You are in a git worktree of your own: git checkout -b round6b-${area} claude/gallant-galileo-egxsnh. The whole city is packed with everything of round 6 that was finished on 28 December: ${S}/r6/lead/base_ready exists, /home/user/budapest-build/web2 is that city. Use it as it is (read only: export DATA_DIR=/home/user/budapest-build/web2); take own_build only if you have to pack something yourself.
At the same time others work on: details of the 35 new buildings and their direct neighbours, roofs, styles of houses, windows of offices and panel blocks, the traffic jam at Oktogon, the number of people, leaning trees, far shadows, courtyards. Do not repair those; name what you see of it only if it is new.
The person plays on a large iPad (tier low, 1366x1024, touch), knows Budapest well and looks at single houses and shops.
Save your first list of faults, worst first, within your first 40 minutes: ${S}/r6b/checks/${area}.md, with exact places and pictures in ${S}/r6b/checks/${area}/. The lead reads it while you go on. Then repair what you can: program, data, tests; one cause at a time, and prove each with a picture or a test. What needs a new packing of the whole city goes into lead_must.\n\n`
const TAIL = `\nLeave no process running at the end. Keep your worktree. Time: about two hours. Return the report: only what you verified.`

const AREAS = [
  ['play', `1. The long tests on the new city, in parts of about ten minutes through $S/bin/turn: ROBOT_MINUTES=5 ROBOT_LANDMARKS=all node --test tests/skate_robot.test.mjs with four different ROBOT_SEED; tests/enemy_city.test.mjs; tests/landmark_ways.test.mjs, tests/landmark_solids.test.mjs (they read web/data of the main checkout: link it into your worktree with $S/bin/own_models).
   The "hole" in the Széchenyi Bath is explained and closed by the lead (docs/SKATING.md, place()): he had been set down inside the building. Try 200 chance places around each of the 141 models with ${S}/r6b/lead/inside.mjs <part> <parts> (it prints where he is set down without a way out) and repair what is left.
2. All 40 tasks (tests/missions_play.mjs, then --reach --all) and the repairs of point 1 of checks.md.
3. The tests in the page, tests/ui_pages.mjs, play_page.mjs, visit_page.mjs (point 3).
4. The tablet (point 4): the whole interface with touch, in Chromium and once in WebKit (tools/webkit.mjs). Then docs/another_city/scripts/late_programs.mjs on a release folder (node tools/release.mjs <empty folder>, in your scratch folder, with DATA_DIR of the new city).`],
  ['middle', `Look at the middle of the city with the eyes of somebody who lives there. First the places that the person named, each from two or three places where one would stand, tier low 1366x1024:
   - the walls along the Danube that are not there in reality, and the gangway to the boat: their screenshot is /root/.claude/uploads/5b749c27-a268-5920-884b-8228672184cd/df493969-image.png (camera at 341.8,109,-466.8 look 126,-7.4). Are the walls gone, does the gangway reach the quay, can one skate onto the boat and back (tests/skate_world.mjs shows how to ride without a browser)? Then all other landing stages between Margaret Bridge and Liberty Bridge, on both banks.
   - Hotel Memories Budapest, Wesselényi utca 4: its sign belongs at x 1522.8, z 147.6 on the wall, next to its door; and the signs of thirty other hotels, cafés and shops taken by chance in districts V, VI and VII against the map (pipeline/shops_check.py).
   - Kádár Étkezde, Klauzál tér 9 (x 1845.3, z -194.8): compare with the brief ${R}/docs/handover/round6/kadar.md and the photographs named there, point by point: the front, the window with its one broad pane facing out, the oval signs, the plain bright room behind the glass. You did not build it: say what is wrong.
   - rooms behind the windows of forty shops and restaurants of different kinds: does a restaurant look like a restaurant, a chemist like a chemist?
   Then 24 views: Fisherman's Bastion, Castle terrace, Szentháromság tér, Clark Ádám tér, Batthyány tér, Parliament from there and Kossuth tér, Szabadság tér, Basilica, Deák tér, Vörösmarty tér, Váci utca, the quay before Vigadó, Great Market Hall, Fővám tér, Kálvin tér, Astoria, Blaha Lujza tér, Oktogon, Opera, Liszt Ferenc tér, Gozsdu udvar, Dohány synagogue, Nyugati, Keleti; by day, six of them at dusk and at night, two in rain. Photographs beside them where you can (common.md).`],
  ['outer', `Look at everything outside of the middle with the eyes of somebody who lives there, tier low 1366x1024, from the pavement and eight times from the air:
   - ground, which was computed anew for the whole city and has never been seen outside of eleven regions: both quays from Óbuda to Lágymányos, the lower quay below Liberty Bridge (it was hilly), Ráday Gedeon utca (it was far too steep; at the foot of its ramp a pale kerb ran across the street), Fővám tér, pavements beside slopes (Gellért Hill, Castle Hill, Rózsadomb, Naphegy), stairs of all kinds, the footbridge at 2255,3134, the ramps of all bridges, cars that float above or sink into the road, the edges where two regions meet. docs/handover/reports/round6_land.txt, list OPEN, names the places that its maker could not check.
   - twenty-four views: Heroes' Square, Városliget with the castle, Széchenyi Bath, Zoo, Andrássy út at Kodály körönd, Margaret Island (two), Pozsonyi út, Újlipótváros, Óbuda Fő tér, Aquincum, a housing estate in Óbuda and one in Kelenföld, Széll Kálmán tér, Rózsadomb, Pasarét, Gellért Hill and Citadel, Hotel Gellért, Bartók Béla út, Móricz Zsigmond körtér, Kopaszi gát, Müpa and National Theatre, Népliget, Kőbánya, Kerepesi cemetery, Örs vezér tere, Zugló.
   - a second list by chance: forty addresses drawn from all thirteen districts (docs/another_city/scripts/views_across_the_city.mjs does this), small pictures, sheets of twelve: what gives the game away first?`],
]
phase('Check and repair')
return parallel(AREAS.map(([area, text]) => () => agent(HEAD(area) + text + TAIL, { label: `check:${area}`, phase: 'Check and repair', schema: REPORT, isolation: 'worktree' })))
