export const meta = {
  name: 'budapest-round-one',
  description: 'The whole game together for the first time: ten owners look, compare with photographs, repair and prove it',
  phases: [
    { title: 'Look and repair', detail: 'one owner per area: a list of faults first, then repairs in an own branch' },
    { title: 'Check', detail: 'an independent checker tries to refute every repair and looks for what was broken' },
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
const CHECK = {
  type: 'object',
  properties: {
    repairs: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, holds: { type: 'boolean' }, evidence: { type: 'string' } }, required: ['title', 'holds', 'evidence'] } },
    broken: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, severity: { type: 'string', enum: ['must', 'should', 'nice'] }, evidence: { type: 'string' }, fix: { type: 'string' } }, required: ['title', 'severity', 'evidence', 'fix'] } },
    safe_to_merge: { type: 'boolean' }, commit: { type: 'string', description: 'last commit of the branch after your own small repairs' }, advice: { type: 'string' },
  },
  required: ['repairs', 'broken', 'safe_to_merge', 'commit', 'advice'],
}

const COMMON = args.common
const AREAS = args.areas

phase('Look and repair')
const out = await pipeline(
  AREAS,
  (a) => agent(`${COMMON}\n\n## Your area: ${a.title}\n\nYour branch: round1-${a.key} (create it from the main line claude/gallant-galileo-egxsnh in your worktree).\n\n${a.text}`, { label: `own:${a.key}`, phase: 'Look and repair', schema: REPORT, isolation: 'worktree' }),
  (r, a) => r && agent(`${COMMON}\n\n## Your task: check the work of the owner of "${a.title}"\n\nYou are not the owner. Their branch is ${r.branch} at ${r.commit}. Work in your own worktree: check that commit out as branch round1-${a.key}-checked. Try to refute every repair that is reported as done: go to the place, at another hour, from another side, at tier low as well as high, and look. Then look for what the changes may have broken elsewhere (other streets, night, pencil look, probe, shadows, collisions, tests, speed). Small faults you repair yourself and commit; larger ones you report. Run the unit tests that touch the changed files.\n\nThe owner's brief was:\n${a.text}\n\nThe owner's report:\n${JSON.stringify(r)}`, { label: `check:${a.key}`, phase: 'Check', schema: CHECK, isolation: 'worktree' })
    .then((c) => ({ key: a.key, owner: r, check: c })),
)
return out
