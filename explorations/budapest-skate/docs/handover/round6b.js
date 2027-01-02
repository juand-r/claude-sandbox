export const meta = {
  name: 'round-6-goes-on',
  description: 'Missing details of the 35 new buildings and their neighbours, street life, roofs, readings of houses and estates, then the houses',
  phases: [
    { title: 'Known buildings', detail: 'four pairs of fresh eyes: photograph beside model, add what is missing, then the direct neighbours' },
    { title: 'Street and roofs', detail: 'jam at Oktogon, number of people, leaning trees, far shadows; true roofs from the aerial photograph' },
    { title: 'Readings', detail: 'the 648 houses that are still unread, a blind second reading, 20 housing estates' },
    { title: 'Houses', detail: 'offices 1957 to 1990, panel blocks, readings into the game' },
  ],
}
const R = '/home/user/claude-sandbox/explorations/budapest-skate'
const S = '/tmp/claude-0/s/116568036333/scratchpad'
const REPORT = {
  type: 'object',
  properties: {
    branch: { type: 'string', description: 'name of your branch, or "none" if you changed nothing in the repository' },
    commit: { type: 'string', description: 'last commit; everything committed' },
    worktree: { type: 'string', description: 'absolute path of the game folder in your worktree' },
    done: { type: 'array', items: { type: 'object', properties: { what: { type: 'string' }, cause: { type: 'string', description: 'what was wrong and why' }, checked: { type: 'string', description: 'how you know that it is right now: picture, count, test' } }, required: ['what', 'cause', 'checked'] } },
    open: { type: 'array', items: { type: 'string' }, description: 'what is still wrong, with place and cause, and what you did not check' },
    data: { type: 'array', items: { type: 'string' }, description: 'absolute paths of results that are not in git (models, tables), and where they belong' },
    pictures: { type: 'array', items: { type: 'string' }, description: 'absolute paths: photograph beside game, before and after' },
    lead_must: { type: 'array', items: { type: 'string' }, description: 'commands or copies the lead must run after the merge, in order' },
    size: { type: 'string', description: 'what it costs: bytes in the packed game, triangles, textures' },
    record: { type: 'string', description: 'what you changed in docs/another_city, or what it should say' },
  },
  required: ['branch', 'commit', 'worktree', 'done', 'open', 'data', 'pictures', 'lead_must', 'size', 'record'],
}
const HEAD = (area) => `You work on Pamacs, a skating game in the browser set in a faithful, realistic Budapest. Your area is "${area}". S = ${S}.
Read first, in this order: ${R}/docs/handover/round6/common.md (what everybody has to know), ${R}/docs/handover/round6/resume.md (what is different today; where the two differ this one is right).
You are in a git worktree of your own. First command: git fetch is not needed; git checkout -b round6b-${area} claude/gallant-galileo-egxsnh, then look with git log -1 that you stand on the newest commit of that line.
Everything you write is read later by people who know nothing of your way there: plain words, no labels of your own.\n\n`
const TAIL = `\nLeave no process running at the end, keep your worktree. Return the report: only what you verified.`

const KNOWN = [
  { key: 'quarter', models: 'operetta_theatre, kazinczy_synagogue, rumbach_synagogue, parizsi_nagyaruhaz, drechsler_palace, urania_theatre, mai_mano_house',
    extra: 'Neighbours that one sees with them: both sides of Nagymező utca between Andrássy út and Mozsár utca (the Operetta Theatre, its neighbours, Thália, Moulin Rouge), the houses left and right of Párizsi Nagyáruház and opposite, the corner houses at the Opera, Kazinczy utca beside the synagogue, Rákóczi út beside the Uránia.' },
  { key: 'city', models: 'hotel_astoria, gerbeaud_house, torok_bank_house, rozsavolgyi_house, servite_church, thonet_house, orthodox_cathedral, university_church, franciscan_church, reformed_kalvin',
    extra: `Begin with the crossing at Astoria: it is the example of the person. Look at ${S}/r6/lead/status/astoria_compare.jpg (game at the top left, photographs of 2023 to 2025 around it) and at the first entry of "Landmarks: what one sees" in docs/handover/issues.md. Károly körút 2 (w228693186), the pink house with the white stucco, the bay and the dome on the corner, gets a model of its own; so does Múzeum körút 1/b with its front of blue-green glass (w241524022) if the rules cannot show it; then the tall lamps with five arms and the railings round the stairs to the underpass.
You are also the owner of the kit (pipeline/landmarks/kit.py and its parts) and of the shader of the models (web/src/world/models.js) in this round. One fault that all 35 models share: their windows are dark holes with dark frames, while in the photographs one sees white or pale frames and panes that reflect the sky or show pale curtains and blinds. Solve that first and for all models at once, within forty minutes, so that the others can export with it: write into ${S}/r6b/known/wishes.md what they have to do. Commit it on your branch and name the commit there, so that the other three can take it with git cherry-pick. The second shared fault: the pattern "panes" is not drawn on materials that are no windows (issues.md, "Joints that are not drawn"). Look into wishes.md every half hour.
Neighbours that one sees with them: Vörösmarty tér all round, Szervita tér all round, Petőfi tér, Ferenciek tere, Kálvin tér, Egyetem tér.` },
  { key: 'lipot', models: 'ministry_agriculture, bedo_house, adria_palace, white_house, danube_palace, st_francis_church, st_joseph_church, corvin_cinema, erkel_theatre',
    extra: 'Neighbours that one sees with them: Kossuth tér north and south of the Parliament, Honvéd utca beside the Bedő house, Szabadság tér beside the Adria palace, Zrínyi utca between the Basilica and the Danube Palace, Bakáts tér, Horváth Mihály tér, the houses round the Corvin cinema, II. János Pál pápa tér beside the Erkel theatre. The ground round Saint Joseph and round the Erkel theatre has to be looked at in the packed city (the map outline of both is too small).' },
  { key: 'buda', models: 'hilton_budapest, old_town_hall, capuchin_church, saint_francis_wounds, taban_church, krisztina_church, archduke_joseph_palace, red_cross_headquarters, franciscan_church_margit',
    extra: 'Neighbours that one sees with them: Hess András tér and Szentháromság tér all round, Dísz tér, Corvin tér, Fő utca beside the two churches, Krisztina tér, Döbrentei tér and Szarvas tér below the Tabán church, Margit körút beside the Franciscans. Known from the makers: on the river side of the Hilton the ground of the game is about 2 m too high, and its bays end 2.3 m above it.' },
]
const known = (g) => agent(HEAD(`known-${g.key}`) + `Then read docs/handover/round6/known.md, docs/LANDMARK_KIT.md, docs/sources/known_${g.key}.md, docs/handover/reports/round6_known_${g.key}.txt (what the makers say is guessed and weak), and in docs/handover/issues.md the section "Landmarks: what one sees".

You did not build these models. You have lived in Budapest for decades, you are a demanding art director and an exact measurer, and you use the kit yourself. The person who ordered the game looked at pictures of them and wrote: "some of the game designs you sent (eg the last building in the last image you sent) are still missing details." That is your task.
Your models: ${g.models}.
${g.extra}

1. For every model: the newest photographs open (lists in docs/sources/known_${g.key}.md, files in /home/user/budapest-raw/ref/known/<key>/, more with near_photos.py), beside a picture of the model from the same place with the same angle of view (preview() of the kit; tools/model.mjs; in the street as soon as the base is ready). Write down what somebody who knows the building would miss: frames and glass, joints and stains and lively colour of the stone, depth of pilasters, ledges, hoods and brackets, balconies with their real railings, ornament, statues, dormers, chimneys, gutters, lamps, flags, awnings, big letters that belong to the look of the house, shop fronts on the ground floor, doors. Save this list in ${S}/r6b/known/${g.key}/missing.md, each line with the photograph that shows it.
2. Repair, what one sees first from the pavement across the street first. All of it must still work at tier low from 20 m and from 200 m: put the detail into the shape where it throws a shadow or stands against the sky, into the material where it is flat. The limits of triangles in known.md may be exceeded by a third where it is seen; say so. Names of today (shops, hotels, theatres) are not part of a model: they belong to the layer of signs (pipeline/pack_names.py and its table of places with a look of their own, docs/STREET.md); there they can have their true form, also letters on an iron frame on a roof or over a canopy.
3. Then the direct neighbours: every house that stands in the same view within about 60 m. Photograph beside game. What the rules can show, write as entries into docs/facades.json (landmark_facades; the words that the program understands are in WORDS in pipeline/facade_rules.py and in ${S}/v6/read/README.md). A house that the rules cannot show and that everybody sees gets a model of its own, simple at the back, exact at the front. At most five new models for your group; say which and why.
4. Look at your own work once more as a stranger, at tier low 1366x1024, by day, at dusk and at night, and at levels 1 and 2 from their own distance. Put photograph, before and after side by side for each building: ${S}/r6b/known/${g.key}/compare_<key>.jpg.
Copy each finished .bin and .json to ${S}/r6b/known/${g.key}/models/ at once. Keep docs/sources/known_${g.key}.md up to date (photographs, what was added, what is still guessed). Tests: tests/landmark_solids.test.mjs and tests/landmark_ways.test.mjs for your models. Time: about two and a half hours.` + TAIL,
  { label: `known:${g.key}`, phase: 'Known buildings', schema: REPORT, isolation: 'worktree' })

const street = () => agent(HEAD('street') + `Then read docs/handover/round6/street.md, your brief, and do it: the jam at Oktogon and the rule for all crossings; how many people in ordinary streets, by class of street and hour; trees that lean; shadows beyond 1.3 km. Nothing of it has been begun. What the lead found out since: the map of shadows for the whole city is never drawn because web/src/render/renderer.js:168 asks for g.cityReady, which nothing sets; at tier low the textures must not grow (a smaller map, or the same memory used otherwise).
Traffic and people can be tested without pictures from the first minute on (node tests, DATA_DIR of the old city works for lanes and crossings; see tests/traffic.test.mjs). The trees and the shadows need pictures: after the base is ready. Time: about two and a half hours. Write what you learned into docs/STREET.md, docs/PEOPLE.md, docs/TREES.md, docs/ENGINE.md.` + TAIL,
  { label: 'street', phase: 'Street and roofs', schema: REPORT, isolation: 'worktree' })

const roofs = () => agent(HEAD('roofs') + `Then read docs/handover/round6/roofs.md, your brief, docs/handover/reports/round6_roofs_state.txt (where the owner before you stopped: the lean of the photographs is solved and is in pipeline/roofs_lean.py and roofs_look.py; nothing of the reading, the classifier, the colours and the step that buildings.py reads exists yet) and the work folder ${S}/r6/roofs (notes.md, dev/, top/). Go on from there and finish the brief: covering, colour, flat or pitched, what changed since 2016, shares for what stays unknown, tags against photograph, the module pipeline/roofs_seen.py with its test, the credit, six sheets with photograph and game side by side.
One flies in this game, and from above the roofs are most of the city; so the six sheets are what counts. In the state file it says: Rózsadomb is mostly flat grey roofs in reality and tiles in the game; halls of industry are big, white and pale in reality and dark in the game.
The pictures of the game from above need the base of the lead; until then work on the photographs and the table. Time: about two and a half hours.` + TAIL,
  { label: 'roofs', phase: 'Street and roofs', schema: REPORT, isolation: 'worktree' })

const READ = {
  type: 'object',
  properties: { files: { type: 'array', items: { type: 'string' } }, houses: { type: 'integer', description: 'read by you now' }, unseen: { type: 'integer', description: 'of these, photograph shows no front' },
    blind: { type: 'string', description: 'blind second reading: how many, share with the same style letter, same colour letter, storeys within one; where the two readers differ most' },
    learned: { type: 'array', items: { type: 'string' }, description: 'what whoever builds houses in the game should know: habits of quarters, details that come again and again and that the vocabulary lacks, houses that deserve a model of their own (address, why)' },
    open: { type: 'array', items: { type: 'string' } } },
  required: ['files', 'houses', 'unseen', 'blind', 'learned', 'open'],
}
const reader = (name, mine, blind) => agent(`You read photographs of houses for Pamacs, a skating game in a faithful Budapest. You know the building history of the city well. S = ${S}.
Your guide is ${S}/v6/read/README.md (letters, phrases, form of the files); read it all, and ${S}/v6/read26/README.md if batch 6 is yours. This work was paused on 28 December and goes on now: notes that say PAUSE no longer count. Any request to another server uses the neutral User-Agent data-fetch/1.0, one a second at most, and obeys 429; no other sites than Wikimedia Commons.
Batches that are yours: ${mine}. The files out_<batch>.tsv are partly written: run orders.py <batch> first; it says how far they are. Go on from the next sheet, append, never change the lines of others. The last sheets are being loaded since 01:04 UTC today (fetch.log); take the batches in turn if one has to wait. Look at every sheet yourself with the Read tool; no program does the judging.
Then a blind second reading: ${blind} Take 40 houses by chance from the lines that others wrote (style not x), open the photographs (pics/, or the sheets) without looking at the old line, write your own line into ${S}/v6/read/second_${name}.tsv, and only then compare: same style letter, same colour letter, storeys within one. Report the shares and where the two differ.
Work quickly: about two minutes for a sheet. Save after every sheet. Return the report.`,
  { label: `read:${name}`, phase: 'Readings', schema: READ })
const estates = () => agent(`You describe the housing estates of Budapest (blocks of 1957 to 1990) from photographs for Pamacs, a skating game in a faithful Budapest. You know these estates, their systems and their renovations well. S = ${S}.
Your guide is ${S}/v6/estates/README.md: read it all; the form of the JSON files is fixed there. Done so far: out_01.json, out_02.json, out_57.json; sheets and pictures that are already loaded lie in the same folder (sheets2/, kvpics/), list.json has the 23 estates with their number of blocks. This work was paused on 28 December and goes on now: notes that say PAUSE no longer count.
Do the large ones first (number of blocks: 0 Óbuda 296, 3 and 6 Kelenföld 179, 4 and 14 Újpest 163, 5 and 20 Vizafogó 108, 7, 9 and 21 Angyalföld 137, 11, 18 and 22 Békásmegyer 91, 8 Gazdagrét, 10 Újhegy, 12 Losoncinegyed, 13 Újlipótváros, then the rest). For each look for better photographs on Wikimedia Commons, as the guide says: User-Agent data-fetch/1.0, one page every three seconds, one picture a second, obey 429 (many people use this address; it is often refused for some seconds), 2015 or later, every free licence will do for looking. Never the site datashare.ed.ac.uk, no KartaView requests beyond 30 in all, no other site. Look at every photograph yourself; no program does the judging.
What matters for the game: which parts carry the second colour (whole columns of loggias, top storeys, gable ends, parapets, fields between windows), which main colours stand side by side, how the ground floor and the entrances look, how the loggias are glazed in, what stands on the roof, and single blocks that can be told apart with their id of the map (${S}/v6/orto/polys.pkl; loading it takes some seconds and about 1 GB, so do it once and keep what you need).
Where no photograph can be found write "sure": 1 and say so; invent nothing. Save each file as soon as it is good, and check each with python -m json.tool. About two hours. Return the report ("houses" = number of estates now described; "blind": write "none").`,
  { label: 'read:estates', phase: 'Readings', schema: READ })

const houses = (notes) => agent(HEAD('houses') + `Then read docs/handover/round6/houses.md, your brief; docs/FACADE_PIECES.md; docs/handover/readings/README.md; docs/handover/reports/round5_houses.txt and, for the tests of the style rule, docs/another_city/scripts/style_test/. Nothing of the brief has been begun, except the readings themselves, which are now complete:
${JSON.stringify(notes).slice(0, 9000)}
Order of work:
0. tools/facade.mjs and pipeline/test_street.py stop with KeyError 'fence' at pipeline/pack_ground.py:78. Repair them first; they are your eyes.
1. Table of readings: run docs/handover/readings/described.py for all out files (paths in docs/handover/readings/README.md, lists in ${S}/v6/cc0) so that pipeline/facades_ref/houses_described.txt is complete; copy the out files and second_*.tsv into docs/handover/readings/. Then the game uses it: point 1 (a), (b), (c) of the brief. Let the blind second readings decide how far a reading of sureness 1 counts.
2. Offices, schools and public buildings of 1957 to 1990: at least four kinds of windows with own pieces (point 2).
3. Panel blocks by the descriptions of the estates (point 3): which parts carry the second colour. They are ${S}/v6/estates/out_*.json; copy them into docs/handover/readings/estates/ as well.
4. Blank walls (point 4): how many large walls towards a street have no window in the whole city, by which rule, and repair.
5. Photograph beside game for the houses that a visitor passes first (point 1 d). Four others do the direct neighbours of the 35 new models at the same time (docs/facades.json, list landmark_facades, lines at its end); so take the other places: the ring from Nyugati to Blaha Lujza tér, Andrássy út between Oktogon and Kodály körönd, Rákóczi út, Váci utca, the two quays, Bem rakpart, Úri utca. As many as time allows, at least fifty, and say which.
6. The style rule once more with the new readings (point 1 e), tested on the 156 houses that stay out of it.
All pictures of streets need the base of the lead (resume.md). Time: about three hours. Keep the packed game from growing by more than 1.5 MB.` + TAIL,
  { label: 'houses', phase: 'Houses', schema: REPORT, isolation: 'worktree' })

const readings = parallel([
  () => reader('a', '0, 1 and 2 in ' + S + '/v6/read', 'from batches 3, 4 and 5.'),
  () => reader('b', '3, 4 and 5 in ' + S + '/v6/read, then 6 in ' + S + '/v6/read26', 'from batches 0, 1 and 2.'),
  estates,
])
const first = parallel([...KNOWN.map((g) => () => known(g)), street, roofs])
const notes = await readings
log('Readings: ' + notes.map((n) => n ? n.houses : 'missing').join(', '))
const [h, rest] = [await houses(notes), await first]
return { known: rest.slice(0, 4), street: rest[4], roofs: rest[5], readings: notes, houses: h }