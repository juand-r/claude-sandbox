export const meta = {
  name: 'budapest-round-one',
  description: 'The whole game together for the first time: six owners look, compare with photographs, repair and prove it',
  phases: [
    { title: 'Look and repair', detail: 'one owner per area: a list of faults first, then repairs in an own branch' },
  ],
}

const REPORT = {
  type: 'object',
  properties: {
    branch: { type: 'string' }, commit: { type: 'string', description: 'last commit; everything must be committed' },
    faults: { type: 'array', items: { type: 'object', properties: {
      title: { type: 'string' }, severity: { type: 'string', enum: ['must', 'should', 'nice'] }, place: { type: 'string', description: 'exact --at/--look/--hour or steps' },
      state: { type: 'string', enum: ['repaired', 'open', 'belongs to another part'] }, proof: { type: 'string', description: 'pictures before and after, or numbers' },
      cause: { type: 'string' }, fix: { type: 'string', description: 'what was changed, or, if open, exactly what should be changed and where' } },
      required: ['title', 'severity', 'place', 'state', 'proof', 'cause', 'fix'] } },
    verdict: { type: 'string', description: 'plain words: how good is this area now against the photographs or the reference game, what gives it away' },
    lead_must: { type: 'array', items: { type: 'string' }, description: 'commands the lead must run after merging (packing steps with arguments), order, expected result' },
    numbers: { type: 'string', description: 'cost before and after: draws, triangles, MB, ms, bytes; and how measured' },
    advice: { type: 'string' },
  },
  required: ['branch', 'commit', 'faults', 'verdict', 'lead_must', 'numbers', 'advice'],
}
const COMMON = args.common
const AREAS = args.areas

phase('Look and repair')
const out = await parallel(AREAS.map((a) => () => agent(`${COMMON}\n\n## Your area: ${a.title}\n\nYour branch: round1-${a.key} (create it from the main line claude/gallant-galileo-egxsnh in your worktree).\n\n${a.text}`, { label: `own:${a.key}`, phase: 'Look and repair', schema: REPORT, isolation: 'worktree' }).then((r) => ({ key: a.key, owner: r }))))
return out
