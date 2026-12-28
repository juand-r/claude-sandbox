export const meta = {
  name: 'budapest-facades',
  description: 'House fronts of Budapest: 94 pieces by five modellers with critics, the wall shader, the rules that dress 100,000 houses',
  phases: [
    { title: 'Build', detail: 'five authors of pieces, one of the wall shader, one of the rules' },
    { title: 'Critique', detail: 'an independent critic compares with photographs' },
    { title: 'Improve', detail: 'defects fixed' },
  ],
}

const PIECES = {
  type: 'object',
  properties: {
    pieces: { type: 'array', items: { type: 'object', properties: {
      name: { type: 'string' }, status: { type: 'string', enum: ['finished', 'usable', 'missing'] }, triangles: { type: 'array', items: { type: 'integer' }, description: 'levels 0 and 1' },
      weak: { type: 'string', description: 'what is still wrong or differs from docs/facades.json, or empty' } }, required: ['name', 'status', 'triangles', 'weak'] } },
    looked_at: { type: 'string', description: 'which photographs were compared with which pictures, and the result' },
    kit_problems: { type: 'array', items: { type: 'string' } },
    for_the_walls: { type: 'array', items: { type: 'string' }, description: 'what the wall shader or the rules must do so that these pieces look right' },
  },
  required: ['pieces', 'looked_at', 'kit_problems', 'for_the_walls'],
}
const DEFECTS = {
  type: 'object',
  properties: {
    grade: { type: 'integer', description: '1 (unusable) to 10 (a street of these cannot be told from a photograph at 15 m)' },
    verdict: { type: 'string' },
    defects: { type: 'array', items: { type: 'object', properties: { piece: { type: 'string' }, title: { type: 'string' }, severity: { type: 'string', enum: ['must', 'should', 'nice'] },
      evidence: { type: 'string', description: 'photograph and picture, or numbers' }, fix: { type: 'string', description: 'concrete, with numbers' } }, required: ['piece', 'title', 'severity', 'evidence', 'fix'] } },
    keep: { type: 'string' },
  },
  required: ['grade', 'verdict', 'defects', 'keep'],
}
const WORK = {
  type: 'object',
  properties: {
    done: { type: 'array', items: { type: 'string' } }, checked: { type: 'string', description: 'tests, pictures and numbers with their results' },
    changed_files: { type: 'array', items: { type: 'string' } }, open: { type: 'array', items: { type: 'string' }, description: 'known faults, things left out, decisions the lead must take' },
    how_to_use: { type: 'string', description: 'fields, functions, names that others need' }, cost: { type: 'string', description: 'time per frame before and after in the same view, bytes, triangles, texture memory' },
  },
  required: ['done', 'checked', 'changed_files', 'open', 'how_to_use', 'cost'],
}

const COMMON = `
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
const MAIN = `
Work in the main checkout: /home/user/claude-sandbox/explorations/budapest-skate (no worktree). Do not use git at all; the lead commits. Change only the files named as yours.
`
const AUTHORS = [
  { key: 'eclectic', file: 'pipeline/modules/eclectic.py', list: 'author_file "eclectic" (17 pieces: ecl_*, pal_*)', note: 'These are the houses of 1860 to 1914 that make Pest what it is: Andrassy ut, the Great Boulevard, Lipotvaros, Terezvaros. They matter more than all others together. Work out shared parts once (moulded surround, sill on little brackets, consoles with a volute, straight hood, triangular and segmental pediment with a sunk field, cartouche, colonnettes) as functions with sizes, then build the pieces from them. The old Budapest window: two leaves, a thick cross bar at about three quarters of the height, one or two small panes above; outer frame set back 12 to 18 cm.' },
  { key: 'secession', file: 'pipeline/modules/secession.py, pipeline/modules/balconies.py and web/src/world/facade/railings.js', list: 'author_file "secession" (6 pieces: sec_*) and "balconies" (8 pieces: bal_*, ori_old)', note: 'Balconies come first: they stand on every main street and are what a skater rides on, so slab, brackets, railing and door must be right in silhouette. Railings are flat panels in which the shader cuts a pattern (railings.js: RAILINGS in modules/base.py has the same order; you may add patterns at the end of both lists, and only there): make the patterns of Budapest (plain bars with rings, scrolls, cast-iron lyres, Art Nouveau whiplash, steel tubes with sheet panels) convincing from 3 m and calm from 60 m, with correct width of bars and anti-aliasing by the size of a pixel. The bay window ori_old hangs over the pavement through a storey and is stacked over several floors.' },
  { key: 'modern', file: 'pipeline/modules/modern.py', list: 'author_file "modern" (23 pieces: mod_*, soc_*, s60_*, pan_*, new_*, off_*)', note: 'Houses from 1920 to today: Ujlipotvaros of the 1930s, socialist realism, the slabs of 1960, prefabricated estates (10 to 12 storeys, seen by the thousand in Obuda, Kelenfold, Ujpalota: joints between panels, loggias, some closed with glass by their owners), new flats, offices with curtain walls. They have little ornament, so everything depends on exact proportions, depth of the reveals, thin frames, shutter boxes, joints, ledges and on small irregular things of real life (a closed loggia, an air conditioner beside a window, a half lowered shutter). Window bands and curtain walls must join their neighbours without a seam.' },
  { key: 'houses', file: 'pipeline/modules/houses.py', list: 'author_file "houses" (21 pieces: bar_*, vil_*, hou_*, ind_*, chu_*, box_*, gla_*, yard_*)', note: 'Baroque houses of the Castle and Vizivaros (deep walls, stone frames, small windows), villas of the hills, 43,000 family houses, factories, churches, halls, and the courtyards with their open galleries (yard_gallery: door and kitchen window of a flat on the gallery; the gallery itself with slab and railing is drawn by the wall engine). Priority 1 first.' },
  { key: 'ground', file: 'pipeline/modules/ground.py', list: 'author_file "ground" (19 pieces: gate_*, door_*, shop_*, grd_*, blank)', note: 'The ground floor is what the player passes at arm\'s length all the time: gates of apartment houses (heavy wooden double doors with panels, iron grilles, transom lights, stone frames, wheel guards), shop fronts of all ages (arched stone openings with a recessed door, wooden portals of 1900, aluminium and glass, roller shutters half down, sign boards, awnings), basement windows with gratings. Give them the most detail that the budget of triangles and the relief allow. Shops need glass that goes nearly to the pavement, a recessed door, and a board for a sign (material sign) above; the text on it comes later from map data, so leave a clean field and note its rectangle in the docstring and in your report.' },
]

const piece = (a) => `${COMMON}${MAIN}
Your files: ${a.file}. You make the facade pieces with ${a.list} of docs/facades.json. Names, cells, roles, openings and tags as there.
${a.note}
Take about 70 minutes. Order: priority 1 first, all of them in a correct simple form, then detail, then priority 2 and 3. A piece that is missing looks like a bare wall in the city, so none of priority 1 may be missing.
Before you report: bake all your pieces without an error, look at a contact sheet of all of them, and at one or two pictures of the real renderer.`

phase('Build')
const authors = pipeline(AUTHORS,
  (a) => agent(piece(a), { label: `build:${a.key}`, phase: 'Build', schema: PIECES }),
  (r, a) => r && agent(`${COMMON}${MAIN}
You did not make these pieces; you are the critic: somebody who has walked past the houses of Budapest for decades, a demanding art director and an exact measurer in one person. A colleague made the pieces with ${a.list} in ${a.file}.
Their report: ${JSON.stringify(r)}
Take your own contact sheets (python -m modules.base sheet ...) and two or three pictures from the real renderer (tools/facade.mjs: across the street, and one window from 6 m), put them side by side with photographs of such houses, and compare numbers with docs/facades.json. Check level 0 against the relief (near and far must agree in shape and place), and level 1 for
things that vanish or jump. About 25 minutes. Then list what keeps them from being convincing, the most important first, at most 20 in all, each with evidence and a concrete fix. Change no file. Matters of taste are not "must".`,
    { label: `critique:${a.key}`, phase: 'Critique', schema: DEFECTS }).then((c) => ({ built: r, critique: c })),
  (x, a) => x && x.critique && agent(`${COMMON}${MAIN}
Your files: ${a.file}. Pieces: ${a.list} of docs/facades.json. ${a.note}
A colleague made them and a critic examined them. Improve them now, about 45 minutes, the most visible things first.
Report of the maker: ${JSON.stringify(x.built)}
Findings of the critic: ${JSON.stringify(x.critique)}
Fix every "must" and "should" (if you disagree with one, say why with evidence), then go on improving what you see yourself. Bake everything at the end and report the final state in full (it replaces the first report).`,
    { label: `improve:${a.key}`, phase: 'Improve', schema: PIECES }).then((f) => ({ author: a.key, final: f, critique: x.critique })),
)

const walls = () => agent(`${COMMON}
Your job: the wall engine of the game, so that houses look like rendered, bricked, soiled, lived-in buildings and not like coloured boxes. You own web/src/world/facade/{glsl,layout,near,near_mesh,profiles,pieces}.js and the roof shader in web/src/world/shaders.js. You work in your own git worktree (the current directory, folder explorations/budapest-skate).
First: git merge claude/gallant-galileo-egxsnh (the main line), then git checkout -b part-walls . Link the data that git does not hold: mkdir -p web/data && ln -s /home/user/claude-sandbox/explorations/budapest-skate/web/data/tex web/data/tex . Commit often, end each commit message with the two lines
(the two lines at the end of a commit message that the session itself prescribes)
Claude-Session: https://claude.ai/code/session_01A4TuTi3LwzXEe3xoQ42sg8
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
Take about 100 minutes, in small steps that always run, with pictures side by side with photographs. Keep node --test tests/*.test.mjs green and add tests for changed layout rules. At the end write the section "Facades" of docs/ENGINE.md (engine side: fields, bands, near and far, costs), merge the main line once more, run the tests, take a last set of pictures, commit.`,
  { label: 'build:walls', phase: 'Build', schema: WORK, isolation: 'worktree' })

const rules = () => agent(`${COMMON}${MAIN}
Your file: pipeline/facade_table.py (you may add pipeline/facade_rules.py and tests/facade_rules_test.py). Your job: give each of the 100,000 real buildings its front: house type, pieces for each storey, axes, storey heights, colours, surfaces, mouldings, balconies, shops, gates, dirt, light at night. Others use facade_table.py while you work (tools/facade.mjs),
so develop in a copy (facade_table_new.py), and replace the original only with a version that has passed your checks and tools/facade.mjs.
Input: /home/user/budapest-build/buildings.pkl and walls.pkl (complete since 02:00 UTC; look at the keys: id, poly, eave, levels, h_src, style, year, color, roof_mat, roof_color, use, name, street, number, quarter, zone, landmark), docs/facades.json (read "meta" and "frame" first; docs/facades.md explains), shops and other points in /home/user/budapest-build/objects.pkl or the OSM extracts in
/home/user/budapest-raw. pack_buildings.py calls table(buildings, gref, terrain) for the buildings of one region; if you need knowledge about the whole city (type of street, distance, shops near a front, neighbours), compute it once in a step of its own that writes BUILD/facades.pkl, and let table() read that file.
What is wanted:
1. One house type per building (styles[...].types: weights by zone main, side, outer and years), then its pieces by name (Choice.number(name) knows all names, also of pieces that are not made yet; fail loudly for a name that does not exist): mod1, mod1b, mod2, modTop, modTopB, modGround, modYard, door, shop, balcony, balconyShare, balconyFloors; "alternate" lists use the b fields.
2. Storey heights by the formula of docs/facades.md section 2 (cornice, frieze, split of the ground floor, storey_by_levels, ground_without_shops, one_field). Where levels and eave of the data contradict each other, trust the height and correct the levels within reason; count how often and report. Width of axes from the cell of the chosen piece and the walls of the house, so that gates and windows are not stretched.
3. Colours by the weights of each style with believable neighbours: no two adjoining houses of the same colour unless the data say so; colours of OSM win; trim_rule, base_rule, frame colours; surfaces plaster and baseMat by name through packlib.material_number (57 layers in web/data/tex/materials.json); dirt by style, street and year; renovated houses clean, others black.
4. Cornice, courses, rustic, quoins, parapet, plinth, end piers with their shares; roof colours; lit, curtain. The meaning of the numbers is in web/src/world/facade/layout.js, profiles.js and glsl.js; an author of the wall shader works on these at the same moment with the meanings in docs/facades.json (rustic 0 none, 1 flat joints, 2 bevelled blocks, 3 banded; quoins 0 none, 1 plain, 2 alternating; parapet as in the JSON).
5. Shops where real shops are: use the points of OSM (shop, amenity, craft) to decide which fronts have shops, with shares by zone where the map is silent; gates in the middle or at the end as given.
6. landmark_facades: 283 real houses with what is known about them (274 with an OSM id): give them what is written there.
7. Same city after every run (seed from the id), and quick: all buildings in about two minutes on a free core.
Check it with numbers against the research (table by style and zone: share of types, pieces, colours, shops, balconies, storey heights, widths of axes: wanted and got) and with pictures: about ten houses of each important style with tools/facade.mjs --houses, and the real streets of the five inner regions: copy /tmp/claude-0/s/116568036333/scratchpad/rb (a build folder with links to the real data) for yourself, run
BUDAPEST_REGIONS="0,0 0,1 1,0 -1,0 0,-1" BUDAPEST_BUILD=<your copy> python pack_buildings.py and python pack.py <your folder>/city , link pieces and tex beside it (see /tmp/claude-0/s/116568036333/scratchpad/rdata), then DATA_DIR=<your folder> node tools/shot.mjs ... --query "parts=City,Solid,Probe" (python where.py "Andrassy ut" gives camera places).
Take about 80 minutes. Report the table, open questions and every assumption that is a guess.`,
  { label: 'build:rules', phase: 'Build', schema: WORK })

const [p, w, r] = await Promise.all([authors, walls(), rules()])
return { pieces: p.map((x, i) => x ?? { author: AUTHORS[i].key, failed: true }), walls: w ?? { failed: true }, rules: r ?? { failed: true } }