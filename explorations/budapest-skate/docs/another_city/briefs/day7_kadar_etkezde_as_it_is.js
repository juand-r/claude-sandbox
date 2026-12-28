export const meta = {
  name: 'kadar-etkezde-as-it-is',
  description: 'One owner makes Kádár Étkezde true from the photographs (front, lettering on the glass, room, no invented plaques); a second one compares with the photographs and repairs',
  phases: [
    { title: 'Build', detail: 'front from the street, lettering on the glass, room, plaques' },
    { title: 'Check', detail: 'somebody else compares with the photographs and repairs' },
  ],
}
const DIR = '/home/user/claude-sandbox/explorations/budapest-skate/docs/handover/round6'
const S = '/tmp/claude-0/s/116568036333/scratchpad'
const REPORT = {
  type: 'object',
  properties: {
    branch: { type: 'string' },
    commit: { type: 'string', description: 'last commit; everything that belongs into git is committed' },
    worktree: { type: 'string', description: 'absolute path of the game folder in your worktree' },
    front: { type: 'string', description: 'what the front looks like now, what is known, what is inferred, which photographs were found (title, year, maker, licence)' },
    room: { type: 'string', description: 'what one sees through the glass by day, in the evening, after closing' },
    plaques: { type: 'string', description: 'how many invented plaques there were in the city, where they hung, what became of them' },
    old_shops: { type: 'string', description: 'other simple eating places that had the fancy front, and what was changed' },
    table: { type: 'string', description: 'how another place gets a look of its own' },
    pictures: { type: 'array', items: { type: 'string' }, description: 'absolute paths; the first one shows photographs and game side by side' },
    tests: { type: 'string', description: 'which tests ran, with their result' },
    lead_must: { type: 'array', items: { type: 'string' }, description: 'commands or copies the lead must run after merging, in order' },
    open: { type: 'string', description: 'what is not right yet or was not checked' },
  },
  required: ['branch', 'commit', 'worktree', 'front', 'room', 'plaques', 'old_shops', 'table', 'pictures', 'tests', 'lead_must', 'open'],
}

phase('Build')
const built = await agent(`You own the area "kadar" of the game Pamacs, a skating game in a faithful Budapest. Read ${DIR}/common.md first (what everybody has to know; S = ${S}), then your brief, ${DIR}/kadar.md, and do the work described there completely, in your own git worktree.
The computer is busy with other teams: use previews and unit tests while you design, take pictures in the real renderer in the background and only a few at a time, commit after each finished part. Leave no process running at the end and keep your worktree. Return the report: only what you verified.`,
  { label: 'own:kadar', phase: 'Build', schema: REPORT, isolation: 'worktree' })
if (!built) return { kadar: null }

phase('Check')
const checked = await agent(`You check and repair one place in the game Pamacs, a skating game in a faithful Budapest: Kádár Étkezde, Klauzál tér 9. You did not build it. You are an exact observer and a demanding art director. Read ${DIR}/common.md first (S = ${S}), then the brief ${DIR}/kadar.md.
Report of the owner: ${JSON.stringify(built)}
Work in your own worktree on a new branch round6-kadar-checked that starts from ${built.branch}.
Open the photographs yourself, take your own pictures of the game at tier low from the same places (from the pavement, with the nose at the glass, from the square; at noon, in the evening, at night after closing), put them side by side and ask: would a regular guest know the place at once? Then try to refute the report point by point: is the lettering on the glass spelled and set as in the photograph; is anything on the front still invented and fancy; is what is only inferred called so; does a plaque with an invented person or year still hang anywhere in the city; did other shops lose or change something they should have kept; is the table really separate from the houses, so that another era can exchange it; do the tests pass? Repair what is wrong, the most visible first, and look again.
Return the final report in full (it takes the place of the first one).`,
  { label: 'check:kadar', phase: 'Check', schema: REPORT, isolation: 'worktree' })
return checked ? { kadar: checked } : { kadar: built, unchecked: true }