export const meta = {
  name: 'houses-with-photographs',
  description: 'Every house that has a photograph is designed with that photograph open; first the tools and the kinds of houses, then seven designers side by side',
  phases: [
    { title: 'Preparation', detail: 'photograph beside game for any house, a file of designs that the game reads, kinds of windows, panel blocks' },
    { title: 'Design', detail: 'seven designers, about 250 houses each, photograph open at every house' },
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

const RULE = `The person who ordered the game said on 28 December and again on 2 January: the photographs are to be consulted WHILE the houses are designed; a description in words is not enough. So: no house that has a photograph gets its look from the description or from a rule alone. You open its photograph (Read), design from what you see, look at the game from the same side, correct. The photograph is a guide as for an artist: no texture, no cut-out, no tracing by a program, no photograph in the repository or the game. Photographs newest first, not before 2016 (estates: from 2015).\n`

const prepare = () => agent(HEAD('houses') + RULE + `Then read docs/handover/round6/houses.md (the box at its top decides where anything differs), docs/FACADE_PIECES.md, docs/handover/readings/README.md with notes_a.md and notes_b.md, docs/handover/reports/round5_houses.txt. The branch round6b-houses may exist from a helper that was stopped at its very beginning; use git checkout -B.
You prepare the work of seven designers who start when you are done. Order of work:
0. tools/facade.mjs and pipeline/test_street.py stop with KeyError 'fence' in pipeline/pack_ground.py. Repair them first.
1. A place for designs: pipeline/facades_ref/designed/<name>.json, one file for each designer, a list of houses, each with the id of the building, address, style, storeys, every field of the front that the game can show (facade_table.FIELDS: windows by storey, axes and their spacing, balconies, bays, gables, ground floor, roof edge, colours), and "photos": title and year of each photograph that was open. The program reads all files of the folder; they go before every rule and before the descriptions. A test: a field that does not exist, a house without "photos", an id that is not in the city stop the packing with a clear message. Where one front of the building needs another look than the next one, the form must allow it.
2. A tool tools/house_beside.mjs (with Python where that is simpler): for a list of ids it makes sheets with the photograph(s) at the left and the game at the right, the camera placed before the same front at the same side as in the photograph, without trees, cars and people in the way, at least 700 pixels for each picture, four to six houses on a sheet. It must show a changed design within seconds to a minute, without packing the city: pack only the buildings of the region into the designer's own build (own_build) or draw the single house. Measure how long 20 houses take; designers will do hundreds.
3. Lists for the designers: all houses of ${S}/v6/read/list.json and ${S}/v6/read26/list.json whose photograph shows the front, without those that are landmark models and those that stand in landmark_facades of docs/facades.json on the branches round6b-known-quarter, -city, -lipot, -buda (git show), sorted into seven neighbourhoods of about the same number: ${S}/r6b/houses/list_1.json to list_7.json, in each the houses that most visitors pass first. Each entry: id, address, local paths of the photographs (fetch what is missing with pipeline/facades_ref/commons.py at 1280 pixels, one a second), title, year, maker, licence, the description. And list_later.json: the houses read in round 5 (houses_seen.txt) with a photograph of 2016 or later, in the same form.
4. Kinds of houses for those without a photograph of their own, each designed with at least ten photographs of such houses open (titles into docs/sources/houses_kinds.md): offices, schools and public buildings of 1957 to 1990 in at least four kinds with their own window pieces; panel blocks by the estates (${S}/v6/estates/out_*.json, photographs of the estates beside them: readerA to C, kvpics, readerB/pics), which parts carry the second colour. Copy the descriptions of the estates into docs/handover/readings/estates/.
5. Blank walls (point 4 of the brief), and the style rule for houses without a photograph counted again with the readings (point 1 e), tested on the 156 houses that stay out of it.
6. Design twenty houses of list_1 yourself with your tool, from photograph to agreement, and write docs/handover/round6/design_houses.md for the designers: how to work, what each field does, pitfalls, two examples with the order of the steps. What the pieces cannot show yet and would be needed often: make it now.
Keep the packed game from growing by more than 1.5 MB.` + TAIL, { label: 'houses:prepare', phase: 'Preparation', schema: REPORT, isolation: 'worktree' })

const DESIGN = { ...REPORT, properties: { ...REPORT.properties, houses: { type: 'integer', description: 'designed with the photograph open and compared with the game beside it' }, left: { type: 'array', items: { type: 'string' }, description: 'houses of the list not done, with the reason' } }, required: [...REPORT.required, 'houses', 'left'] }
const design = (n, ready) => agent(HEAD('houses-' + n) + RULE + `After git checkout merge the branch round6b-houses, which holds the tools made for you. Then read docs/handover/round6/design_houses.md (your guide), docs/handover/round6/houses.md (the box at its top), docs/FACADE_PIECES.md.
Report of whoever prepared the work: ${JSON.stringify(ready ?? 'none: read the branch').slice(0, 6000)}
Your houses: ${S}/r6b/houses/list_${n}.json, from the first to the last. For each house: open its photograph with Read, large enough to count windows; write its design into pipeline/facades_ref/designed/part_${n}.json from what you SEE (the description in the list only tells you where to look); make the sheet with the photograph beside the game; look at it; correct what differs; go on when one recognises the house. Work in batches of about ten houses. Commit after every thirty. Never fill in a house from its description without having opened the photograph; where the photograph does not show the front write the id into "left". What no piece of the game can show and what several of your houses need: make the piece (docs/FACADE_PIECES.md) if it takes less than half an hour, otherwise write it down.
At the end take thirty of your houses by chance, look at the sheets once more with fresh eyes and report how many are recognised at first sight. Return also the paths of six sheets, good and bad ones.` + TAIL, { label: 'houses:design-' + n, phase: 'Design', schema: DESIGN, isolation: 'worktree' })

const ready = await prepare()
if (!ready) throw new Error('the preparation gave no report')
log('Tools are ready, the designers begin')
const designed = await parallel([1, 2, 3, 4, 5, 6, 7].map((n) => () => design(n, ready)))
log('Designed with the photograph open: ' + designed.map((d) => d ? d.houses : 'missing').join(', '))
return { ready, designed }
