export const meta = {
  name: 'finish-round-6',
  description: 'Three teams take over the areas cut off by the usage limit: tablet (map crash and memory, as release 5.1), land (river and ground), shops (Kádár Étkezde, signs, rooms); somebody else then checks Kádár',
  phases: [
    { title: 'Finish', detail: 'tablet and release 5.1; land; shops with Kádár' },
    { title: 'Check', detail: 'Kádár and the shops against the photographs' },
  ],
}
const GAME = '/home/user/claude-sandbox/explorations/budapest-skate', DIR = GAME + '/docs/handover/round6'
const S = '/tmp/claude-0/s/116568036333/scratchpad', T = '/home/user/claude-sandbox/.claude/worktrees'
const LOG = '/root/.claude/projects/-home-user-claude-sandbox/5b749c27-a268-5920-884b-8228672184cd/subagents/workflows/wf_a2206043-932/agent-'
const START = `The game is Pamacs, a skating game in a faithful Budapest. In the morning of 28 December nine colleagues repaired it; a usage limit of the account cut all of them off at about 07:05 UTC, in the middle of a sentence. Their commits, uncommitted changes and notes are there, they themselves cannot be asked. You take over. It is afternoon now; the computer was restarted at 16:08 UTC, no job of theirs runs any more, their private builds are mounted again.
Read ${DIR}/common.md first (what everybody has to know; S = ${S}). What a colleague did last: python ${S}/bin/last_words.py <file> 60 500 (python of the project: /home/user/budapest-raw/venv/bin/python).
Work in your own git worktree. Commit and note after each step: the limit can come again at any moment. Browsers: the team "tablet" needs them first; everybody else starts at most one picture job at a time as long as ${S}/r6/lead/browsers_free does not exist. Leave no process running at the end. Report only what you verified.
`
const REPORT = {
  type: 'object',
  properties: {
    branch: { type: 'string' }, commit: { type: 'string', description: 'last commit; everything that belongs into git is committed' },
    worktree: { type: 'string', description: 'absolute path of the game folder in your worktree' },
    done: { type: 'array', items: { type: 'object', properties: { what: { type: 'string' }, before: { type: 'string' }, after: { type: 'string' }, how_verified: { type: 'string' } }, required: ['what', 'before', 'after', 'how_verified'] } },
    tests: { type: 'string', description: 'which tests ran on the final commit, with their result' },
    pictures: { type: 'array', items: { type: 'string' }, description: 'absolute paths' },
    lead_must: { type: 'array', items: { type: 'string' }, description: 'commands or copies the lead must run after merging, in order' },
    open: { type: 'array', items: { type: 'string' }, description: 'what is not right yet or was not checked' },
  },
  required: ['branch', 'commit', 'worktree', 'done', 'tests', 'pictures', 'lead_must', 'open'],
}
const RELEASE = { type: 'object', properties: { ...REPORT.properties,
  ready: { type: 'boolean', description: 'true only if everything asked for was run on the release folder itself and nothing got worse than in version 5' },
  why: { type: 'string' }, folder: { type: 'string' }, changed: { type: 'string', description: 'absolute path of the list of files that differ from the published version 5' },
  memory: { type: 'string', description: 'textures and buffers in MB on a tablet in version 5 and now: riding, map open, map closed again' } },
  required: [...REPORT.required, 'ready', 'why', 'folder', 'changed', 'memory'] }

phase('Finish')
const tablet = () => agent(`${START}
Your areas: "map" and "memory", and from them a small release of the game, version 5.1. The person who ordered the game plays on a large iPad: when they open the map there, the page loses its picture ("the picture is gone") and the game falls back to its first page. That is the worst fault of the published version, and nobody here has an iPad: only they can say whether the repair helps. So the repair goes out by itself, before the big version 6. It is possible because both areas change only program code; the packed city stays that of version 5.
1. Briefs: ${DIR}/map.md, ${DIR}/memory.md. Notes: ${S}/r6/map/notes.md, ${S}/r6/memory/notes.md. Transcripts: ${LOG}a0c65edb7a0a1feb6.jsonl (map), ${LOG}a3ac8bea27c5d5fc2.jsonl (memory). Branch round6-map is complete (c05037f3). In the worktree of round6-memory (${T}/wf_a2206043-932-2) eight files are not committed; docs/ENGINE.md there still has three gaps (@@BUDGET@@, @@SUMS@@, @@TABLE@@) that wait for measured numbers. Commit that state there as it is, first of all.
2. Branch round6-tablet from claude/gallant-galileo-egxsnh (that is version 5 with documents); merge round6-map, then round6-memory. The lead merged earlier states of both into lead-round6 together with other areas; how conflicts were settled is seen there (3309dd65, c8f97ddd, 58b0f8c8, 124d2e3b): options of the renderer { tool, compress, picture, touch, hidden, tier, thrift: last.thrift, trade, features }; setTier compares q too; resize uses drop(); room() returns at once when the picture is lent or has no width; the map draws in a canvas of its own only where that is meant. Nothing of river, places, rooms, ground may come in.
3. Fill the gaps in the document with numbers you measure (tools/memory.mjs, tests/packing.page.mjs, tests/play_journey.mjs as described there), or say in the text that it was not measured.
4. Test the merged state with the data of version 5 (web/data of the main checkout and /home/user/budapest-build/web2, that is without DATA_DIR of anybody else): all unit tests, also those that need packed data; the page tests; tests/visit_page.mjs; in Chromium and in WebKit (tools/webkit.mjs), as a tablet (--tier low --size 1366x1024 --query "touch=1&compress=etc") a ride, map open, map closed, three times over, then the way back after a lost picture; memory of textures and buffers in each state. Twelve places of the city, day and night, tier low with touch and tier high, version 5 beside the merged state: does any picture look worse? Two missions with tests/missions_play.mjs.
5. Build the release: node tools/release.mjs ${S}/v51 (empty folder; look into docs/HANDOVER.md for how version 5 was built and checked). ${S}/v5 is the published version 5, file by file. Write the list of files that are new, changed or gone (compare contents) to ${S}/r6/tablet/changed.txt. Then play the release folder itself, served as plain files: title, ride, map, back, in Chromium and WebKit.
6. The version shown in the game, if any, becomes 5.1. You publish nothing; the lead does.
You have about an hour and a quarter. When you do not need several browsers any more, create the file ${S}/r6/lead/browsers_free.`,
  { label: 'finish:tablet', phase: 'Finish', schema: RELEASE, isolation: 'worktree' })

const land = () => agent(`${START}
Your areas: "river" and "ground". Briefs: ${DIR}/river.md, ${DIR}/ground.md. Notes: ${S}/r6/river/notes.md, ${S}/r6/ground/notes.md. Transcripts: ${LOG}a478f4ffb72a81ab6.jsonl (river), ${LOG}afdb378d2a6e72591.jsonl (ground). Private builds: own_build river, own_build ground (the ground's holds a repaired terrain; 278 regions).
1. In the worktree of round6-river (${T}/wf_a2206043-932-3) two files are not committed: the passage under the royal palace (pipeline/landmarks/buda_castle.py, tests/landmark_ways.test.mjs). See whether the change is whole, finish it, export the model again, test it, commit it there. Its web/data is a private overlay again.
2. Branch round6-land from lead-round6; merge round6-river and round6-ground into it (the colleague had begun to test just that). lead-round6 holds earlier states of all areas; its merge commits show how conflicts were settled.
3. Finish what the two were on: the ground at the Athletics Centre in the south and what else the notes list as open, in the order in which people see it. The faults the person named: false walls along the lower quay, a gangway that ends at a wall, wavy pavements beside slopes, the hilly quay below Liberty Bridge, one far too steep street in the east (Ráday Gedeon utca). Prove each with a picture at tier low from the pavement, version 5 beside now. For the boardwalk see their screenshot /root/.claude/uploads/5b749c27-a268-5920-884b-8228672184cd/df493969-image.png: find that place and show it.
4. Say exactly which steps of pipeline/pack_all.sh have to run, in which order, with which files copied from where, so that the lead can pack the whole city once with everything; name steps you added.
About an hour and a half.`,
  { label: 'finish:land', phase: 'Finish', schema: REPORT, isolation: 'worktree' })

const shops = () => agent(`${START}
Your areas: "kadar", "places" and "rooms", in this order. Briefs: ${DIR}/kadar.md, ${DIR}/places.md, ${DIR}/rooms.md. Notes: ${S}/r6/kadar/notes.md, ${S}/r6/places/notes.md, ${S}/r6/rooms/notes.md. Transcripts: /root/.claude/projects/-home-user-claude-sandbox/5b749c27-a268-5920-884b-8228672184cd/subagents/workflows/wf_2c90b820-752/agent-a5e5d5887c5789da9.jsonl (Kádár, six minutes of reading), ${LOG}a23ad24f18c2e6863.jsonl (places), ${LOG}a9e8d51c73f92c29b.jsonl (rooms). All branches are committed.
1. Branch round6-shops from lead-round6; merge round6-places (ac32eace) and round6-rooms (db5e0b68). The drawn things of the rooms (web/data/rooms, not in git) lie in ${T}/wf_a2206043-932-5/explorations/budapest-skate/web/data/rooms, the words and signs in ${T}/wf_a2206043-932-4/explorations/budapest-skate/web/data/names: copy, do not link.
2. Kádár Étkezde, completely, as its brief says. It is the place the person named first, and since this afternoon there is a photograph of its front. It must be right.
3. Then what the two others were on: words on invented shops in well-known streets; shop fronts whose window contradicts their name (12,433 real fronts were compared, the list is in the notes); lamps that burn all night before closed windows; the index.json in ${S}/r6/places/build/web2/city knows only one region (a complete one: ${S}/r6/rooms/build2/web2/city).
4. Look at twenty shop fronts that visitors know (Andrássy út, Váci utca, Király utca, Ráday utca, Nagymező utca, the ring), from the pavement at tier low: name, trade and window agree?
5. Say exactly which steps of pipeline/pack_all.sh have to run and what has to be copied into web/data, so that the lead can pack the whole city once with everything.
About two hours. Commit Kádár before you begin with point 3 and copy its pictures to ${S}/r6/kadar/ by then.`,
  { label: 'finish:shops', phase: 'Finish', schema: REPORT, isolation: 'worktree' }).then((r) => r && agent(`${START}
You check and repair what a colleague built; you have not built it. You are an exact observer and a demanding art director. Brief: ${DIR}/kadar.md. Report of the colleague: ${JSON.stringify(r)}
Branch round6-shops-checked from ${r.branch}.
Kádár Étkezde first: open the photographs yourself (front, room, lettering), take your own pictures of the game at tier low from the pavement, with the nose at the glass and from the square, at noon, in the evening and after closing, put them side by side and ask: would a regular guest know the place at once? Then try to refute the report: is the lettering spelled and set as in the photographs; are the oval signs right; is anything on the front still invented and fancy; is what is only inferred called so; does a plaque with an invented person or year still hang anywhere in the city; did other shops lose something they should have kept; is the table for places with a look of their own really separate from the houses, so that another era can exchange it; do all unit tests pass? Then ten other shop fronts of your own choice. Repair what is wrong, the most visible first, and look again.
Return the final report in full (it takes the place of the first one).`,
  { label: 'check:shops', phase: 'Check', schema: REPORT, isolation: 'worktree' }).then((c) => c ?? { ...r, unchecked: true }))

const [t, l, s] = await parallel([tablet, land, shops])
return { tablet: t, land: l, shops: s }
