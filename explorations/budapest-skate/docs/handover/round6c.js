export const meta = {
  name: 'last-known-buildings-and-yards',
  description: 'Ten well-known buildings that nobody has begun, each looked at again by somebody else; courtyards and squares from the aerial photograph; the pavements that are still wavy',
  phases: [
    { title: 'Build', detail: 'three modellers: ten buildings' },
    { title: 'Ground', detail: 'courtyards and squares from the aerial photograph; wavy pavements beside slopes' },
    { title: 'Second look', detail: 'somebody else beside the photographs, and repair' },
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

const GROUPS = [
  { key: 'new-pest', list: 'Hotel Memories Budapest, Wesselényi utca 4 (r3479355; the person who ordered the game named this house: its sign and its place were wrong in version 5; photographs not older than 2016); church of Saint Teréz, Nagymező utca / Király utca (w25215160, part 0); Madách theatre, Erzsébet körút 29-33 (r20144871)' },
  { key: 'new-centre', list: 'Lutheran church, Deák tér 4 (w24322299); Wenckheim palace, the Szabó Ervin library, Reviczky utca 1 (w254044422); Red Hedgehog house, Hess András tér 3 (w379070848; described in docs/sources/known_buda.md); Museum of Military History, Kapisztrán tér 2-4 (w315142849). The Holy Trinity column needs no model: pipeline/landmarks/finance_ministry.py has it' },
  { key: 'new-park', list: 'Gundel restaurant beside the zoo, Gundel Károly út 4 (w25227262; photographs and the next command in docs/sources/known_lipot.md); Reformed church, Pozsonyi út (w135109579); Rosary church, Thököly út 56 (w257207951)' },
]
phase('Build')
const build = pipeline(GROUPS,
  (g) => agent(HEAD(g.key) + `You are a modeller. Then read docs/handover/round6/known.md, your brief (its branch names and budgets are of the first round; yours: branch round6b-${g.key}, models to ${S}/r6b/known/${g.key}/models/), docs/LANDMARK_KIT.md, the files docs/sources/known_*.md that name your buildings, and ${S}/r6b/known/wishes.md (what the kit can do since today: windows with frames, panes and curtains).
Your buildings, the most important first: ${g.list}.
What the person said about the last models: they "are still missing details". So before you call a building finished, put photograph and model side by side in one picture, from the same place, and name everything that the photograph has and the model lacks: cornices, string courses, window hoods, frames, balconies, railings, portals, shop windows, gutters, dormers, chimneys, lanterns, steps, stains; then add what one sees from the pavement at tier low.
The packed city is ready: look at each building in its street too, with its neighbours. About two and a half hours. Commit after each building.` + TAIL, { label: `build:${g.key}`, phase: 'Build', schema: REPORT, isolation: 'worktree' }),
  (r, g) => r && agent(HEAD(`${g.key}-checked`).replace('claude/gallant-galileo-egxsnh, then look', `${r.branch}, then look`) + `You did not build these models. You have lived in Budapest for decades, you are a demanding art director and an exact measurer, and you can use the kit yourself (docs/LANDMARK_KIT.md, docs/handover/round6/known.md). Report of the modeller: ${JSON.stringify(r)}
For each building open photographs yourself, also one that the modeller did not use; take pictures of the model from the same places with the same angle of view, in its street, at tier low; put them side by side. Would somebody from Budapest know it at once? Outline, height against the neighbours, axes, storeys, portal, gable, towers, roof, colours, windows, details; does it stand on the ground, does it meet its neighbours, is anything replaced that should stay? Then repair, the most visible first, and look again. Copy the final models to ${S}/r6b/known/${g.key}/final/. About an hour.` + TAIL, { label: `look:${g.key}`, phase: 'Second look', schema: REPORT, isolation: 'worktree' }).then((c) => c ? { group: g.key, final: c } : { group: g.key, final: r, unchecked: true }))
const yards = agent(HEAD('yards') + `Then read docs/handover/round6/yards.md, your brief, docs/handover/reports/round6_yards_state.txt (where the owner before you stopped), docs/sources/aerial.md. Thirteen pavings of squares are in the game already; no courtyard is. Do point 1 (courtyards of the town houses), point 2 (plots, estates, factory yards) as far as the look for each face goes, then what is left of point 3, then point 4. The heights and outlines of the ground stay as they are.
Your result is a table that ground_partition.py or pack_ground.py reads, made by a module of its own; the lead packs the city once more at the end of the day. Show it in your private build for two regions of the middle and one of the outer city. About two and a half hours.` + TAIL, { label: 'yards', phase: 'Ground', schema: REPORT, isolation: 'worktree' })
const ground = agent(HEAD('ground') + `Then read docs/handover/round6/ground.md, your brief; docs/handover/reports/round6_land.txt (what the owner before you did, and the list OPEN); the section "Ground, streets and bridges" of docs/handover/issues.md; docs/STREET.md. The quay below the Liberty Bridge, Ráday Gedeon utca and the stairs at kerbs are done and packed. What the person listed and what is not done: "wavy pavements beside slopes". The run of today says: waves over 0.12 m on ways and pavements at 39,441 places before terrain_paved.py, at 26,922 after it.
First find out what these 26,922 places are: how many a skater or walker really sees (height, length, class, near a street or not), where they come from (bank, wall that the map lacks, metro entrance, path to stairs, strips that disagree, border of a region, a hill that is really there), and draw 40 by chance at tier low from the pavement. Then repair the largest causes first. Every simple cure moved the waves elsewhere before, so measure the whole city before and after with the same tool (terrain_waves.py), and look at ten other places on slopes. Then the named places of issues.md: Carl Lutz rakpart, Hunyadi János út, metro entrance at Deák tér, Jane Haining rakpart, stairs of Verejték utca, stairs into the river at 152,125, the ground before the Hotel Gellért, the pale kerb across the road at the foot of the ramp of Ráday Gedeon utca and on Fővám tér, footbridge 2255,3134, the paths on the lower quay near 436,-1611, 437,-223 and 625,329.
Then the banks: where the ground beside open water lies lower than the water, the sheet of water ends in the air over a pit. docs/handover/round6/scripts/dips.py <pack folder> finds the corners of the ground on the outline of the Danube, lakes and ponds that lie more than 0.2 m under the water beside them (2 January: 495 corners at 70 places; the longest at 2048,4096, 2817,-7480 and 768,-4760), sunk.py all ground within 6 m of water that is lower than it (51,663 m2, much of it behind a dike, under a moored ship or under a model, which is no fault). Look at ten of them first. Likely cure: water is held by a bank, so ground beside open water is at least 0.2 m above it and falls off behind with a slope of 1 in 2. One flight of stairs (w389102081 at 1421,5932) leads down a bank and ends 2 m under water; it is not built now and leaves a pit.
The owner "yards" works on what covers the ground (ground_look.py, ground_partition.py fill_rest, squares.py, paving.js) at the same time; you own the heights (terrain_*.py, ground_slopes.py, decks.py) and pack_ground.py. Heights reach into every step of the packing, so give the lead exact commands with the expected numbers; the lead packs the whole city once more at the end of the day. About two and a half hours.` + TAIL, { label: 'ground', phase: 'Ground', schema: REPORT, isolation: 'worktree' })
return { buildings: await build, yards: await yards, ground: await ground }
